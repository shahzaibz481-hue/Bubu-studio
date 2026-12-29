"""Why a video does badly, and what the next film should change. Plain rules over the platforms' own numbers, no AI.

`growth.json` holds one row for every posted video with every number the free official interfaces give, and the reason
for every number they do not give: a missing number is never written as 0. `growth_history.json` keeps the counts at fixed
ages and one total a day, so films are always compared at the same age and with films of the same kind.
"""
from __future__ import annotations

import csv
import io
import json
import os
import re
import statistics
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import standards as S
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso

FILE, HISTORY, PKT = "growth.json", "growth_history.json", timezone(timedelta(hours=5))
AGES = (6, 24, 48, 72, 168, 672)          # hours after posting at which the counts are kept
ENOUGH = 3                                # videos per group before groups are compared
SEEN, SHOWN, REACHED = 100, 500, 50       # views, impressions and views in two days below which a rate says nothing
REPORT = "channel_reach_basic_a1"         # YouTube's bulk report with impressions and click rate (since January 2026)
VIDEO = "views,engagedViews,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained,subscribersLost"
NAMES = {"views": "views", "engagedViews": "engaged_views", "estimatedMinutesWatched": "watch_minutes", "averageViewDuration": "avg_seconds", "averageViewPercentage": "avg_percent", "likes": "likes", "comments": "comments", "shares": "shares", "subscribersGained": "subs_gained", "subscribersLost": "subs_lost"}
METRICS = {"youtube": ("views", "impressions", "ctr", "avg_seconds", "avg_percent", "keep_3s", "keep_30s", "watch_minutes", "likes", "comments", "shares", "subs_gained", "subs_lost"),
           "tiktok": ("views", "likes", "comments", "shares", "avg_seconds"), "instagram": ("views", "reach", "likes", "comments", "shares", "saves", "avg_seconds"), "facebook": ("views", "reach", "watch_minutes", "avg_seconds", "keep_3s", "likes", "comments", "shares")}
WAITING = "YouTube gives this two to three days after posting"


def load(path: Path, default: Any) -> Any: return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default
def video_id(row: dict[str, Any]) -> str: return (re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", row["url"]) or [""] * 2)[1] if row["platform"] == "youtube" else row["url"].rstrip("/").rsplit("/", 1)[-1]
# What a platform's refusal means, in words the owner can act on; the full answer stays in the run's log.
MEANING = (("SCOPE_INSUFFICIENT|insufficient authentication scopes", "YouTube needs one more permission from the owner for this (YouTube Analytics reports)"), ("valid insights metric|read_insights|pages_read_engagement|\\(#10\\)|\\(#200\\)", "The Facebook Page key may not read views yet (permission read_insights)"), ("invalid_grant", "The YouTube sign-in has expired and must be renewed once"), ("timed out|ConnectionError|HttpError 5|Max retries", "The platform did not answer; it is asked again in three hours"))


def clean(exc: Exception | str) -> str:
    text = exc if isinstance(exc, str) else f"{type(exc).__name__}: {exc}"
    return next((plain for sign, plain in MEANING if re.search(sign, text, re.I)), "") or re.sub(r"access_token=[^&\s]+|https?://\S+", "", text)[:220].strip()




# ------------------------------------------------------------------ the platforms' own interfaces
def credentials() -> Any:
    from google.oauth2.credentials import Credentials
    return Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token", client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"])


def service(name: str, version: str, cred: Any) -> Any:
    from googleapiclient.discovery import build
    return build(name, version, credentials=cred, cache_discovery=False)


def kept(curve: list[tuple[float, float]], seconds: float, length: float) -> float | None:
    """How many of 100 viewers are still there after so many seconds, from YouTube's curve of 100 steps."""
    if not curve or length <= seconds: return None
    at = seconds / length; near = min(curve, key=lambda p: abs(p[0] - at)); return round(100 * near[1], 1)


def youtube_videos(ids: dict[str, dict[str, Any]], now: datetime, api: Any = None) -> dict[str, dict[str, Any]]:
    """YouTube Analytics for every documentary by its own video number. A video it does not answer for yet is left out, not set to 0."""
    api = api or service("youtubeAnalytics", "v2", credentials()); until = now.date().isoformat(); out: dict[str, dict[str, Any]] = {}; todo = list(ids)[-50:]
    ask = lambda **q: api.reports().query(ids="channel==MINE", startDate="2026-12-25", endDate=until, **q).execute()
    if not todo: return out
    a = ask(dimensions="video", metrics=VIDEO, filters="video==" + ",".join(todo), sort="-views", maxResults=50); names = [h["name"] for h in a["columnHeaders"]]
    for row in a.get("rows") or []:
        d = dict(zip(names, row)); out[d["video"]] = {NAMES[k]: round(v, 2) if isinstance(v, float) else v for k, v in d.items() if k in NAMES}
    for v, got in list(out.items())[:15]:
        if got["views"] < 5: continue
        try: curve = [(float(x), float(y)) for x, y in ask(dimensions="elapsedVideoTimeRatio", metrics="audienceWatchRatio", filters=f"video=={v}").get("rows") or []]
        except Exception as exc: print(f"[growth] no retention curve for {v}: {clean(exc)}"); continue
        if curve: got |= {"keep_3s": kept(curve, 3, ids[v]["duration_seconds"]), "keep_30s": kept(curve, 30, ids[v]["duration_seconds"]), "curve": [round(100 * y) for _, y in curve[::5]]}
    return out


def youtube_audience(now: datetime, api: Any = None) -> dict[str, Any]:
    """Age, gender and subscribed or not. YouTube has no returning-viewer number in its free interface."""
    api = api or service("youtubeAnalytics", "v2", credentials()); out: dict[str, Any] = {}
    for name, q in {"ages": dict(dimensions="ageGroup", metrics="viewerPercentage"), "genders": dict(dimensions="gender", metrics="viewerPercentage"), "subscribed": dict(dimensions="subscribedStatus", metrics="views")}.items():
        try: out[name] = api.reports().query(ids="channel==MINE", startDate=(now - timedelta(days=28)).date().isoformat(), endDate=now.date().isoformat(), **q).execute().get("rows") or []
        except Exception as exc: out[name] = []; out["reason"] = clean(exc)
    return out


def reach_rows(text: str) -> dict[str, dict[str, list[float]]]:
    """{video: {day: [impressions, clicks]}} from one bulk report. The click rate may come as a share or in percent."""
    rows = list(csv.DictReader(io.StringIO(text))); rate = "video_thumbnail_impressions_ctr"; percent = any(float(r[rate] or 0) > 1 for r in rows); out: dict[str, dict[str, list[float]]] = {}
    for r in rows:
        if not r.get("video_id"): continue
        n = float(r["video_thumbnail_impressions"] or 0); x = out.setdefault(r["video_id"], {}).setdefault(r["date"], [0.0, 0.0]); x[0] += n; x[1] += n * float(r[rate] or 0) / (100 if percent else 1)
    return out


def youtube_reach(old: dict[str, Any], api: Any = None, get: Callable[[str], str] | None = None) -> dict[str, Any]:
    """Impressions and click rate. YouTube makes these reports only after they were ordered once; the first ones come a day or two later."""
    if not api: cred = credentials(); api = service("youtubereporting", "v1", cred)
    def fetch(url: str) -> str:
        from google.auth.transport.requests import AuthorizedSession
        r = AuthorizedSession(cred).get(url, timeout=120); r.raise_for_status(); return r.text
    out = {"done": list(old.get("done") or []), "videos": dict(old.get("videos") or {}), "ordered_at": old.get("ordered_at", "")}
    job = next((j for j in api.jobs().list().execute().get("jobs", []) if j["reportTypeId"] == REPORT), None)
    if not job: job = api.jobs().create(body={"reportTypeId": REPORT, "name": "Documentary Studio reach"}).execute(); print("[growth] YouTube's impression reports are ordered")
    out["ordered_at"] = job.get("createTime", "") or out["ordered_at"]
    for r in api.jobs().reports().list(jobId=job["id"]).execute().get("reports", []):
        if r["id"] in out["done"]: continue
        for v, days in reach_rows((get or fetch)(r["downloadUrl"])).items(): out["videos"].setdefault(v, {}).update(days)      # a later report of the same day replaces the earlier one
        out["done"].append(r["id"])
    out["done"] = out["done"][-200:]; return out


def facebook_followers(ask: Callable[..., dict[str, Any]] | None = None) -> int | None:
    """The page's followers, read with the page's own number. None when Facebook does not tell."""
    if not ask:
        import requests
        from bot import publish
        page = os.environ["FB_PAGE_ID"]; token = publish._fb_page_token(page, os.environ["FB_PAGE_TOKEN"]); ask = lambda **p: requests.get(f"https://graph.facebook.com/v21.0/{page}", params={"access_token": token, **p}, timeout=60).json()
    n = ask(fields="followers_count").get("followers_count"); return n if isinstance(n, int) else None


def facebook_videos(rows: list[dict[str, Any]], ask: Callable[..., dict[str, Any]] | None = None) -> tuple[dict[str, dict[str, Any]], str]:
    """Likes, comments and, once the Page key may read them, views, reach and watch time."""
    if not ask:
        import requests
        from bot import publish
        token = publish._fb_page_token(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"]); ask = lambda path, **p: requests.get(f"https://graph.facebook.com/v21.0/{path}", params={"access_token": token, **p}, timeout=60).json()
    out: dict[str, dict[str, Any]] = {}; why = ""
    for r in rows[-40:]:
        v = video_id(r); a = ask(v, fields="likes.summary(true).limit(0),comments.summary(true).limit(0)")
        if "error" in a: why = why or clean(str(a["error"].get("message"))); continue
        got = out[v] = {k: a[k]["summary"].get("total_count") for k in ("likes", "comments") if (a.get(k) or {}).get("summary")}
        b = ask(f"{v}/video_insights")          # without a list Facebook gives every number it has; one retired name in a list would spoil them all
        seen = {m["name"]: (m.get("values") or [{}])[0].get("value") for m in b.get("data") or []}; num = lambda *names: next((seen[k] for k in names if isinstance(seen.get(k), (int, float))), None)
        if not out.get("told") and seen: print("[growth] Facebook gives:", ", ".join(sorted(seen))); out["told"] = {}
        if not seen: told = str((b.get("error") or {}).get("message") or "an empty list"); why or print("[growth] Facebook answered:", told[:300]); why = why or clean(told if "error" in b else "read_insights"); continue
        whole, each = num("post_video_view_time", "total_video_view_total_time"), num("post_video_avg_time_watched", "total_video_avg_time_watched")
        got |= {k: v for k, v in {"views": num("fb_reels_total_plays", "blue_reels_play_count", "total_video_views", "post_video_views"), "reach": num("post_impressions_unique", "post_total_media_view_unique", "total_video_impressions_unique"), "watch_minutes": None if whole is None else round(whole / 60000, 1), "avg_seconds": None if each is None else round(each / 1000, 1)}.items() if v is not None}
        if (stay := seen.get("post_video_retention_graph")) and isinstance(stay, dict) and isinstance(stay.get("3"), (int, float)): got["keep_3s"] = round(100 * stay["3"], 1)          # the share of viewers left at each second, 0 to 40
    out.pop("told", None); return out, why


def from_main(name: str) -> dict[str, Any]:
    """Numbers that the workflows on `main` already collect."""
    try:
        with urllib.request.urlopen(f"https://raw.githubusercontent.com/{S.REPO}/main/{name}", timeout=30) as r: return json.load(r)
    except (OSError, ValueError): return {}


# ------------------------------------------------------------------ one row for every video
def opening(item: dict[str, Any], platform: str = "youtube") -> str:
    """The first sentence that is heard, as it stands in the video's own text."""
    y = (item.get("seo") or {}).get("youtube" if item.get("mode") in ("main", "collection") else "youtube_shorts") or {}; return str(y.get("description") or "").split("\n")[0][:200]


def hook_kind(line: str) -> str:
    if line.rstrip().endswith("?"): return "question"
    if re.search(r"\d|\b(two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million|billion)\b", line, re.I): return "number"
    return "scene" if line else ""


def rows_of(log: list[dict[str, Any]], items: dict[str, dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    out = []
    for r in log:
        if r["status"] not in ("published", "scheduled") or not r.get("url") or datetime.fromisoformat(r["publish_at"]) > now: continue
        i = items.get(r["production_id"], {}); line = opening(i); at = datetime.fromtimestamp(int(video_id(r)) >> 32, timezone.utc) if r["platform"] == "tiktok" and video_id(r).isdigit() else datetime.fromisoformat(r["publish_at"])      # TikTok's numbers begin with the real time
        out.append({"key": r["key"], "production_id": r["production_id"], "platform": r["platform"], "video_id": video_id(r), "mode": r["mode"], "title": r["title"], "url": r["url"], "published_at": at.astimezone(PKT).isoformat(), "age_hours": round((now - at).total_seconds() / 3600, 1), "duration_seconds": r.get("duration_seconds"), "topic": i.get("category", ""), "part": i.get("part"), "hook": line, "hook_kind": hook_kind(line), "style": r.get("style", ""), "slot": at.astimezone(PKT).strftime("%H:%M"), "slot_reason": r.get("slot_reason", ""), "thumbnail": i.get("thumbnail_url", ""), "numbers": {}, "missing": {}})
    return out


def fill(rows: list[dict[str, Any]], got: dict[str, dict[str, dict[str, Any]]], why: dict[str, dict[str, str]]) -> None:
    """Put the numbers into their rows; every number that did not arrive gets its reason instead of a 0."""
    for r in rows:
        r["numbers"] = {k: v for k, v in (got.get(r["platform"], {}).get(r["video_id"]) or {}).items() if v is not None}
        n = r["numbers"]; reasons = why.get(r["platform"], {}); r["missing"] = {k: reasons.get(k) or reasons.get("*") or "The platform did not give it" for k in METRICS[r["platform"]] if k not in n}
        if n.get("views"): n["engagement"] = round(100 * sum(n.get(k) or 0 for k in ("likes", "comments", "shares")) / n["views"], 2)


def remember(old: dict[str, Any], rows: list[dict[str, Any]], followers: dict[str, int | None], now: datetime) -> dict[str, Any]:
    """The counts at fixed ages (a late reading fills nothing in) and one line for each day."""
    out = {"videos": dict(old.get("videos") or {}), "days": dict(old.get("days") or {})}
    for r in rows:
        if "views" not in r["numbers"]: continue
        mine = out["videos"].setdefault(r["key"], {})
        for h in AGES:
            if str(h) not in mine and h <= r["age_hours"] < h * 1.5: mine[str(h)] = {k: r["numbers"][k] for k in ("views", "likes", "comments", "shares", "avg_percent", "ctr") if k in r["numbers"]}
    day = {p: {"videos": len(x), **{k: sum(r["numbers"].get(k) or 0 for r in x) if any(k in r["numbers"] for r in x) else None for k in ("views", "likes", "comments", "shares", "watch_minutes")}, "followers": followers.get(p)} for p in METRICS for x in [[r for r in rows if r["platform"] == p]]}
    out["days"][now.astimezone(PKT).date().isoformat()] = day; out["days"] = dict(sorted(out["days"].items())[-400:]); return out


# ------------------------------------------------------------------ what it means
def same_age(row: dict[str, Any], history: dict[str, Any], hours: int) -> int | None: return (((history.get("videos") or {}).get(row["key"]) or {}).get(str(hours)) or {}).get("views")


def diagnose(r: dict[str, Any], peers: list[int], now_views: int | None) -> dict[str, str]:
    """One main reason, from the first gate a viewer passes: shown, clicked, stayed, reacted, followed. `peers`: views of the same kind of video at the same age."""
    n = r["numbers"]; views, shown = n.get("views"), n.get("impressions"); main = r["mode"] in ("main", "collection"); say = lambda code, text, fix: {"code": code, "text": text, "fix": fix}
    if r["age_hours"] < 48: return say("too_young", "Less than two days old: too early to judge.", "Wait. Numbers of the first two days change a lot.")
    if views is None: return say("no_numbers", "The platform gives no views for this video.", "Connect the account's statistics once.")
    if shown is not None and shown < SHOWN: return say("not_shown", f"{r['platform'].title()} showed it to only {shown:,.0f} people.", "The subject and the channel's position decide this: choose subjects people already look for.")
    if shown is not None and main and n.get("ctr", 99) < 3: return say("not_clicked", f"Only {n['ctr']:.1f} of 100 people who saw the picture opened the video.", "Change the picture and the title: one subject, one number, fewer words.")
    if views < REACHED: return say("not_shown", f"Only {views} views: the platform hardly showed it, so the film itself is not judged yet.", "Reach comes first: subject, first second, posting time and the account itself." )
    stay, least = n.get("avg_percent"), 40 if main else 70
    if stay is not None and stay < least: return say("left_early", f"Viewers saw {stay:.0f}% on average." + (f" After 3 seconds {n['keep_3s']:.0f} of 100 were still there." if n.get("keep_3s") is not None else ""), "Stronger first sentence and faster start; nothing that repeats.")
    if views >= SEEN and (n.get("engagement") or 0) < 1: return say("no_reaction", f"{n.get('engagement') or 0:.1f} of 100 viewers liked, commented or shared.", "A clearer ending and one question that people want to answer.")
    if views >= 3 * SEEN and n.get("subs_gained") == 0: return say("no_followers", "Many views, but nobody subscribed.", "Say in the last seconds what comes next and why to come back.")
    if len(peers) >= ENOUGH and now_views is not None and now_views < statistics.median(peers) / 2: return say("below_usual", f"{now_views} views where similar videos of the same age have {statistics.median(peers):.0f}.", "Compare its subject and first line with the better ones.")
    return say("fine", "No weak point stands out.", "Do more like this.")


def groups(rows: list[dict[str, Any]], history: dict[str, Any], key: Callable[[dict[str, Any]], Any], hours: int = 48) -> list[dict[str, Any]]:
    """Views at the same age, by group; the middle video of a group counts, so one lucky video proves nothing."""
    by: dict[str, list[int]] = {}
    for r in rows:
        if (k := key(r)) and (v := same_age(r, history, hours)) is not None: by.setdefault(str(k), []).append(v)
    return sorted(({"name": k, "videos": len(v), "views": statistics.median(v), "enough": len(v) >= ENOUGH} for k, v in by.items()), key=lambda x: -x["views"])


def winner(g: list[dict[str, Any]]) -> dict[str, Any] | None:
    s = [x for x in g if x["enough"]]; return s[0] if len(s) > 1 and s[0]["views"] >= 1.3 * max(1, s[1]["views"]) else None


def next_hook(rows: list[dict[str, Any]], history: dict[str, Any], turn: int) -> tuple[str, str]:
    """The kind of first sentence for the next script: the measured best one, or the kinds in turn while there is too little to compare."""
    g = {x["name"]: x for x in groups([r for r in rows if r["mode"] != "clip"], history, lambda r: r["hook_kind"])}; kinds = ("number", "question", "scene")
    if all(g.get(k, {}).get("enough") for k in kinds) and turn % 4 != 3 and (w := winner(list(g.values()))): return w["name"], "measured"
    return kinds[turn % 3], "test"


def advise(rows: list[dict[str, Any]], history: dict[str, Any], channel: dict[str, Any], why: dict[str, dict[str, str]], regions: dict[str, str]) -> list[dict[str, Any]]:
    """What the next production changes. `by`: "studio" does it alone, "owner" needs a person, "wait" has too few numbers."""
    out: list[dict[str, Any]] = []; say = lambda by, text, proof, source: out.append({"by": by, "text": text, "proof": proof, "source": source})
    tt = [r for r in rows if r["platform"] == "tiktok" and "views" in r["numbers"]]; where: dict[str, list[int]] = {}
    for r in tt:
        if r["age_hours"] >= 12 and regions.get(r["video_id"]): where.setdefault(regions[r["video_id"]], []).append(r["numbers"]["views"])
    if len(ok := sorted(((statistics.median(v), k, len(v)) for k, v in where.items() if len(v) >= ENOUGH), reverse=True)) > 1 and ok[0][0] >= 4 * max(1, ok[-1][0]) and max(where[ok[-1][1]]) < ok[0][0]:          # one video that did as well from there shows that the region is not the reason
        a, b = ok[0], ok[-1]; say("owner", f"TikTok shows posts made from region {b[1]} to far fewer people than posts from {a[1]}", f"Usual views: {a[0]:.0f} from {a[1]} ({a[2]} videos), {b[0]:.0f} from {b[1]} ({b[2]} videos), same account and the same kind of video.", "tiktok_stats.json")
    old = [r for r in rows if r["age_hours"] >= 48 and "views" in r["numbers"]]
    if len(old) >= ENOUGH and sum(r["diagnosis"]["code"] == "not_shown" for r in old) > len(old) / 2: say("studio", "Reach is the first problem: most videos were hardly shown to anybody", f"{sum(r['diagnosis']['code'] == 'not_shown' for r in old)} of {len(old)} videos older than two days have under {REACHED} views. Before a video is shown, its quality cannot help it. The studio now takes subjects with a real event that many people already read about.", "growth.json")
    days = [d for d in channel.get("days") or [] if d.get("views")]
    if len(days) >= 6:
        k = len(days) // 3; early, late = statistics.mean(d["views"] for d in days[:k * 2]), statistics.mean(d["views"] for d in days[-k:])
        if late < early * .3: say("wait", "YouTube had stopped spreading the channel before the documentaries began", f"From {early:.0f} views a day to {late:.0f}. Until then most viewers came to children's cartoons beside other cartoons; YouTube has to learn a new audience for documentaries.", "insights.json")
    for name, key in (("Posting time", lambda r: r["slot"]), ("First sentence", lambda r: r["hook_kind"]), ("Topic", lambda r: r["topic"])):
        for p in ("youtube", "tiktok"):
            if w := winner(groups([r for r in rows if r["platform"] == p], history, key)): say("studio", f"{name}: \"{w['name']}\" works best on {p.title() if p != 'tiktok' else 'TikTok'}", f"{w['views']:.0f} views after two days for the usual video ({w['videos']} videos).", "growth_history.json")
    sh, ma = ([same_age(r, history, 48) for r in rows if r["platform"] == "youtube" and r["mode"] == m] for m in ("short", "main")); sh, ma = [x for x in sh if x is not None], [x for x in ma if x is not None]
    if min(len(sh), len(ma)) >= ENOUGH and statistics.median(sh) >= 5 * max(1, statistics.median(ma)): say("studio", "Shorts are watched, the full films are not", f"{statistics.median(sh):.0f} views for a Short, {statistics.median(ma):.0f} for a film after two days. Shorts name the full film and link to it.", "growth_history.json")
    if why.get("instagram", {}).get("*"): say("owner", "Connect Instagram once, so that the studio can learn from it", why["instagram"]["*"], "docs/instagram.html")
    if why.get("facebook", {}).get("*"): say("owner", "Let the Facebook Page key read views (permission read_insights)", why["facebook"]["*"], "ANALYTICS_PERMISSIONS_URDU.md")
    if "permission" in why.get("youtube", {}).get("ctr", ""): say("owner", "Let YouTube tell how often each thumbnail is shown and clicked", why["youtube"]["ctr"], "ANALYTICS_PERMISSIONS_URDU.md")
    if not any(a["by"] == "studio" for a in out): say("wait", "Too few videos are two days old to compare hooks, times and topics", f"Each group needs {ENOUGH} videos. Until then the studio tries them in turn.", "growth_history.json")
    return out


def summary(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Totals of the documentaries for each platform; rates are weighted by views."""
    out: dict[str, dict[str, Any]] = {}
    for p in METRICS:
        x = [r for r in rows if r["platform"] == p]; have = lambda k: [r for r in x if k in r["numbers"]]; total = lambda k: sum(r["numbers"][k] for r in have(k)) if have(k) else None
        rate = lambda k, by: (round(sum(r["numbers"][k] * r["numbers"].get(by, 0) for r in have(k)) / w, 2) if (w := sum(r["numbers"].get(by, 0) for r in have(k))) else None)
        out[p] = {"videos": len(x), "measured": len(have("views")), **{k: total(k) for k in ("views", "likes", "comments", "shares", "watch_minutes", "impressions", "reach", "saves", "subs_gained", "subs_lost")}, "avg_seconds": rate("avg_seconds", "views"), "avg_percent": rate("avg_percent", "views"), "keep_3s": rate("keep_3s", "views"), "keep_30s": rate("keep_30s", "views"), "ctr": rate("ctr", "impressions")}
    return out


def study(rows: list[dict[str, Any]], history: dict[str, Any], channel: dict[str, Any], why: dict[str, dict[str, str]], regions: dict[str, str], state: dict[str, Any], now: datetime) -> dict[str, Any]:
    for r in rows:
        h = max((a for a in AGES if a <= r["age_hours"]), default=0); like = [v for o in rows if o is not r and (o["platform"], o["mode"]) == (r["platform"], r["mode"]) and (v := same_age(o, history, h)) is not None]; r["diagnosis"] = diagnose(r, like, same_age(r, history, h))
    kind, reason = next_hook(rows, history, len({r["production_id"].split("-short-")[0].split("-part-")[0] for r in rows}))
    return {"checked_at": utc_now_iso(), "sources": state, "totals": summary(rows), "advice": advise(rows, history, channel, why, regions), "next_film": {"hook_kind": kind, "chosen_by": reason}, "videos": sorted(rows, key=lambda r: r["published_at"], reverse=True),
            "best": {name: {p: groups([r for r in rows if r["platform"] == p], history, key)[:8] for p in METRICS} for name, key in {"hooks": lambda r: r["hook_kind"], "topics": lambda r: r["topic"], "times": lambda r: r["slot"], "kinds": lambda r: r["mode"], "titles": lambda r: r["style"]}.items()}, "unavailable": {"returning_viewers": "YouTube shows returning viewers only inside YouTube Studio; its free interface has no such number.", "tiktok_retention": "TikTok gives watch time only to connected business tools."}}


def run(data: Path, now: datetime, performance: list[dict[str, Any]], tiktok: dict[str, Any], channel: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Collect, keep and explain. A platform that does not answer leaves its reason; the others go on."""
    log = load(data / "publish_log.json", []); items = {i["production_id"]: i for i in load(data / "review_queue.json", [])}; rows = rows_of(log, items, now); reach = load(data / "youtube_reach.json", {}); state: dict[str, Any] = {}; why: dict[str, dict[str, str]] = {p: {} for p in METRICS}; got: dict[str, dict[str, dict[str, Any]]] = {p: {} for p in METRICS}
    def step(name: str, do: Callable[[], Any]) -> Any:
        try: x = do(); state[name] = {"state": "ok", "at": utc_now_iso()}; return x
        except Exception as exc: print(f"[growth] {name} answered: {type(exc).__name__}"); state[name] = {"state": "unavailable", "reason": clean(exc), "at": utc_now_iso()}; print(f"::warning::{name}: {clean(exc)}"); return None
    films = {r["video_id"]: r for r in rows if r["platform"] == "youtube"}
    for p in performance:      # the public counters, a few minutes old
        r = next((r for r in rows if (r["production_id"], r["platform"]) == (p["production_id"], p["platform"])), None)
        if r: got[r["platform"]][r["video_id"]] = {k: p[k] for k in ("views", "likes", "comments", "shares") if p.get(k) is not None}
    detail = step("YouTube Analytics", lambda: youtube_videos(films, now))
    for v, d in (detail or {}).items(): fresh = got["youtube"].get(v, {}); got["youtube"][v] = {**d, **{k: max(n, d.get(k) or 0) for k, n in fresh.items()}}
    why["youtube"]["*"] = WAITING if detail is not None else state["YouTube Analytics"]["reason"]
    new = step("YouTube impressions", lambda: youtube_reach(reach))
    if new: reach = new
    for v, days in (reach.get("videos") or {}).items():
        if v in films and (n := sum(x[0] for x in days.values())): got["youtube"].setdefault(v, {}).update(impressions=int(n), ctr=round(100 * sum(x[1] for x in days.values()) / n, 2))
    if new and not new["videos"]: state["YouTube impressions"] = {"state": "waiting", "reason": "Ordered from YouTube; the first report comes one or two days later", "at": utc_now_iso()}
    for k in ("impressions", "ctr"): why["youtube"][k] = state["YouTube impressions"].get("reason") or WAITING
    fb = step("Facebook", lambda: facebook_videos([r for r in rows if r["platform"] == "facebook"])); got["facebook"] = fb[0] if fb else {}; why["facebook"]["*"] = fb[1] if fb else state["Facebook"]["reason"]
    if fb and fb[1]: state["Facebook"] = {"state": "partly", "reason": f"Likes and comments arrive. Views do not: {fb[1]}", "at": utc_now_iso()}
    try: fans = facebook_followers()
    except Exception as exc: fans = None; print(f"[growth] Facebook followers not read: {type(exc).__name__}")
    page, days = from_main("docs/facebook.json"), from_main("data/stats/history.json").get("days") or {}; last = lambda p: next(((days[d][p], d) for d in sorted(days, reverse=True) if (days[d].get(p) or {}).get("available")), (None, ""))
    ig, when = last("instagram")
    if ig:
        for r in rows:
            if r["platform"] == "instagram" and (hit := next((v for v in (ig.get("videos") or {}).values() if str(v.get("title", "")).startswith(r["title"][:40])), None)): got["instagram"][r["video_id"]] = {k: hit[k] for k in ("views", "reach", "likes", "comments", "shares") if hit.get(k) is not None}
        state["Instagram"] = {"state": "ok", "at": when}; why["instagram"]["*"] = "Instagram did not give it"; why["instagram"].pop("*") if got["instagram"] else None
    else: why["instagram"]["*"] = "Instagram gives its numbers only after the account is connected once on the Instagram page of the studio"; state["Instagram"] = {"state": "unavailable", "reason": why["instagram"]["*"], "at": utc_now_iso()}
    why["tiktok"]["*"] = "Not on TikTok's public pages"; state["TikTok"] = {"state": "ok" if tiktok.get("checked_at") else "unavailable", "at": tiktok.get("checked_at", "")}
    fill(rows, got, why); counted = channel.get("days") or []; followers = {"tiktok": tiktok.get("followers"), "facebook": page.get("followers") if fans is None else fans, "youtube": (last("youtube")[0] or {}).get("followers"), "instagram": (ig or {}).get("followers")}
    history = load(data / HISTORY, {})
    for v, x in (tiktok.get("videos") or {}).items():      # TikTok's counts at the same age are already being kept
        if row := next((r for r in rows if r["platform"] == "tiktok" and r["video_id"] == v), None):
            for h, n in (x.get("by_age") or {}).items():
                if int(h) in AGES: history.setdefault("videos", {}).setdefault(row["key"], {}).setdefault(h, {"views": n})
    history = remember(history, rows, followers, now); out = study(rows, history, channel, why, {v: x.get("region", "") for v, x in (tiktok.get("videos") or {}).items()}, state, now); out["followers"] = followers
    audience = step("YouTube audience", lambda: youtube_audience(now)); out["audience"] = audience or {}; return out, history, reach
