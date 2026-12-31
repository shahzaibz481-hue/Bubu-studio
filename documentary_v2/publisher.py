"""Posts videos the owner has approved, each one once per platform. Nothing else can be posted.

A row is posted only while its video is approved by the owner, still passes every quality rule, and has no
earlier row for the same platform. A row is saved as `posting` before any upload starts, so a run that stops
half way is flagged for checking and never uploaded a second time. Every step is kept in `publish_log.json`.

Routes: `api` rows are posted by GitHub itself. `vidiq` rows are posted through the owner's connected vidIQ
account, whose worker leaves its results in `publish_results/`; tokens never enter this repository.

    python -m documentary_v2.publisher run        # plan, post what GitHub can post, record results
    python -m documentary_v2.publisher next --platform tiktok --mode clip   # the next free posting time, nothing else
    python -m documentary_v2.publisher accounts   # check the linked accounts, post nothing
"""
from __future__ import annotations

import hashlib
import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import growth, rivals, seo_learning, standards as S
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso
from documentary_v2.decisions import settings
from documentary_v2.seo_scheduler import windows, with_channel

DATA, LOG, PKT = Path("data/doc_v2"), "publish_log.json", timezone(timedelta(hours=5))
GO_LIVE = "2026-12-25T17:29:00+00:00"   # the owner asked for publishing at this moment; earlier approvals were only reviews
PLATFORMS = {"main": ("youtube", "facebook"), "short": ("youtube", "tiktok", "instagram", "facebook"), "clip": ("tiktok", "instagram")}
# The owner left the times to the studio (28 Dec 2026). The start values follow Buffer's 2026 study: evenings from 6 to 11 PM first, then
# late mornings and midday, nothing in the night. On YouTube, 58 of the 60 films that lifted
# Hindi and Urdu documentary channels in December 2026 (rivals.json) went up before 9 PM, so ours start at 4, 6 and 8 PM. The day's upload is at 1:20 PM, just after YouTube's free uploads renew; what is approved later goes up with the 5:20 PM run. They stand two hours or more apart where the day allows it, and real views reorder them.
# TikTok (29 Dec 2026): of 24 posts, the 11 before 4 PM got 2 to 41 views, 5 of the 13 after it more than 100. A hint, not a proof, so mornings are left out.
SLOTS = {"youtube": ("16:00", "17:00", "18:00", "18:45", "19:30", "20:00", "20:30", "21:30"), "facebook": ("09:00", "12:30", "17:30", "19:30", "21:30"), "tiktok": ("14:35", "15:50", "17:05", "18:20", "19:35", "20:50", "22:05", "23:15"), "instagram": ("14:50", "16:05", "17:20", "18:35", "19:50", "21:05", "22:15", "23:20")}
MAIN_TIMES = ("16:00", "18:00", "20:00")                           # YouTube's documentaries; its other times are for Shorts
A_DAY = {("youtube", "main"): 1, ("youtube", "short"): 2, ("facebook", "main"): 1, ("facebook", "short"): 2}          # at most one main film and two Shorts per day
A_WEEK = {("youtube", "main"): 7, ("youtube", "short"): 14}  # owner target: seven main documentaries and fourteen Shorts per week
MIN_SPACING = {"youtube": 3600, "facebook": 3600, "tiktok": 3600, "instagram": 3600}
APART = 3600          # seconds between two posts on one platform, where the day allows it
OPEN, CLOSED, MAX_TRIES = {"pending", "paused"}, {"withdrawn", "failed"}, 3   # "paused": the owner switched posting off


def moment(platform: str, date: datetime, slot: str) -> datetime:
    """The minute of one posting time on one day. The owner, 30 December 2026: another time every day on every platform, but still the good hours.
    So the whole day of a platform moves by up to 20 minutes and every post by up to 9 more; the same day always gives the same answer, and no post lands on a round minute."""
    dice = lambda key, span: int.from_bytes(hashlib.sha256(f"{platform}|{date:%Y-%m-%d}|{key}".encode()).digest()[:4], "big") % (2 * span + 1) - span
    m = int(slot[:2]) * 60 + int(slot[3:]) + dice("day", 20) + dice(slot, 9); return date + timedelta(minutes=m + (m % 5 == 0))


def load(path: Path, default: Any) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def may_publish(item: dict[str, Any], owner: str) -> str:
    """Empty when this exact video may be posted now, otherwise the reason it may not."""
    if item.get("mode") not in PLATFORMS: return "not a publishable video"
    if item.get("status") != "approved": return f"status is {item.get('status')}"
    if str(item.get("approved_by", "")).lower() != owner.lower(): return "not approved by the owner"
    last = (item.get("decision_history") or [{}])[-1]
    if last.get("action") != "approve" or str(last.get("reviewer", "")).lower() != owner.lower(): return "the newest decision is not the owner's approval"
    if datetime.fromisoformat(item["approved_at"]) < datetime.fromisoformat(GO_LIVE): return "approved before publishing was switched on"
    return ", ".join(S.blocking_reasons({**item, "status": "ready_for_review"}))


def next_slot(platform: str, rows: list[dict[str, Any]], now: datetime, posts: list[dict[str, Any]] | None = None, mode: str = "short", long: bool = False) -> tuple[str, str]:
    """The next free posting time (Pakistan) at least 40 minutes ahead, and why it was chosen: "every slot", "test" or "measured".
    TikTok and Instagram fill all their times, so there the order of the parts counts; elsewhere the times are tested in turn until real views name the best one."""
    day = now.astimezone(PKT).replace(hour=0, minute=0, second=0, microsecond=0); kind = "main" if mode == "main" else "short"; live = [r for r in rows if r["platform"] == platform and r["status"] not in CLOSED]; taken = {r["publish_at"] for r in live}
    if long and day.weekday() in (4, 5): day += timedelta(days=6 - day.weekday())          # Sunday's long film waits for its Sunday; one that became late does not wait a week
    times = SLOTS[platform] if platform != "youtube" else MAIN_TIMES if kind == "main" else tuple(t for t in SLOTS["youtube"] if t not in MAIN_TIMES); most = A_DAY.get((platform, kind), len(times))
    for d in range(60):
        date = day + timedelta(days=d); same = sum(r["publish_at"][:10] == date.date().isoformat() and (r["mode"] == "main") == (kind == "main") and not r.get("swapped_from") for r in live)          # an old film shown again never pushes the film of the day to a later day
        if same >= most: continue
        week_start = date.date() - timedelta(days=date.weekday())
        week_end = week_start + timedelta(days=7)
        weekly_cap = A_WEEK.get((platform, kind))
        if weekly_cap is not None:
            weekly = 0
            for row in live:
                if row.get("platform") != platform or (row.get("mode") == "main") != (kind == "main") or row.get("swapped_from"): continue
                try: posted_day = datetime.fromisoformat(row["publish_at"]).astimezone(PKT).date()
                except (KeyError, TypeError, ValueError): continue
                weekly += week_start <= posted_day < week_end
            if weekly >= weekly_cap: continue
        order, why = (times, "every slot") if platform in ("tiktok", "instagram") else windows(times, [p for p in posts or [] if p.get("platform") == platform and (p.get("mode") == "main") == (kind == "main")], date.toordinal() * most)
        free = [t for s in order if (t := moment(platform, date, s)) >= now + timedelta(minutes=40)]
        gap = lambda t: min((abs((t - datetime.fromisoformat(x)).total_seconds()) for x in taken), default=APART)      # two posts close together take each other's first viewers
        free = [t for t in free if gap(t) >= MIN_SPACING.get(platform, APART)]
        if free and why == "every slot": return free[0].isoformat(), why      # the parts of a film stay in their order
        if free: return max(free, key=lambda t: min(gap(t), APART)).isoformat(), why      # the first in order that stands an hour from every other post, else the one furthest away
    raise RuntimeError(f"No free posting time for {platform}")


def without_links(text: str) -> str:
    """Facebook hardly spreads posts that lead away from it: the sources stay by name, their addresses are on YouTube."""
    text = re.sub(r"(?m)^Full documentary: https?://\S+\n*", "", text); return re.sub(r"[ \t]*:?[ \t]*https?://\S+", "", text).strip()


def file_for(item: dict[str, Any], platform: str) -> str:
    """Facebook puts every video in a tall frame, so it gets the film's tall version when there is one."""
    return (item.get("tall_video_url") if platform == "facebook" and item["mode"] == "main" else "") or item["video_url"]


def text_for(item: dict[str, Any], platform: str) -> dict[str, Any]:
    seo = item.get("seo") or {}; short = item["mode"] != "main"; y = seo.get("youtube_shorts" if platform == "youtube" and short else platform) or {}
    text = str(y.get("description") or y.get("caption") or item.get("summary") or item["title"])
    return {"title": str(y.get("title") or item["title"])[:100], "text": without_links(text) if platform == "facebook" else text, "tags": list(y.get("tags") or [])[:20], **({"style": seo.get("style", "search")} if platform == "youtube" else {})}


def plan(data: Path, owner: str, now: datetime, routes: dict[str, str]) -> list[dict[str, Any]]:
    """Add one row per approved video and platform; withdraw waiting rows whose video is no longer approved."""
    rows, items = load(data / LOG, []), {i["production_id"]: i for i in load(data / "review_queue.json", [])}; have = {r["key"] for r in rows}; rule = settings(data); hold = lambda p: "pending" if rule["posting"] and p not in rule["off"] else "paused"; seen = load(data / "performance.json", []); slot = lambda r: next_slot(r["platform"], rows, now, seen, r["mode"], items.get(r["production_id"], {}).get("long") is True)[0]
    for r in rows:
        if r["status"] in OPEN: r["route"] = routes[r["platform"]]          # the owner connected an account meanwhile: GitHub posts what is still waiting
        if r["status"] == "failed" and r["error"] == "daily limit": r.update(status=hold(r["platform"]), publish_at=slot(r), updated_at=utc_now_iso())   # nothing was uploaded; YouTube's free uploads start again at 13:00 Pakistan time
        why = may_publish(items.get(r["production_id"], {}), owner)
        if r["status"] in OPEN and r["status"] != hold(r["platform"]):
            if r["status"] == "paused": r["publish_at"] = slot(r)
            r.update(status=hold(r["platform"]), updated_at=utc_now_iso())
        if r["status"] in OPEN and why: r.update(status="withdrawn", error=why, updated_at=utc_now_iso())
        elif r["status"] == "withdrawn" and not why: r.update(**text_for(items[r["production_id"]], r["platform"]), url="", tries=0, finished=False, audience_checked=False, seen_public=False, video_url=file_for(items[r["production_id"]], r["platform"]), approved_at=items[r["production_id"]]["approved_at"], status=hold(r["platform"]), error="", updated_at=utc_now_iso(), publish_at=slot(r))
    for pid, item in items.items():
        if may_publish(item, owner): continue
        for p in PLATFORMS[item["mode"]]:
            if (key := f"{pid}|{p}") in have: continue
            at, why = next_slot(p, rows, now, seen, item["mode"], item.get("long") is True)
            rows.append({"key": key, "production_id": pid, "platform": p, "mode": item["mode"], "route": routes[p], "status": hold(p), "publish_at": at, "slot_reason": why, "tries": 0, "url": "", "error": "", "video_url": file_for(item, p), "thumbnail_url": item.get("thumbnail_url", ""), "duration_seconds": item["duration_seconds"], **text_for(item, p), "approved_at": item["approved_at"], "approved_by": item["approved_by"], "created_at": utc_now_iso(), "updated_at": utc_now_iso()})
    for r in rows:
        if r["platform"] == "youtube" and r["status"] in OPEN: r["text"] = with_channel(r["text"])
    for r in rows:   # a waiting Short sends its viewers to the full film once that has an address
        full = next((x["url"] for x in rows if x["mode"] == "main" and x["platform"] == "youtube" and x["url"] and r["production_id"].startswith(x["production_id"] + "-")), "")
        if full and r["status"] in OPEN and r["platform"] == "youtube" and full not in r["text"]: r["text"] = f"Full documentary: {full}\n\n{r['text']}"
    atomic_write_json(data / LOG, rows); return rows


def mark(data: Path, key: str, **fields: Any) -> dict[str, Any]:
    rows = load(data / LOG, []); row = next(r for r in rows if r["key"] == key); row.update(fields, updated_at=utc_now_iso()); row.setdefault("history", []).append({"at": utc_now_iso(), **{k: v for k, v in fields.items() if k in ("status", "url", "error")}}); atomic_write_json(data / LOG, rows); return row


def posted_by_owner(data: Path, pid: str, urls: dict[str, str]) -> None:
    """The owner posted this video with ChatGPT: record it, so nothing posts it a second time."""
    known = {r["key"]: r for r in load(data / LOG, [])}; keys = [f"{pid}|{p}" for p in urls]
    for k in keys:
        if k not in known: raise ValueError(f"no post planned for {k}")
        if known[k]["status"] in ("posting", "scheduled", "published") and not (known[k]["status"] == "published" and not known[k]["url"]): raise ValueError(f"{k} is already posted or being posted")
    for k in keys: mark(data, k, status="published", url=urls[k.split("|")[1]], error="", posted_by="owner")


def find_posted(rows: list[dict[str, Any]], channel: list[dict[str, Any]]) -> dict[str, str]:
    """Waiting YouTube posts that are on the channel already, whoever put them there: {key: link}. Titles must be the same."""
    plain = lambda t: re.sub(r"\W+", " ", str(t)).strip().lower(); there = {plain(v.get("title")): v["id"] for v in channel if v.get("id") and (v.get("privacy") == "public" or v.get("publishAt"))}
    return {r["key"]: f"https://youtu.be/{there[plain(r['title'])]}" for r in rows if r["platform"] == "youtube" and r["status"] in OPEN and plain(r["title"]) in there}


def channel_videos() -> list[dict[str, Any]]:
    """The channel's video list, refreshed twice an hour on main."""
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{S.REPO}/main/docs/channel_audit.json", timeout=30) as r: return json.load(r).get("videos") or []
    except (OSError, ValueError): return []


def claim(data: Path, key: str, owner: str) -> dict[str, Any] | None:
    """Reserve a row just before uploading; None when it was taken, rejected or withdrawn meanwhile."""
    row = next((r for r in load(data / LOG, []) if r["key"] == key), None); item = next((i for i in load(data / "review_queue.json", []) if row and i["production_id"] == row["production_id"]), {})
    if not row or row["status"] != "pending" or may_publish(item, owner): return None
    now = datetime.now(timezone.utc); at = row["publish_at"]
    if datetime.fromisoformat(at) < now + timedelta(minutes=20) and not (row["platform"] == "instagram" and row["route"] == "api"): at = next_slot(row["platform"], [r for r in load(data / LOG, []) if r["key"] != key], now, load(data / "performance.json", []), row["mode"])[0]
    return mark(data, key, status="posting", tries=row["tries"] + 1, publish_at=at)


def apply_results(data: Path) -> int:
    """Take over what the vidIQ worker reported: [{key, status: posting|scheduled|published|failed, url, post_id, error}]."""
    n = 0
    for f in sorted((data / "publish_results").glob("*.json")):
        known = {r["key"]: r for r in load(data / LOG, [])}
        try: rows = json.loads(f.read_text(encoding="utf-8")); assert isinstance(rows, list)
        except (ValueError, AssertionError): rows = []; print(f"[publish] unreadable result file {f.name}")
        for x in rows:
            r = known.get(x.get("key")); u = str(x.get("url") or "")
            if not r or r["route"] != "vidiq" or x.get("status") not in {"posting", "scheduled", "published", "failed"} or r["status"] == "published" or (u and not u.startswith("https://")): print(f"[publish] ignored result for {x.get('key')}"); continue
            mark(data, x["key"], status=x["status"], url=u or r["url"], error=str(x.get("error") or "")[:300], **({"post_id": str(x["post_id"])[:80]} if x.get("post_id") else {}), **({"publish_at": x["publish_at"]} if re.fullmatch(r"20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d\+05:00", str(x.get("publish_at") or "")) else {})); n += 1
        f.unlink()
    return n


# ------------------------------------------------------------------ the uploads GitHub can do itself
def fetch(url: str, out: Path) -> Path:
    if not url.startswith(S.RELEASE_BASE): raise ValueError("The video is not hosted in this repository's releases.")
    try:
        with urllib.request.urlopen(url, timeout=120) as r: out.write_bytes(r.read())
    except OSError as exc: raise RuntimeError(f"Video file could not be downloaded: {exc}") from exc
    return out


def facebook_film(path: Path, title: str, text: str, at: datetime) -> str:
    """Upload a film to Facebook piece by piece: in one piece Facebook refuses files over about 100 MB (HTTP 413)."""
    import requests
    from bot import publish
    page = os.environ["FB_PAGE_ID"]; token = publish._fb_page_token(page, os.environ["FB_PAGE_TOKEN"])
    def ask(phase: str, files: Any = None, **data: Any) -> dict[str, Any]:
        r = requests.post(f"https://graph-video.facebook.com/v21.0/{page}/videos", data={"access_token": token, "upload_phase": phase, **data}, files=files, timeout=600)
        try: a = r.json()
        except ValueError: a = {}
        if not r.ok or "error" in a: raise RuntimeError(f"Facebook refused the {phase} of the upload: HTTP {r.status_code} {(a.get('error') or {}).get('message', '')}")
        return a
    s = ask("start", file_size=path.stat().st_size); session = s["upload_session_id"]; a, b = int(s["start_offset"]), int(s["end_offset"])
    with path.open("rb") as f:
        while a < b:
            f.seek(a); n = ask("transfer", {"video_file_chunk": ("part.mp4", f.read(b - a), "application/octet-stream")}, upload_session_id=session, start_offset=a); a, b = int(n["start_offset"]), int(n["end_offset"])
    when = {"published": "false", "scheduled_publish_time": int(at.timestamp())} if at > datetime.now(timezone.utc) + timedelta(minutes=11) else {}
    if not ask("finish", upload_session_id=session, title=title[:250], description=text[:5000], **when).get("success"): raise RuntimeError("Facebook did not accept the finished upload")
    return f"https://facebook.com/{s['video_id']}"


def requests_final(url: str) -> str:
    """Instagram fetches the file itself and does not follow GitHub's forwarding, so it gets the final address."""
    import requests
    return requests.head(url, allow_redirects=False, timeout=60).headers.get("Location") or url


def with_key() -> None:
    from documentary_v2.auto_producer import with_state
    try: with_state(keep_instagram_key, "doc-v2: Instagram key renewed (encrypted)")
    except Exception as exc: print(f"::warning::Instagram key not kept: {type(exc).__name__}")          # the key on main still works; a post that is out is never lost for this


def upload(row: dict[str, Any], folder: Path) -> str:
    """Post one video with the repository's existing upload code. Returns its public link."""
    from bot import publish
    at = datetime.fromisoformat(row["publish_at"]); video = fetch(row["video_url"], folder / "video.mp4") if row["platform"] != "instagram" else folder
    if row["platform"] == "facebook":
        if row["mode"] == "main": return facebook_film(video, row["title"], row["text"], at)
        return publish.facebook_reel_upload(str(video), f"{row['title']}\n\n{row['text']}", at, row["title"])
    if row["platform"] == "instagram":
        from bot import instagram as ig
        try: return ig.post(requests_final(row["video_url"]), row["text"])
        finally: with_key()
    from googleapiclient.http import MediaFileUpload
    yt = publish._yt(); body = {"snippet": {"title": publish.clean(row["title"])[:100], "description": publish.clean(row["text"])[:4900], "tags": row["tags"], "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "ur"}, "status": {"privacyStatus": "private", "publishAt": at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), "selfDeclaredMadeForKids": False}}
    req, res = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(video), chunksize=8 << 20, resumable=True)), None
    while res is None: _, res = req.next_chunk()
    try: yt.thumbnails().set(videoId=res["id"], media_body=MediaFileUpload(str(fetch(row["thumbnail_url"], folder / "thumb.jpg")))).execute()
    except Exception as exc: print(f"[publish] poster not set: {exc}")
    return f"https://youtu.be/{res['id']}"


def cancel_facebook(row: dict[str, Any]) -> None:
    """Take a post back that Facebook has not published yet."""
    import requests
    from bot import publish
    if datetime.fromisoformat(row["publish_at"]) < datetime.now(timezone.utc) + timedelta(minutes=5): raise RuntimeError(f"{row['key']} is already out or about to be")
    r = requests.delete(f"https://graph.facebook.com/v21.0/{row['url'].rstrip('/').rsplit('/', 1)[1]}", params={"access_token": publish._fb_page_token(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"])}, timeout=60)
    if not (r.ok and r.json().get("success")): raise RuntimeError(f"Facebook refused to cancel {row['key']}: HTTP {r.status_code}")


def swap_facebook(row: dict[str, Any], folder: Path, save: Callable[..., Any], now: datetime) -> None:
    """Put a better file of the same film on Facebook in place of a post that is out, when the owner asked for it ("swap" is
    the new file's address, "swap_at" the hour if it is to come later). The new post is made first, so a refused upload leaves the old one standing."""
    import requests
    from bot import publish
    old = row["url"]; at = max(now + timedelta(minutes=25), datetime.fromisoformat(row.get("swap_at") or now.isoformat())).astimezone(timezone(timedelta(hours=5))).isoformat(timespec="seconds"); save(swap="", swapped_from=old)      # noted first: a broken run never posts it twice
    new = upload({**row, "video_url": row["swap"], "publish_at": at}, folder); save(status="scheduled", url=new, video_url=row["swap"], publish_at=at, error="", edit=False)
    r = requests.delete(f"https://graph.facebook.com/v21.0/{old.rstrip('/').rsplit('/', 1)[1]}", params={"access_token": publish._fb_page_token(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"])}, timeout=60)
    if not (r.ok and r.json().get("success")): save(error=f"The old post is still there: {old}"); raise RuntimeError(f"Facebook refused to delete the old post: HTTP {r.status_code}")


def video_id(url: str) -> str:
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", url or ""); return m.group(1) if m else ""


def correct_audience(rows: list[dict[str, Any]], save: Callable[[str], Any]) -> None:
    """The channel was set up for children's cartoons: documentaries must not carry its "made for kids" label."""
    todo = {video_id(r["url"]): r["key"] for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and not r.get("audience_checked") and video_id(r["url"])}
    if not todo or not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    yt = publish._yt()
    for v in yt.videos().list(part="status", id=",".join(list(todo)[:50])).execute().get("items", []):
        st = v["status"]
        if st.get("madeForKids") or st.get("selfDeclaredMadeForKids"):
            yt.videos().update(part="status", body={"id": v["id"], "status": {**{k: st[k] for k in ("privacyStatus", "publishAt", "license", "embeddable", "publicStatsViewable") if k in st}, "selfDeclaredMadeForKids": False}}).execute()
        save(todo[v["id"]])


def make_public(rows: list[dict[str, Any]], now: datetime, save: Callable[[str], Any]) -> None:
    """YouTube keeps a scheduled film private until its time. If the time has passed and it is still private, open it.
    Once seen public it is never touched again, so the owner can still hide a film; withdrawn films are left alone."""
    todo = {video_id(r["url"]): r["key"] for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and not r.get("seen_public") and video_id(r["url"]) and datetime.fromisoformat(r["publish_at"]) < now - timedelta(minutes=5)}
    if not todo or not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    yt = publish._yt()
    for v in yt.videos().list(part="status", id=",".join(list(todo)[:50])).execute().get("items", []):
        st = v["status"]
        if st["privacyStatus"] != "public":
            now_is = yt.videos().update(part="status", body={"id": v["id"], "status": {**{k: st[k] for k in ("license", "embeddable", "publicStatsViewable", "selfDeclaredMadeForKids") if k in st}, "privacyStatus": "public"}}).execute()["status"]["privacyStatus"]
            print(f"[publish] {todo[v['id']]}: was still {st['privacyStatus']}, now {now_is}")
            if now_is != "public": continue
        save(todo[v["id"]])


def finish_youtube(rows: list[dict[str, Any]], items: dict[str, dict[str, Any]], save: Callable[[str], Any]) -> None:
    """Tell YouTube that the film is spoken in Urdu, so that it is shown to people who watch in Urdu and Hindi, and put it in
    the playlist of its category, so that one film leads to the next."""
    todo = {video_id(r["url"]): r for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and not r.get("finished") and video_id(r["url"]) and r["production_id"] in items}
    if not todo or not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    yt = publish._yt(); mine = {p["snippet"]["title"]: p["id"] for p in yt.playlists().list(part="snippet", mine=True, maxResults=50).execute().get("items", [])}
    for v in yt.videos().list(part="snippet", id=",".join(list(todo)[:50])).execute().get("items", []):
        row, s = todo[v["id"]], v["snippet"]; name = f"{items[row['production_id']]['category']} | Urdu Hindi Documentaries"
        yt.videos().update(part="snippet", body={"id": v["id"], "snippet": {**{k: s[k] for k in ("title", "description", "tags") if k in s}, "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "ur"}}).execute()
        if new := name not in mine: mine[name] = yt.playlists().insert(part="snippet,status", body={"snippet": {"title": name, "description": "A new documentary every day. Narration in Urdu, subtitles in English. Real facts with sources.", "defaultLanguage": "en"}, "status": {"privacyStatus": "public"}}).execute()["id"]
        if new: time.sleep(20)          # YouTube needs a moment before a new playlist can be used
        there = [] if new else yt.playlistItems().list(part="id", playlistId=mine[name], videoId=v["id"]).execute().get("items")
        if not there: yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": mine[name], "resourceId": {"kind": "youtube#video", "videoId": v["id"]}}}).execute()
        save(row["key"]); print(f"[publish] {row['key']}: language and playlist set")


OLD_MAP = {"sVqzNPgOsdU"}          # stays public as the owner wishes, but is not recommended: its map is not the official one
FULL_FILMS = "Full Documentaries in Urdu Hindi | Bubu Noir"


def full_films(rows: list[dict[str, Any]], save: Callable[[str], Any]) -> None:
    """One list with every whole film, and a link to it in the text of each film and Short: a new channel has one film per
    category, so a category's own list ends after the first film. Whoever finishes a film is led to the next one."""
    todo = {video_id(r["url"]): r for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and r.get("finished") and not r.get("listed") and r["mode"] in ("main", "short") and video_id(r["url"])}
    if not todo or not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    yt = publish._yt(); lists = {p["snippet"]["title"]: p["id"] for p in yt.playlists().list(part="snippet", mine=True, maxResults=50).execute().get("items", [])}; new = FULL_FILMS not in lists
    if new:
        lists[FULL_FILMS] = yt.playlists().insert(part="snippet,status", body={"snippet": {"title": FULL_FILMS, "description": "Every full documentary of Bubu Noir. Narration in Urdu, subtitles in English. Real facts with sources.", "defaultLanguage": "en"}, "status": {"privacyStatus": "public"}}).execute()["id"]; time.sleep(20)
    line = f"All full films: https://www.youtube.com/playlist?list={lists[FULL_FILMS]}"
    for v in yt.videos().list(part="snippet", id=",".join(list(todo)[:50])).execute().get("items", []):
        row, s = todo[v["id"]], v["snippet"]; text = s.get("description", "")
        if row["mode"] == "main" and v["id"] not in OLD_MAP and (new or not yt.playlistItems().list(part="id", playlistId=lists[FULL_FILMS], videoId=v["id"]).execute().get("items")):
            put = lambda **at: yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": lists[FULL_FILMS], "resourceId": {"kind": "youtube#video", "videoId": v["id"]}, **at}}).execute()
            try: put(position=0)          # the newest film first
            except Exception: put()          # YouTube allows a place only in lists that are sorted by hand
        if line not in text and len(text) + len(line) + 2 <= 4900:
            head, gap, rest = text.partition("\n\n")
            yt.videos().update(part="snippet", body={"id": v["id"], "snippet": {**{k: s[k] for k in ("title", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in s}, "description": f"{head}\n\n{line}{gap}{rest}"}}).execute()
        save(row["key"]); print(f"[publish] {row['key']}: linked to the list of full films")


def new_covers(rows: list[dict[str, Any]], save: Callable[[str, str], Any]) -> None:
    """Another cover for a film that is already out, where the owner approved one: `cover` names a file in data/doc_v2/covers."""
    todo = [r for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and r.get("cover") and r["cover"] != r.get("cover_set") and video_id(r["url"])]
    if not todo or not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    from googleapiclient.http import MediaFileUpload
    yt = publish._yt()
    for r in todo: yt.thumbnails().set(videoId=video_id(r["url"]), media_body=MediaFileUpload(str(DATA / "covers" / Path(r["cover"]).name), mimetype="image/jpeg")).execute(); save(r["key"], r["cover"]); print(f"[publish] {r['key']}: new cover {r['cover']}")


def in_their_letters(text: str, subject: str, title: str = "") -> dict[str, dict[str, str]]:
    """The film's opening line as its title for viewers whose YouTube is in Hindi or Urdu. The line stands in the description already, in both scripts."""
    out = {}; shown = title if re.search(r"[\u0900-\u097f]", title) else ""          # a Hindi title is the same for everybody
    for lang, letters in (("hi", r"[\u0900-\u097f]"), ("ur", r"[\u0600-\u06ff]")):
        if not (said := next((x.strip() for x in text.split("\n") if len(re.findall(letters, x)) > 12), "")): continue
        whole = f"{said} | {subject}"; title = whole if len(whole) <= 100 else said if len(said) <= 100 else ""
        for end in re.finditer(r"[।۔?؟!]", said) if not title else ():          # a long line: as many whole sentences as fit
            if end.end() + len(subject) + 3 <= 100: title = f"{said[:end.end()]} | {subject}"
        if lang == "hi" and shown: title = shown
        if title: out[lang] = {"title": title, "description": f"{said}\n\n{text}"[:4900]}
    return out


def localise(rows: list[dict[str, Any]], items: dict[str, dict[str, Any]], save: Callable[[str], Any]) -> None:
    """YouTube shows a title in the viewer's own language when there is one. The English title stays for everybody else."""
    todo = {video_id(r["url"]): r for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and r.get("finished") and not r.get("localized") and video_id(r["url"]) and r["production_id"] in items}
    if not todo or not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    yt = publish._yt()
    for v in yt.videos().list(part="snippet,localizations", id=",".join(list(todo)[:50])).execute().get("items", []):
        row = todo[v["id"]]; item = items[row["production_id"]]; subject = (item.get("seo") or {}).get("subject") or item.get("title") or row["title"]; mine = in_their_letters(v["snippet"]["description"], subject, v["snippet"].get("title", ""))
        if mine and v["snippet"].get("defaultLanguage"): yt.videos().update(part="localizations", body={"id": v["id"], "localizations": {**(v.get("localizations") or {}), **mine}}).execute(); print(f"[publish] {row['key']}: title in {' and '.join(mine)}")
        save(row["key"])


def edit_live(rows: list[dict[str, Any]], save: Callable[..., Any]) -> None:
    """Give posts that are already out a better title and text, without posting them again. YouTube and Facebook allow it; TikTok and Instagram do not."""
    todo = [r for r in rows if r.get("edit") and r["status"] in ("scheduled", "published") and r["url"] and r["platform"] in ("youtube", "facebook")]
    if not todo: return
    import requests
    from bot import publish
    for r in todo:
        try:
            if r["platform"] == "youtube":
                yt = publish._yt(); s = yt.videos().list(part="snippet", id=video_id(r["url"])).execute()["items"][0]["snippet"]
                yt.videos().update(part="snippet", body={"id": video_id(r["url"]), "snippet": {**{k: s[k] for k in ("categoryId", "defaultLanguage", "defaultAudioLanguage") if k in s}, "title": publish.clean(r["title"])[:100], "description": publish.clean(r["text"])[:4900], "tags": r["tags"]}}).execute()
            else:
                a = requests.post(f"https://graph.facebook.com/v21.0/{r['url'].rstrip('/').rsplit('/', 1)[1]}", data={"description": r["text"] if r["mode"] == "main" else f"{r['title']}\n\n{r['text']}", "access_token": publish._fb_page_token(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"])}, timeout=60).json()
                if "error" in a: raise RuntimeError(a["error"].get("message", "refused"))
            save(r["key"], edit=False, edit_error="", listed=False, **({"localized": False} if r["platform"] == "youtube" else {})); print(f"[publish] {r['key']}: text improved")
        except Exception as exc: reason = re.sub(r"access_token=[^&\s]+", "access_token=…", f"{type(exc).__name__}: {exc}")[:200]; save(r["key"], edit=False, edit_error=reason); print(f"::warning::{r['key']}: text not changed: {reason}")


def retitle(data: Path, now: datetime) -> list[str]:
    """A film that found almost nobody gets its next title pattern, once. The new title is one of those written for it before the owner approved it."""
    seen = load(data / "performance.json", []); rows = load(data / LOG, []); items = {i["production_id"]: i for i in load(data / "review_queue.json", [])}; done = []
    for r in rows:
        p = next((x for x in seen if x["production_id"] == r["production_id"] and x["platform"] == r["platform"]), None)
        if r["platform"] != "youtube" or r["status"] != "published" or r.get("retitled") or not p or (r["mode"] == "main" and r.get("style") == "hindi") or not seo_learning.needs_new_title(p, seen, now): continue
        titles = ((items.get(r["production_id"], {}).get("seo") or {}).get("youtube" if r["mode"] == "main" else "youtube_shorts") or {}).get("titles") or {}; style = seo_learning.next_style(r.get("style", "search"), r["mode"])
        if titles.get(style) in (None, r["title"]): style = seo_learning.next_style(style, r["mode"])
        if titles.get(style) in (None, r["title"]): continue
        r.setdefault("history", []).append({"at": utc_now_iso(), "old_title": r["title"], "views": p["views"]}); r.update(title=titles[style], first_style=r.get("style", "search"), style=style, retitled=True, edit=True, updated_at=utc_now_iso()); done.append(r["key"])
    if done: atomic_write_json(data / LOG, rows)
    return done


KEYWORDS = "documentary; urdu documentary; hindi documentary; history; mystery; science; true stories; business stories; 3d documentary; space; Bubu Noir"


def channel_keywords() -> None:
    """The channel still told YouTube that it is about nursery rhymes. Only the keywords change; the name and description stay as the owner wrote them."""
    if not os.environ.get("YT_REFRESH_TOKEN"): return
    from bot import publish
    yt = publish._yt(); ch = yt.channels().list(part="brandingSettings", mine=True).execute()["items"][0]; c = dict(ch["brandingSettings"].get("channel", {}))
    if not re.search(r"nursery|kids|toddler|bubu toons", c.get("keywords", ""), re.I): return
    c["keywords"] = " ".join(f'"{k.strip()}"' if " " in k.strip() else k.strip() for k in KEYWORDS.split(";"))
    yt.channels().update(part="brandingSettings", body={"id": ch["id"], "brandingSettings": {"channel": c}}).execute(); print("[publish] channel keywords are about documentaries now")


def insights(now: datetime) -> dict[str, Any]:
    """How people find the channel and how long they stay, from YouTube's own analytics. Without that permission only the reason is kept."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    out: dict[str, Any] = {"checked_at": utc_now_iso(), "available": False}
    try:
        cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token", client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], scopes=["https://www.googleapis.com/auth/youtube"])
        api = build("youtubeAnalytics", "v2", credentials=cred, cache_discovery=False); since, until = (now - timedelta(days=28)).date().isoformat(), now.date().isoformat()
        ask = lambda **q: (lambda a: [dict(zip([h["name"] for h in a["columnHeaders"]], x)) for x in a.get("rows") or []])(api.reports().query(ids="channel==MINE", startDate=since, endDate=until, **q).execute())
        out |= {"days": ask(metrics="views,estimatedMinutesWatched,averageViewPercentage,subscribersGained,subscribersLost", dimensions="day", sort="day"), "sources": ask(metrics="views,estimatedMinutesWatched", dimensions="insightTrafficSourceType", sort="-views"), "countries": ask(metrics="views", dimensions="country", sort="-views", maxResults=8), "videos": ask(metrics="views,averageViewPercentage,averageViewDuration", dimensions="video", sort="-views", maxResults=50), "available": True}
    except Exception as exc: out["reason"] = re.sub(r"https?://\S+", "", f"{type(exc).__name__}: {exc}")[:300]
    return out


def views(rows: list[dict[str, Any]], items: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Real YouTube views of every posted video: Sunday's category and the best posting times come from these."""
    films = {video_id(r["url"]): r for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and video_id(r["url"]) and r["production_id"] in items}
    if not films or not os.environ.get("YT_REFRESH_TOKEN"): return []
    from bot import publish
    got = publish._yt().videos().list(part="statistics", id=",".join(list(films)[-50:])).execute().get("items", [])          # the latest 50 films
    return [{"production_id": films[v["id"]]["production_id"], "category_slug": items[films[v["id"]]["production_id"]]["category_slug"], "platform": "youtube", "mode": films[v["id"]]["mode"], "title": films[v["id"]]["title"], "url": films[v["id"]]["url"], "style": films[v["id"]].get("first_style") or films[v["id"]].get("style", "search"), "published_at": films[v["id"]]["publish_at"], "views": int(v["statistics"].get("viewCount", 0)), "likes": int(v["statistics"].get("likeCount", 0)), "comments": int(v["statistics"].get("commentCount", 0)), "checked_at": utc_now_iso()} for v in got]


TIKTOK = "https://www.tiktok.com/@bubutoonss"


def tiktok_page(url: str) -> dict[str, Any]:
    """The counters that TikTok shows to everybody on a public page; no login and no key."""
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "BubuStudio-stats/1.0"}), timeout=30) as r: text = r.read().decode("utf-8", "replace")
    m = re.search(r'"stats":(\{[^{}]*\})', text); region = re.search(r'"locationCreated":"([A-Z]{2})"', text)
    return {**json.loads(m.group(1)), **({"region": region.group(1)} if region else {})} if m else {}


def by_age(old: dict[str, Any], video: str, views: int, now: datetime) -> dict[str, int]:
    """Views at the first reading after 3, 6, 12, 24 and 48 hours, so that films are compared at the same age. A late reading fills nothing in."""
    age = (now.timestamp() - (int(video) >> 32)) / 3600; seen = dict(old.get("by_age") or {})          # TikTok's video numbers begin with the time of posting
    for h in (3, 6, 12, 24, 48):
        if str(h) not in seen and h <= age < h * 1.5: seen[str(h)] = views
    return seen


def tiktok_list() -> list[str]:
    """The numbers of the newest videos on our public page, from the small page TikTok offers for showing a profile elsewhere."""
    with urllib.request.urlopen(urllib.request.Request(TIKTOK.replace("tiktok.com/@", "tiktok.com/embed/@"), headers={"User-Agent": "BubuStudio-stats/1.0"}), timeout=30) as r: return list(dict.fromkeys(re.findall(r'"id":"(\d{19})"', r.read().decode("utf-8", "replace"))))


def tiktok_links(rows: list[dict[str, Any]], ids: list[str], now: datetime) -> dict[str, str]:
    """The address of each TikTok post that went out by itself. A video's number begins with the second it was made; it belongs to the one post whose time came within the quarter of an hour before."""
    known = {r["url"].rstrip("/").rsplit("/", 1)[-1] for r in rows if r.get("url")}; made = {v: datetime.fromtimestamp(int(v) >> 32, timezone.utc) for v in ids if v not in known}; out: dict[str, str] = {}
    for r in rows:
        if r["platform"] != "tiktok" or r["status"] != "scheduled" or r.get("url") or (due := datetime.fromisoformat(r["publish_at"])) > now: continue
        if len(near := [v for v, t in made.items() if -60 <= (t - due).total_seconds() < 900]) == 1: out[r["key"]] = f"{TIKTOK}/video/{near[0]}"
    return out if len(set(out.values())) == len(out) else {}


def tiktok_counts(rows: list[dict[str, Any]], old: dict[str, Any], now: datetime, page: Callable[[str], dict[str, Any]] = tiktok_page, rest: float = 3) -> dict[str, Any]:
    """Views, likes and followers of our own TikTok posts. A post that cannot be read keeps its last known numbers; nothing is ever guessed."""
    out = {"checked_at": old.get("checked_at", ""), "followers": old.get("followers"), "videos": dict(old.get("videos") or {}), "days": dict(old.get("days") or {})}; read = 0
    for url in [TIKTOK, *[r["url"] for r in rows if r["platform"] == "tiktok" and "/video/" in r["url"] and r["status"] != "withdrawn"][-40:]]:
        try: st = page(url)
        except (OSError, ValueError) as exc: print(f"[publish] TikTok page not read: {type(exc).__name__}"); st = {}
        if "/video/" not in url and "followerCount" in st: out["followers"] = int(st["followerCount"]) or out["followers"]          # TikTok now and then answers 0 for everything: that is no number
        elif "playCount" in st: read += 1; v = url.rstrip("/").rsplit("/", 1)[1]; out["videos"][v] = {**({"region": st["region"]} if st.get("region") else {}), "by_age": by_age(out["videos"].get(v) or {}, v, int(st["playCount"]), now), "views": int(st["playCount"]), "likes": int(st.get("diggCount", 0)), "comments": int(st.get("commentCount", 0)), "shares": int(st.get("shareCount", 0))}
        time.sleep(rest)
    if not read: return old
    out["checked_at"] = utc_now_iso(); out["days"][now.astimezone(PKT).date().isoformat()] = {"followers": out["followers"], "views_total": sum(v["views"] for v in out["videos"].values())}
    out["days"] = dict(sorted(out["days"].items())[-120:]); return out


def tiktok_views(rows: list[dict[str, Any]], items: dict[str, dict[str, Any]], counts: dict[str, Any]) -> list[dict[str, Any]]:
    """The same shape as `views`, so that TikTok's posting times are learned from its own viewers."""
    seen = counts.get("videos") or {}; vid = lambda r: r["url"].rstrip("/").rsplit("/", 1)[-1]
    return [{"production_id": r["production_id"], "category_slug": items[r["production_id"]]["category_slug"], "platform": "tiktok", "mode": r["mode"], "title": r["title"], "url": r["url"], "published_at": r["publish_at"], **{k: seen[vid(r)][k] for k in ("views", "likes", "comments", "shares")}, "checked_at": counts["checked_at"]} for r in rows if r["platform"] == "tiktok" and r["production_id"] in items and vid(r) in seen]


def facebook_live(rows: list[dict[str, Any]], now: datetime, save: Callable[[str], Any]) -> None:
    """A Facebook post counts as posted only when Facebook itself says that it is public."""
    late = [r for r in rows if r["platform"] == "facebook" and r["status"] == "scheduled" and r["url"] and datetime.fromisoformat(r["publish_at"]) < now - timedelta(minutes=10)]
    if not late or not os.environ.get("FB_PAGE_TOKEN"): return
    import requests
    from bot import publish
    token = publish._fb_page_token(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"])
    for r in late:
        a = requests.get(f"https://graph.facebook.com/v21.0/{r['url'].rstrip('/').rsplit('/', 1)[1]}", params={"fields": "published", "access_token": token}, timeout=60).json()
        if a.get("published") is True: save(r["key"]); print(f"[publish] {r['key']}: Facebook shows it to everybody")
        else: print(f"::warning::{r['key']}: not public on Facebook yet: {str((a.get('error') or {}).get('message') or a.get('published'))[:160]}")


IG_TOKEN = "data/instagram_token.enc"          # written on main when the owner connects the account once (docs/instagram.html); encrypted with the app's secret


def instagram_ready() -> bool:
    """The owner's own free Instagram app, once connected: its key is fetched from main, unless ours, renewed by the last post, is newer."""
    if not (os.environ.get("IG_APP_ID") and os.environ.get("IG_APP_SECRET")): return False
    from bot import instagram as ig
    ours = DATA / "instagram_token.enc"; found = [ours.read_bytes()] if ours.exists() else []
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{S.REPO}/main/{IG_TOKEN}", timeout=30) as r: found.append(r.read())
    except OSError: pass
    best = None
    for raw in found:
        try: t = json.loads(ig._fernet().decrypt(raw))
        except Exception: continue          # made with another app secret
        if best is None or t.get("saved", 0) > best[0]: best = (t.get("saved", 0), raw)
    if not best: return False
    ig.TOKEN_FILE = str(Path(tempfile.gettempdir()) / "instagram_token.enc"); Path(ig.TOKEN_FILE).write_bytes(best[1]); return True


def keep_instagram_key() -> None:
    """The key lasts 60 days; every use renews it, and the renewed one is kept, still encrypted."""
    from bot import instagram as ig
    if Path(ig.TOKEN_FILE).exists() and str(ig.TOKEN_FILE).startswith(tempfile.gettempdir()): raw = Path(ig.TOKEN_FILE).read_bytes(); (DATA / "instagram_token.enc").write_bytes(raw)


def to_post_now(rows: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """What GitHub itself posts in this run. YouTube and Facebook take a post with its future time; Instagram cannot, so there the
    one that has waited longest goes out when its time has come, one in each hourly run and never several at once."""
    mine = [r for r in rows if r["route"] == "api" and r["status"] == "pending"]; due = sorted((r for r in mine if r["platform"] == "instagram" and datetime.fromisoformat(r["publish_at"]) <= now), key=lambda r: r["publish_at"])
    return [r for r in mine if r["platform"] != "instagram"] + due[:1]


def routes() -> dict[str, str]:
    """YouTube moves to GitHub by itself once Google's audit has passed (checked twice a week on main)."""
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{S.REPO}/main/config.json", timeout=30) as r: api = json.load(r).get("youtube_upload") == "api"
    except (OSError, ValueError): api = False
    return {"youtube": "api" if api else "vidiq", "facebook": "api", "tiktok": "vidiq", "instagram": "api" if instagram_ready() else "vidiq"}


def cmd_run(owner: str) -> int:
    from documentary_v2.auto_producer import with_state
    way, channel = routes(), channel_videos(); bad = 0
    def update() -> list[dict[str, Any]]:
        apply_results(DATA); found = find_posted(plan(DATA, owner, datetime.now(timezone.utc), way), channel)
        for key, url in found.items(): mark(DATA, key, status="published", url=url, error="")
        return load(DATA / LOG, [])
    for r in [r for r in load(DATA / LOG, []) if r["status"] == "cancel"]:
        try: cancel_facebook(r); done = {"status": "withdrawn", "url": ""}
        except Exception as exc: done = {"status": "check", "error": re.sub(r"access_token=[^&\s]+", "access_token=…", str(exc))[:300]}; bad += 1
        with_state(lambda k=r["key"], d=done: mark(DATA, k, **d), f"doc-v2: {done['status']} {r['key']}"); print(f"[publish] cancel {r['key']}: {done['status']}")
    rows = with_state(update, "doc-v2: publishing plan")
    for r in [r for r in rows if r["platform"] == "facebook" and r.get("swap") and r["url"] and r["status"] in ("scheduled", "published")]:
        try:
            with tempfile.TemporaryDirectory() as t: swap_facebook(r, Path(t), lambda k=r["key"], **f: with_state(lambda: mark(DATA, k, **f), f"doc-v2: new file on Facebook {k}"), datetime.now(timezone.utc)); print(f"[publish] {r['key']}: new file on Facebook, old post deleted")
        except Exception as exc: bad += 1; why = re.sub(r"access_token=[^&\s]+", "access_token=…", str(exc))[:200]; print(f"::warning::{r['key']}: not replaced: {why}")
    for r in to_post_now(rows, datetime.now(timezone.utc)):
        row = with_state(lambda k=r["key"]: claim(DATA, k, owner), f"doc-v2: posting {r['key']}")
        if not row: continue
        try:
            with tempfile.TemporaryDirectory() as t: url = upload(row, Path(t))
            done = {"status": "published" if row["platform"] == "instagram" else "scheduled", "url": url, "error": ""}
        except Exception as exc:
            # Only a clear refusal by the platform is tried again; after a lost connection the post may exist.
            refused = isinstance(exc, (RuntimeError, ValueError)) and not isinstance(exc, (OSError, json.JSONDecodeError)); done = {"status": "pending" if refused and row["tries"] < MAX_TRIES else "failed" if refused else "check", "error": re.sub(r"access_token=[^&\s]+", "access_token=…", f"{type(exc).__name__}: {exc}")[:300]}; bad += 1
        with_state(lambda k=r["key"], d=done: mark(DATA, k, **d), f"doc-v2: {done['status']} {r['key']}"); print(f"[publish] {r['key']}: {done['status']} {done.get('url', '')}{done['error']}")
    correct_audience(rows, lambda k: with_state(lambda: mark(DATA, k, audience_checked=True), f"doc-v2: audience checked {k}"))
    try: make_public(rows, datetime.now(timezone.utc), lambda k: with_state(lambda: mark(DATA, k, status="published", seen_public=True), f"doc-v2: public on YouTube {k}"))
    except Exception as exc: print(f"::warning::YouTube visibility not checked: {type(exc).__name__}: {str(exc)[:200]}")
    try: finish_youtube(rows, {i["production_id"]: i for i in load(DATA / "review_queue.json", [])}, lambda k: with_state(lambda: mark(DATA, k, finished=True), f"doc-v2: YouTube details set {k}"))
    except Exception as exc: print(f"::warning::YouTube language and playlist not set: {type(exc).__name__}: {str(exc)[:200]}")          # a bonus: it never stops the posting
    films = {i["production_id"]: i for i in load(DATA / "review_queue.json", [])}
    try: localise(load(DATA / LOG, []), films, lambda k: with_state(lambda: mark(DATA, k, localized=True), f"doc-v2: Hindi and Urdu title on YouTube {k}"))
    except Exception as exc: print(f"::warning::Hindi and Urdu titles not set: {type(exc).__name__}: {str(exc)[:200]}")
    try: full_films(load(DATA / LOG, []), lambda k: with_state(lambda: mark(DATA, k, listed=True), f"doc-v2: in the list of full films {k}"))
    except Exception as exc: print(f"::warning::list of full films: {type(exc).__name__}: {str(exc)[:200]}")
    try: new_covers(load(DATA / LOG, []), lambda k, c: with_state(lambda: mark(DATA, k, cover_set=c), f"doc-v2: new cover on YouTube {k}"))
    except Exception as exc: print(f"::warning::new covers: {type(exc).__name__}: {str(exc)[:300]}")
    now = datetime.now(timezone.utc)
    try: facebook_live(rows, now, lambda k: with_state(lambda: mark(DATA, k, status="published", error=""), f"doc-v2: public on Facebook {k}"))
    except Exception as exc: print(f"::warning::Facebook state not checked: {type(exc).__name__}")
    try:
        found = tiktok_links(load(DATA / LOG, []), seen_ids := tiktok_list(), now); print(f"[publish] TikTok's own list: {len(seen_ids)} videos, {len(found)} new links")
        if found: with_state(lambda: [mark(DATA, k, status="published", url=u, error="") for k, u in found.items()], "doc-v2: links of the TikTok posts"); rows = load(DATA / LOG, [])
    except (OSError, ValueError) as exc: print(f"[publish] TikTok's own list not read: {type(exc).__name__} {getattr(exc, 'code', '')}")
    films = {i["production_id"]: i for i in load(DATA / "review_queue.json", [])}; counts = tiktok_counts(rows, load(DATA / "tiktok_stats.json", {}), now)
    if counts: with_state(lambda: atomic_write_json(DATA / "tiktok_stats.json", counts), "doc-v2: TikTok views")
    if seen := views(rows, films) + tiktok_views(rows, films, counts): with_state(lambda: atomic_write_json(DATA / "performance.json", seo_learning.remember([dict(x) for x in seen], load(DATA / "performance.json", []), now)), "doc-v2: views of posted documentaries")
    for name, step in (("titles", lambda: with_state(lambda: retitle(DATA, now), "doc-v2: another title for films few people found")), ("live texts", lambda: edit_live(load(DATA / LOG, []), lambda k, **f: with_state(lambda: mark(DATA, k, **f), f"doc-v2: live text {k}"))), ("channel keywords", channel_keywords)):
        try: step()
        except Exception as exc: print(f"::warning::{name}: {type(exc).__name__}: {str(exc)[:200]}")          # improvements never stop the posting
    if os.environ.get("YT_REFRESH_TOKEN"): found = insights(now); with_state(lambda: atomic_write_json(DATA / "insights.json", found), "doc-v2: how viewers find the channel"); print("[publish] insights:", found.get("reason") or f"{len(found['sources'])} sources")
    try:
        if os.environ.get("YT_REFRESH_TOKEN") and rivals.due(load(DATA / rivals.FILE, {}), now):
            from bot import publish
            seen_there = rivals.read(publish._yt(), now); with_state(lambda: atomic_write_json(DATA / rivals.FILE, seen_there), "doc-v2: what works for others in our niche"); print("[publish] rivals:", len(seen_there["videos"]))
    except Exception as exc: print(f"::warning::other channels not read: {type(exc).__name__}: {str(exc)[:200]}")
    try: diagnosis(now)
    except Exception as exc: print(f"::warning::growth: {type(exc).__name__}: {str(exc)[:200]}")          # numbers never stop the posting
    for r in load(DATA / LOG, []): print(f"{r['key']}: {r['status']} via {r['route']} at {r['publish_at']}")
    return 1 if bad else 0


def diagnosis(now: datetime) -> None:
    """Every number of every posted video, what it means, and what the next film changes."""
    from documentary_v2.auto_producer import with_state
    out, history, reach = growth.run(DATA, now, load(DATA / "performance.json", []), load(DATA / "tiktok_stats.json", {}), load(DATA / "insights.json", {}))
    def save() -> None: atomic_write_json(DATA / growth.FILE, out); atomic_write_json(DATA / growth.HISTORY, history); atomic_write_json(DATA / "youtube_reach.json", reach)
    with_state(save, "doc-v2: what the numbers say"); print("[growth]", json.dumps({**out["sources"], "advice": [a["text"] for a in out["advice"]]}, ensure_ascii=False))


def facebook_key(page: str, token: str, answer: dict[str, Any], get: Any = None) -> str:
    """What the Facebook key is allowed to do and until when, for the log. The key itself is never printed."""
    if not get: import requests
    ask = get or (lambda path, **p: requests.get(f"https://graph.facebook.com/v21.0/{path}", params={"access_token": token, **p}, timeout=60).json())
    if "error" in answer: print("[facebook] the page answered:", str(answer["error"].get("message")).replace(token, "***")[:300])
    try: d = ask("debug_token", input_token=token)
    except Exception as exc: d = {"error": {"message": type(exc).__name__}}          # this is only for the log
    k = d.get("data") or {}
    line = f"app {k.get('application')}, type {k.get('type')}, valid {k.get('is_valid')}, for this page {str(k.get('profile_id')) == str(page)}, ends {k.get('expires_at')}, data access ends {k.get('data_access_expires_at')}, may {', '.join(k.get('scopes') or [])}" if k else str((d.get("error") or {}).get("message")).replace(token, "***")[:300]
    print("[facebook] key:", line)
    try: i = ask(f"{page}/insights", metric="page_views_total", period="day")          # one read of the page's own numbers a day keeps Meta's 30-day test of read_insights alive
    except Exception as exc: i = {"error": {"message": type(exc).__name__}}
    print("[facebook] page numbers:", str((i.get("error") or {}).get("message") or f"{len(i.get('data') or [])} rows").replace(token, "***")[:300]); return line


def cmd_accounts() -> int:
    """Read-only check of the accounts GitHub is linked to."""
    import requests
    from bot import publish
    from documentary_v2.auto_producer import with_state
    out = load(DATA / "accounts.json", {}); way = routes(); now = utc_now_iso()
    try: ch = publish._yt().channels().list(part="snippet,status", mine=True).execute()["items"][0]; out["youtube"] = {"name": ch["snippet"]["title"], "handle": ch["snippet"].get("customUrl", ""), "connected": True, "channel_made_for_kids": ch["status"].get("madeForKids"), "route": way["youtube"], "checked_at": now}
    except Exception as exc: out["youtube"] = {**out.get("youtube", {}), "connected": False, "error": type(exc).__name__, "checked_at": now}
    try:
        page = os.environ["FB_PAGE_ID"]; j = requests.get(f"https://graph.facebook.com/v21.0/{page}", params={"fields": "name,link", "access_token": publish._fb_page_token(page, os.environ["FB_PAGE_TOKEN"])}, timeout=60).json(); line = facebook_key(page, publish._fb_page_token(page, os.environ["FB_PAGE_TOKEN"]), j); until = re.search(r"data access ends (\d{9,})", line); out["facebook"] = {"name": j["name"], "handle": j.get("link", ""), "connected": True, "route": "api", "checked_at": now, **({"data_until": datetime.fromtimestamp(int(until[1]), timezone.utc).isoformat()} if until else {})}
    except Exception as exc: out["facebook"] = {**out.get("facebook", {}), "connected": False, "error": type(exc).__name__, "checked_at": now}
    with_state(lambda: atomic_write_json(DATA / "accounts.json", out), "doc-v2: linked accounts checked"); print(json.dumps(out, ensure_ascii=False, indent=1)); return 0 if all(out[k]["connected"] for k in ("youtube", "facebook")) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("command", choices=("run", "accounts", "next")); ap.add_argument("--platform", default="tiktok", choices=tuple(SLOTS)); ap.add_argument("--mode", default="short"); ap.add_argument("--owner", default=S.REPO.split("/")[0]); a = ap.parse_args()
    if a.command == "next": print(next_slot(a.platform, load(DATA / LOG, []), datetime.now(timezone.utc), load(DATA / "performance.json", []), a.mode)[0]); sys.exit(0)
    sys.exit(cmd_accounts() if a.command == "accounts" else cmd_run(a.owner))
