"""Render one resumable slice of a production's frames with real Blender (Cycles CPU).

    python -m documentary_v2.render_shard plan.json --shard 3 --shards 14 --out frames/

Finished frames are kept on disk, so a re-run (or a restored cache) renders only what is missing.
The slice is then encoded to a near-lossless MP4 for the assembly job.
"""
from __future__ import annotations

import argparse
import functools
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageEnhance, ImageFilter

from documentary_v2.slicing import shard_range


@functools.lru_cache(maxsize=4)
def _vignette(size: tuple[int, int]) -> Image.Image:
    g = Image.radial_gradient("L").resize(size, Image.BICUBIC)
    return Image.merge("RGB", [g.point(lambda v: 255 - int(max(0, v - 90) * .52))] * 3)


CURVE = [min(255, max(0, int(255 * ((x / 255) + .16 * ((x / 255) - .42) * 4 * (x / 255) * (1 - x / 255))))) for x in range(256)] * 3


def grade(im: Image.Image, fade: float = 1.0, colour: float = 1.52, tint: tuple[float, ...] = (1, 1, 1), credit: str = "", natural: bool = False) -> Image.Image:
    """Filmic finishing: contrast curve, colour, soft highlight bloom, vignette and fades. `tint` is the film's own colour, `credit` names who made a picture.
    `natural` (filmic.py): the colours stay as they were drawn, with a third of the film's own colour; glow and corners are made when the film is put together."""
    if natural:
        im = im.convert("RGB"); im = im if colour == 1 else ImageEnhance.Color(im).enhance(colour); im = im if tuple(tint) == (1, 1, 1) else im.point([min(255, round(v * (1 + (k - 1) / 3))) for k in tint for v in range(256)])
        if credit: write_credit(im, credit)
        return im if fade >= .999 else ImageEnhance.Brightness(im).enhance(max(0.0, fade))
    im = ImageEnhance.Color(im.convert("RGB").point(CURVE)).enhance(colour)
    if tuple(tint) != (1, 1, 1): im = im.point([min(255, round(v * k)) for k in tint for v in range(256)])
    small = im.resize((im.width // 4, im.height // 4), Image.BILINEAR).point(lambda v: int(max(0, v - 178) * .62)).filter(ImageFilter.GaussianBlur(im.height / 130))
    im = ImageChops.multiply(ImageChops.screen(im, small.resize(im.size, Image.BILINEAR)), _vignette(im.size))
    if credit: write_credit(im, credit)
    return im if fade >= .999 else ImageEnhance.Brightness(im).enhance(max(0.0, fade))


def write_credit(im: Image.Image, text: str) -> None:
    """Small, at the top of a wide film, inside the part that phone versions keep, and under the subtitles on a phone film."""
    from PIL import ImageDraw
    from documentary_v2.graphics import font
    W, H = im.size; d = ImageDraw.Draw(im); f = font(max(9, round(min(W, H) * .024)), text="A"); edge = {"font": f, "fill": (235, 230, 220), "stroke_width": max(1, H // 700), "stroke_fill": (12, 10, 8)}
    if W > H: d.text((min(W * .985, W / 2 + H * .655), H * .025), text, anchor="ra", **edge)
    else: d.text((W / 2, H * .795), text, anchor="ma", **edge)


def fade_at(shot: dict[str, Any], f: int, fps: int) -> float:
    k = 1.0
    if shot.get("fade_in"): k = min(k, (f + 1) / (shot["fade_in"] * fps))
    if shot.get("fade_out"): k = min(k, (shot["frames"] - f) / (shot["fade_out"] * fps))
    return min(1.0, k)


ACTED = ("cabin", "control_face")          # skin is not made more colourful than it is

SMALL = 75          # per cent. The finer scenes are drawn smaller and enlarged with care: side by side no difference is seen (castle, 29 December), and a frame takes 37 seconds instead of 65

FILM_SIZE = 60          # the scenes of film_scenes.py, as in the sample of 1 January 2027

SMALL_LONG = (60, 75)      # the same for a film of 18 to 20 minutes, which has to be drawn in one night: finer scenes, and pictures and charts. Compared side by side on 29 December: 33 seconds a frame became 21, 17 became 11, and no difference is seen


def size_of(plan: dict[str, Any], fine: bool) -> int:
    """Per cent of the full size at which a frame of this video is drawn."""
    if plan.get("percent"): return int(plan["percent"])          # a clip for judging a look
    if min(plan["width"], plan["height"]) < 1080: return 100
    return SMALL_LONG[not fine] if plan.get("filmic") or sum(x["frames"] for x in plan["shots"]) > 900 * plan["fps"] else SMALL if fine else 100


def full_size(im: Image.Image, w: int, h: int) -> Image.Image:
    im = im.convert("RGB"); return im if im.size == (w, h) else im.resize((w, h), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 70, 2))


def render(plan: dict[str, Any], a: int, b: int, out: Path, deadline: float | None = None) -> int:
    """Render global frames [a, b); returns how many are still missing."""
    import bpy
    from documentary_v2 import cinema, filmic, scenes
    from documentary_v2.packs import FILM_SCENES
    from documentary_v2.finer import finish, needs
    out.mkdir(parents=True, exist_ok=True); start = 0; missing = 0
    for shot in plan["shots"]:
        n = shot["frames"]; todo = [f for f in range(max(a, start), min(b, start + n)) if not valid_frame(out / f"f_{f:06d}.jpg")]
        if todo:
            fine = bool((shot.get("params") or {}).get("fine")) and not shot["scene"].startswith("pic_")
            begin, whole = shot.get("of") or (0, n); stage = scenes.build(shot, whole, plan["fps"], plan["width"], plan["height"], out / "cache")          # a second camera joins an action that has begun
            film = shot["scene"] in FILM_SCENES; bpy.context.scene.render.resolution_percentage = min(FILM_SIZE, size_of(plan, True)) if film and min(plan["width"], plan["height"]) >= 1080 else size_of(plan, fine)
            t0, done, blurred = time.time(), 0, bool((shot.get("params") or {}).get("blur") or fine and needs(shot).get("cinema"))
            for f in todo:
                if deadline and time.time() > deadline: missing += len(todo) - done; break
                stage.update(f - start + begin) if not blurred else cinema.motion(stage, f - start + begin); raw = out / "raw.png"
                bpy.context.scene.render.filepath = str(raw); bpy.ops.render.render(write_still=True)
                tmp = out / f"f_{f:06d}.tmp.jpg"; big = full_size(Image.open(raw), plan["width"], plan["height"])
                grade(finish(big) if fine or blurred else big, fade_at(shot, f - start, plan["fps"]), 1.0 if shot["scene"].startswith("pic_") else (filmic.FACE_COLOUR if film or shot["scene"] in ACTED else filmic.SCENE_COLOUR) if plan.get("filmic") else 1.18 if shot["scene"] in ACTED else 1.26 if (shot.get("params") or {}).get("person") else 1.52, plan.get("tint") or (1, 1, 1), (shot.get("params") or {}).get("credit", ""), bool(plan.get("filmic"))).save(tmp, quality=96, subsampling=0); tmp.replace(out / f"f_{f:06d}.jpg"); done += 1
            print(f"[render] {shot['id']} {shot['scene']}: {done}/{len(todo)} frames, {(time.time() - t0) / max(1, done):.1f}s each", flush=True)
        start += n
    return missing


def valid_frame(p: Path) -> bool:
    if not p.is_file() or p.stat().st_size < 1500: return False
    with p.open("rb") as fh:
        fh.seek(-2, 2); return fh.read() == b"\xff\xd9"


def encode(out: Path, a: int, b: int, fps: int, target: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-start_number", str(a), "-i", str(out / "f_%06d.jpg"), "-frames:v", str(b - a),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-g", str(fps), "-video_track_timescale", "24000", str(target)], check=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("--shard", type=int, required=True); ap.add_argument("--shards", type=int, required=True); ap.add_argument("--out", required=True); ap.add_argument("--minutes", type=float, default=300)
    x = ap.parse_args(argv); plan = json.loads(Path(x.plan).read_text(encoding="utf-8")); out = Path(x.out)
    a, b = shard_range(sum(s["frames"] for s in plan["shots"]), x.shard, x.shards)
    missing = render(plan, a, b, out, time.time() + x.minutes * 60)
    if missing: print(f"[render] {missing} frames left; re-run resumes from here."); return 75
    encode(out, a, b, plan["fps"], out / f"part_{x.shard:03d}.mp4"); print(f"[render] shard {x.shard} complete: frames {a}-{b - 1}"); return 0


if __name__ == "__main__":
    sys.exit(main())
