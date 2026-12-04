"""Viral research: what is getting views right now, so the studio makes more of it.

Two sources, both free:
  1. Our own channel (docs/stats.json from bot/stats.py): which topics and which formats
     (song / learning / story, main / short) get the most views per day on Bubu Toons.
  2. The market: the most-viewed Hindi/Urdu kids videos of the last 30 days on YouTube
     (search.list with the owner's YouTube login, ~800 of the 10,000 free daily quota units).

Every title is matched to one of our topics and tagged song / short. The result
(docs/research.json, also shown on the dashboard calendar page) is a ranking of topics
and formats that daily.py uses to replace calendar slots with what is hot.

python -m bot.viral       (run on its own, prints the ranking)
"""
import datetime as dt
import json
import math
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "research.json")

# what Pakistani and Indian parents type for small kids, in Roman Urdu/Hindi, Hindi and English
QUERIES = ["urdu cartoon for kids", "hindi cartoon for kids", "bachon ki kahani", "hindi rhymes for kids",
           "urdu poems for kids", "bachon ke gaane", "kids songs hindi", "baby learning video hindi"]

SONG_WORDS = ["song", "rhyme", "poem", "nazm", "gaana", "gana", "geet", "balgeet", "lori", "lullaby", "music",
              "गाना", "गीत", "कविता", "बालगीत", "राइम", "لوری", "نظم", "گانا", "گیت"]

# extra words (Roman/Hindi/Urdu) that point to one of our topics, on top of each topic's English keywords
EXTRA = {
    "phonics": ["abc", "a for apple", "alphabet", "phonics", "अक्षर", "حروف"],
    "colors": ["color", "colour", "rang", "रंग", "رنگ"],
    "numbers": ["counting", "number", "ginti", "1 to 10", "गिनती", "گنتی"],
    "shapes": ["shape", "circle", "triangle", "आकार", "شکل"],
    "animals": ["animal", "janwar", "जानवर", "جانور", "cow", "lion", "shark", "billi", "बिल्ली", "بلی", "kutta", "chidiya", "चिड़िया"],
    "vehicles": ["vehicle", "gaadi", "gadi", "गाड़ी", "گاڑی", "car", "truck", "train", "plane"],
    "fruits": ["fruit", "phal", "फल", "پھل", "vegetable", "sabzi", "सब्ज़ी"],
    "habits": ["good habits", "good manners", "achhi aadat", "अच्छी आदत", "اچھی عادت", "hand wash"],
    "bus": ["wheels on the bus", "bus song", "school bus", "bus wala", "बस का गाना", "बस गाना", "بس کا گانا"],
    # the kinds of rhymes that go viral -> our own song of that kind (bot/songs.py SPECIAL_SONGS)
    "machli": ["machli", "machhli", "मछली", "مچھلی", "fish", "jal ki rani"],
    "haathi": ["haathi", "hathi", "हाथी", "ہاتھی", "elephant"],
    "sach": ["johny johny", "johnny johnny", "yes papa", "जॉनी", "sach bolo", "सच बोलो"],
    "zebra": ["lakdi ki kathi", "kathi pe ghoda", "ghoda", "घोड़ा", "گھوڑا", "horse", "zebra", "sawari", "सवारी"],
    "gajar": ["aloo kachaloo", "aalu kachalu", "आलू", "آلو", "potato", "gajar", "गाजर", "tamatar", "टमाटर"],
    "battakh": ["five little", "paanch chhote", "पाँच छोटे", "monkeys jumping", "bandar", "बंदर", "monkey", "ducks", "battakh", "बत्तख", "بطخ"],
    "moon": ["chanda mama", "चंदा मामा", "چندا ماموں", "moon"],
    "bedtime": ["lori", "लोरी", "لوری", "bedtime", "sleep"],
    "train": ["rail gaadi", "chuk chuk", "छुक", "ریل"],
    "birthday": ["birthday", "janamdin", "जन्मदिन", "سالگرہ"],
    "rain": ["baarish", "barish", "बारिश", "بارش"],
    "brushing": ["brush", "teeth", "दाँत", "دانت"],
    "bath": ["bath", "nahana", "नहाना", "نہانا"],
    "farm": ["farm", "old macdonald", "khet", "खेत"],
    "zoo": ["zoo", "chidiya ghar", "चिड़ियाघर", "چڑیا گھر"],
    "sharing": ["sharing", "share", "baant", "बाँट"],
    "tidy": ["clean up", "safai", "सफ़ाई", "صفائی"],
}


def _keywords():
    from .writer import LEARN, TOPICS
    kw = {}
    for k, v in list(TOPICS.items()) + list(LEARN.items()):
        kw[k] = [w.lower() for w in v.get("keywords", [])]
    for k, words in EXTRA.items():
        kw.setdefault(k, [])
        kw[k] += [w.lower() for w in words]
    return kw


def _hit(word, text):
    """Whole-word match for Latin words ("car" must not match "cartoon"), plain match for Hindi/Urdu."""
    if word.isascii():
        return re.search(r"(?<![a-z])" + re.escape(word) + r"(?:s|es)?(?![a-z])", text) is not None
    return word in text


def topic_of(title, kw=None):
    """Best-matching topic key for a video title (or None). Longer keyword matches win."""
    t = " " + title.lower() + " "
    best, best_len = None, 0
    for k, words in (kw or _keywords()).items():
        for w in words:
            if len(w) >= 3 and len(w) > best_len and _hit(w, t):
                best, best_len = k, len(w)
    return best


def is_song(title):
    t = title.lower()
    return any(w in t for w in SONG_WORDS)


def _seconds(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return sum(int(x or 0) * f for x, f in zip(m.groups(), (3600, 60, 1))) if m else 0


def market(yt=None, days=30, per_query=25):
    """Most-viewed recent Hindi/Urdu kids videos -> list of dicts (title, views, views_per_day, short, song, topic)."""
    if yt is None:
        from .publish import _yt
        yt = _yt()
    after = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    for q in QUERIES:
        try:
            r = yt.search().list(part="id", q=q, type="video", order="viewCount", publishedAfter=after,
                                 maxResults=per_query, safeSearch="strict", regionCode="PK").execute()
            ids += [it["id"]["videoId"] for it in r.get("items", []) if it.get("id", {}).get("videoId")]
        except Exception as e:  # research must never stop the pipeline
            print("viral: query failed:", q, e)
    ids = list(dict.fromkeys(ids))
    kw = _keywords()
    now = dt.datetime.now(dt.timezone.utc)
    rows = []
    for i in range(0, len(ids), 50):
        try:
            r = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).execute()
        except Exception as e:
            print("viral: videos.list failed:", e)
            continue
        for v in r.get("items", []):
            sn, st = v["snippet"], v.get("statistics", {})
            title = sn.get("title", "")
            try:
                pub = dt.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
            except Exception:
                pub = now
            age = max((now - pub).total_seconds() / 86400, 1.0)
            views = int(st.get("viewCount", 0))
            secs = _seconds(v.get("contentDetails", {}).get("duration"))
            rows.append({"id": v["id"], "title": title, "channel": sn.get("channelTitle", ""), "views": views,
                         "views_per_day": round(views / age), "seconds": secs,
                         "short": secs <= 180 and ("#short" in title.lower() or secs <= 60),
                         "song": is_song(title), "topic": topic_of(title, kw)})
    return sorted(rows, key=lambda x: -x["views_per_day"])


def _heat(rows):
    """Topic heat from market rows: sum of log(views/day) so one mega-hit can't decide everything.
    A hit for one of our special songs also warms the topic it belongs to (half), e.g. machli -> animals."""
    from .songs import SPECIAL_SONGS
    heat = {}
    for r in rows:
        if r["topic"]:
            w = math.log10(1 + r["views_per_day"])
            heat[r["topic"]] = heat.get(r["topic"], 0.0) + w
            like = SPECIAL_SONGS.get(r["topic"], {}).get("like")
            if like:
                heat[like] = heat.get(like, 0.0) + w / 2
    top = max(heat.values()) if heat else 1.0
    return {k: round(v / top, 3) for k, v in sorted(heat.items(), key=lambda kv: -kv[1])}


def _share(rows, key):
    tot = sum(r["views_per_day"] for r in rows) or 1
    return round(sum(r["views_per_day"] for r in rows if r[key]) / tot, 3)


def own(stats=None):
    """Our channel's judged topics and formats from docs/stats.json (bot/stats.py)."""
    from . import stats as perf
    s = stats or perf.load()
    cats = {k: c["score"] for k, c in s.get("categories", {}).items() if c.get("score") is not None}
    forms = {k: c["score"] for k, c in s.get("formats", {}).items() if c.get("score") is not None}
    return cats, forms


def rank(market_heat, own_scores):
    """Combined topic ranking. Our own channel counts double once it has numbers (it is our audience)."""
    keys = set(market_heat) | set(own_scores)
    top_own = max(own_scores.values()) if own_scores else 0
    out = {}
    for k in keys:
        o = (own_scores.get(k, 0) / top_own) if top_own else 0
        out[k] = round(market_heat.get(k, 0) + 2 * o, 3)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def run(stats=None, yt=None, save=True):
    """Do the research and write docs/research.json. Never raises: returns {} when nothing could be read."""
    try:
        rows = market(yt)
    except Exception as e:
        print("viral: market research skipped:", e)
        rows = []
    try:  # new story topics from what is trending (bot/trend_engine.py), before the topics are ranked
        from . import trend_engine
        trend_engine.update(rows)
        rows = [dict(r, topic=topic_of(r["title"])) for r in rows]  # titles may now match a new topic
    except Exception as e:
        print("viral: trend engine skipped:", e)
    own_topics, own_formats = own(stats)
    heat = _heat(rows)
    report = {
        "updated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
        "scanned": len(rows),
        "song_share": _share(rows, "song") if rows else None,     # share of market views that are songs
        "short_share": _share(rows, "short") if rows else None,
        "market_heat": heat,
        "own_topics": own_topics,
        "own_formats": own_formats,
        "ranking": rank(heat, own_topics),
        "names": {},
        "top_videos": [{k: r[k] for k in ("title", "channel", "views", "views_per_day", "song", "short", "topic")}
                       for r in rows[:15]],
    }
    from . import song
    report["names"] = {k: song.names(k)[2] for k in report["ranking"]}
    if save and (rows or own_topics):
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(report, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("viral:", json.dumps({k: report[k] for k in ("scanned", "song_share", "short_share")}),
          "ranking:", list(report["ranking"].items())[:6])
    return report


def load():
    return json.load(open(OUT)) if os.path.exists(OUT) else {}


def songs_hot(report, own_formats=None):
    """True when songs should get the extra slot: the market's views are mostly songs, or on our own
    channel song videos beat the others."""
    f = own_formats if own_formats is not None else report.get("own_formats", {})
    if "song" in f and any(k in f for k in ("story", "learning")):
        other = max(f.get("story", 0), f.get("learning", 0))
        return f["song"] >= other * 0.8
    return (report.get("song_share") or 0) >= 0.35


def songs_cold(report):
    """True only when our own channel has judged songs AND they clearly lose to the other formats."""
    f = report.get("own_formats", {})
    if "song" in f and any(k in f for k in ("story", "learning")):
        return f["song"] < 0.5 * max(f.get("story", 0), f.get("learning", 0))
    return False


def hot_topics(report, allowed, exclude=(), n=3):
    """The hottest topics among `allowed`, not in `exclude`."""
    return [k for k in report.get("ranking", {}) if k in allowed and k not in exclude][:n]




def _merge_auto_topics():  # Hindi/Urdu words that point to a trend engine topic
    import sys
    from . import autodata
    from .trend_engine import merge_one
    for _k, _A in autodata.topics().items():
        try:
            merge_one(_k, _A, viral=sys.modules[__name__])
        except Exception as e:
            print("auto topic skipped:", _k, e)


_merge_auto_topics()


if __name__ == "__main__":
    run()
