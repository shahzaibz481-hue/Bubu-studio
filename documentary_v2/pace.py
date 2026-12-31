"""What keeps a viewer in the first seconds and after them: no dark opening, a quick move at the start, and a closer
or wider view of the same 3D picture whenever a new sentence begins. Only ffmpeg; nothing is rendered again.
"""
from __future__ import annotations

from typing import Any

from documentary_v2.packs import DATA_SCENES

CLOSE = 1.14            # how much closer the second view is
MIN_VIEW = 2.0          # seconds a view stays at least
OPEN, OPEN_CLOSE = 6.0, 1.3          # with a quick opening: for so many seconds a new view every MIN_VIEW seconds, and how close it goes
LIVELY, CREEP = 1.4, .10          # the livelier opening: a new view every so many seconds, and how far the camera moves in during each of them
LEFT = .4               # seconds of an old picture that are too short to be seen at the start
PUSH = 10               # frames of the quick move at the very start


def vivid(size: tuple[int, int], fps: int) -> str:
    """Bright, many-coloured pictures from any source, black and white photographs too: lighter middle tones, warm light against
    cool shadows, and a slowly moving wash of orange, pink and turquoise light that leaves black black and gives snow, paper and bright sky a little colour instead of plain white."""
    return ("curves=all='0/0 0.2/0.27 0.5/0.61 0.8/0.85 1/0.95',vibrance=intensity=0.35,colorbalance=rh=.10:gh=.03:bh=-.12:rm=.04:bm=-.05,format=gbrp[vivid];"
            f"gradients=s=192x108:c0=0xFF7A1A:c1=0x808080:c2=0xFF3D9A:c3=0x18C8E8:nb_colors=4:type=linear:speed=0.012:seed=7:rate={fps}:x0=0:y0=0:x1=191:y1=107,scale={size[0]}:{size[1]}:flags=bicubic,setsar=1,format=gbrp[light];"
            "[vivid][light]blend=all_mode=softlight:all_opacity=0.7:shortest=1,format=yuv420p,")


def depth(size: tuple[int, int], fps: int) -> str:
    """The HDR look on a normal screen: more detail in shadows and in bright places, and light that glows softly around itself.
    Soft shadows drift slowly over the picture, as from clouds or branches, so that nothing is lit flat."""
    w, h = size[0] // 8, size[1] // 8
    return (f"split=3[hdr][soft][glow];[soft]scale={w}:{h},gblur=sigma={h / 14:.1f},scale={size[0]}:{size[1]}:flags=bicubic,negate[soft];"          # the picture against its own soft negative lifts dark areas and holds bright ones
            f"[glow]scale={w}:{h},curves=all='0/0 0.7/0 1/1',gblur=sigma={h / 20:.1f},scale={size[0]}:{size[1]}:flags=bicubic,format=gbrp[glow];"
            "[hdr][soft]blend=c0_mode=softlight:c0_opacity=0.75:c1_mode=normal:c1_opacity=1:c2_mode=normal:c2_opacity=1,unsharp=13:13:0.8:3:3:0,eq=contrast=1.14:saturation=1.2,format=gbrp[hdr];"
            f"[hdr][glow]blend=all_mode=screen:all_opacity=0.25[lit];gradients=s=192x108:c0=0x3A3A48:c1=0xFFFFFF:c2=0xFFFFFF:c3=0x4A4250:nb_colors=4:type=linear:speed=0.008:seed=3:rate={fps}:x0=10:y0=107:x1=181:y1=0,scale={size[0]}:{size[1]}:flags=bicubic,setsar=1,format=gbrp[shade];"
            "[lit][shade]blend=all_mode=multiply:all_opacity=0.6:shortest=1,format=yuv420p,")


SWEEP = 6               # frames a picture takes to rush out, and the next one to arrive


def sweeps(shots: list[dict[str, Any]], first: int, last: int) -> list[tuple[int, int]]:
    """The cuts that become a fast camera move, with its direction: two of every three, never into or out of a map or a chart, and never through a fade."""
    out, at = [], 0
    for a, b in zip(shots, shots[1:]):
        at += a["frames"]
        if first + 2 * SWEEP < at < last - 2 * SWEEP and not {a["scene"], b["scene"]} & DATA_SCENES and not a.get("fade_out") and not b.get("fade_in"): out.append(at - first)
    return [(c, -1 if k % 3 else 1) for k, c in enumerate(out) if k % 3 != 2]


def rush(shots: list[dict[str, Any]], first: int, last: int, size: tuple[int, int]) -> str:
    """Motion blur and mirrors: the picture rushes sideways into its own mirror image, blurred in the direction it moves, and the next one arrives the same way."""
    cuts = sweeps(shots, first, last)
    if not cuts: return ""
    w, h = size; go = "+".join(f"{d}*(between(n,{c - SWEEP},{c - 1})*pow((n-{c - SWEEP - 1})/{SWEEP},2)-between(n,{c},{c + SWEEP - 1})*pow(({c + SWEEP}-n)/{SWEEP},2))" for c, d in cuts)
    blur = lambda near, far: "+".join(f"between(n,{c - far},{c - near - 1})+between(n,{c + near},{c + far - 1})" for c, _ in cuts)
    return (f"split=3[m0][m1][m2];[m0]hflip[m0];[m2]hflip[m2];[m0][m1][m2]hstack=inputs=3,crop={w}:{h}:x='{w}+{w * .7:.0f}*({go})':y=0,"
            f"dblur=angle=0:radius={w // 16}:enable='{blur(0, 3)}',dblur=angle=0:radius={w // 48}:enable='{blur(3, SWEEP)}',setsar=1,")


def dark_frames(shots: list[dict[str, Any]], fps: float, first: int, last: int) -> int:
    """How many frames after `first` still belong to a fade from or to black."""
    at, dark = 0, set()
    for s in shots:
        end = at + s["frames"]; dark |= set(range(at, at + round(s.get("fade_in", 0) * fps))) if s.get("fade_in") else set(); dark |= set(range(end - round(s.get("fade_out", 0) * fps), end)) if s.get("fade_out") else set(); at = end
    n = 0
    while first + n < last - 1 and first + n in dark: n += 1
    if n > 2 * fps: return 0
    return next((c - first for c in cuts(shots) if first + n < c <= first + LEFT * fps and c < last - 1), n)          # a cut just before a new picture left a blink of the old one: a church at night was the first frame of a part about banknotes


def cuts(shots: list[dict[str, Any]]) -> list[int]:
    """The frames at which a new picture begins."""
    at, out = 0, []
    for s in shots: at += s["frames"]; out.append(at)
    return out[:-1]


def bright_start(shots: list[dict[str, Any]], fps: float, first: int, last: int) -> str:
    """The first frame is the cover on most platforms and the first thing seen in the feed: hold the first bright one instead."""
    n = dark_frames(shots, fps, first, last)
    return f"trim=start_frame={n},setpts=PTS-STARTPTS,tpad=start={n}:start_mode=clone," if n else ""


def views(shots: list[dict[str, Any]], starts: list[float], fps: float, first: int, last: int, quick: bool = False, lively: bool = False) -> list[tuple[int, int]]:
    """Frame ranges shown closer. `quick`: in the first seconds the view also changes in the middle of a sentence. Maps, charts and timelines always stay whole, so that nothing written on them is cut."""
    spans, at = [], 0
    for s in shots: spans.append((at, at + s["frames"], s["scene"] in DATA_SCENES)); at += s["frames"]
    marks = [first]
    step = LIVELY if quick and lively else MIN_VIEW; beats = {first + round(k * step * fps) for k in range(1, int(OPEN / step + .01) + 1)} if quick else set()
    for x in sorted({round(t * fps) for t in starts} | {a for a, _, _ in spans} | beats):
        if first < x < last and x - marks[-1] >= (step if x <= first + OPEN * fps else MIN_VIEW) * fps - 1: marks.append(x)
    out = []
    for k, (a, b) in enumerate(zip(marks, [*marks[1:], last])):
        if k % 2:       # every second view is the closer one
            for s, e, flat in spans:
                lo, hi = max(a, s), min(b, e)
                if hi > lo and not flat: out.append((lo - first, hi - first))
    return out


def moves(shots: list[dict[str, Any]], starts: list[float], fps: int, first: int, last: int, size: tuple[int, int], quick: bool = False, lively: bool = False) -> str:
    """A zoompan filter for the whole video. Empty when the video is only maps and charts."""
    close = views(shots, starts, fps, first, last, quick, lively); at, flat = 0, False
    for s in shots:
        if at <= first < at + s["frames"]: flat = s["scene"] in DATA_SCENES
        at += s["frames"]
    z = "+".join(f"between(on,{a},{b - 1})" for a, b in close) or "0"; push = "" if flat else f"+{CLOSE - 1:.2f}*max(0,1-on/{PUSH})"
    if quick and (near := [(a, b) for a, b in close if a < OPEN * fps]): push += f"+{OPEN_CLOSE - CLOSE:.2f}*(" + "+".join(f"between(on,{a},{b - 1})" for a, b in near) + ")"
    if quick and lively and not flat: push += f"+{CREEP:.2f}*lt(on,{round(OPEN * fps)})*mod(on,{LIVELY * fps:.1f})/{LIVELY * fps:.1f}"
    if not close and flat: return ""
    return f"zoompan=z='1+{CLOSE - 1:.2f}*min(1,{z}){push}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={size[0]}x{size[1]}:fps={fps},setsar=1,"
