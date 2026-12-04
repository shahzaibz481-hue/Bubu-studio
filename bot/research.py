"""Researcher: picks today's topics from what is trending on YouTube (free YouTube Data API),
the season, and what we already made (history), so topics don't repeat."""
import datetime as dt
import json
import os
import random

import requests

from .writer import TOPICS

SEASON = {  # month -> topics that get a bonus
    1: ["snow", "bedtime"], 2: ["snow", "sharing"], 3: ["butterflies", "rain"], 4: ["rain", "butterflies"],
    5: ["beach", "bubbles"], 6: ["beach", "bubbles"], 7: ["beach", "rain"], 8: ["rain", "cars"],
    9: ["abc", "numbers"], 10: ["abc", "fruits"], 11: ["fruits", "bedtime"], 12: ["snow", "birthday"],
}

QUERIES = ["cartoon for kids", "baby cartoon", "nursery rhymes", "toddler learning video", "kids songs"]


def trending_titles(api_key, days=7, per_query=25):
    """Titles of the most-viewed recent kids videos (search.list costs 100 quota units per query)."""
    after = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    titles = []
    for q in QUERIES:
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=30, params={
                "part": "snippet", "q": q, "type": "video", "order": "viewCount", "publishedAfter": after,
                "maxResults": per_query, "safeSearch": "strict", "key": api_key})
            r.raise_for_status()
            titles += [it["snippet"]["title"].lower() for it in r.json().get("items", [])]
        except Exception as e:  # research must never stop the pipeline
            print("research query failed:", q, e)
    return titles


def pick_topics(history, api_key=None, seed=None, today=None):
    today = today or dt.date.today()
    rng = random.Random(seed if seed is not None else today.toordinal())
    titles = trending_titles(api_key) if api_key else []
    scores = {}
    recent = [h.get("main") for h in history[-6:]] + [s for h in history[-3:] for s in h.get("shorts", [])]
    for key, T in TOPICS.items():
        hits = sum(1 for t in titles for kw in T["keywords"] if kw in t)
        s = hits * 1.0
        if key in SEASON.get(today.month, []):
            s += 4
        if key in recent:
            s -= 8 * (recent.count(key))
        s += rng.random() * 2  # a little variety
        scores[key] = s
    ranked = sorted(scores, key=scores.get, reverse=True)
    report = {"date": str(today), "scanned_titles": len(titles), "scores": {k: round(scores[k], 2) for k in ranked}}
    return ranked[0], ranked[1:3], report


def load_history(path):
    if os.path.exists(path):
        return json.load(open(path))
    return []


def _performance_pick(keys, history, rng, stats):
    """Test phase: a category never posted comes first. Then pick by score
    (views per day x engagement): 70% the best ones, 30% a random other one, never yesterday's."""
    used = [h.get("main") for h in history] + [x for h in history for x in h.get("shorts", [])]
    untested = [k for k in keys if k not in used]
    if untested:
        return rng.choice(untested), "test"
    cats = (stats or {}).get("categories", {})
    scored = {k: cats[k]["score"] for k in keys if k in cats and cats[k].get("score") is not None}
    recent = used[-3:]
    pool = [k for k in keys if k not in recent] or keys
    if not scored:  # nothing judged yet: keep rotating, least recently used first
        def last_used(k):
            idx = [i for i, u in enumerate(used) if u == k]
            return idx[-1] if idx else -1
        return sorted(pool, key=lambda k: (last_used(k), rng.random()))[0], "rotate"
    ranked = sorted(pool, key=lambda k: scored.get(k, -1), reverse=True)
    if rng.random() < 0.7:
        return ranked[0] if len(ranked) < 2 else rng.choice(ranked[:2]), "winner"
    return rng.choice(ranked), "explore"


def pick_learning(history, seed=None, exclude=(), stats=None):
    from .writer import LEARN
    rng = random.Random(seed)
    keys = [k for k in LEARN if k not in exclude]
    return _performance_pick(keys, history, rng, stats)[0]


def pick_story(history, seed=None, exclude=(), stats=None, today=None):
    from .writer import TOPICS
    rng = random.Random(seed)
    used = {h.get("main") for h in history} | {x for h in history for x in h.get("shorts", [])}
    # trend engine topics (t_...) join the normal rotation once posted; new ones come in through daily.py's trend step
    keys = [k for k in TOPICS if k not in exclude and (not k.startswith("t_") or k in used)]
    k, why = _performance_pick(keys, history, rng, stats)
    if why in ("test", "rotate"):  # among untested ones prefer the season
        season = [x for x in SEASON.get((today or dt.date.today()).month, []) if x in keys]
        used = [h.get("main") for h in history] + [x for h in history for x in h.get("shorts", [])]
        fresh = [x for x in season if x not in used[-6:]]
        if fresh and why == "test" and fresh[0] not in used:
            return fresh[0]
    return k


def learning_day(today, stats=None):
    """Alternate during testing; afterwards lean to whichever format performs better (2 days of 3)."""
    from .writer import LEARN
    cats = (stats or {}).get("categories", {})
    learn = [c["score"] for k, c in cats.items() if k in LEARN and c.get("score") is not None]
    story = [c["score"] for k, c in cats.items() if k not in LEARN and c.get("score") is not None]
    if len(learn) >= 3 and len(story) >= 3:
        lavg, savg = sum(learn) / len(learn), sum(story) / len(story)
        if lavg > savg * 1.3:
            return today.toordinal() % 3 != 0
        if savg > lavg * 1.3:
            return today.toordinal() % 3 == 0
    return today.toordinal() % 2 == 0
