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


@functools.lru_cache(maxsize=4)
def _vignette(size: tuple[int, int]) -> Image.Image:
    g = Image.radial_gradient("L").resize(size, Image.BICUBIC)
    return Image.merge("RGB", [g.point(lambda v: 255 - int(max(0, v - 90) * .52))] * 3)


CURVE = [min(255, max(0, int(255 * ((x / 255) + .16 * ((x / 255) - .42) * 4 * (x / 255) * (1 - x / 255))))) for x in range(256)] * 3


def grade(im: Image.Image, fade: float = 1.0) -> Image.Image:
    """Filmic finishing: contrast curve, colour, soft highlight bloom, vignette and fades."""
    im = ImageEnhance.Color(im.convert("RGB").point(CURVE)).enhance(1.52)
    small = im.resize((im.width // 4, im.height // 4), Image.BILINEAR).point(lambda v: int(max(0, v - 178) * .62)).filter(ImageFilter.GaussianBlur(im.height / 130))
    im = ImageChops.multiply(ImageChops.screen(im, small.resize(im.size, Image.BILINEAR)), _vignette(im.size))
    return im if fade >= .999 else ImageEnhance.Brightness(im).enhance(max(0.0, fade))


def shard_range(total: int, shard: int, shards: int) -> tuple[int, int]:
    return total * shard // shards, total * (shard + 1) // shards


def fade_at(shot: dict[str, Any], f: int, fps: int) -> float:
    k = 1.0
    if shot.get("fade_in"): k = min(k, (f + 1) / (shot["fade_in"] * fps))
    if shot.get("fade_out"): k = min(k, (shot["frames"] - f) / (shot["fade_out"] * fps))
    return min(1.0, k)


def render(plan: dict[str, Any], a: int, b: int, out: Path, deadline: float | None = None) -> int:
    """Render global frames [a, b); returns how many are still missing."""
    import bpy
    from documentary_v2 import scenes
    out.mkdir(parents=True, exist_ok=True); start = 0; missing = 0
    for shot in plan["shots"]:
        n = shot["frames"]; todo = [f for f in range(max(a, start), min(b, start + n)) if not valid_frame(out / f"f_{f:06d}.jpg")]
        if todo:
            stage = scenes.build(shot, n, plan["fps"], plan["width"], plan["height"], out / "cache")
            t0, done = time.time(), 0
            for f in todo:
                if deadline and time.time() > deadline: missing += len(todo) - done; break
                stage.update(f - start); raw = out / "raw.png"
                bpy.context.scene.render.filepath = str(raw); bpy.ops.render.render(write_still=True)
                tmp = out / f"f_{f:06d}.tmp.jpg"
                grade(Image.open(raw), fade_at(shot, f - start, plan["fps"])).save(tmp, quality=96, subsampling=0); tmp.replace(out / f"f_{f:06d}.jpg"); done += 1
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
