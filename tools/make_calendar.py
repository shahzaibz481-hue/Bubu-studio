"""Builds data/calendar.json: 5 months of daily topics (main + 2 shorts), by season, no repeats close together.
Run again any time: python3 tools/make_calendar.py 2026-12-04 151"""
import datetime as dt
import json
import sys

LEARN = ["phonics", "colors", "numbers", "animals", "shapes", "fruits", "vehicles", "habits"]
SEASON = {  # story topics that fit each month (Pakistan weather / events)
    12: ["snow", "birthday", "bedtime", "sharing", "balloons", "music", "bath", "moon", "tidy", "brushing", "zoo", "train"],
    1: ["snow", "bedtime", "bath", "sharing", "music", "balloons", "abc", "moon", "tidy", "brushing", "farm", "train"],
    2: ["kite", "snow", "sharing", "bubbles", "music", "bedtime", "abc", "zoo", "farm", "garden", "tidy", "train"],
    3: ["butterflies", "rain", "balloons", "music", "fruits", "bubbles", "sharing", "garden", "kite", "zoo", "farm", "boat"],
    4: ["rain", "butterflies", "beach", "cars", "fruits", "bubbles", "birthday", "garden", "icecream", "boat", "zoo", "train"],
    5: ["beach", "bubbles", "cars", "fruits", "butterflies", "bath", "rain", "icecream", "boat", "garden", "kite", "farm"],
}
# weekly rhythm (Mon..Sun): learning days carry most views, stories bring variety
WEEK = ["learn", "story", "learn", "story", "learn", "learn", "story"]
STAR = ["phonics", "colors", "numbers"]  # the biggest kids' searches get the most slots
# third upload (short2): a song video on 5 days of 7 (kids' songs are the most-watched format), a story/learning short
# on the others. Every second song day it is one of our special songs in the style of the most-watched rhymes
# (bus, fish, elephant, "sach bolo", zebra ride, vegetables, five ducks), taking turns. Research can still swap these.
SPECIALS = ["machli", "bus", "haathi", "gajar", "zebra", "battakh", "sach"]
SHORT2 = ["song", "song", "short", "song", "song", "song", "short"]


def build(start, days):
    out, li, used, recent = {}, 0, {}, []
    song_n = 0
    learn_cycle = []

    def pick(pool):  # least-used topic of the month that wasn't on screen in the last 3 days
        ok = [t for t in pool if t not in recent[-6:]] or pool
        t = min(ok, key=lambda x: (used.get(x, 0), pool.index(x)))
        used[t] = used.get(t, 0) + 1
        recent.append(t)
        return t

    for k in range(days):
        d = start + dt.timedelta(days=k)
        if not learn_cycle:
            learn_cycle = STAR + ["animals"] + STAR + ["shapes", "fruits", "vehicles", "habits"]
        kind = WEEK[d.weekday()]
        pool = SEASON[d.month]
        main = learn_cycle.pop(0) if kind == "learn" else pick(pool)
        story_short = pick(pool)
        learn_short = next(LEARN[(li + j) % len(LEARN)] for j in range(3, 11) if LEARN[(li + j) % len(LEARN)] != main)
        li += 1
        day = {"main": main, "kind": "learning" if kind == "learn" else "story",
               "learn_short": learn_short, "story_short": story_short, "short2": SHORT2[d.weekday()]}
        if day["short2"] == "song":  # a special song, or a song about the day's other-format topic
            day["song"] = SPECIALS[song_n // 2 % len(SPECIALS)] if song_n % 2 == 0 else (story_short if kind == "learn" else learn_short)
            song_n += 1
        out[str(d)] = day
    return out


if __name__ == "__main__":
    start = dt.date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2026-12-04")
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 151
    cal = build(start, days)
    json.dump({"start": str(start), "days": cal}, open("data/calendar.json", "w"), indent=1)
    # a copy for the dashboard's calendar page, with names and our song lyrics
    sys.path.insert(0, ".")
    from bot import songs, writer
    names = {**{k: v["en"] for k, v in writer.TOPICS.items()}, **{"L:" + k: v["en"] for k, v in writer.LEARN.items()}}
    lyr = {"learn": {k: [l[2] for l in v] for k, v in songs.LEARN_SONGS.items()},
           "story": {k: [l[2] for l in v] for k, v in songs.STORY_SONGS.items()},
           "learn_ur": {k: [l[1] for l in v] for k, v in songs.LEARN_SONGS.items()},
           "story_ur": {k: [l[1] for l in v] for k, v in songs.STORY_SONGS.items()},
           "chorus": songs.CHORUS_ROMAN,
           "special": {k: [l[2] for l in v["chorus"]] for k, v in songs.SPECIAL_SONGS.items()},
           "special_names": {k: v["title"][2] for k, v in songs.SPECIAL_SONGS.items()}}
    json.dump({"start": str(start), "days": cal, "names": names, "songs": lyr}, open("docs/calendar.json", "w"),
              indent=1, ensure_ascii=False)
    print(len(cal), "days", list(cal.items())[:3])
