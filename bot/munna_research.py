"""Daily research for the Mishi & Bobo stories (owner, 13 Dec 2026: "research wala process sahi nahi chal raha").

Free, every morning in the plan job:
  1. Our own channel: how many views a day each kind of main story got (docs/channel_audit.json + the YouTube
     links in docs/batches.json), judged only once a video is 2+ days old.
  2. The market: the Hindi / Urdu kids-cartoon videos of the last 7 days with the most views (YouTube Data API,
     free key YT_API_KEY): which animals and things are in their titles.
The two make a score for every story kind (pattern), animal and thing. plan_day() then picks the day's main story
from the ones not told recently, weighted by that score (never the same pick every day: it is a weighted draw), and
the scores, top market titles and trending words go to data/munna_research.json and the dashboard (docs/research.json).
"""
import datetime as dt
import json
import os
import random
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "munna_research.json")
DASH = os.path.join(ROOT, "docs", "research.json")

# words in a video title -> our animal / thing / story kind
ANIMAL_WORDS = {"dog": ["dog", "puppy", "kutta", "pilla", "कुत्ता", "पिल्ला", "کتا"], "cat": ["cat", "kitten", "billi", "बिल्ली", "بلی"],
                "cow": ["cow", "gaay", "gaye", "गाय", "گائے"], "goat": ["goat", "bakri", "बकरी", "بکری"],
                "pig": ["pig", "suar", "सूअर"], "elephant": ["elephant", "hathi", "haathi", "हाथी", "ہاتھی"],
                "panda": ["panda", "पांडा"], "bear": ["bear", "bhalu", "bhaalu", "भालू", "بھالو"]}
THING_WORDS = {"balloon": ["balloon", "gubbara", "gubbare", "गुब्बारा", "غبارہ"], "kite": ["kite", "patang", "पतंग", "پتنگ"],
               "ball": ["ball", "गेंद"], "cake": ["cake", "केक", "کیک"], "star": ["star", "tara", "तारा", "ستارہ"],
               "flower": ["flower", "phool", "फूल", "پھول"], "train": ["train", "rail", "ट्रेन", "ٹرین"], "car": [" car ", "gaadi", "गाड़ी", "گاڑی"],
               "boat": ["boat", "naav", "kashti", "नाव", "کشتی"], "plane": ["plane", "aeroplane", "hawai jahaz", "जहाज़"],
               "bubble": ["bubble", "bulbula"], "crown": ["crown", "taj", "ताज"], "ice_cream": ["ice cream", "icecream", "आइसक्रीम"],
               "apple": ["apple", "seb", "सेब"], "banana": ["banana", "kela", "केला"], "watermelon": ["watermelon", "tarbooz", "तरबूज"]}
PATTERN_WORDS = {"lost_animal": sum(ANIMAL_WORDS.values(), []) + ["lost", "khoya", "khoyi", "bhoola", "खोया"],
                 "treasure": ["treasure", "khazana", "khazane", "खजाना", "خزانہ", "map", "naqsha"],
                 "wishes": ["wish", "khwahish", "jadui", "jadu", "magic", "magical", "जादू", "جادو", "pari", "परी"],
                 "race": ["race", "daud", "दौड़", "دوڑ", "competition", "muqabla"]}
QUERIES = ["hindi cartoon kahani", "urdu cartoon kahani", "bachon ki kahani cartoon", "moral stories for kids hindi cartoon"]


def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def _count(text, words):
    t = " " + text.lower() + " "
    return sum(1 for w in words if w.lower() in t)


def own_scores(now=None):
    """Views a day per story kind / animal / thing, from our own published main videos (2+ days old)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    aud = {v["id"]: v for v in _load(os.path.join(ROOT, "docs", "channel_audit.json"), {}).get("videos", [])}
    rows = {"pattern": {}, "animal": {}, "thing": {}}
    for b in _load(os.path.join(ROOT, "docs", "batches.json"), {}).get("batches", []):
        topic = (b.get("topic_keys") or {}).get("main", "")
        m = re.search(r"v=([\w-]{11})|youtu\.be/([\w-]{11})", (b.get("links") or {}).get("main", ""))
        if not topic.startswith("munna-") or not m:
            continue
        v = aud.get(m.group(1) or m.group(2))
        if not v or not v.get("published"):
            continue
        days = (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400
        if days < 2:
            continue
        vpd = (v.get("views") or 0) / days
        parts = topic.split("-")[1:-1]  # munna-lost_animal-ball-cat-590 -> lost_animal, ball, cat
        if not parts:
            continue
        for kind, key in (("pattern", parts[0]), ("thing", parts[1] if len(parts) > 1 else ""), ("animal", parts[2] if len(parts) > 2 else "")):
            if key:
                rows[kind].setdefault(key, []).append(vpd)
    return {k: {x: sum(v) / len(v) for x, v in d.items()} for k, d in rows.items()}


def market(days=7):
    """The last week's most-viewed Hindi / Urdu kids-cartoon videos (YouTube Data API: ~410 of the free 10,000 units)."""
    key = os.environ.get("YT_API_KEY")
    if not key:
        return []
    import requests
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    for q in QUERIES:
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=30, params={
                "part": "snippet", "q": q, "type": "video", "order": "viewCount", "publishedAfter": after,
                "maxResults": 25, "relevanceLanguage": "hi", "regionCode": "PK", "safeSearch": "strict", "key": key}).json()
            ids += [it["id"]["videoId"] for it in r.get("items", []) if it.get("id", {}).get("videoId")]
        except Exception as e:
            print("research search failed:", q, e)
    ids = list(dict.fromkeys(ids))
    vids = []
    for i in range(0, len(ids), 50):
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=30, params={
                "part": "snippet,statistics", "id": ",".join(ids[i:i + 50]), "key": key}).json()
            for it in r.get("items", []):
                vids.append({"id": it["id"], "title": it["snippet"]["title"], "channel": it["snippet"]["channelTitle"],
                             "views": int(it.get("statistics", {}).get("viewCount", 0)), "published": it["snippet"]["publishedAt"]})
        except Exception as e:
            print("research videos failed:", e)
    return sorted(vids, key=lambda v: -v["views"])


def market_scores(vids):
    """Share of the week's views whose titles mention each animal / thing / story kind (0..1)."""
    total = sum(v["views"] for v in vids) or 1
    out = {"pattern": {}, "animal": {}, "thing": {}}
    for kind, table in (("pattern", PATTERN_WORDS), ("animal", ANIMAL_WORDS), ("thing", THING_WORDS)):
        for k, words in table.items():
            out[kind][k] = round(sum(v["views"] for v in vids if _count(v["title"], words)) / total, 4)
    return out


def refresh(save_dash=True):
    """Run the research (once a day is enough: a fresh file from today is reused)."""
    old = _load(OUT, {})
    today = str(dt.date.today())
    if old.get("date") == today and old.get("market_n"):
        return old
    try:
        vids = market()
    except Exception as e:  # Phase 21: no internet / no key / API down: the research goes on from the saved data
        print("research: market not reachable, using the saved research:", str(e)[:160])
        vids = []
    try:
        own = own_scores()
    except Exception as e:
        print("research: own scores from the saved file:", str(e)[:160])
        own = old.get("own", {})
    # Phase 21: when nothing new could be fetched the old market data is kept, and labelled with its real date
    mdate = today if vids else (old.get("market_date") or old.get("date"))
    res = {"date": today, "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
           "own": own, "market": market_scores(vids) if vids else old.get("market", {}),
           "market_n": len(vids) or old.get("market_n", 0), "top": (vids[:12] if vids else old.get("top", [])),
           "market_date": mdate, "market_stale": not vids,
           "source": "live (YouTube Data API)" if vids else (f"CACHED from {mdate}" if mdate else "none: evergreen story weights only")}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False)
    if save_dash:
        d = _load(DASH, {})
        d.update({"munna": {"updated": res["updated"], "own": res["own"], "market": res["market"], "top": res["top"][:8],
                            "market_date": res["market_date"], "stale": res["market_stale"], "source": res["source"]}})
        json.dump(d, open(DASH, "w"), indent=1, ensure_ascii=False)
    print(f"research: {res['market_n']} market videos, own patterns {res['own'].get('pattern')}")
    return res


def weight(key, res):
    """How much today's research likes a main story key ('gen:lost_animal:ball:cat', 'gen:race:kite', 'treasure')."""
    if not res:
        return 1.0
    parts = key.split(":")
    if parts[0] == "gen":
        pat, thing, animal = parts[1], parts[2] if len(parts) > 2 else "", parts[3] if len(parts) > 3 else ""
    else:
        pat, thing, animal = {"puppy": ("lost_animal", "", "dog")}.get(key, (key, "", ""))
    mk, own = res.get("market", {}), res.get("own", {})
    w = 1.0
    w += 4 * mk.get("pattern", {}).get(pat, 0) + 3 * mk.get("animal", {}).get(animal, 0) + 2 * mk.get("thing", {}).get(thing, 0)
    allp = own.get("pattern", {})
    if allp:  # our own channel: a kind that gets more views a day than our average counts double
        avg = sum(allp.values()) / len(allp) or 1
        w *= 0.6 + 0.8 * min(2.0, allp.get(pat, avg) / avg)
    if animal:  # owner's own data (Dec 2026): animal stories were our best videos
        w *= 1.3
    return round(w, 3)


def pick_main(candidates, seed, res):
    """A weighted draw among the main stories not told recently (variety stays; the research tilts the odds)."""
    if not candidates:
        return None
    r = random.Random(seed * 7 + 3)
    ws = [weight(k, res) for k in candidates]
    return r.choices(candidates, weights=ws, k=1)[0]
