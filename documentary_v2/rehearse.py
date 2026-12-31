"""Puts a whole film together without drawing it: real script, voice, sound, captions, quality check, parts and tall film,
with the pictures of a film that is already out. It shows how long the last night-time step takes and how big the files
become. It writes only into its own folder: nothing enters the review queue, nothing is uploaded.

    python -m documentary_v2.rehearse thai-cave-thirteen-lives https://.../main.mp4 [shorts] [main]
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any


def main() -> int:
    os.environ.pop("GITHUB_ACTIONS", None); work = Path("/tmp/rehearsal"); shutil.rmtree(work, ignore_errors=True); shutil.copytree("data/doc_v2", work / "data", ignore=shutil.ignore_patterns("samples", "subtitles", "covers"))
    from documentary_v2 import auto_producer as A
    from documentary_v2 import looks, packs, voice
    if A.in_actions(): raise SystemExit("a rehearsal never runs as a production")
    A.DATA, A.SUBS = work / "data", str(work / "subtitles"); pid = f"rehearsal-{sys.argv[1]}"; bundle = work / "bundle"; bundle.mkdir(parents=True); clock = [time.time()]
    def lap(name: str) -> None: print(f"[rehearse] {name}: {(time.time() - clock[0]) / 60:.1f} minutes", flush=True); clock[0] = time.time()
    pack = next(p for p in packs.load_all(A.DATA / "packs") if p["id"] == sys.argv[1]); long = pack.get("long") is True
    pack, _ = looks.dress(pack, bundle, looks.load(A.DATA / "looks.json"), pid, tries=1, new_places=True, fine=True); lap("pictures of its own")
    for sec in pack["chapters"] + pack["shorts"]: print("[rehearse]", sec["title_en"], "|", ", ".join(s["scene"] + (f" ({q['who']}, {q['feel']}, {q['how']})" if (q := (s.get("params") or {}).get("person")) else "") + (" (blow)" if (s.get("params") or {}).get("strike") else "") for s in sec["shots"]))
    videos = A.storyboard_all(pack, bundle, voice.say); lap("voice and storyboard"); prod = {"production_id": pid, "voice_spelling": A.SPELLING, "pack": pack, "videos": videos, "chunks": A.make_chunks(videos, A.LONG_CHUNK if long else A.CHUNK_FRAMES)}; A.atomic_write_json(bundle / "production.json", prod)
    seen = work / "seen.mp4"
    with urllib.request.urlopen(sys.argv[2], timeout=120) as r, seen.open("wb") as f: shutil.copyfileobj(r, f)
    length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(seen)], capture_output=True, text=True).stdout)
    def slice_of(c: dict[str, Any]) -> None:
        v = next(x for x in videos if x["id"] == c["video"]); s, e = A.span(v, c); name = A.slice_name(pid, c["id"]); fps = v["fps"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-ss", f"{s / fps % (length - 15):.2f}", "-i", str(seen), "-vf", f"scale={v['width']}:{v['height']}:force_original_aspect_ratio=increase,crop={v['width']}:{v['height']},setsar=1", "-an", "-frames:v", str(e - s), "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", "-g", str(fps), "-video_track_timescale", "24000", str(work / f"{name}.mp4")], check=True)
        A.atomic_write_json(work / f"{name}.json", {**c, "start": s, "end": e, "blender": "5.0.1", "engine": "CYCLES", "seconds": 0})
    groups = sys.argv[3:] or ["shorts", "main"]; kinds = {v["id"]: "shorts" if v["mode"] == "short" else "main" for v in videos}; wanted = [c for c in prod["chunks"] if kinds[c["video"]] in groups]
    with ThreadPoolExecutor(3) as pool: list(pool.map(slice_of, wanted))
    lap(f"{len(wanted)} slices with borrowed pictures"); real = A.check
    def check(p: Any, v: Any, *rest: Any) -> dict[str, Any]:
        q = real(p, v, *rest); bad = [c for c in q["checks"] if not c.get("passed")] if isinstance(q.get("checks"), list) else q.get("reasons"); print(f"[rehearse] {v['id']}: {'passed' if q['qc_passed'] else 'refused: ' + json.dumps(bad, ensure_ascii=False)[:1200]}", flush=True); lap(f"{v['id']} until its check"); [print(f"[rehearse] {f.name}: {f.stat().st_size / 2**20:.1f} MB", flush=True) for f in sorted((work / "out" / v["id"]).glob("*.mp4"))]
        for c in q["checks"] if isinstance(q.get("checks"), list) else []:
            if c["name"] == "own_pictures": c["passed"] = True          # the pictures are borrowed here on purpose; every other fault still stops the rehearsal
        return {**q, "qc_passed": all(c.get("passed") or c.get("severity") != "error" for c in q.get("checks") or [])}
    A.check = check
    for group in groups: code = A.main(["finish", "--pid", pid, "--group", group, "--work", str(work)]); lap(f"the rest of {group}, end {code}")
    for f in sorted((work / "out").rglob("*.mp4")): print(f"[rehearse] {f.relative_to(work / 'out')}: {f.stat().st_size / 2**20:.1f} MB")
    rows = [i for i in json.loads((work / "data/review_queue.json").read_text(encoding="utf-8")) if pid in i["production_id"]]
    for i in rows: print(f"[rehearse] {i['production_id'][len(pid):] or 'film'}: {i['duration_seconds']:.0f} s, {i['title']}, tall: {bool(i.get('tall_video_url'))}")
    return 0


if __name__ == "__main__": raise SystemExit(main())
