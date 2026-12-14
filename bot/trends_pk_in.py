"""Pakistan + India trend research (Phase 22, owner 14 Dec 2026). Zero cost, no AI, no vidIQ, no logins, no scraping
of pages that forbid it. Every item keeps its source URL, the time it was fetched and whether it is LIVE (this run),
CACHED (an earlier run, labelled with its date) or unavailable.

Sources (all free and public):
  google_trends   Google Trends "Trending now" RSS for PK and IN (Google's own approximate search volume per topic)
  yt_suggest      YouTube search suggestions (the box that completes what people type) for format seed words, in
                  Pakistan (gl=PK, Urdu) and India (gl=IN, Hindi): what viewers are searching for now
  wikipedia       the most-read Hindi and Urdu Wikipedia pages yesterday (Wikimedia's public pageview API)
  youtube_api     only when the free YT_API_KEY secret exists: the week's most-viewed Hindi / Urdu shorts and cartoons
Not available to an automated free tool, reported as such (never guessed): TikTok Creative Center (no public data
feed; its web page needs a browser session), Instagram Reels trends (no public API), Facebook Reels trends (the Page
token has no insights permission), view counts of other creators' TikTok / Instagram videos.

    python -m bot.trends_pk_in            -> data/trends_pk_in.json + docs/trends.json (dashboard)

Output: topics (what people talk about), formats (what kind of video they look for: comedy, animal, suspense,
family drama ...), each with a score from the evidence: recency, how many sources and both countries agree, the
source's own volume figure, and relevance to what Bubu Studio can make (two kids, family, animals, everyday comedy).
"""
import datetime as dt
import json
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "trends_pk_in.json")
DASH = os.path.join(ROOT, "docs", "trends.json")
UA = {"User-Agent": "BubuStudio/1.0 (kids cartoon studio; trend research; contact via GitHub shahzaibz481-hue)"}

# what viewers type, per format (Roman Urdu / Hindi / English seeds as people actually search)
FORMAT_SEEDS = {
    "desi_comedy": ["funny video", "comedy video", "desi comedy", "funny cartoon", "comedy cartoon"],
    "animal_comedy": ["funny snake", "funny cat", "funny dog", "funny animals", "sheru"],
    "family_drama": ["family drama", "saas bahu", "emotional story", "sad story"],
    "suspense": ["bhoot", "horror cartoon", "mystery story", "chor"],
    "kids_cartoon": ["urdu cartoon", "hindi cartoon", "cartoon kahani", "moral story"],
    "school_friends": ["school comedy", "dosti", "best friend", "teacher student"],
    "food": ["laddoo", "biryani", "golgappa", "mango"],
}
# words that tie a topic or a suggestion to a story Bubu Studio can tell well
RELEVANT = {"cartoon": 1.0, "kahani": 1.0, "story": 0.9, "funny": 0.9, "comedy": 0.9, "prank": 0.6, "cat": 0.8, "billi": 0.8,
            "dog": 0.8, "kutta": 0.8, "snake": 0.7, "saanp": 0.7, "sheru": 0.6, "bhoot": 0.7, "ghost": 0.7, "school": 0.8,
            "dosti": 0.9, "friend": 0.8, "family": 0.8, "ammi": 0.8, "dadi": 0.8, "mango": 0.6, "laddoo": 0.8, "eid": 0.7,
            "diwali": 0.7, "cricket": 0.5, "rain": 0.6, "barish": 0.6, "winter": 0.6, "sardi": 0.6, "wedding": 0.6, "shaadi": 0.6}
NOT_FOR_US = ("death", "died", "murder", "election", "vote", "war", "attack", "blast", "accident", "rape", "arrest", "killed",
              "share price", "stock", "match live", "score", "result", "lottery", "betting", "18+", "hot ", "sexy",
              "love story", "love", "romance", "romantic", "girlfriend", "boyfriend", "kiss", "pyar", "ishq", "shaadi night")


def _get(url, timeout=25):
    import requests
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    return r


def google_trends(geo):
    url = f"https://trends.google.com/trending/rss?geo={geo}"
    root = ET.fromstring(_get(url).content)
    ns = {"ht": "https://trends.google.com/trending/rss"}
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        traffic = it.findtext("ht:approx_traffic", namespaces=ns) or ""
        news = [n.findtext("ht:news_item_title", namespaces=ns) for n in it.findall("ht:news_item", ns)]
        out.append({"topic": title, "traffic": traffic, "volume": _volume(traffic), "pubdate": it.findtext("pubDate"),
                    "news": [x for x in news if x][:2], "source": url})
    return out


def _volume(s):
    m = re.match(r"([\d,.]+)\s*([KkMm]?)", s or "")
    if not m:
        return 0
    v = float(m.group(1).replace(",", ""))
    return int(v * {"k": 1e3, "m": 1e6}.get(m.group(2).lower(), 1))


def yt_suggest(q, gl, hl):
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "q": q, "gl": gl, "hl": hl})
    j = _get(url).json()
    return [s for s in j[1] if s.lower() != q.lower()], url


def wikipedia_top(lang):
    day = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y/%m/%d")
    url = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{lang}.wikipedia/all-access/{day}"
    arts = _get(url).json()["items"][0]["articles"]
    skip = ("मुख्य_पृष्ठ", "विशेष:", "صفحۂ_اول", "خاص:", "Special:", "Main_Page")
    return [{"page": a["article"].replace("_", " "), "views": a["views"], "source": url} for a in arts
            if not any(a["article"].startswith(s) for s in skip)][:25]


def relevance(text):
    t = text.lower()
    if any(b in t for b in NOT_FOR_US):
        return 0.0
    return max([w for k, w in RELEVANT.items() if k in t] or [0.15])


def research(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    stamp = now.isoformat(timespec="minutes")
    old = {}
    try:
        old = json.load(open(OUT))
    except Exception:
        pass
    res = {"fetched": stamp, "sources": {}, "unavailable": {
        "tiktok_creative_center": "no free public data feed for automated tools (its pages need a browser session); not scraped",
        "instagram_reels": "Instagram has no public trends API; not scraped",
        "facebook_reels": "the Page token has no insights permission (pages_read_engagement only); trends of other pages are not public",
        "creator_view_counts": "TikTok / Instagram view counts of other creators are not available through free official APIs"}}
    topics, formats = [], {}
    # 1. Google Trends
    for geo in ("PK", "IN"):
        try:
            items = google_trends(geo)
            res["sources"][f"google_trends_{geo}"] = {"status": "LIVE", "items": len(items), "url": items[0]["source"] if items else None}
            for it in items:
                topics.append(dict(it, geo=geo, kind="search_trend", fetched=stamp, status="LIVE"))
        except Exception as e:
            res["sources"][f"google_trends_{geo}"] = {"status": "UNAVAILABLE", "error": str(e)[:160]}
    # 2. YouTube suggestions per format, both countries
    for fmt, seeds in FORMAT_SEEDS.items():
        for gl, hl in (("PK", "ur"), ("IN", "hi")):
            for q in seeds:
                try:
                    sug, url = yt_suggest(q, gl, hl)
                except Exception as e:
                    res["sources"].setdefault("yt_suggest", {"status": "UNAVAILABLE", "error": str(e)[:160]})
                    continue
                res["sources"]["yt_suggest"] = {"status": "LIVE", "url": "https://suggestqueries.google.com/complete/search (client=firefox, ds=yt)"}
                f = formats.setdefault(fmt, {"format": fmt, "suggestions": {}, "countries": set(), "seeds": seeds})
                for i, sgt in enumerate(sug[:10]):
                    f["suggestions"].setdefault(sgt, {"rank_best": i + 1, "geo": set(), "source": url})
                    f["suggestions"][sgt]["geo"].add(gl)
                    f["suggestions"][sgt]["rank_best"] = min(f["suggestions"][sgt]["rank_best"], i + 1)
                if sug:
                    f["countries"].add(gl)
    # 3. Wikipedia
    for lang in ("hi", "ur"):
        try:
            w = wikipedia_top(lang)
            res["sources"][f"wikipedia_{lang}"] = {"status": "LIVE", "items": len(w), "url": w[0]["source"] if w else None}
            for a in w:
                topics.append({"topic": a["page"], "volume": a["views"], "geo": "IN" if lang == "hi" else "PK", "kind": "reading_trend",
                               "source": a["source"], "fetched": stamp, "status": "LIVE"})
        except Exception as e:
            res["sources"][f"wikipedia_{lang}"] = {"status": "UNAVAILABLE", "error": str(e)[:160]}
    # 4. YouTube Data API (only with the free key)
    if os.environ.get("YT_API_KEY"):
        try:
            from . import munna_research
            vids = munna_research.market()
            res["sources"]["youtube_api"] = {"status": "LIVE", "items": len(vids)}
            res["youtube_top"] = [{"title": v["title"], "views": v["views"], "channel": v["channel"], "published": v["published"],
                                   "source": f"https://www.youtube.com/watch?v={v['id']}"} for v in vids[:20]]
        except Exception as e:
            res["sources"]["youtube_api"] = {"status": "UNAVAILABLE", "error": str(e)[:160]}
    else:
        res["sources"]["youtube_api"] = {"status": "NOT SET UP", "error": "YT_API_KEY secret missing: no view counts of this week's videos (free key, 5 minutes)"}
    # scores (evidence only)
    seen = {}
    for t in topics:
        key = t["topic"].lower()
        seen.setdefault(key, set()).add(t["geo"])
    for t in topics:
        both = len(seen[t["topic"].lower()]) > 1
        vol = t.get("volume", 0)
        t["relevance"] = relevance(t["topic"] + " " + " ".join(t.get("news", [])))
        t["score"] = round(t["relevance"] * (1 + (0.5 if both else 0)) * (1 + min(vol, 1_000_000) ** 0.5 / 1000), 3)
        t["both_countries"] = both
    fmts = []
    for f in formats.values():
        sugg = [{"text": k, "rank_best": v["rank_best"], "geo": sorted(v["geo"]), "source": v["source"]} for k, v in f["suggestions"].items()]
        sugg = [s for s in sugg if relevance(s["text"]) > 0]
        both = sum(1 for s in sugg if len(s["geo"]) > 1)
        score = round(len(sugg) / 10 + both * 0.15 + sum(relevance(s["text"]) for s in sugg) / max(1, len(sugg)), 3)
        fmts.append({"format": f["format"], "score": score, "suggestions_live": len(sugg), "in_both_countries": both,
                     "countries": sorted(f["countries"]), "top": sorted(sugg, key=lambda s: s["rank_best"])[:12], "status": "LIVE", "fetched": stamp})
    res["topics"] = sorted([t for t in topics if t["relevance"] > 0], key=lambda t: -t["score"])[:40]
    res["formats"] = sorted(fmts, key=lambda f: -f["score"])
    res["usable_for_stories"] = [t["topic"] for t in res["topics"] if t["relevance"] >= 0.6][:10]
    live = sum(1 for s in res["sources"].values() if s.get("status") == "LIVE")
    if not live and old:  # nothing reachable: keep the last research, clearly labelled as cached
        old["status"] = f"CACHED from {old.get('fetched')}"
        old["sources_now"] = res["sources"]
        res = old
    else:
        res["status"] = "LIVE" if live else "UNAVAILABLE"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1, ensure_ascii=False, default=list)
    dash = {k: res.get(k) for k in ("fetched", "status", "sources", "unavailable", "usable_for_stories")}
    dash["formats"] = [{k: f[k] for k in ("format", "score", "suggestions_live", "in_both_countries")} | {"top": [s["text"] for s in f["top"][:6]]}
                       for f in res.get("formats", [])]
    dash["topics"] = [{k: t.get(k) for k in ("topic", "geo", "traffic", "kind", "score", "source")} for t in res.get("topics", [])[:15]]
    json.dump(dash, open(DASH, "w"), indent=1, ensure_ascii=False, default=list)
    return res


if __name__ == "__main__":
    r = research()
    print("status:", r.get("status"))
    for k, v in r.get("sources", {}).items():
        print(f"  {k}: {v.get('status')} {v.get('items', '')} {v.get('error', '')}")
    for f in r.get("formats", [])[:7]:
        print(f"  format {f['format']}: score {f['score']}, {f['suggestions_live']} live suggestions, e.g. {[s['text'] for s in f['top'][:4]]}")
    print("  story topics:", r.get("usable_for_stories"))
