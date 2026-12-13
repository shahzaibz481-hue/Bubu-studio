"""Builds data/munna_calendar.json: months of Munna & Mama stories, one main story + 2 Shorts a day.

    python3 tools/make_munna_calendar.py 2026-12-09 210

Rules: the main story's pattern never repeats on the next day; a main story (pattern + thing/animal) comes back at the
earliest after 45 days, a Short after 21 days; the two Shorts of a day are different kinds of story; the hand-written
stories are spread over the months. The daily run (bot/munna.plan_day) reads today's row; nothing posts without
the owner's Approve.
"""
import datetime as dt
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from bot import munna, munna_gen as G  # noqa: E402


def pattern(key):
    return key.split(":")[1] if key.startswith("gen:") else key


def pools(r):
    mains = list(munna.MAINS)
    for p, (_, things) in G.MAIN_PATTERNS.items():
        for t in things:
            if p == "lost_animal":
                mains += [f"gen:{p}:{t}:{a}" for a in G.ANIMALS]
            else:
                mains.append(f"gen:{p}:{t}")
    shorts = list(munna.SHORTS)
    for p, (_, things) in G.SHORT_PATTERNS.items():
        for t in things:
            if p == "animal":
                shorts += [f"gen:{p}:{t}:{a}" for a in G.ANIMALS]
            else:
                shorts.append(f"gen:{p}:{t}")
    r.shuffle(mains); r.shuffle(shorts)
    return mains, shorts


LEARN = {"count", "healthy", "plant", "tidy"}  # Shorts that teach (numbers, healthy food, patience, habits)
LEARN_DAYS = (0, 2, 4)  # Monday, Wednesday, Friday; the other 4 days are plain stories


def build(start, days, seed=2026):
    r = random.Random(seed)
    mains, shorts = pools(r)
    last_main, last_short = {}, {}
    out, prev_pat = {}, None
    for i in range(days):
        d = start + dt.timedelta(days=i)
        ok = [k for k in mains if pattern(k) != prev_pat and i - last_main.get(k, -999) >= 45]
        ok = ok or [k for k in mains if pattern(k) != prev_pat] or mains
        hand = [k for k in ok if not k.startswith("gen:")]
        main = hand[0] if hand and i % 20 == 3 else r.choice(sorted(ok, key=lambda k: last_main.get(k, -999))[:12])
        last_main[main] = i; prev_pat = pattern(main)
        day_shorts, pats = [], set()
        cands = sorted(shorts, key=lambda k: (last_short.get(k, -999), r.random()))
        if d.weekday() in LEARN_DAYS:  # owner (13 Dec): learning videos 3 days a week: the first Short teaches something
            cands = sorted(cands, key=lambda k: 0 if pattern(k) in LEARN else 1)
        for k in cands:
            if i - last_short.get(k, -999) < 21 or pattern(k) in pats:
                continue
            day_shorts.append(k); pats.add(pattern(k)); last_short[k] = i
            if len(day_shorts) == 2:
                break
        out[str(d)] = {"main": main, "shorts": day_shorts}
    return out


if __name__ == "__main__":
    start = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 210
    cal = build(start, days)
    path = os.path.join(ROOT, "data", "munna_calendar.json")
    json.dump({"made": str(dt.date.today()), "start": str(start), "days": cal}, open(path, "w"), indent=1, ensure_ascii=False)
    n_main = len({v["main"] for v in cal.values()}); n_short = len({k for v in cal.values() for k in v["shorts"]})
    print(f"{path}: {len(cal)} days, {n_main} different main stories, {n_short} different Shorts")
