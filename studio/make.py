#!/usr/bin/env python3
"""Dudi Dam Dam studio CLI.

  python3 make.py render  story.json --format long  --out main.mp4
  python3 make.py render  story.json --format short --scenes 2-4 --out short1.mp4
  python3 make.py sheet   story.json --format short --out review.png      # Director review frames
  python3 make.py thumb   story.json --t 9.5 --title "RED BALLOON!" --out thumb.jpg
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["render", "sheet", "thumb"])
    ap.add_argument("story")
    ap.add_argument("--format", default="long", choices=["long", "short"])
    ap.add_argument("--scenes", default=None, help="e.g. 2-4 (1-based, inclusive)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--t", type=float, default=None)
    ap.add_argument("--title", default=None)
    a = ap.parse_args()
    story = json.load(open(a.story))
    rng = tuple(int(x) for x in a.scenes.split("-")) if a.scenes else None
    t0 = time.time()
    if a.cmd == "render":
        dur = engine.render(story, a.out, a.format, rng)
        print(f"rendered {a.out}: {dur:.1f}s video in {time.time() - t0:.0f}s")
    elif a.cmd == "sheet":
        engine.contact_sheet(story, a.out, a.format, rng)
        print("sheet", a.out)
    else:
        png = a.out.rsplit(".", 1)[0] + ".png"
        T = a.t if a.t is not None else 6.0
        engine.still(story, T, png, "long", size=(1280, 720), scene_range=rng, title=a.title)
        if a.out.lower().endswith((".jpg", ".jpeg")):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", png, "-q:v", "3", a.out], check=True)
            os.remove(png)
        print("thumb", a.out)


if __name__ == "__main__":
    main()
