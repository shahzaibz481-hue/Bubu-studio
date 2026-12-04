"""Song videos: one of our topic songs performed over the Bubu Toons band.

Form (matches studio/music2.py): 2 bars intro, verse (4 lines x 2 bars), chorus (4 x 2), 2 bars break,
verse again, chorus again, 2 bars ending. Every line starts on its bar's downbeat and is stretched to fit,
and the voice is doubled (a second, slightly higher copy) so it sounds like kids singing together."""
import os
import subprocess
import sys

from . import cast, narrate, songs, writer
from .narrate import L

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio"))


def _sung(wav, fit):
    """Doubled 'group' voice, stretched (not pitched) to at most `fit` seconds. -> (wav, seconds)"""
    out = wav[:-4] + "_sung.wav"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                               capture_output=True, text=True).stdout.strip() or 1)
    tempo = min(2.0, max(1.0, dur / fit))
    flt = (f"[0]atempo={tempo:.3f},asplit[a][b];[b]asetrate=44100*1.035,aresample=44100,atempo=0.966,adelay=28|28,volume=0.55[c];"
           "[a][c]amix=inputs=2:normalize=0,aecho=0.8:0.5:60:0.18")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-filter_complex", flt, "-ac", "1", "-ar", "44100", out], check=True)
    return out, dur / tempo


def has_song(topic):
    return topic in songs.SPECIAL_SONGS or bool(songs.song_for(topic))


def make_song(topic, voice, seed, friends=None, mood="party", short=False):
    """Full song (~75s, for a main/long video) or, with short=True, a Shorts cut:
    intro, verse, chorus, ending (~40s, under the 60s Shorts limit)."""
    import music2
    if topic in songs.SPECIAL_SONGS:
        mood = songs.SPECIAL_SONGS[topic].get("music", mood)
    bpm = music2.STYLES[mood]["bpm"]
    bar = 60.0 / bpm * 4
    if friends:
        cast.use(friends)
    A, B = narrate.NAMES["dudi"], narrate.NAMES["damdam"]
    n = {"a": A[0], "b": B[0], "ua": A[1], "ub": B[1]}
    SP = songs.SPECIAL_SONGS.get(topic)
    fmt = lambda lines: [(l[0].format(**n), l[1].format(**n)) for l in lines]  # noqa: E731
    if SP:  # a full song with its own two verses and chorus
        verse, verse2, chorus = fmt(SP["verse1"]), fmt(SP["verse2"]), fmt(SP["chorus"])
        T = {"bg": SP["bg"], "items": list(SP.get("items", [])), "hero": SP["prop"]}
    else:
        verse = fmt(songs.STORY_SONGS.get(topic) or songs.LEARN_SONGS[topic])
        verse2 = verse
        nm = narrate.LEARN_NAME.get(topic) or narrate.names(topic)[:2]
        from .episode import CHORUS
        chorus = [(hi.format(t=nm[0], **n), ur.format(t=nm[1], **n)) for hi, ur in CHORUS]
        T = writer.TOPICS.get(topic) or {"bg": writer.LEARN[topic]["bg"], "items": [], "hero": ("star", "yellow")}
    items = [T["hero"]] + list(T.get("items", []))
    vehicle = SP.get("drive", False) if SP else items[0][0] in ("bus", "car", "train", "truck", "boat", "plane")
    floaty = ("balloon", "star", "butterfly", "bubble", "music_note", "kite", "cloud", "moon", "bird", "plane", "heart")
    acts = [["dance", "clap"], ["jump", "dance"], ["spin", "dance"], ["clap", "hop"], ["dance", "wave"], ["hop", "jump"]]

    def scene(lines, bg, k, kind):
        dur = bar * 2 * max(1, len(lines))
        sc = {"duration": round(dur, 3), "background": bg, "say": [], "sfx": [], "transition": "none",
              "camera": {"zoom": [1.0, 1.12] if kind == "chorus" else [1.08, 1.0], "focus": [0.5, 0.6]},
              "characters": {"dudi": {"x": 0.32, "actions": [[0, acts[k % 6][0]], [dur / 2, acts[k % 6][1]]]},
                             "damdam": {"x": 0.68, "facing": -1, "actions": [[0, acts[(k + 2) % 6][0]], [dur / 2, acts[(k + 2) % 6][1]]]}},
              "props": [], "effects": [[0.1, "confetti" if kind == "chorus" else "sparkles", 0.5, 0.3]]}
        if vehicle:  # the star of the song drives across, once per line
            kd, c = items[0]
            per = bar * 2
            for li in range(max(1, len(lines))):
                pr = {"type": kd, "color": c, "x": [[li * per, -0.35], [li * per + per, 1.35]] if li % 2 == 0 else [[li * per, 1.35], [li * per + per, -0.35]],
                      "size": (SP or {}).get("size", 0.34), "start": li * per, "end": li * per + per, "behind": True, "pop_in": False}
                if (SP or {}).get("drive_y"):  # e.g. a fish swims in the water, not on the sand
                    pr.update(y=SP["drive_y"], motion="float")
                sc["props"].append(pr)
                if kd in ("bus", "car", "train", "truck", "boat", "plane"):
                    sc.setdefault("sfx", []).append([li * per + per * 0.45, "ding", 0.5])
            # leave the middle of the road to the vehicle (a vertical Short shows less width)
            sc["characters"]["dudi"]["x"], sc["characters"]["damdam"]["x"] = (0.33, 0.67) if short else (0.22, 0.78)
        statics = items[:3] if not vehicle else (items[1:3] if SP else [])
        for j, (kd, c) in enumerate(statics):
            # a vertical Short only shows the middle: keep the things between the two friends
            p = {"type": kd, "color": c, "x": ([0.5, 0.41, 0.59] if short else [0.15, 0.5, 0.85])[j],
                 "size": (0.09 if short else 0.12) if SP else 0.1, "start": 0.2 + j * 0.3}
            if kd in floaty:
                p.update(y=0.28 + 0.06 * (j % 2), motion="float")
            sc["props"].append(p)
        if kind == "chorus":
            sc["props"] += [{"type": "music_note", "color": col, "x": [x, x + 0.04], "y": [0.6, 0.12], "size": 0.06, "start": st}
                            for col, x, st in (("pink", 0.25, 0.5), ("blue", 0.75, 1.5), ("orange", 0.45, 2.5), ("purple", 0.6, 3.5))]
        for li, (hi, ur) in enumerate(lines):
            wav, d = voice.make(L(hi, ur, ""))
            wav, d = _sung(wav, bar * 2 - 0.25)
            t0 = li * bar * 2 + 0.05
            sc["say"].append([round(t0, 3), "narrator", dict(L(hi, ur, ""), wav=wav, dur=round(d, 2))])
            sc["say"].append([round(t0 + d + 0.15, 3), "dudi" if li % 2 else "damdam", "yay!" if li % 2 else "hey!"])
        sc["_narrated"] = True
        return sc

    def instrumental(bg, kind):
        dur = bar * 2
        return {"duration": round(dur, 3), "background": bg, "transition": "none", "say": [[dur - 1.0, "dudi", "lalala!"]], "sfx": [],
                "camera": {"zoom": [1.2, 1.0], "focus": [0.5, 0.6]},
                "characters": {"dudi": {"x": 0.38, "actions": [[0, "wave"], [dur / 2, "jump"]]},
                               "damdam": {"x": 0.62, "facing": -1, "actions": [[0, "wave"], [dur / 2, "jump"]]}},
                "effects": [[dur / 2, "stars", 0.5, 0.3]], "props": [], "_narrated": True}

    bg = T["bg"]
    cbg = bg if vehicle else "party"  # a bus song stays on the road
    if short:
        scenes = [instrumental(bg, "intro"), scene(verse, bg, 0, "verse"), scene(chorus, cbg, 1, "chorus"), instrumental(bg, "end")]
    else:
        scenes = [instrumental(bg, "intro"), scene(verse, bg, 0, "verse"), scene(chorus, cbg, 1, "chorus"),
                  instrumental(cbg, "break"), scene(verse2, bg, 2, "verse"), scene(chorus, cbg, 3, "chorus"), instrumental(bg, "end")]
    story = {"title": "", "music": mood, "seed": seed, "music_seed": 2024, "song": True, "scenes": scenes, "topic": topic,
             "narrated": True, "outro": True, "intro": True}
    return cast.apply(story, friends) if friends else story


# ------------------------------------------------------------------ posting text for song videos
SONG_TAGS = ["kids songs", "nursery rhymes", "hindi rhymes", "urdu poems for kids", "bachon ki nazmein",
             "balgeet", "baby songs", "kids songs hindi", "urdu nursery rhymes", "toddler songs"]


def names(topic):
    """(hindi, urdu, english) name of a song's topic."""
    if topic in songs.SPECIAL_SONGS:
        return songs.SPECIAL_SONGS[topic]["title"]
    hi, ur, en = narrate.names(topic)
    if topic in narrate.LEARN_NAME:
        hi, ur = narrate.LEARN_NAME[topic]
    return hi, ur, en


def song_name(topic):
    """English song name parents search for, e.g. 'Colors Song', 'Rain Song', 'Bubu Bus Song'."""
    hi, ur, en = names(topic)
    lead = narrate.SEARCH.get(topic, "")
    lead = next((p for p in lead.split(" | ") if "Song" in p), "") or (en if en.endswith("Song") else f"{en} Song")
    return lead.replace(" for Kids", "")


def title(topic, brand, kind="short"):
    hi, ur, en = names(topic)
    lead = song_name(topic) + " for Kids"
    tail = " #shorts #kidssongs" if kind != "main" else f" | {brand}"
    for t in (f"{lead} | {ur} کا گانا | {hi} का गाना{tail}", f"{lead} | {ur} کا گانا{tail}", f"{lead}{tail}"):
        if len(t) <= 100:
            return t
    return t[:100]


def lyrics_roman(topic):
    if topic in songs.SPECIAL_SONGS:
        return [l[2] for l in songs.SPECIAL_SONGS[topic]["chorus"]]
    return [l[2] for l in (songs.song_for(topic) or [])]


def description(topic, brand, kind="short"):
    hi, ur, en = names(topic)
    A, B = narrate.NAMES["dudi"], narrate.NAMES["damdam"]
    words = "\n".join("🎵 " + l.format(a=A[2], b=B[2]) for l in lyrics_roman(topic))
    tagline = "#kidssongs #nurseryrhymes #urducartoon #hindicartoon #" + brand.replace(" ", "").lower()
    return (f"🎶 {hi} का गाना! {A[0]} और {B[0]} के साथ गाओ और नाचो!\n"
            f"🎶 {ur} کا گانا! {A[1]} اور {B[1]} کے ساتھ گاؤ اور ناچو!\n\n{words}\n\n"
            f"Our own {song_name(topic)} for kids in Hindi & Urdu: sing, clap and dance along. New songs every week!\n\n"
            + ("#shorts " if kind != "main" else "") + tagline)


def tags(topic, brand, kind="short"):
    base = narrate.tags(songs.SPECIAL_SONGS[topic].get("like", "vehicles") if topic in songs.SPECIAL_SONGS else topic, brand, kind)
    hi, ur, en = names(topic)
    out = []
    nm = song_name(topic).lower()
    try:
        from . import growth
        found = growth.top_for(topic, 5)
    except Exception:
        found = []
    for t in (["shorts"] if kind != "main" else []) + [nm] + found + [f"{nm} for kids", f"{nm} hindi urdu"] + SONG_TAGS + base:
        if t not in out:
            out.append(t)
    return out
