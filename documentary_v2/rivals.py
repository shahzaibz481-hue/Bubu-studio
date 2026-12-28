"""What other Hindi and Urdu documentary channels posted this month that people really watched.
Read with YouTube's own free search, once a week. Only facts about their videos are kept (title, views, length, hour): nothing of theirs is copied.
`strength` compares a video with the usual video of its own channel, so a small channel's hit counts and a big channel's routine does not."""
from __future__ import annotations

import re
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

FILE, PKT, EVERY_DAYS = "rivals.json", timezone(timedelta(hours=5)), 7
QUERIES = {"history": ("history documentary in hindi", "tareekh documentary urdu"), "mystery": ("unsolved mystery hindi documentary", "raaz mystery urdu"), "science": ("space science facts hindi documentary",),
           "real-stories": ("survival true story hindi", "real story documentary urdu"), "business": ("company failure case study hindi",), "hidden-world": ("duniya ki ajeeb jagah hindi", "hidden places documentary urdu")}
# Songs, serials, news and cartoons turn up in every search; they are not our niche.
OTHER = re.compile(r"\b(song|lyrics|full movie|web series|episode|ep\.? ?\d|drama|trailer|cartoon|kids|news|live|bhajan|naat|gameplay|minecraft|podcast|vlog)\b", re.I)


def seconds(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or ""); return sum(int(x or 0) * k for x, k in zip(m.groups(), (86400, 3600, 60, 1))) if m else 0


def find(yt: Any, now: datetime) -> list[dict[str, Any]]:
    since, ids = (now - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ"), {}
    for kind, queries in QUERIES.items():
        for q in queries:
            for length in ("short", "medium", "long"):
                got = yt.search().list(part="id", q=q, type="video", order="viewCount", publishedAfter=since, relevanceLanguage="ur" if "urdu" in q else "hi", regionCode="PK" if "urdu" in q else "IN", videoDuration=length, maxResults=25).execute()
                for i in got.get("items", []): ids.setdefault(i["id"]["videoId"], kind)
    videos, channels = [], {}
    keys = list(ids)
    for k in range(0, len(keys), 50): videos += yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(keys[k:k + 50])).execute().get("items", [])
    owners = sorted({v["snippet"]["channelId"] for v in videos})
    for k in range(0, len(owners), 50):
        for c in yt.channels().list(part="statistics", id=",".join(owners[k:k + 50])).execute().get("items", []): channels[c["id"]] = c["statistics"]
    out = []
    for v in videos:
        s, st, c = v["snippet"], v.get("statistics", {}), channels.get(v["snippet"]["channelId"], {})
        if "viewCount" not in st or OTHER.search(s["title"]) or s.get("categoryId") in ("10", "20", "25"): continue
        usual = int(c.get("viewCount", 0)) / max(1, int(c.get("videoCount", 1))); views = int(st["viewCount"]); t = datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00"))
        out.append({"id": v["id"], "kind": ids[v["id"]], "title": s["title"], "channel": s["channelTitle"], "subscribers": int(c["subscriberCount"]) if "subscriberCount" in c else None, "views": views,
                    "likes": int(st["likeCount"]) if "likeCount" in st else None, "usual_views": round(usual), "strength": round(views / usual, 1) if usual >= 1 else None, "seconds": seconds(v["contentDetails"]["duration"]),
                    "language": s.get("defaultAudioLanguage", ""), "posted": t.astimezone(PKT).strftime("%a %H:%M"), "published_at": s["publishedAt"]})
    return sorted(out, key=lambda x: -x["views"])


def summary(videos: list[dict[str, Any]]) -> dict[str, Any]:
    """Shorts and films apart: a middle length, the busiest posting hours and how the titles are written."""
    out = {}
    for name, group in (("short", [v for v in videos if v["seconds"] <= 180]), ("film", [v for v in videos if v["seconds"] > 180])):
        best = sorted((v for v in group if v["strength"]), key=lambda v: -v["strength"])[:40]
        if not best: continue
        titles = [v["title"] for v in best]; share = lambda f: round(100 * sum(bool(f(t)) for t in titles) / len(titles))
        out[name] = {"count": len(group), "read": len(best), "median_seconds": int(statistics.median(v["seconds"] for v in best)), "median_views": int(statistics.median(v["views"] for v in best)), "hours": Counter(v["posted"][-5:-3] for v in best).most_common(6),
                     "kinds": Counter(v["kind"] for v in best).most_common(), "title_letters": int(statistics.median(len(t) for t in titles)), "hindi_letters": share(lambda t: re.search(r"[\u0900-\u097f]", t)), "urdu_letters": share(lambda t: re.search(r"[\u0600-\u06ff]", t)),
                     "question": share(lambda t: "?" in t), "number": share(lambda t: re.search(r"\d", t)), "capitals": share(lambda t: re.search(r"\b[A-Z]{4,}\b", t))}
    return out


def due(old: dict[str, Any], now: datetime) -> bool:
    return not old.get("checked_at") or now - datetime.fromisoformat(old["checked_at"]) >= timedelta(days=EVERY_DAYS)


def read(yt: Any, now: datetime) -> dict[str, Any]:
    videos = find(yt, now); return {"checked_at": now.isoformat(), "summary": summary(videos), "videos": videos[:150] + [v for v in videos[150:] if (v["strength"] or 0) >= 3][:100]}
