"""Turn a script pack plus measured narration into exact frame plans, captions and titles."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import standards as S
from documentary_v2.graphics import NASKH

GAP = {"main": .36, "short": .20, "sample": .36}
LEAD, CHAPTER_GAP, TAIL = {"main": .7, "short": .12, "sample": .5}, .75, {"main": 2.4, "short": .7, "sample": 1.4}
SAFE = {"main": (186.0, 234.0, 212.0), "short": (32.0, 57.5, 40.0), "sample": (12.5, 16.0, 14.5)}   # low, high, aim
WIDTH = {"main": 1500, "short": 860, "sample": 1500}
SIZE = {"main": 58, "short": 74, "sample": 58}


def narrate(sections: list[dict[str, Any]], mode: str, folder: Path, say: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """Speak every line; if the film would miss its length rule, re-speak at a slightly different pace."""
    folder.mkdir(parents=True, exist_ok=True); rate = 0
    n = sum(len(c["lines"]) for c in sections); pauses = LEAD[mode] + TAIL[mode] + n * GAP[mode] + (len(sections) - 1) * CHAPTER_GAP
    for attempt in range(4):
        clips = [[say(x["ur"], folder / f"{i:02d}_{j:02d}.wav", rate=rate) for j, x in enumerate(c["lines"])] for i, c in enumerate(sections)]
        speech = sum(k["duration"] for c in clips for k in c); total = speech + pauses; lo, hi, aim = SAFE[mode]
        if lo <= total <= hi: return {"clips": clips, "rate": rate, "total": total, "gap": 0.0}
        if rate == -10 and (extra := (lo + .5 - total) / n) <= .35 and total < lo: return {"clips": clips, "rate": rate, "total": lo + .5, "gap": extra}   # breathe a little longer between sentences
        goal = min(max(aim, total * .90), hi - 3) if total > hi else max(lo + 2, min(aim, total * 1.10))
        rate = max(-10, min(16, round(((1 + rate / 100) * speech / (goal - pauses) - 1) * 100)))
    raise RuntimeError(f"Narration is {total:.0f}s; the script itself is too {'long: split it into parts' if total > hi else 'short'}.")


def split_caption(text: str, mode: str) -> list[str]:
    """Break a sentence into readable captions, preferring punctuation."""
    limit = 6 if mode == "short" else 11; ws = text.split(); out: list[list[str]] = [[]]
    for i, w in enumerate(ws):
        out[-1].append(w); left = len(ws) - i - 1
        if left >= 3 and (len(out[-1]) >= limit or (w[-1] in "،:؟۔" and len(out[-1]) >= 4)): out.append([])
    return [" ".join(x) for x in out if x]


def cue_times(text: str, start: float, clip: dict[str, Any], mode: str) -> list[dict[str, Any]]:
    """Time caption parts by the voice's own word marks when available, otherwise by length."""
    parts = split_caption(text, mode); counts = [len(p.split()) for p in parts]; marks = clip.get("marks") or []; exact = len(marks) == sum(counts); out, k, chars, seen = [], 0, sum(map(len, parts)), 0
    for i, (p, c) in enumerate(zip(parts, counts)):
        shift = marks[0][0] if marks else 0
        a = marks[k][0] - shift if exact else clip["duration"] * seen / chars; k += c; seen += len(p); b = clip["duration"] if i == len(parts) - 1 else marks[k][0] - shift if exact else clip["duration"] * seen / chars
        out.append({"start": start + min(a, clip["duration"]), "end": start + min(b, clip["duration"]), "text": p})
    return out


def layout(sections: list[dict[str, Any]], mode: str, voice: dict[str, Any], seed: int = 1) -> dict[str, Any]:
    """Return timed captions, chapter starts and a frame-exact shot list."""
    t = LEAD[mode]; gap = GAP[mode] + voice.get("gap", 0); lines, cues, starts = [], [], []
    for i, (c, clips) in enumerate(zip(sections, voice["clips"])):
        starts.append(0.0 if i == 0 else t - CHAPTER_GAP * .55)
        for j, (x, k) in enumerate(zip(c["lines"], clips)):
            lines.append({"start": t, "end": t + k["duration"], "wav": f"{i:02d}_{j:02d}.wav", **x}); cues += cue_times(x["ur"], t, k, mode); t += k["duration"] + gap
        t += CHAPTER_GAP if i < len(sections) - 1 else 0
    frames = math.ceil((t - gap + TAIL[mode]) * S.FPS); w, h = map(int, S.RESOLUTION[mode].split("x")); shots: list[dict[str, Any]] = []
    for i, c in enumerate(sections):
        a, b = round(starts[i] * S.FPS), round(starts[i + 1] * S.FPS) if i + 1 < len(sections) else frames; tw = sum(s["weight"] for s in c["shots"]); at = a; acc = 0.0
        for j, s in enumerate(c["shots"]):
            acc += s["weight"]; end = b if j == len(c["shots"]) - 1 else a + round((b - a) * acc / tw)
            shots.append({"id": f"{i + 1}-{j + 1}", "scene": s["scene"], "cam": s.get("cam", 0), "params": s.get("params") or {}, "frames": end - at, "seed": seed + i * 7 + j,
                          **({"fade_in": .5 if i else .7} if j == 0 and mode != "short" else {}), **({"fade_out": .35} if j == len(c["shots"]) - 1 and mode == "main" and i < len(sections) - 1 else {}), **({"fade_out": 1.2 if mode == "main" else .6} if mode != "short" and i == len(sections) - 1 and j == len(c["shots"]) - 1 else {})}); at = end
    return {"mode": mode, "width": w, "height": h, "fps": S.FPS, "frames": frames, "duration": frames / S.FPS, "lines": lines, "cues": cues, "chapter_starts": starts, "chapter_titles": [c.get("title_ur", "") for c in sections], "shots": shots, "speech_rate": voice["rate"], "voice_engines": sorted({k["engine"] for c in voice["clips"] for k in c})}


def stamp(x: float, sep: str) -> str:
    ms = round(max(0, x) * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}{sep}{ms % 1000:03d}"


def write_subtitles(plan: dict[str, Any], out: Path) -> dict[str, Path]:
    """Urdu SRT/VTT follow the on-screen captions; English and Hindi are timed to the same sentences."""
    out.mkdir(parents=True, exist_ok=True); rows = {"ur": [(c["start"], c["end"], c["text"]) for c in plan["cues"]], **{k: [(x["start"], x["end"], x[k]) for x in plan["lines"]] for k in ("en", "hi")}}; files = {}
    for lang, r in rows.items():
        p = out / f"subtitles_{lang}.vtt"; p.write_text("WEBVTT\n\n" + "\n".join(f"{stamp(a, '.')} --> {stamp(b, '.')}\n{t}\n" for a, b, t in r), encoding="utf-8"); files[f"{lang}_vtt"] = p
    p = out / "subtitles_ur.srt"; p.write_text("\n".join(f"{i}\n{stamp(a, ',')} --> {stamp(b, ',')}\n{t}\n" for i, (a, b, t) in enumerate(rows["ur"], 1)), encoding="utf-8"); files["ur_srt"] = p; return files


def write_ass(plan: dict[str, Any], title: str, credit: str, out: Path) -> Path:
    """Burned-in Urdu captions, chapter titles and source credit (shaped by libass/HarfBuzz)."""
    from PIL import ImageDraw, Image
    from documentary_v2.graphics import font, wrap
    m, W, H = plan["mode"], plan["width"], plan["height"]; f, d = font(SIZE[m]), ImageDraw.Draw(Image.new("L", (8, 8))); t = lambda x: f"{int(x // 3600)}:{int(x // 60 % 60):02d}:{x % 60:05.2f}"; rtl = lambda rows: r"\N".join(f"\u200f{x}\u200f" for x in rows)   # keeps commas on the correct side
    one = lambda s: rtl(wrap(s, f, WIDTH[m], d)); face = "Noto Naskh Arabic"; short = m == "short"
    st = lambda n, size, col, bord, al, mv, extra="&H00100804", bs=1: f"Style: {n},{face},{size},{col},{col},{extra},&H96000000,-1,0,0,0,100,100,0,0,{bs},{bord},1,{al},90,90,{mv},1"
    head = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]", "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
            st("Cap", 128 if short else 100, "&H00FFFFFF", 5 if short else 4, 2, 470 if short else 58), st("Chap", 122, "&H0078D6FF", 4, 9, 70), st("Title", 144 if short else 156, "&H0078D6FF", 6, 8 if short else 5, 260 if short else 0), st("Src", 62 if short else 56, "&H00E6DCD2", 2, 8 if short else 7, 130 if short else 48), "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
    ev = []
    for i, c in enumerate(plan["cues"]):
        end = c["end"] + .12; nxt = plan["cues"][i + 1]["start"] if i + 1 < len(plan["cues"]) else 1e9
        ev.append(f"Dialogue: 0,{t(c['start'])},{t(min(end, nxt))},Cap,,0,0,0,,{{\\fad(70,50)}}{one(c['text'])}")
    if short: ev.append(f"Dialogue: 1,{t(0)},{t(2.6)},Title,,0,0,0,,{{\\fad(0,250)}}" + rtl(wrap(title, font(84), 900, d)))
    elif m == "main":
        for i, (a, name) in enumerate(zip(plan["chapter_starts"], plan["chapter_titles"])):
            if i: ev.append(f"Dialogue: 1,{t(a + .35)},{t(a + 4.2)},Chap,,0,0,0,,{{\\fad(350,350)}}{name}")
        last = plan["lines"][-1]["end"]; ev.append(f"Dialogue: 1,{t(last + .25)},{t(plan['duration'] - .3)},Title,,0,0,0,,{{\\fad(300,400)}}" + rtl(wrap(title, font(92), 1500, d)))
    ev.append(f"Dialogue: 1,{t(3 if short else 5)},{t(min(9 if short else 12, plan['duration'] - .5))},Src,,0,0,0,,{{\\fad(300,300)}}{credit}")
    out.write_text("\n".join(head + ev) + "\n", encoding="utf-8"); assert NASKH.exists(); return out
