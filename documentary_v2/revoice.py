"""Speak a finished documentary again with corrected pronunciation. The 3D picture is kept, so nothing is rendered.

`build` makes the corrected files beside the old ones and checks them. `apply` cancels posts of the old files that are
still in the future and puts the corrected videos back in the review queue: the owner has to approve what will be posted.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from documentary_v2 import auto_producer as A, media_checks as M, packs, parts, standards as S, storyboard as B, voice
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso


def spoken_at(srt: str) -> list[tuple[float, float]]:
    """Start and end of every spoken line, from the Urdu subtitle file of the finished video."""
    sec = lambda t: sum(float(x) * k for x, k in zip(t.replace(",", ".").split(":"), (3600, 60, 1)))
    return [(sec(a), sec(b)) for a, b in re.findall(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})", srt)]


def fit(text: str, wav: Path, seconds: float) -> dict[str, Any]:
    """Speak a line so that it lasts exactly as long as before: first by the voice's own pace, the rest by a tiny stretch."""
    k = voice.say(text, wav); rate = round((k["duration"] / seconds - 1) * 100)
    if abs(rate) > 1: k = voice.say(text, wav, rate=max(-14, min(18, rate)))
    pace = k["duration"] / seconds
    if not .85 < pace < 1.18: raise RuntimeError(f"The new voice does not fit the old picture ({pace:.2f}): {text}")
    tmp = wav.with_suffix(".fit.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", f"atempo={pace:.5f},apad", "-t", f"{seconds:.4f}", "-ar", "48000", "-ac", "1", str(tmp)], check=True); tmp.replace(wav)
    return {**k, "duration": seconds, "marks": []}


def build(pid: str, pack: dict[str, Any], work: Path, version: int) -> list[dict[str, Any]]:
    tag = f"doc-v2-{pid}"; A.download(tag, "*.mp4", work); jobs = [("main", "main", pack["chapters"])] + [(f"short-{i:02d}", "short", [s]) for i, s in enumerate(pack["shorts"], 1)]; made = []
    def finish(name: str, sound: Path, cut: str, script: str, spoken: Path) -> None:
        old, new = work / f"{name}.mp4", work / f"{name}_v{version}.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(old), "-i", str(sound), "-map", "0:v", "-map", "1:a", *(["-af", cut] if cut else []), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(new)], check=True)
        a, clear = M.analyse(new), (True, "part") if name.startswith("part") else M.narration_clarity(spoken, script); bad = [x for x, ok in (("damaged", not a["decode_errors"]), ("sound length", a["av_gap"] <= .15), ("silence", not a["silence"]), ("loudness", -12 <= a["lufs"] <= -7), (f"clarity {clear[1]}", clear[0] is not False)) if not ok]
        print(f"[revoice] {name}: {a['lufs']} LUFS, gap {a['av_gap']:.2f}s, {clear[1]}", bad or "passed", flush=True)
        if bad: raise RuntimeError(f"{name}: {', '.join(bad)}")
        made.append({"id": name, "file": new})
    for name, mode, sections in jobs:
        srt = (Path(A.SUBS) / pid / f"{name}_subtitles_ur.srt").read_text(encoding="utf-8"); at = spoken_at(srt); out = work / "out" / name; audio = work / "bundle" / "audio" / name; audio.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
        if len(at) != sum(len(c["lines"]) for c in sections): raise RuntimeError(f"{name}: the script and the subtitles do not have the same lines")
        k = iter(at); clips = [[fit(x["ur"], audio / f"{i:02d}_{j:02d}.wav", (t := next(k))[1] - t[0]) for j, x in enumerate(c["lines"])] for i, c in enumerate(sections)]
        gaps = [b[0] - a[1] for a, b in zip(at, at[1:])]; v = B.layout(sections, mode, {"clips": clips, "gap": min(gaps) - B.GAP[mode], "rate": 0}); v["id"] = name
        for x, (s, e) in zip(v["lines"], at):
            if abs(x["start"] - s) > .06: raise RuntimeError(f"{name}: timing could not be restored ({x['start']:.2f} and {s:.2f})")
            x["start"], x["end"] = s, e
        frames = M.analyse(work / f"{name}.mp4")["frames"]
        if abs(frames - v["frames"]) > 2: raise RuntimeError(f"{name}: {frames} frames, expected {v['frames']}")
        A.soundtrack(pack, v, work, out); script = " ".join(x["ur"] for x in v["lines"]); finish(name, out / "mix.wav", "", script, out / "voice.wav")
        if mode == "main":
            cuts = parts.cut_points(v)
            for n, (a, b) in enumerate(zip(cuts, cuts[1:]), 1): p = parts.clip_plan(v, a, b, n, len(cuts) - 1); s, long = p["first"] / p["fps"], p["duration"]; finish(p["id"], out / "mix.wav", f"atrim={s:.4f}:{s + long:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,afade=t=out:st={max(0, long - .25):.3f}:d=0.25", script, out / "voice.wav")
    A.upload(tag, *[m["file"] for m in made])
    for m in made: A.verify_url(f"{S.RELEASE_BASE}{tag}/{m['file'].name}", m["file"].stat().st_size)
    return made


def cancel_facebook(row: dict[str, Any]) -> None:
    """Take a post back that Facebook has not published yet."""
    import os
    import requests
    from bot import publish
    if datetime.fromisoformat(row["publish_at"]) < datetime.now(timezone.utc) + timedelta(minutes=5): raise RuntimeError(f"{row['key']} is already out or about to be")
    r = requests.delete(f"https://graph.facebook.com/v21.0/{row['url'].rstrip('/').rsplit('/', 1)[1]}", params={"access_token": publish._fb_page_token(os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"])}, timeout=60)
    if not (r.ok and r.json().get("success")): raise RuntimeError(f"Facebook refused to cancel {row['key']}: HTTP {r.status_code}")


def apply(pid: str, version: int) -> None:
    from documentary_v2.publisher import LOG, mark
    mine = lambda i: i == pid or i.startswith(pid + "-"); gone = []
    for r in A.load(A.DATA / LOG, []):
        if mine(r["production_id"]) and r["platform"] == "facebook" and r["status"] == "scheduled": cancel_facebook(r); gone.append(r["key"]); print(f"[revoice] cancelled {r['key']}")
    def change() -> None:
        for r in A.load(A.DATA / LOG, []):
            if r["key"] in gone or (mine(r["production_id"]) and r["status"] in ("pending", "paused")): mark(A.DATA, r["key"], status="withdrawn", url="", error="Voice corrected; waiting for a new approval")
        rows = A.load(A.DATA / "review_queue.json", [])
        for i in rows:
            if mine(i["production_id"]) and i.get("voice_version", 1) < version and i["status"] in ("approved", "ready_for_review"):
                name = "main" if i["mode"] == "main" else i["production_id"][len(pid) + 1:]
                i.setdefault("decision_history", []).append({"production_id": i["production_id"], "action": "voice_corrected", "reviewer": "studio", "notes": "The voice was corrected. Please approve this version.", "timestamp": utc_now_iso()})
                i.update(video_url=f"{S.RELEASE_BASE}doc-v2-{pid}/{name}_v{version}.mp4", status="ready_for_review", voice_version=version)
        atomic_write_json(A.DATA / "review_queue.json", rows)
    A.with_state(change, f"doc-v2: corrected voice of {pid} ready for review")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("command", choices=("build", "apply")); ap.add_argument("--pid", required=True); ap.add_argument("--version", type=int, default=2); ap.add_argument("--work", default="/tmp/revoice"); a = ap.parse_args()
    if a.command == "apply": apply(a.pid, a.version); sys.exit(0)
    item = next(i for i in json.loads((A.DATA / "review_queue.json").read_text(encoding="utf-8")) if i["production_id"] == a.pid); w = Path(a.work); w.mkdir(parents=True, exist_ok=True)
    build(a.pid, next(p for p in packs.load_all(A.DATA / "packs") if p["id"] == item["pack_id"]), w, a.version)
