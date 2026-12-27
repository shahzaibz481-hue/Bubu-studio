"""What keeps a viewer in the first seconds and after them: no dark opening, a quick move at the start, and a closer
or wider view of the same 3D picture whenever a new sentence begins. Only ffmpeg; nothing is rendered again.
"""
from __future__ import annotations

from typing import Any

from documentary_v2.packs import DATA_SCENES

CLOSE = 1.14            # how much closer the second view is
MIN_VIEW = 2.0          # seconds a view stays at least
PUSH = 10               # frames of the quick move at the very start


def vivid(size: tuple[int, int], fps: int) -> str:
    """Bright, many-coloured pictures from any source, black and white photographs too: lighter middle tones, warm light against
    cool shadows, and a slowly moving wash of orange, pink and turquoise light that leaves black black and gives snow, paper and bright sky a little colour instead of plain white."""
    return ("curves=all='0/0 0.2/0.27 0.5/0.61 0.8/0.85 1/0.95',vibrance=intensity=0.35,colorbalance=rh=.10:gh=.03:bh=-.12:rm=.04:bm=-.05,format=gbrp[vivid];"
            f"gradients=s=192x108:c0=0xFF7A1A:c1=0x808080:c2=0xFF3D9A:c3=0x18C8E8:nb_colors=4:type=linear:speed=0.012:seed=7:rate={fps}:x0=0:y0=0:x1=191:y1=107,scale={size[0]}:{size[1]}:flags=bicubic,setsar=1,format=gbrp[light];"
            "[vivid][light]blend=all_mode=softlight:all_opacity=0.7:shortest=1,format=yuv420p,")


def dark_frames(shots: list[dict[str, Any]], fps: float, first: int, last: int) -> int:
    """How many frames after `first` still belong to a fade from or to black."""
    at, dark = 0, set()
    for s in shots:
        end = at + s["frames"]; dark |= set(range(at, at + round(s.get("fade_in", 0) * fps))) if s.get("fade_in") else set(); dark |= set(range(end - round(s.get("fade_out", 0) * fps), end)) if s.get("fade_out") else set(); at = end
    n = 0
    while first + n < last - 1 and first + n in dark: n += 1
    return n if n <= 2 * fps else 0


def bright_start(shots: list[dict[str, Any]], fps: float, first: int, last: int) -> str:
    """The first frame is the cover on most platforms and the first thing seen in the feed: hold the first bright one instead."""
    n = dark_frames(shots, fps, first, last)
    return f"trim=start_frame={n},setpts=PTS-STARTPTS,tpad=start={n}:start_mode=clone," if n else ""


def views(shots: list[dict[str, Any]], starts: list[float], fps: float, first: int, last: int) -> list[tuple[int, int]]:
    """Frame ranges shown closer. Maps, charts and timelines always stay whole, so that nothing written on them is cut."""
    spans, at = [], 0
    for s in shots: spans.append((at, at + s["frames"], s["scene"] in DATA_SCENES)); at += s["frames"]
    marks = [first]
    for x in sorted({round(t * fps) for t in starts} | {a for a, _, _ in spans}):
        if first < x < last and x - marks[-1] >= MIN_VIEW * fps: marks.append(x)
    out = []
    for k, (a, b) in enumerate(zip(marks, [*marks[1:], last])):
        if k % 2:       # every second view is the closer one
            for s, e, flat in spans:
                lo, hi = max(a, s), min(b, e)
                if hi > lo and not flat: out.append((lo - first, hi - first))
    return out


def moves(shots: list[dict[str, Any]], starts: list[float], fps: int, first: int, last: int, size: tuple[int, int]) -> str:
    """A zoompan filter for the whole video. Empty when the video is only maps and charts."""
    close = views(shots, starts, fps, first, last); at, flat = 0, False
    for s in shots:
        if at <= first < at + s["frames"]: flat = s["scene"] in DATA_SCENES
        at += s["frames"]
    z = "+".join(f"between(on,{a},{b - 1})" for a, b in close) or "0"; push = "" if flat else f"+{CLOSE - 1:.2f}*max(0,1-on/{PUSH})"
    if not close and flat: return ""
    return f"zoompan=z='1+{CLOSE - 1:.2f}*min(1,{z}){push}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={size[0]}x{size[1]}:fps={fps},setsar=1,"
