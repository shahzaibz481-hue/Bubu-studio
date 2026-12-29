"""What other Hindi and Urdu documentary channels posted this month that people really watched.
Read with YouTube's own free search, once a week. Only facts about their videos are kept (title, views, length, hour): nothing of theirs is copied.
`strength` compares a video with the usual video of its own channel, so a small channel's hit counts and a big channel's routine does not."""
from __future__ import annotations

import json
import re
import statistics
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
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


# Our own part of the world, in the letters the titles are written in.
HOME = re.compile(r"\b(india\w*|pakistan\w*|bharat|hindustan|south asia\w*|mughal|mogul|punjab|sindh|lahore|karachi|peshawar|delhi|kashmir|indus|harappa\w*|mohenjo\S*|taxila|kohinoor|koh-i-noor|partition|british raj|rupee|abdali|akbar|babur|sikh|tipu|bengal|mumbai|gandhi|howrah|maurya\w*|gandhara)\b"
                  r"|भारत|हिंदुस्तान|पाकिस्तान|मुग़?ल|अकबर|बाबर|दिल्ली|पंजाब|लाहौर|कश्मीर|हड़प्पा|मोहनजोदड़ो|रुपय|मुंबई|काला पानी|प्रयागराज|निहंग|गांधी|किला|हावड़ा|पटना|ہندوستان|پاکستان|مغل|لاہور|پنجاب", re.I)


def home_pull(data: Path) -> float:
    """How much better films about our own part of the world do for channels like ours: 1.0 (no difference) to 1.4. Counted from what small channels
    posted, half from the share of hits and half from a neutral start, so that a thin week changes little."""
    p = data / FILE; seen = [v for v in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).get("videos", []) if v.get("strength") and not v.get("language", "").startswith("en")]
    rate = lambda group: (sum(v["strength"] >= 3 and v["views"] >= 10000 for v in group) + 5) / (len(group) + 10); near = [v for v in seen if HOME.search(v["title"])]; far = [v for v in seen if not HOME.search(v["title"])]
    return round(max(1.0, min(1.4, rate(near) / rate(far))), 2) if len(near) >= 8 and len(far) >= 8 else 1.0


# Kinds of stories, as they show in the titles of channels like ours and in the names of our own topics.
STORIES = {
    "survival": re.compile(r"surviv|rescue|trapped|stranded|castaway|air disaster|\bflight \d|plane crash|shipwreck|expedition|ज़िंदा|जिंदा|फँस|फंस|अकेल|बच(े|ा|ी|कर)\b|zinda|akel", re.I),
    "unsolved": re.compile(r"myster|unsolved|unexplained|disappear|vanish|missing|रहस्य|राज़|राज\b|ग़ायब|गायब|rahas|\braaz", re.I),
    "war": re.compile(r"\bwar\b|battle|siege|military|army|युद्ध|जंग\b|\bjung\b", re.I),
    "business": re.compile(r"compan(y|ies)|business|billionaire|bankrupt|कंपनी|बिज़नेस|crore|\btata\b", re.I)}


def story_pull(data: Path) -> dict[str, float]:
    """How much better or worse each kind of story does for channels like ours: .8 to 1.25. Read again every week, so the choice of topics follows what people watch now."""
    p = data / FILE; seen = [v for v in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).get("videos", []) if v.get("strength")]
    rate = lambda group: (sum(v["strength"] >= 3 and v["views"] >= 10000 for v in group) + 5) / (len(group) + 10); out = {}
    for kind, words in STORIES.items():
        of, rest = [v for v in seen if words.search(v["title"])], [v for v in seen if not words.search(v["title"])]
        if len(of) >= 8 and len(rest) >= 8: out[kind] = round(max(.8, min(1.25, rate(of) / rate(rest))), 2)
    return out


def due(old: dict[str, Any], now: datetime) -> bool:
    return not old.get("checked_at") or now - datetime.fromisoformat(old["checked_at"]) >= timedelta(days=EVERY_DAYS)


def read(yt: Any, now: datetime) -> dict[str, Any]:
    videos = find(yt, now); return {"checked_at": now.isoformat(), "summary": summary(videos), "videos": videos[:150] + [v for v in videos[150:] if (v["strength"] or 0) >= 3][:100]}
