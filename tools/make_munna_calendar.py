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
            if p in G.ANIMAL_SHORTS:
                shorts += [f"gen:{p}:{t}:{a}" for a in G.ANIMALS]
            else:
                shorts.append(f"gen:{p}:{t}")
    r.shuffle(mains); r.shuffle(shorts)
    return mains, shorts


LEARN = {"count", "healthy", "plant", "tidy", "guess", "brush", "shapes", "wash", "colours", "road", "tap"}  # 25 Dec: colours; 26 Dec: road; 27 Dec: tap  # Shorts that teach (numbers, food, patience, habits, games; 21 Dec: brushing, shapes; 23 Dec: washing hands)
LEARN_DAYS = (0, 2, 4)  # Monday, Wednesday, Friday
# Dec 14, the owner's weekly mix: 3 learning, 2 funny, 1 mystery, 1 friendship / animal (the day's first Short)
WEEK_MIX = {0: LEARN, 1: {"twist", "fair", "hiccup", "hide"}, 2: LEARN, 3: {"box", "magic", "lost", "shadow"}, 4: LEARN,
            5: {"twist", "fair", "hiccup", "hide"}, 6: {"echo", "castle", "slide", "kite", "thanks", "choice", "animal", "share", "brave", "please", "jhappi"}}  # 22 Dec: brave, please; 23 Dec: jhappi


def build(start, days, seed=2026, favour=(), past=None):
    r = random.Random(seed)
    mains, shorts = pools(r)
    last_main, last_short, last_pat = {}, {}, {}
    out, prev_pat = {}, None
    for d, v in sorted((past or {}).items()):  # 17 Dec: what has already been on counts as used
        i = (dt.date.fromisoformat(d) - start).days
        last_main[v["main"]] = i; prev_pat = pattern(v["main"])
        for k in v["shorts"]:
            last_short[k] = last_pat[pattern(k)] = i
    for i in range(days):
        d = start + dt.timedelta(days=i)
        ok = [k for k in mains if pattern(k) != prev_pat and i - last_main.get(k, -999) >= 45]
        ok = ok or [k for k in mains if pattern(k) != prev_pat] or mains
        hand = [k for k in ok if not k.startswith("gen:")]
        fav = [k for k in ok if pattern(k) in favour]  # Dec 13: the weekly report's best story kinds (our own views)
        if fav and i % 2 == 0:
            ok = fav
        main = hand[0] if hand and i % 20 == 3 else r.choice(sorted(ok, key=lambda k: last_main.get(k, -999))[:12])
        last_main[main] = i; prev_pat = pattern(main)
        day_shorts, pats = [], set()
        cands = sorted(shorts, key=lambda k: (last_short.get(k, -999), r.random()))
        lead = WEEK_MIX.get(d.weekday(), set())  # owner (14 Dec): the week's mix decides the day's first Short
        cands = sorted(cands, key=lambda k: (0 if pattern(k) in lead else 1, last_pat.get(pattern(k), -999)))  # 17 Dec: the kinds take turns (some never came)
        for k in cands:
            if i - last_short.get(k, -999) < 21 or pattern(k) in pats:
                continue
            day_shorts.append(k); pats.add(pattern(k)); last_short[k] = last_pat[pattern(k)] = i
            if len(day_shorts) == 2:
                break
        out[str(d)] = {"main": main, "shorts": day_shorts}
    return out


def weekly(today=None):
    """Every Monday (workflow weekly-report.yml): keep the days already planned up to today, plan the rest again with the
    weekly report's favoured story kinds (only when the report had enough data)."""
    today = today or dt.date.today()
    path = os.path.join(ROOT, "data", "munna_calendar.json")
    old = json.load(open(path))
    rep = json.load(open(os.path.join(ROOT, "docs", "weekly_report.json"))) if os.path.exists(os.path.join(ROOT, "docs", "weekly_report.json")) else {}
    favour = tuple((rep.get("next_week") or {}).get("favour") or ())
    end = max(dt.date.fromisoformat(k) for k in old["days"])
    start = today + dt.timedelta(days=1)
    days = {k: v for k, v in old["days"].items() if k < str(start)}
    cal = build(start, (end - start).days + 1, seed=int(today.strftime("%Y%m%d")), favour=favour, past=days)
    days.update(cal)
    json.dump({"made": str(today), "start": old["start"], "days": days, "favour": list(favour)}, open(path, "w"), indent=1, ensure_ascii=False)
    print(f"calendar re-planned from {start}, favouring {favour or 'nothing (not enough data yet)'}")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "weekly":
    weekly()
elif __name__ == "__main__":
    start = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 210
    cal = build(start, days)
    path = os.path.join(ROOT, "data", "munna_calendar.json")
    json.dump({"made": str(dt.date.today()), "start": str(start), "days": cal}, open(path, "w"), indent=1, ensure_ascii=False)
    n_main = len({v["main"] for v in cal.values()}); n_short = len({k for v in cal.values() for k in v["shorts"]})
    print(f"{path}: {len(cal)} days, {n_main} different main stories, {n_short} different Shorts")
