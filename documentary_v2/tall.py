"""The whole documentary for a phone screen, for Facebook.

Facebook shows every video as a Reel, so a wide film becomes a small picture in a tall, blurred frame. This makes one tall
film out of the six finished parts: their picture without the part titles, one title per chapter, and the film's own sound.

    python -m documentary_v2.tall --pid <production> [--version 2]     # for a film that is finished already
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from documentary_v2 import parts, standards as S

NAME = "facebook"          # the file is called facebook.mp4, or facebook_v2.mp4 for a corrected voice
PICTURE = "crop=1080:810:0:540"          # where `parts.look` puts the film's picture
CLOSE = f"crop=1080:1080:0:{parts.TOP}"          # and the larger one, which carries its subtitles already


def cues_of(vtt: str) -> list[dict[str, Any]]:
    """Start, end and words of every subtitle in a WebVTT file."""
    sec = lambda t: sum(float(x) * k for x, k in zip(t.split(":"), (3600, 60, 1)))
    return [{"start": sec(a), "end": sec(b), "text": " ".join(words.split())} for a, b, words in re.findall(r"(\d\d:\d\d:\d\d\.\d{3}) --> (\d\d:\d\d:\d\d\.\d{3})[^\n]*\n(.+?)(?:\n\n|\Z)", vtt, re.S)]


def frames_of(video: Path) -> int:
    return int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True).stdout.strip().strip(","))


def make(films: list[tuple[Path, str]], sound: Path, chapters: list[dict[str, Any]], subject: str, credit: str, out: Path, fps: int = 24, close: bool | None = None) -> Path:
    """`films`: every part with the text of its English subtitle file. `chapters`: start and title. `sound`: any file with the whole film's sound."""
    from documentary_v2 import graphics, storyboard as B
    cues, at, close = [], 0, parts.close_up() if close is None else close
    for video, vtt in films: cues += [{**c, "start": c["start"] + at / fps, "end": c["end"] + at / fps} for c in cues_of(vtt)]; at += frames_of(video)
    long = at / fps; plan = {"mode": "clip", "width": 1080, "height": 1920, "duration": long, "cues": [] if close else cues, "next": "", "part": 1, "parts": 1}; ass = B.write_ass(plan, "", credit, out.with_suffix(".ass"), badge=subject[:24])
    from PIL import Image, ImageDraw
    d, f = ImageDraw.Draw(Image.new("L", (8, 8))), graphics.font(80, text="A"); two = lambda name: r"\N".join(graphics.wrap(name, f, 900, d)[:2])
    clock = lambda x: f"{int(x // 3600)}:{int(x // 60 % 60):02d}:{x % 60:05.2f}"; names = [c for c in chapters if c.get("title")]; ends = [*(c["start"] for c in names[1:]), long - 3.0]
    ass.write_text(ass.read_text(encoding="utf-8") + "".join(f"Dialogue: 1,{clock(c['start'])},{clock(min(e, long - 3))},Title,,0,0,0,,{two(c['title'])}\n" for c, e in zip(names, ends) if c["start"] < long - 3), encoding="utf-8")
    n = len(films); look = f"split[a][b];[a]scale=108:192:force_original_aspect_ratio=increase,crop=108:192,gblur=sigma=6,eq=brightness=-0.04:saturation=1.45,scale=1080:1920:flags=bicubic[bg];[bg][b]overlay=0:{parts.TOP if close else 540},setsar=1,ass={ass}:fontsdir={graphics.ASSETS}"
    graph = "".join(f"[{i}:v]{CLOSE if close else PICTURE},setpts=PTS-STARTPTS[p{i}];" for i in range(n)) + "".join(f"[p{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,{look}[v]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *[x for v, _ in films for x in ("-i", str(v))], "-i", str(sound), "-filter_complex", graph, "-map", "[v]", "-map", f"{n}:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "7M" if long < 600 else "4M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{long:.4f}", "-movflags", "+faststart", str(out)], check=True)
    return out


def faults(video: Path, seconds: float) -> list[str]:
    """What is wrong with the finished file; empty when it may be posted."""
    from documentary_v2 import media_checks as M
    a = M.analyse(video); size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip(); return [x for x, ok in (("damaged", not a["decode_errors"]), ("size", size == "1080,1920"), ("length", abs(a["frames"] / 24 - seconds) < .5), ("sound length", a["av_gap"] <= .15), ("silence", not a["silence"]), ("loudness", -12 <= a["lufs"] <= -7)) if not ok]


def main() -> int:
    from documentary_v2 import auto_producer as A
    from documentary_v2.checkpoint_manager import atomic_write_json
    ap = argparse.ArgumentParser(); ap.add_argument("--pid", required=True); ap.add_argument("--version", type=int, default=1); ap.add_argument("--work", default="/tmp/tall"); a = ap.parse_args()
    work, end, tag = Path(a.work), "" if a.version == 1 else f"_v{a.version}", f"doc-v2-{a.pid}"; rows = json.loads((A.DATA / "review_queue.json").read_text(encoding="utf-8")); item = next(i for i in rows if i["production_id"] == a.pid)
    names = [f"part-{k:02d}" for k in range(1, S.CLIPS_PER_MAIN + 1)]
    for n in ("main", *names): A.download(tag, f"{n}{end}.mp4", work)
    subs = Path(A.SUBS) / a.pid; pack = next(p for p in A.packs.load_all(A.DATA / "packs") if p["id"] == item["pack_id"])
    out = make([(work / f"{n}{end}.mp4", (subs / f"{n}_subtitles_en.vtt").read_text(encoding="utf-8")) for n in names], work / f"main{end}.mp4", item["chapters"], pack["subject"], "", work / f"{NAME}{end}.mp4", item["fps"], parts.close_up(a.pid)); bad = faults(out, item["duration_seconds"]); print(f"[tall] {out.name}: {out.stat().st_size / 1048576:.0f} MB", bad or "passed")
    if bad: return 1
    A.upload(tag, out); url = f"{S.RELEASE_BASE}{tag}/{out.name}"; A.verify_url(url, out.stat().st_size)
    def keep() -> None:
        rows = A.load(A.DATA / "review_queue.json", [])
        for i in rows:
            if i["production_id"] == a.pid: i["tall_video_url"] = url
        atomic_write_json(A.DATA / "review_queue.json", rows)
    A.with_state(keep, f"doc-v2: tall film for Facebook {a.pid}"); return 0


if __name__ == "__main__": sys.exit(main())
