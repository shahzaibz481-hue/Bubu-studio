"""Performance tracker: reads views and likes of every posted video and scores each category.

Test phase: every category gets posted at least once. After that the Researcher favours the
categories whose videos get the most views per day (plus likes), and still tries others sometimes."""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BATCHES = os.path.join(ROOT, "docs", "batches.json")
STATS = os.path.join(ROOT, "docs", "stats.json")
MIN_AGE_DAYS = 2  # judge a video only after it has had 2 days to collect views


def _video_id(url):
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def _name_to_key():
    from .writer import LEARN, TOPICS
    out = {}
    for k, v in list(TOPICS.items()) + list(LEARN.items()):
        out[v["en"]] = k
    return out


def posted_videos():
    """[(video_id, topic_key, kind, batch_date, format)] for every published video on the dashboard.
    format is song / learning / story (older batches have no formats: guessed from the topic)."""
    from .writer import LEARN
    if not os.path.exists(BATCHES):
        return []
    d = json.load(open(BATCHES))
    names = _name_to_key()
    rows = []
    for b in d.get("batches", []):
        links = b.get("links") or {}
        keys = b.get("topic_keys") or {k: names.get(v) for k, v in (b.get("topics") or {}).items()}
        forms = b.get("formats") or {}
        for item_key, url in links.items():
            vid = _video_id(url)
            topic = keys.get(item_key)
            if vid and topic:
                fmt = forms.get(item_key) or ("learning" if topic in LEARN else "story")
                rows.append((vid, topic, "main" if item_key == "main" else "short", b.get("date"), fmt))
    return rows


def fetch_stats(ids):
    """views/likes/comments/publishedAt per video id via the owner's YouTube login (read-only use)."""
    from .publish import _yt
    yt = _yt()
    out = {}
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="statistics,snippet,status", id=",".join(ids[i:i + 50])).execute()
        for it in r.get("items", []):
            st = it.get("statistics", {})
            out[it["id"]] = {"views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                             "comments": int(st.get("commentCount", 0)),
                             "published": it["status"].get("publishAt") or it["snippet"].get("publishedAt"),
                             "privacy": it["status"].get("privacyStatus")}
    return out


def _blank():
    return {"videos": 0, "judged": 0, "views": 0, "likes": 0, "vpd_sum": 0.0, "eng_sum": 0.0}


def _score(c):
    c["avg_views_per_day"] = round(c["vpd_sum"] / c["judged"], 1) if c["judged"] else None
    c["engagement"] = round(c["eng_sum"] / c["judged"], 3) if c["judged"] else None
    # score: views per day, boosted a little by engagement
    c["score"] = round(c["avg_views_per_day"] * (1 + 5 * c["engagement"]), 2) if c["judged"] else None


def update():
    rows = posted_videos()
    if not rows:
        print("stats: no posted videos yet")
        return load()
    try:
        s = fetch_stats(sorted({r[0] for r in rows}))
    except Exception as e:
        print("stats: could not read YouTube stats:", e)
        return load()
    now = dt.datetime.now(dt.timezone.utc)
    videos, cats, forms = [], {}, {}
    for vid, topic, kind, date, fmt in rows:
        v = s.get(vid)
        if not v:
            continue
        try:
            pub = dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))
        except Exception:
            pub = now
        age = max((now - pub).total_seconds() / 86400, 0.01)
        live = v["privacy"] == "public" and pub <= now
        vpd = v["views"] / max(age, 1.0) if live else 0.0
        eng = (v["likes"] + 3 * v["comments"]) / max(v["views"], 1)
        videos.append({"id": vid, "topic": topic, "kind": kind, "format": fmt, "views": v["views"], "likes": v["likes"],
                       "age_days": round(age, 1), "views_per_day": round(vpd, 1), "live": live})
        for c in (cats.setdefault(topic, _blank()), forms.setdefault(fmt, _blank()), forms.setdefault(kind, _blank())):
            c["videos"] += 1
            c["views"] += v["views"]; c["likes"] += v["likes"]
            if live and age >= MIN_AGE_DAYS:
                c["judged"] += 1; c["vpd_sum"] += vpd; c["eng_sum"] += eng
    from .writer import LEARN, info
    for k, c in list(cats.items()) + list(forms.items()):
        _score(c)
    for k, c in cats.items():
        try:
            c["name"] = info(k)["en"]
        except KeyError:
            c["name"] = k
        c["format"] = "learning" if k in LEARN else "story"
    out = {"updated": now.isoformat(timespec="minutes"), "videos": videos, "categories": cats, "formats": forms}
    json.dump(out, open(STATS, "w"), indent=1)
    print("stats:", {k: c["score"] for k, c in cats.items()})
    return out


def load():
    return json.load(open(STATS)) if os.path.exists(STATS) else {"categories": {}, "formats": {}, "videos": []}


if __name__ == "__main__":
    update()
