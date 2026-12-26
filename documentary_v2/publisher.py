"""Posts videos the owner has approved, each one once per platform. Nothing else can be posted.

A row is posted only while its video is approved by the owner, still passes every quality rule, and has no
earlier row for the same platform. A row is saved as `posting` before any upload starts, so a run that stops
half way is flagged for checking and never uploaded a second time. Every step is kept in `publish_log.json`.

Routes: `api` rows are posted by GitHub itself. `vidiq` rows are posted through the owner's connected vidIQ
account, whose worker leaves its results in `publish_results/`; tokens never enter this repository.

    python -m documentary_v2.publisher run        # plan, post what GitHub can post, record results
    python -m documentary_v2.publisher accounts   # check the linked accounts, post nothing
"""
from __future__ import annotations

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

from documentary_v2 import standards as S
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso
from documentary_v2.decisions import settings
from documentary_v2.seo_scheduler import best_slots, with_channel

DATA, LOG, PKT = Path("data/doc_v2"), "publish_log.json", timezone(timedelta(hours=5))
GO_LIVE = "2026-12-25T17:29:00+00:00"   # the owner asked for publishing at this moment; earlier approvals were only reviews
PLATFORMS = {"main": ("youtube", "facebook"), "short": ("youtube", "tiktok", "instagram", "facebook"), "clip": ("tiktok", "instagram")}
SLOTS = {"youtube": ("18:00", "20:30", "22:00"), "facebook": ("13:00", "19:00", "21:00"), "tiktok": ("12:00", "13:30", "15:00", "16:30", "18:00", "19:30", "21:00", "22:30"), "instagram": ("12:15", "13:45", "15:15", "16:45", "18:15", "19:45", "21:15", "22:45")}
OPEN, CLOSED, MAX_TRIES = {"pending", "paused"}, {"withdrawn", "failed"}, 3   # "paused": the owner switched posting off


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


def next_slot(platform: str, taken: set[str], now: datetime, posts: list[dict[str, Any]] | None = None) -> str:
    """The next day with a free posting time (Pakistan) at least 40 minutes ahead; on that day the most watched free time first."""
    day = now.astimezone(PKT).replace(hour=0, minute=0, second=0, microsecond=0)
    for d in range(60):
        for s in best_slots(SLOTS[platform], [p for p in posts or [] if p.get("platform") == platform]):
            h, m = map(int, s.split(":")); t = day + timedelta(days=d, hours=h, minutes=m)
            if t >= now + timedelta(minutes=40) and t.isoformat() not in taken: return t.isoformat()
    raise RuntimeError(f"No free posting time for {platform}")


def text_for(item: dict[str, Any], platform: str) -> dict[str, Any]:
    seo = item.get("seo") or {}; short = item["mode"] != "main"; y = seo.get("youtube_shorts" if platform == "youtube" and short else platform) or {}
    return {"title": str(y.get("title") or item["title"])[:100], "text": str(y.get("description") or y.get("caption") or item.get("summary") or item["title"]), "tags": list(y.get("tags") or [])[:20]}


def plan(data: Path, owner: str, now: datetime, routes: dict[str, str]) -> list[dict[str, Any]]:
    """Add one row per approved video and platform; withdraw waiting rows whose video is no longer approved."""
    rows, items = load(data / LOG, []), {i["production_id"]: i for i in load(data / "review_queue.json", [])}; have = {r["key"] for r in rows}; wait = "pending" if settings(data)["posting"] else "paused"; seen = load(data / "performance.json", [])
    for r in rows:
        if r["status"] == "failed" and r["error"] == "daily limit": r.update(status=wait, publish_at=next_slot(r["platform"], {x["publish_at"] for x in rows if x["platform"] == r["platform"] and x["status"] not in CLOSED}, now), updated_at=utc_now_iso())   # nothing was uploaded; YouTube's free uploads start again at 13:00 Pakistan time
        why = may_publish(items.get(r["production_id"], {}), owner)
        if r["status"] in OPEN and r["status"] != wait:
            if r["status"] == "paused": r["publish_at"] = next_slot(r["platform"], {x["publish_at"] for x in rows if x["platform"] == r["platform"] and x["status"] not in CLOSED}, now)
            r.update(status=wait, updated_at=utc_now_iso())
        if r["status"] in OPEN and why: r.update(status="withdrawn", error=why, updated_at=utc_now_iso())
        elif r["status"] == "withdrawn" and not why: r.update(**text_for(items[r["production_id"]], r["platform"]), url="", tries=0, finished=False, audience_checked=False, seen_public=False, video_url=items[r["production_id"]]["video_url"], approved_at=items[r["production_id"]]["approved_at"], status=wait, error="", updated_at=utc_now_iso(), publish_at=next_slot(r["platform"], {x["publish_at"] for x in rows if x["platform"] == r["platform"] and x["status"] not in CLOSED}, now))
    for pid, item in items.items():
        if may_publish(item, owner): continue
        for p in PLATFORMS[item["mode"]]:
            if (key := f"{pid}|{p}") in have: continue
            at = next_slot(p, {r["publish_at"] for r in rows if r["platform"] == p and r["status"] not in CLOSED}, now, seen)
            rows.append({"key": key, "production_id": pid, "platform": p, "mode": item["mode"], "route": routes[p], "status": wait, "publish_at": at, "tries": 0, "url": "", "error": "", "video_url": item["video_url"], "thumbnail_url": item.get("thumbnail_url", ""), "duration_seconds": item["duration_seconds"], **text_for(item, p), "approved_at": item["approved_at"], "approved_by": item["approved_by"], "created_at": utc_now_iso(), "updated_at": utc_now_iso()})
    for r in rows:
        if r["platform"] == "youtube" and r["status"] in OPEN: r["text"] = with_channel(r["text"])
    for r in rows:   # a waiting Short sends its viewers to the full film once that has an address
        full = next((x["url"] for x in rows if x["mode"] == "main" and x["platform"] == "youtube" and x["url"] and r["production_id"].startswith(x["production_id"] + "-")), "")
        if full and r["status"] in OPEN and r["platform"] in ("youtube", "facebook") and full not in r["text"]: r["text"] = f"Full documentary: {full}\n\n{r['text']}"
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
    if datetime.fromisoformat(at) < now + timedelta(minutes=20): at = next_slot(row["platform"], {r["publish_at"] for r in load(data / LOG, []) if r["platform"] == row["platform"]}, now)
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
            mark(data, x["key"], status=x["status"], url=u or r["url"], error=str(x.get("error") or "")[:300], **({"post_id": str(x["post_id"])[:80]} if x.get("post_id") else {})); n += 1
        f.unlink()
    return n


# ------------------------------------------------------------------ the uploads GitHub can do itself
def fetch(url: str, out: Path) -> Path:
    if not url.startswith(S.RELEASE_BASE): raise ValueError("The video is not hosted in this repository's releases.")
    try:
        with urllib.request.urlopen(url, timeout=120) as r: out.write_bytes(r.read())
    except OSError as exc: raise RuntimeError(f"Video file could not be downloaded: {exc}") from exc
    return out


def upload(row: dict[str, Any], folder: Path) -> str:
    """Post one video with the repository's existing upload code. Returns its public link."""
    from bot import publish
    at = datetime.fromisoformat(row["publish_at"]); video = fetch(row["video_url"], folder / "video.mp4")
    if row["platform"] == "facebook":
        if row["mode"] == "main": return publish.facebook_upload(str(video), row["title"], row["text"], at)
        return publish.facebook_reel_upload(str(video), f"{row['title']}\n\n{row['text']}", at, row["title"])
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


def views(rows: list[dict[str, Any]], items: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Real YouTube views of every posted video: Sunday's category and the best posting times come from these."""
    films = {video_id(r["url"]): r for r in rows if r["platform"] == "youtube" and r["status"] in ("scheduled", "published") and video_id(r["url"]) and r["production_id"] in items}
    if not films or not os.environ.get("YT_REFRESH_TOKEN"): return []
    from bot import publish
    got = publish._yt().videos().list(part="statistics", id=",".join(list(films)[-50:])).execute().get("items", [])
    return [{"production_id": films[v["id"]]["production_id"], "category_slug": items[films[v["id"]]["production_id"]]["category_slug"], "platform": "youtube", "mode": films[v["id"]]["mode"], "published_at": films[v["id"]]["publish_at"], "views": int(v["statistics"].get("viewCount", 0)), "checked_at": utc_now_iso()} for v in got]


def routes() -> dict[str, str]:
    """YouTube moves to GitHub by itself once Google's audit has passed (checked twice a week on main)."""
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{S.REPO}/main/config.json", timeout=30) as r: api = json.load(r).get("youtube_upload") == "api"
    except (OSError, ValueError): api = False
    return {"youtube": "api" if api else "vidiq", "facebook": "api", "tiktok": "vidiq", "instagram": "vidiq"}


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
    for r in [r for r in rows if r["route"] == "api" and r["status"] == "pending"]:
        row = with_state(lambda k=r["key"]: claim(DATA, k, owner), f"doc-v2: posting {r['key']}")
        if not row: continue
        try:
            with tempfile.TemporaryDirectory() as t: url = upload(row, Path(t))
            done = {"status": "scheduled", "url": url, "error": ""}
        except Exception as exc:
            # Only a clear refusal by the platform is tried again; after a lost connection the post may exist.
            refused = isinstance(exc, (RuntimeError, ValueError)) and not isinstance(exc, (OSError, json.JSONDecodeError)); done = {"status": "pending" if refused and row["tries"] < MAX_TRIES else "failed" if refused else "check", "error": re.sub(r"access_token=[^&\s]+", "access_token=…", f"{type(exc).__name__}: {exc}")[:300]}; bad += 1
        with_state(lambda k=r["key"], d=done: mark(DATA, k, **d), f"doc-v2: {done['status']} {r['key']}"); print(f"[publish] {r['key']}: {done['status']} {done.get('url', '')}{done['error']}")
    correct_audience(rows, lambda k: with_state(lambda: mark(DATA, k, audience_checked=True), f"doc-v2: audience checked {k}"))
    try: make_public(rows, datetime.now(timezone.utc), lambda k: with_state(lambda: mark(DATA, k, status="published", seen_public=True), f"doc-v2: public on YouTube {k}"))
    except Exception as exc: print(f"::warning::YouTube visibility not checked: {type(exc).__name__}: {str(exc)[:200]}")
    try: finish_youtube(rows, {i["production_id"]: i for i in load(DATA / "review_queue.json", [])}, lambda k: with_state(lambda: mark(DATA, k, finished=True), f"doc-v2: YouTube details set {k}"))
    except Exception as exc: print(f"::warning::YouTube language and playlist not set: {type(exc).__name__}: {str(exc)[:200]}")          # a bonus: it never stops the posting
    if seen := views(rows, {i["production_id"]: i for i in load(DATA / "review_queue.json", [])}): with_state(lambda: atomic_write_json(DATA / "performance.json", seen), "doc-v2: views of posted documentaries")
    for r in load(DATA / LOG, []): print(f"{r['key']}: {r['status']} via {r['route']} at {r['publish_at']}")
    return 1 if bad else 0


def cmd_accounts() -> int:
    """Read-only check of the accounts GitHub is linked to."""
    import requests
    from bot import publish
    from documentary_v2.auto_producer import with_state
    out = load(DATA / "accounts.json", {}); way = routes(); now = utc_now_iso()
    try: ch = publish._yt().channels().list(part="snippet,status", mine=True).execute()["items"][0]; out["youtube"] = {"name": ch["snippet"]["title"], "handle": ch["snippet"].get("customUrl", ""), "connected": True, "channel_made_for_kids": ch["status"].get("madeForKids"), "route": way["youtube"], "checked_at": now}
    except Exception as exc: out["youtube"] = {**out.get("youtube", {}), "connected": False, "error": type(exc).__name__, "checked_at": now}
    try:
        page = os.environ["FB_PAGE_ID"]; j = requests.get(f"https://graph.facebook.com/v21.0/{page}", params={"fields": "name,link", "access_token": publish._fb_page_token(page, os.environ["FB_PAGE_TOKEN"])}, timeout=60).json(); out["facebook"] = {"name": j["name"], "handle": j.get("link", ""), "connected": True, "route": "api", "checked_at": now}
    except Exception as exc: out["facebook"] = {**out.get("facebook", {}), "connected": False, "error": type(exc).__name__, "checked_at": now}
    with_state(lambda: atomic_write_json(DATA / "accounts.json", out), "doc-v2: linked accounts checked"); print(json.dumps(out, ensure_ascii=False, indent=1)); return 0 if all(out[k]["connected"] for k in ("youtube", "facebook")) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("command", choices=("run", "accounts")); ap.add_argument("--owner", default=S.REPO.split("/")[0]); a = ap.parse_args()
    sys.exit(cmd_accounts() if a.command == "accounts" else cmd_run(a.owner))
