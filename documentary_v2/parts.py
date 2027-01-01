"""Cut the finished documentary into six vertical clips, "Part 1/6" to "Part 6/6", for TikTok and Instagram.

Cuts fall in the pauses between two sentences, so no word is cut. The clips use the film's own 3D picture
and sound; only the layout, title and subtitles are drawn again for a phone screen.
"""
from __future__ import annotations

import itertools
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from documentary_v2 import figures, filmic, pace, standards as S
from documentary_v2.everyday import WEAK_START

TOP = 490          # where the square picture begins on the tall screen; it is 1080 high


HANGING = re.compile(r"^\W*(then|and|but|so|it|its|they|their|he|she|his|her|this|these|those|that|yet|also|perhaps|not|no|yes|other|others|some|there|here|still|because|after that|today (it|they)|the (next|same|other|answer|reason|strange))\b", re.I)
SPEAKS = re.compile(r"^\W*(imagine|think|look|you|your|picture|what if|suppose|now (look|imagine|lift|think))\b", re.I)


STRIKES = re.compile(r"\b(never|nobody|no one|died|dead|killed|vanish\w*|disappear\w*|explo\w+|bomb|gold|secret|alone|suddenly|(ten |hundred |two hundred )?thousands?|millions?|billions?)\b|\b(?!1\d{3}\b|20\d{2}\b)\d{2,}", re.I)


def opening_cost(line: dict[str, Any]) -> float:
    """How badly a part would begin with this sentence, in seconds of uneven length it is worth. A viewer in the feed has not seen the part before it."""
    said = str(line.get("en", "")); return 4 if (WEAK_START.match(said) or said.split("?")[0] != said and len(said.split()) < 7) and not HANGING.match(said) else -4 if SPEAKS.match(said) else 7 if HANGING.match(said) else -3 if said.rstrip().endswith("?") and len(said.split()) > 6 and not re.search(r"\b(it|its|they|them|he|she|him|her|this|that)\b", said, re.I) else -2 if STRIKES.search(said) else 0


def scene_at(v: dict[str, Any], t: float) -> str:
    """What is seen in the second after `t`."""
    end = 0
    for s in v.get("shots") or []:
        end += s["frames"]
        if end > (t + 1) * v["fps"]: return s["scene"]
    return ""


def on_paper(v: dict[str, Any], t: float) -> float:
    """What it costs to begin a part on a chart or a map: a new viewer has to read before anything happens, and leaves."""
    return 5 if scene_at(v, t) in pace.DATA_SCENES else 0


def pause_before(a: dict[str, Any], b: dict[str, Any]) -> float:
    """The cut between two sentences: close to the next one, so that a part begins with a voice and not with silence."""
    return max((a["end"] + b["start"]) / 2, b["start"] - .15)


def cut_points(v: dict[str, Any], n: int = S.CLIPS_PER_MAIN, pid: str = "") -> list[float]:
    """n + 1 times. Chooses the pauses that give even parts which begin with a sentence that makes sense on its own, preferring a new chapter. `pid`: a finished film."""
    if (made := re.search(r"-(\d{8})-", pid)) and made[1] < "20261228": return even_points(v, n)
    lines, total = v["lines"], v["duration"]; opens = {(t := pause_before(a, b)): opening_cost(b) + on_paper(v, t) for a, b in zip(lines, lines[1:])}; pauses = list(opens); chapters = set(v["chapter_starts"][1:])
    share = total / n; seen = {t: scene_at(v, t) for t in (0.0, *pauses)}; cost = {t: 20 * (opens[t] - (3 if any(abs(t - c) < 1.2 for c in chapters) else 0)) for t in pauses}; spare = 20 * -7.0; best: tuple[float, list[float]] | None = None
    even = lambda x: max(0, abs(x - share) - 12) ** 2 + .3 * abs(x - share)          # up to 12 s longer or shorter costs almost nothing, a weak first sentence costs a lot
    def go(at: list[float], score: float) -> None:
        """Every way to cut, left as soon as it cannot become the best one."""
        nonlocal best
        left = n - len(at)
        if best and score + spare * left >= best[0]: return
        if not left:
            last = total - at[-1]
            if S.CLIP_MIN_SECONDS + 1 <= last <= S.CLIP_MAX_SECONDS - 1 and (best is None or score + even(last) < best[0]): best = (score + even(last), at)
            return
        for t in sorted((t for t in pauses if abs(t - share * len(at)) < 26 and S.CLIP_MIN_SECONDS + 1 <= t - at[-1] <= S.CLIP_MAX_SECONDS - 1), key=lambda t: cost[t]):
            again = 170 * bool(seen[t] and seen[t] in {seen[x] for x in at})          # four of the six parts of D. B. Cooper began with the same aeroplane: in a feed they look like one video posted again and again
            go([*at, t], score + cost[t] + again + even(t - at[-1]))
    go([0.0], 0.0)
    if best is None: raise RuntimeError("The documentary cannot be cut into six parts between sentences.")
    return [*best[1], total]


def even_points(v: dict[str, Any], n: int = S.CLIPS_PER_MAIN) -> list[float]:
    """How films from before 28 December 2026 were cut. A correction of such a film must cut it in the same places."""
    lines, total = v["lines"], v["duration"]; pauses = [(a["end"] + b["start"]) / 2 for a, b in zip(lines, lines[1:])]; chapters = set(v["chapter_starts"][1:]); cost = lambda t, want: abs(t - want) - (3 if any(abs(t - c) < 1.2 for c in chapters) else 0)
    near = [sorted(pauses, key=lambda t, w=total * k / n: cost(t, w))[:4] for k in range(1, n)]; best = None
    for pick in itertools.product(*near):
        at = [0.0, *pick, total]; size = [b - a for a, b in zip(at, at[1:])]
        if min(size) < S.CLIP_MIN_SECONDS + 1 or max(size) > S.CLIP_MAX_SECONDS - 1: continue
        score = sum((x - total / n) ** 2 for x in size) + sum(20 * cost(t, total * k / n) for k, t in enumerate(pick, 1))
        if best is None or score < best[0]: best = (score, at)
    if best is None: raise RuntimeError("The documentary cannot be cut into six parts between sentences.")
    return best[1]


def long_points(v: dict[str, Any]) -> list[float]:
    """The same for a long film, which needs more parts: one after another, each up to the pause that lies nearest to its share."""
    lines, total = v["lines"], v["duration"]; opens = {(t := pause_before(a, b)): opening_cost(b) + on_paper(v, t) for a, b in zip(lines, lines[1:])}; pauses = list(opens); n = round(total / 50); at = [0.0]
    for k in range(n - 1):
        want = at[-1] + (total - at[-1]) / (n - k); fit = [p for p in pauses if S.CLIP_MIN_SECONDS + 1 <= p - at[-1] <= S.CLIP_MAX_SECONDS - 1]
        if not fit: raise RuntimeError("The long documentary cannot be cut into parts between sentences.")
        at.append(min(fit, key=lambda p: abs(p - want) + opens[p]))
    if not S.CLIP_MIN_SECONDS <= total - at[-1] <= S.CLIP_MAX_SECONDS - 1: raise RuntimeError("The last part of the long documentary has the wrong length.")
    return [*at, total]


def scene(v: dict[str, Any], a: float, b: float) -> str:
    """The title of the chapter that fills most of this part."""
    ends = [*v["chapter_starts"][1:], v["duration"]]; shown = [max(0, min(b, e) - max(a, s)) for s, e in zip(v["chapter_starts"], ends)]
    return v["chapter_titles"][shown.index(max(shown))]


def clip_plan(v: dict[str, Any], a: float, b: float, k: int, n: int) -> dict[str, Any]:
    """The same kind of plan as a whole video, with times counted from the start of the part."""
    from documentary_v2 import storyboard as B
    first, last = round(a * v["fps"]), round(b * v["fps"]) if k < n else v["frames"]; start = first / v["fps"]; lines = [{**x, "start": x["start"] - start, "end": x["end"] - start} for x in v["lines"] if a <= x["start"] < b]; w, h = map(int, S.RESOLUTION["clip"].split("x"))
    cues = [c for x in lines for c in B.cue_times(x[B.CAPTION], x["start"], {"duration": x["end"] - x["start"], "marks": x.get("marks")}, "clip", x["ur"])]
    return {"id": f"part-{k:02d}", "mode": "clip", "part": k, "parts": n, "width": w, "height": h, "fps": v["fps"], "first": first, "frames": last - first, "duration": (last - first) / v["fps"], "lines": lines, "cues": cues, "chapter_starts": [0.0], "chapter_titles": [""], "scene": scene(v, a, b), "next": "", "charts": figures.charts(v["shots"], v["fps"], first, last), "voice_engines": v["voice_engines"], "title": v["title"], **({"filmic": True, "faces": filmic.faces(v["shots"], v["fps"], first, last)} if v.get("filmic") else {})}


def close_up(pid: str = "") -> bool:
    """The larger picture, the first words in big letters and the short poster words, which the owner approved. `pid` is a finished film: it keeps
    the layout it was made with, so films from before `close_up_since` answer no."""
    p = Path("data/doc_v2/new_look.json"); look = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; made = re.search(r"-(\d{8})-", pid)
    return look.get("close_up") is True and not (made and made[1] < str(look.get("close_up_since", "")))


def quick_open() -> bool:
    """A new view every two seconds at the start, and the subject written over every part: only once the owner has seen it and said yes."""
    p = Path("data/doc_v2/new_look.json"); return p.exists() and json.loads(p.read_text(encoding="utf-8")).get("quick_open") is True


def lively_open() -> bool:
    """Every 1.4 instead of 2 seconds a new view, and the camera always moving in, for the first six seconds: only once the owner has seen it and said yes."""
    p = Path("data/doc_v2/new_look.json"); return p.exists() and json.loads(p.read_text(encoding="utf-8")).get("lively_open") is True


def badge(v: dict[str, Any], k: int, n: int, quick: bool) -> str:
    """What stands over a part. With the subject, a viewer who has not seen the part before it knows what this is about."""
    name = str(v.get("subject") or "").strip(); return f"{name}  |  Part {k}/{n}" if quick and 0 < len(name) <= 24 else f"Part {k}/{n}"


def look(captions: Path, fonts: Path | str, close: bool = False, wide: list[tuple[float, float]] | None = None, natural: bool = False) -> str:
    """The wide picture on a tall screen: a soft copy behind, the film in the middle, title and subtitles above and below.
    `close`: a square picture over the full width; only while a chart, a map or a place name is on it (`wide`) is the wider cut shown."""
    soft = f"scale=108:192:force_original_aspect_ratio=increase,crop=108:192,gblur=sigma=6,eq=brightness=-0.04:saturation={1.0 if natural else 1.45},scale=1080:1920:flags=bicubic[bg]"; end = f"setsar=1,ass={captions}:fontsdir={fonts}"
    if not close: return f"split[a][b];[a]{soft};[b]crop=1440:1080,scale=1080:810:flags=lanczos[fg];[bg][fg]overlay=0:540,{end}"
    if not wide: return f"split[a][b];[a]{soft};[b]crop=1080:1080[fg];[bg][fg]overlay=0:{TOP},{end}"
    when = "+".join(f"between(t\\,{a:.3f}\\,{b - .001:.3f})" for a, b in wide)
    return f"split=3[a][b][c];[a]{soft};[b]crop=1080:1080[fg];[c]crop=1440:1080,scale=1080:810:flags=lanczos[whole];[bg][fg]overlay=0:{TOP}:enable='not({when})'[one];[one][whole]overlay=0:{TOP + 135}:enable='{when}',{end}"


def build(v: dict[str, Any], picture: Path, sound: Path, voice: Path, out: Path, credit: str, fonts: Path, long: bool = False) -> list[dict[str, Any]]:
    """Make every part. Returns, for each, its plan and finished files."""
    from documentary_v2 import graphics, storyboard as B
    at = long_points(v) if long else cut_points(v); n = len(at) - 1; made = []; close, quick = close_up(), quick_open(); names = [scene(v, a, b) for a, b in zip(at, at[1:])]
    for k, (a, b) in enumerate(zip(at, at[1:]), 1):
        p = {**clip_plan(v, a, b, k, n), "next": names[k] if k < (S.CLIPS_PER_MAIN if long else n) else ""}; shown = S.CLIPS_PER_MAIN if long else n; p["parts"] = shown; p["whole"] = long; p["quick"] = quick; d = out / p["id"]; d.mkdir(parents=True, exist_ok=True); start, long = p["first"] / p["fps"], p["duration"]; video = d / f"{p['id']}.mp4"
        B.write_ass(p, p["scene"] or v["title"], credit, d / "captions.ass", badge=badge(v, k, shown, quick), close=close); subs = B.write_subtitles(p, d)
        last = p["first"] + p["frames"]; lively = pace.bright_start(v["shots"], p["fps"], p["first"], last) + pace.moves(v["shots"], [x["start"] for x in v["lines"]], p["fps"], p["first"], last, (v["width"], v["height"]), quick, lively_open()) + pace.rush(v["shots"], p["first"], last, (v["width"], v["height"]))
        size, film = (v["width"], v["height"]), bool(v.get("filmic")); colours = filmic.natural(size) if film else pace.vivid(size, p["fps"]) + pace.depth(size, p["fps"]); lively = pace.bright_start(v["shots"], p["fps"], p["first"], last) if film else lively
        graph = f"[0:v]trim=start_frame={p['first']}:end_frame={p['first'] + p['frames']},setpts=PTS-STARTPTS,{colours}{lively}{look(d / 'captions.ass', fonts, close, p['charts'], film)}[v];[1:a]atrim={start:.4f}:{start + long:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,afade=t=out:st={max(0, long - .25):.3f}:d=0.25[s]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-i", str(sound), "-filter_complex", graph, "-map", "[v]", "-map", "[s]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "8M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-r", str(p["fps"]), "-frames:v", str(p["frames"]), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{long:.4f}", "-movflags", "+faststart", str(video)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.4f}", "-t", f"{long:.4f}", "-i", str(voice), str(d / "voice.wav")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{graphics.best_moment(picture, v, d, start, start + long):.2f}", "-i", str(picture), "-vf", (filmic.natural(size) if film else pace.vivid(size, p["fps"]))[:-1], "-frames:v", "1", str(d / "still.png")], check=True)
        made.append({"plan": p, "video": video, "thumb": graphics.make_thumbnail(d / "still.png", graphics.poster_words(p["scene"] or v["title"], f"Part {k}/{shown}") if close else f"{p['scene'] or v['title']} Part {k}/{shown}", d / f"{p['id']}.jpg", portrait=True), "subs": subs, "voice": d / "voice.wav"})
    return made
