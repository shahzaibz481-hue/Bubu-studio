"""Join the finished 3D slices of a film that is still rendering, for the dashboard's Test Videos section.

A test video is only something to look at. It lives in its own list, never enters the review
queue, and so can never be approved or published.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def runs(meta: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Finished slices grouped into unbroken stretches, in film order."""
    out: list[list[dict[str, Any]]] = []
    for m in sorted(meta, key=lambda m: m["start"]):
        if m["end"] <= m["start"]: continue
        if out and out[-1][-1]["end"] == m["start"]: out[-1].append(m)
        else: out.append([m])
    return out


def build(v: dict[str, Any], groups: list[list[dict[str, Any]]], work: Path, out: Path, fonts: Path) -> Path:
    """`out` already holds mix.wav and captions.ass for the whole film; each stretch takes its own piece."""
    fps, pieces = v["fps"], []
    for i, g in enumerate(groups):
        a, d = g[0]["start"] / fps, (g[-1]["end"] - g[0]["start"]) / fps; names, piece = out / f"stretch_{i}.txt", out / f"stretch_{i}.mp4"
        names.write_text("".join("file '{}'\n".format((work / "part_{:03d}.mp4".format(m["id"])).resolve()) for m in g))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(names), "-ss", f"{a:.4f}", "-t", f"{d:.4f}", "-i", str(out / "mix.wav"), "-vf", f"setpts=PTS+{a:.4f}/TB,ass={out / 'captions.ass'}:fontsdir={fonts},setpts=PTS-{a:.4f}/TB", "-map", "0:v", "-map", "1:a", "-af", f"afade=t=in:d=0.25,afade=t=out:st={max(0, d - .35):.3f}:d=0.35",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", f"{d:.4f}", str(piece)], check=True)
        pieces.append(piece)
    (out / "pieces.txt").write_text("".join(f"file '{p.resolve()}'\n" for p in pieces)); video = out / "preview.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(out / "pieces.txt"), "-c", "copy", "-movflags", "+faststart", str(video)], check=True)
    return video
