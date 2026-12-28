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

from documentary_v2 import figures, pace, standards as S

TOP = 490          # where the square picture begins on the tall screen; it is 1080 high


def cut_points(v: dict[str, Any], n: int = S.CLIPS_PER_MAIN) -> list[float]:
    """n + 1 times. Chooses the pauses that give the most even parts, preferring a new chapter."""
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
    lines, total = v["lines"], v["duration"]; pauses = [(a["end"] + b["start"]) / 2 for a, b in zip(lines, lines[1:])]; n = round(total / 50); at = [0.0]
    for k in range(n - 1):
        want = at[-1] + (total - at[-1]) / (n - k); fit = [p for p in pauses if S.CLIP_MIN_SECONDS + 1 <= p - at[-1] <= S.CLIP_MAX_SECONDS - 1]
        if not fit: raise RuntimeError("The long documentary cannot be cut into parts between sentences.")
        at.append(min(fit, key=lambda p: abs(p - want)))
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
    return {"id": f"part-{k:02d}", "mode": "clip", "part": k, "parts": n, "width": w, "height": h, "fps": v["fps"], "first": first, "frames": last - first, "duration": (last - first) / v["fps"], "lines": lines, "cues": cues, "chapter_starts": [0.0], "chapter_titles": [""], "scene": scene(v, a, b), "next": "", "charts": figures.charts(v["shots"], v["fps"], first, last), "voice_engines": v["voice_engines"], "title": v["title"]}


def close_up(pid: str = "") -> bool:
    """The larger picture, the first words in big letters and the short poster words, which the owner approved. `pid` is a finished film: it keeps
    the layout it was made with, so films from before `close_up_since` answer no."""
    p = Path("data/doc_v2/new_look.json"); look = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}; made = re.search(r"-(\d{8})-", pid)
    return look.get("close_up") is True and not (made and made[1] < str(look.get("close_up_since", "")))


def look(captions: Path, fonts: Path | str, close: bool = False, wide: list[tuple[float, float]] | None = None) -> str:
    """The wide picture on a tall screen: a soft copy behind, the film in the middle, title and subtitles above and below.
    `close`: a square picture over the full width; only while a chart, a map or a place name is on it (`wide`) is the wider cut shown."""
    soft = "scale=108:192:force_original_aspect_ratio=increase,crop=108:192,gblur=sigma=6,eq=brightness=-0.04:saturation=1.45,scale=1080:1920:flags=bicubic[bg]"; end = f"setsar=1,ass={captions}:fontsdir={fonts}"
    if not close: return f"split[a][b];[a]{soft};[b]crop=1440:1080,scale=1080:810:flags=lanczos[fg];[bg][fg]overlay=0:540,{end}"
    if not wide: return f"split[a][b];[a]{soft};[b]crop=1080:1080[fg];[bg][fg]overlay=0:{TOP},{end}"
    when = "+".join(f"between(t\\,{a:.3f}\\,{b - .001:.3f})" for a, b in wide)
    return f"split=3[a][b][c];[a]{soft};[b]crop=1080:1080[fg];[c]crop=1440:1080,scale=1080:810:flags=lanczos[whole];[bg][fg]overlay=0:{TOP}:enable='not({when})'[one];[one][whole]overlay=0:{TOP + 135}:enable='{when}',{end}"


def build(v: dict[str, Any], picture: Path, sound: Path, voice: Path, out: Path, credit: str, fonts: Path, long: bool = False) -> list[dict[str, Any]]:
    """Make every part. Returns, for each, its plan and finished files."""
    from documentary_v2 import graphics, storyboard as B
    at = long_points(v) if long else cut_points(v); n = len(at) - 1; made = []; close = close_up(); names = [scene(v, a, b) for a, b in zip(at, at[1:])]
    for k, (a, b) in enumerate(zip(at, at[1:]), 1):
        p = {**clip_plan(v, a, b, k, n), "next": names[k] if k < (S.CLIPS_PER_MAIN if long else n) else ""}; shown = S.CLIPS_PER_MAIN if long else n; p["parts"] = shown; p["whole"] = long; d = out / p["id"]; d.mkdir(parents=True, exist_ok=True); start, long = p["first"] / p["fps"], p["duration"]; video = d / f"{p['id']}.mp4"
        B.write_ass(p, p["scene"] or v["title"], credit, d / "captions.ass", badge=f"Part {k}/{shown}", close=close); subs = B.write_subtitles(p, d)
        last = p["first"] + p["frames"]; lively = pace.bright_start(v["shots"], p["fps"], p["first"], last) + pace.moves(v["shots"], [x["start"] for x in v["lines"]], p["fps"], p["first"], last, (v["width"], v["height"])) + pace.rush(v["shots"], p["first"], last, (v["width"], v["height"]))
        graph = f"[0:v]trim=start_frame={p['first']}:end_frame={p['first'] + p['frames']},setpts=PTS-STARTPTS,{pace.vivid((v['width'], v['height']), p['fps'])}{pace.depth((v['width'], v['height']), p['fps'])}{lively}{look(d / 'captions.ass', fonts, close, p['charts'])}[v];[1:a]atrim={start:.4f}:{start + long:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,afade=t=out:st={max(0, long - .25):.3f}:d=0.25[s]"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-i", str(sound), "-filter_complex", graph, "-map", "[v]", "-map", "[s]", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "8M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-r", str(p["fps"]), "-frames:v", str(p["frames"]), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{long:.4f}", "-movflags", "+faststart", str(video)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.4f}", "-t", f"{long:.4f}", "-i", str(voice), str(d / "voice.wav")], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{graphics.best_moment(picture, v, d, start, start + long):.2f}", "-i", str(picture), "-vf", pace.vivid((v["width"], v["height"]), p["fps"])[:-1], "-frames:v", "1", str(d / "still.png")], check=True)
        made.append({"plan": p, "video": video, "thumb": graphics.make_thumbnail(d / "still.png", graphics.poster_words(p["scene"] or v["title"], f"Part {k}/{shown}") if close else f"{p['scene'] or v['title']} Part {k}/{shown}", d / f"{p['id']}.jpg", portrait=True), "subs": subs, "voice": d / "voice.wav"})
    return made
