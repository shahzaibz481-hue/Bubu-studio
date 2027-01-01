"""Turn a script pack plus measured narration into exact frame plans, captions and titles."""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import standards as S, voice
from documentary_v2.graphics import ENGLISH

CAPTION = "en"   # subtitles on the picture; the narration itself is Urdu
GAP = {"main": .36, "short": .20, "sample": .36}
LEAD, CHAPTER_GAP, TAIL = {"main": .7, "short": .12, "sample": .5}, .75, {"main": 2.4, "short": .7, "sample": 1.4}
LONG = (1084.0, 1196.0, 1140.0)          # the same for Sunday's long film
SAFE = {"main": (186.0, 234.0, 212.0), "short": (32.0, 57.5, 40.0), "sample": (12.5, 16.0, 14.5)}   # low, high, aim
WIDTH = {"main": 1500, "short": 880, "clip": 940, "sample": 1500}
SIZE = {"main": 54, "short": 66, "clip": 58, "sample": 54}


PAUSE = {"main": (.40, .30), "sample": (.40, .30), "short": (.16, .12)}   # silence added after a question, and before the last line of a chapter


BREATH = {"main": (.30, .48, .72, .66), "sample": (.30, .48, .72, .66), "short": (.18, .28, .42, .36)}   # lines said in one breath: silence before "and", "but", "then"; between other lines; after a question; before the last line of a chapter
LINKED = re.compile(r"(?:اور|لیکن|مگر|پھر|تو|کیونکہ|یعنی|بلکہ|جبکہ)(?![\u0620-\u065f\u066e-\u06d3])")


def breath(lines: list[dict[str, Any]], mode: str) -> list[float]:
    """The silence after each line, as a storyteller leaves it: short where the next line carries on, long where the listener should think."""
    on, plain, think, last = BREATH[mode]; out = []
    for j, x in enumerate(lines[:-1]):
        out.append((think if x["ur"].rstrip().endswith("؟") else last if j == len(lines) - 2 else on if LINKED.match(lines[j + 1]["ur"].strip()) else plain) - GAP[mode])
    return [*out, 0.0]


def is_question(text: str) -> bool: return all(x.rstrip().endswith("؟") for x in sentences(text)) and len(text.split()) <= 14


def tone(text: str, first: bool, last: bool) -> dict[str, Any]:
    """How a storyteller would say this line: deep and unhurried; short lines and endings slower still, questions a little higher."""
    pace, pitch = -3, -8
    if text.rstrip().endswith("؟"): pitch = -4
    elif last: pace, pitch = -7, -11
    if len(text.split()) <= 7: pace -= 3
    elif not first and not last: pace += 3
    return {"pace": pace, "pitch": pitch}


def narrate(sections: list[dict[str, Any]], mode: str, folder: Path, say: Callable[..., dict[str, Any]], long: bool = False) -> dict[str, Any]:
    """Speak every line; if the film would miss its length rule, re-speak at a slightly different pace."""
    folder.mkdir(parents=True, exist_ok=True); rate = 0; one_breath = getattr(say, "together", None)
    rest = [breath(c["lines"], mode) if one_breath else [PAUSE[mode][0] * x["ur"].rstrip().endswith("؟") + PAUSE[mode][1] * (j == len(c["lines"]) - 2) if j < len(c["lines"]) - 1 else 0.0 for j, x in enumerate(c["lines"])] for c in sections]
    n = sum(len(c["lines"]) for c in sections); pauses = LEAD[mode] + TAIL[mode] + n * GAP[mode] + (len(sections) - 1) * CHAPTER_GAP + sum(map(sum, rest))

    def chapter(i: int, lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
        wavs = [folder / f"{i:02d}_{j:02d}.wav" for j in range(len(lines))]; said = dict(enumerate(one_breath(lines, wavs, rate=rate + voice.PACE, pitch=voice.PITCH))) if one_breath else {}      # one narrator for the whole film (the owner, 30 December 2026)
        for j, x in enumerate(lines):
            if j not in said: k = tone(x["ur"], j == 0, j == len(lines) - 1); said[j] = say(x["ur"], wavs[j], hi=x.get("hi", ""), rate=rate + k.pop("pace"), **k)
        return [{**said[j], "pause": rest[i][j]} for j in range(len(lines))]

    for attempt in range(4):
        clips = [chapter(i, c["lines"]) for i, c in enumerate(sections)]
        speech = sum(k["duration"] for c in clips for k in c); total = speech + pauses; lo, hi, aim = LONG if long else SAFE[mode]
        if lo <= total <= hi: return {"clips": clips, "rate": rate, "total": total, "gap": 0.0}
        if rate == -10 and (extra := (lo + .5 - total) / n) <= .35 and total < lo: return {"clips": clips, "rate": rate, "total": lo + .5, "gap": extra}   # breathe a little longer between sentences
        goal = min(max(aim, total * .90), hi - 3) if total > hi else max(lo + 2, min(aim, total * 1.10))
        rate = max(-10, min(16, round(((1 + rate / 100) * speech / (goal - pauses) - 1) * 100)))
    raise RuntimeError(f"Narration is {total:.0f}s; the script itself is too {'long: split it into parts' if total > hi else 'short'}.")


SENTENCE, ABBREVIATIONS = re.compile(r"[.?!۔؟।][\"')”]?$"), {"Dr.", "Mr.", "Mrs.", "St.", "Mt.", "No.", "vs.", "c."}


def split_caption(text: str, mode: str) -> list[str]:
    """Break a sentence into readable captions, preferring punctuation."""
    limit = 7 if mode in ("short", "clip") else 12; ws = text.split(); out: list[list[str]] = [[]]
    for i, w in enumerate(ws):
        out[-1].append(w); left = len(ws) - i - 1
        if left >= 2 and len(out[-1]) >= 2 and SENTENCE.search(w) and w not in ABBREVIATIONS: out.append([])   # never one caption across two sentences
        elif left >= 3 and (len(out[-1]) >= limit or (w[-1] in ",;:.?!،؟۔" and len(out[-1]) >= 4)): out.append([])
    return [" ".join(x) for x in out if x]


def sentences(text: str) -> list[str]:
    out: list[list[str]] = [[]]; ws = text.split()
    for i, w in enumerate(ws):
        out[-1].append(w)
        if SENTENCE.search(w) and w not in ABBREVIATIONS and i < len(ws) - 1: out.append([])
    return [" ".join(x) for x in out if x]


def sentence_spans(said: str, marks: list[tuple[float, float]], duration: float) -> list[tuple[float, float]]:
    """When each spoken sentence begins and ends: the word marks nearest to its end, at the voice's longest pause there."""
    parts = sentences(said); total = sum(len(p.split()) for p in parts); shift = marks[0][0]; cuts, n = [0], 0
    for p in parts[:-1]:
        n += len(p.split()); at = round(n * len(marks) / total); near = [j for j in range(at - 2, at + 3) if cuts[-1] < j < len(marks)]
        if not near: return []
        cuts.append(max(near, key=lambda j: marks[j][0] - marks[j - 1][1]))
    out = []
    for i, k in enumerate(cuts):
        last = i == len(cuts) - 1; out.append((marks[k][0] - shift, duration if last else min(marks[cuts[i + 1] - 1][1] + .12, marks[cuts[i + 1]][0]) - shift))
    return out


def cue_times(text: str, start: float, clip: dict[str, Any], mode: str, said: str = "") -> list[dict[str, Any]]:
    """Time caption parts by the voice's own word marks when available, otherwise by length."""
    shown = sentences(text); marks = clip.get("marks") or []
    if len(shown) > 1 and marks and len(shown) == len(sentences(said)) and (spans := sentence_spans(said, marks, clip["duration"])):   # each sentence on its own speech, nothing over the pause between them
        return [c for x, (a, b) in zip(shown, spans) for c in cue_times(x, start + a, {"duration": b - a}, mode)]
    parts = split_caption(text, mode); counts = [len(p.split()) for p in parts]; marks = clip.get("marks") or []; exact = len(marks) == sum(counts); out, k, chars, seen = [], 0, sum(map(len, parts)), 0
    for i, (p, c) in enumerate(zip(parts, counts)):
        shift = marks[0][0] if marks else 0
        a = marks[k][0] - shift if exact else clip["duration"] * seen / chars; k += c; seen += len(p); b = clip["duration"] if i == len(parts) - 1 else marks[k][0] - shift if exact else clip["duration"] * seen / chars
        out.append({"start": start + min(a, clip["duration"]), "end": start + min(b, clip["duration"]), "text": p})
    return out


def spoken_cuts(section: dict[str, Any], lines: list[dict[str, Any]], a: int, b: int) -> list[int]:
    """Frames at which the next shot begins, a blink before the sentence it belongs to; empty when the shots do not say which one that is."""
    marks = [s.get("at") for s in section["shots"]]
    if len(marks) < 2 or None in marks or marks != sorted(marks) or marks[-1] >= len(section["lines"]): return []
    cuts = [round((lines[int(m)]["start"] + (m % 1) * (lines[int(m)]["end"] - lines[int(m)]["start"]) - (.12 if m % 1 == 0 else 0)) * S.FPS) for m in marks[1:]]; low = round(1.5 * S.FPS)
    return cuts if all(y - x >= low for x, y in zip([a, *cuts], [*cuts, b])) else []


def layout(sections: list[dict[str, Any]], mode: str, voice: dict[str, Any], seed: int = 1) -> dict[str, Any]:
    """Return timed captions, chapter starts and a frame-exact shot list."""
    t = LEAD[mode]; gap = GAP[mode] + voice.get("gap", 0); lines, cues, starts = [], [], []
    for i, (c, clips) in enumerate(zip(sections, voice["clips"])):
        starts.append(0.0 if i == 0 else t - CHAPTER_GAP * .55)
        for j, (x, k) in enumerate(zip(c["lines"], clips)):
            lines.append({"start": t, "end": t + k["duration"], "wav": f"{i:02d}_{j:02d}.wav", "marks": k.get("marks") or [], **x}); cues += cue_times(x[CAPTION], t, k, mode, k.get("said") or x["ur"]); t += k["duration"] + gap + k.get("pause", 0)
        t += CHAPTER_GAP if i < len(sections) - 1 else 0
    frames = math.ceil((t - gap + TAIL[mode]) * S.FPS); w, h = map(int, S.RESOLUTION[mode].split("x")); shots: list[dict[str, Any]] = []
    for i, c in enumerate(sections):
        a, b = round(starts[i] * S.FPS), round(starts[i + 1] * S.FPS) if i + 1 < len(sections) else frames; tw = sum(s["weight"] for s in c["shots"]); at = a; acc = 0.0; cuts = spoken_cuts(c, lines[sum(len(q["lines"]) for q in sections[:i]):], a, b)
        for j, s in enumerate(c["shots"]):
            acc += s["weight"]; end = b if j == len(c["shots"]) - 1 else cuts[j] if cuts else a + round((b - a) * acc / tw)
            shots.append({"id": f"{i + 1}-{j + 1}", "scene": s["scene"], "cam": s.get("cam", 0), "params": s.get("params") or {}, "frames": end - at, "seed": seed + i * 7 + j,
                          **({"fade_in": .25} if j == 0 and i and mode != "short" else {}), **({"fade_out": .25} if j == len(c["shots"]) - 1 and mode == "main" and i < len(sections) - 1 else {}), **({"fade_out": 1.2 if mode == "main" else .6} if mode != "short" and i == len(sections) - 1 and j == len(c["shots"]) - 1 else {})}); at = end
    return {"mode": mode, "width": w, "height": h, "fps": S.FPS, "frames": frames, "duration": frames / S.FPS, "lines": lines, "cues": cues, "chapter_starts": starts, "chapter_titles": [c.get("title_en", "") for c in sections], "shots": shots, "speech_rate": voice["rate"], "voice_engines": sorted({k["engine"] for c in voice["clips"] for k in c})}


def stamp(x: float, sep: str) -> str:
    ms = round(max(0, x) * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"


def write_subtitles(plan: dict[str, Any], out: Path) -> dict[str, Path]:
    """English follows the on-screen subtitles; Urdu and Hindi are timed to the same sentences."""
    out.mkdir(parents=True, exist_ok=True); rows = {"en": [(c["start"], c["end"], c["text"]) for c in plan["cues"]], **{k: [(x["start"], x["end"], x[k]) for x in plan["lines"]] for k in ("ur", "hi")}}; files = {}
    for lang, r in rows.items():
        p = out / f"subtitles_{lang}.vtt"; p.write_text("WEBVTT\n\n" + "\n".join(f"{stamp(a, '.')} --> {stamp(b, '.')}\n{t}\n" for a, b, t in r), encoding="utf-8"); files[f"{lang}_vtt"] = p
    p = out / "subtitles_ur.srt"; p.write_text("\n".join(f"{i}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}\n" for i, (a, b, t) in enumerate(rows["ur"], 1)), encoding="utf-8"); files["ur_srt"] = p; return files


def end_card(plan: dict[str, Any]) -> tuple[str, str]:
    """What the viewer is asked to do at the end: a big line and a small one."""
    if plan["mode"] == "clip" and plan.get("whole") and not plan.get("next"): return ("The whole film is on YouTube", "Search for Bubu Noir")
    if plan["mode"] == "clip": return (f"Part {plan['part'] + 1}: {plan['next']}" if plan.get("next") else "A new story every day", "Like, comment, and follow for the next part" if plan.get("next") else "Like, and tell us in the comments")
    if plan["mode"] == "short": return ("What do you think?", "Tell us in the comments, and like if you did not know this")
    return ("", "Subscribe: a new documentary every day")


def first_words(plan: dict[str, Any]) -> tuple[str, float]:
    """What the narrator says first, to be read in the first second by viewers without sound: everyday Urdu in English letters, and when it goes."""
    from documentary_v2 import roman
    from documentary_v2.parts import opening_cost
    if plan.get("quick") and plan["mode"] == "clip" and not (plan.get("lines") and opening_cost(plan["lines"][0]) <= -2):          # a strong first sentence is its own hook, and the big words then say what the voice says; otherwise a part begins in the middle of the story: its own question makes a new viewer curious
        for q in plan.get("lines") or []:
            if q["ur"].rstrip().endswith("؟") and q.get("hi") and len(q["ur"].split()) > 3 and len(asked := roman.line(q["hi"], q["ur"], q.get("en", ""))) <= 62: return asked, 3.6
    x = next(iter(plan.get("lines") or []), None)
    if not x or not x.get("hi"): return "", 0.0
    short = glances(roman.line(x["hi"], x.get("ur", ""), x.get("en", "")))[0]
    return (short, min(3.6, max(2.4, x["end"]))) if len(short) <= 80 else ("", 0.0)


def glances(said: str) -> list[str]:
    """The sentence in pieces that can each be read at a glance: whole sentences or clauses, up to 62 letters, and no lonely word at an edge."""
    out = [""]
    for piece in re.findall(r"[^.!?,]+[.!?,]*", said):
        if out[-1].strip() and len(out[-1]) + len(piece) > 62: out.append("")
        out[-1] += piece
    for k in range(len(out) - 1):          # "Zameen ke neeche baadal? Haan," : the last word belongs to what follows
        if m := re.search(r"[.!?,]\s*(\w+,)\s*$", out[k]): out[k], out[k + 1] = out[k][:m.start(1)], " " + m[1] + out[k + 1]
    if len(out) > 1 and len(out[0].split()) < 2: out = out[1:]          # "Socho," alone says nothing
    out = [x.strip().rstrip(",") for x in out if x.strip()] or [""]; return [out[0][:1].upper() + out[0][1:], *out[1:]]


def second_words(plan: dict[str, Any]) -> tuple[str, float, float]:
    """The rest of a first sentence that is too long for one glance, shown when the voice comes to it: "Four minutes of silence was normal" is no hook without the six minutes that follow. Text, from, to."""
    from documentary_v2 import roman
    x = next(iter(plan.get("lines") or []), None)
    if not x or not x.get("hi"): return "", 0.0, 0.0
    said = glances(roman.line(x["hi"], x.get("ur", ""), x.get("en", ""))); first = first_words(plan)[0]
    if len(said) < 2 or said[0] != first or len(said[1]) > 80: return "", 0.0, 0.0
    whole = sum(map(len, said)); at = x["start"] + (x["end"] - x["start"]) * len(said[0]) / whole; end = x["start"] + (x["end"] - x["start"]) * (len(said[0]) + len(said[1])) / whole
    return (said[1], max(1.2, at), max(at + 1.4, end)) if at < 6 else ("", 0.0, 0.0)


def write_ass(plan: dict[str, Any], title: str, credit: str, out: Path, badge: str = "", close: bool = False) -> Path:
    """Burned-in English subtitles, chapter titles and source credit. `badge` marks a part ("Part 2/6").
    `close` is the layout with the larger picture: subtitles on its lower edge, and the first words of the narration written large."""
    from PIL import ImageDraw, Image
    from documentary_v2 import figures
    from documentary_v2.graphics import even, font, wrap
    m, W, H = plan["mode"], plan["width"], plan["height"]; f, d = font(SIZE[m], text="A"), ImageDraw.Draw(Image.new("L", (8, 8))); t = lambda x: f"{int(x // 3600)}:{int(x // 60 % 60):02d}:{x % 60:05.2f}"; join = lambda rows: r"\N".join(rows)
    one = lambda s: join(map(figures.lit, wrap(s, f, WIDTH[m], d))); face = "Poppins"; clip = m == "clip"; short = m == "short" or clip
    BIG_TEXT = ("Title", "Chap"); st = lambda n, size, col, bord, al, mv, extra="&H00100804", bs=1: f"Style: {n},{face},{size},{col},{col},{extra},&H96000000,-1,0,0,0,100,100,0,0,{bs},{bord},{9 if n in BIG_TEXT else 2},{al},90,90,{mv},1"
    if plan.get("filmic"):          # the letters of the approved sample: lighter, softly shaded, the word that counts in yellow
        from documentary_v2 import filmic
        f = font(SIZE[m], text="A", face="InterDisplay-SemiBold.otf")
        def one(s: str) -> str:
            a, b = filmic.stress(s); rows = even(s, f, WIDTH[m], d); out, n = [], 0
            for r in rows: ws = r.split(); out.append(" ".join(f"{{\\c&H005CCEFF&}}{w}{{\\c&HFFFFFF&}}" if a <= n + i < b else w for i, w in enumerate(ws))); n += len(ws)
            return "{\\blur1.2}" + join(out)
    head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]", "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
            st("Cap", 72 if clip else 82 if short else 66, "&H00FFFFFF", 5 if short else 4, 8 if clip else 2, (1350 if close else 1420) if clip else 470 if short else 58), st("Chap", 78, "&H0078D6FF", 4, 7, 70), st("Title", 80 if clip else 100 if short else 112, "&H0078D6FF", 6, 8 if short else 5, 300 if clip else 260 if short else 0), st("Src", 36, "&H00E6DCD2", 2, 8 if short else 7, 1790 if clip else 170 if short else 60), st("Badge", 62, "&H00FFFFFF", 5, 8, 215), *([f"Style: Cap,Inter Display SemiBold,{70 if clip else 78 if short else 62},&H00FFFFFF,&H00FFFFFF,&H64100804,&H78000000,0,0,0,0,100,100,0,0,1,{3 if short else 2.5},3,{8 if clip else 2},90,90,{(1350 if close else 1420) if clip else 470 if short else 58},1"] if plan.get("filmic") else []), figures.STYLE, "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    if plan.get("filmic"): head.remove(next(x for x in head if x.startswith("Style: Cap,Poppins")))
    ev = []
    for i, c in enumerate(plan["cues"]):
        end = c["end"] + .12; nxt = plan["cues"][i + 1]["start"] if i + 1 < len(plan["cues"]) else 1e9
        ev.append(f"Dialogue: 0,{t(c['start'])},{t(min(end, nxt))},Cap,,0,0,0,,{{\\fad(70,50)}}{one(c['text'])}")
    hook, gone = first_words(plan) if close and short else ("", 0.0); big = lambda text: f"{{\\fscx116\\fscy116\\t(0,220,\\fscx100\\fscy100)\\fad(0,200)\\c&H0000E5FF&}}" + join(even(text, font(92, text="A"), 900, d)[:4]); punch = big(hook)
    then, since, until = second_words(plan) if hook else ("", 0.0, 0.0); gone = since if then else gone
    ending = end_card(plan); away = plan["duration"] - 3.0          # the last three seconds ask for the next step, in the place of the title
    if clip: ev += [f"Dialogue: 1,{t(0)},{t(away)},Title,,0,0,0,,{join(even(title, font(66, text='A'), 900, d)[:2])}", f"Dialogue: 1,{t(0)},{t(away)},Badge,,0,0,0,,{badge}", *([f"Dialogue: 1,{t(away)},{t(plan['duration'])},Badge,,0,0,0,,Next"] if plan.get("next") else [])]
    elif hook: ev.append(f"Dialogue: 3,{t(0)},{t(gone)},Title,,0,0,0,,{punch}")
    elif short: ev.append(f"Dialogue: 1,{t(0)},{t(2.6)},Title,,0,0,0,,{{\\fscx112\\fscy112\\t(0,260,\\fscx100\\fscy100)\\fad(0,250)}}" + join(even(title, font(84, text="A"), 900, d)))
    if clip and hook: ev.append(f"Dialogue: 3,{t(0)},{t(gone)},Title,,0,0,560,,{punch}")
    if then: ev.append(f"Dialogue: 3,{t(since)},{t(until)},Title,,0,0,{560 if clip else 0},,{big(then)}"); gone = until
    if m == "main":
        if not plan.get("filmic"): ev.append(f"Dialogue: 1,{t(0)},{t(3.2)},Title,,0,0,0,,{{\\fscx112\\fscy112\\t(0,300,\\fscx100\\fscy100)\\fad(0,300)}}" + join(even(title, font(96, text="A"), 1500, d)))      # what the film is about, from the very first picture
        for i, (a, name) in enumerate(zip(plan["chapter_starts"], plan["chapter_titles"])):
            if i: ev.append(f"Dialogue: 1,{t(a + .35)},{t(a + 4.2)},Chap,,0,0,0,,{{\\fad(350,350)}}{name}")
        last = plan["lines"][-1]["end"]; ev.append(f"Dialogue: 1,{t(last + .25)},{t(plan['duration'] - .3)},Title,,0,0,0,,{{\\fad(300,400)}}" + join(even(title, font(96, text="A"), 1500, d)) + f"\\N{{\\fs54\\c&HFFFFFF&}}{ending[1]}")
    if m in ("clip", "short"): ev += [f"Dialogue: 2,{t(away)},{t(plan['duration'])},Title,,0,0,0,,{{\\fad(200,0)}}{join(even(ending[0], font(66 if clip else 84, text='A'), 900, d)[:2])}\\N{{\\fs46\\c&HFFFFFF&}}{ending[1]}"]
    ev.append(f"Dialogue: 1,{t(3 if short else 5)},{t(min(9 if short else 12, plan['duration'] - .5))},Src,,0,0,0,,{{\\fad(300,300)}}{credit}")
    if plan.get("lines"): ev += figures.events({**plan, "charts": [*(plan["charts"] if "charts" in plan else figures.charts(plan.get("shots", []), plan["fps"])), *([(0.0, gone)] if hook else []), *((plan["faces"] if "faces" in plan else filmic.faces(plan.get("shots", []), plan["fps"])) if plan.get("filmic") else [])]} if hook or plan.get("filmic") else plan)          # the tall film has none: its picture already carries them
    out.write_text("\n".join(head + ev) + "\n", encoding="utf-8"); assert ENGLISH.exists(); return out
