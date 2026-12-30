"""The drawn frames of a look clip and its sound -> one mp4 in the dashboard's Test videos tab. Only the standard library and ffmpeg."""
from __future__ import annotations

import json
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "doc_v2"
TAG = "doc-v2-test-videos"
BASE = f"https://github.com/shahzaibz481-hue/Bubu-studio/releases/download/{TAG}/"


def join(frames: Path, sound: Path, fps: int, count: int, out: Path) -> None:
    """Refuses a clip with a missing frame: a hole would show as a jump."""
    missing = [i for i in range(count) if not (frames / f"f_{i:06d}.jpg").exists()]
    if missing: raise SystemExit(f"{len(missing)} frames are missing, the first is {missing[0]}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(frames / "f_%06d.jpg"), "-i", str(sound), "-frames:v", str(count), "-vf", "scale=1920:1080:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)


def row(want: dict, seconds: float, now: str) -> dict:
    return {"id": f"test-{want['name']}", "production_id": want["name"], "title": want["title"], "parts_done": 1, "parts_total": 1, "duration_seconds": round(seconds, 1), "video_url": f"{BASE}{want['name']}.mp4", "thumbnail_url": f"{BASE}{want['name']}.jpg", "created_at": now}


def main() -> None:
    want = json.loads((DATA / "look_finish.json").read_text()); work = Path("look"); (work / "f").mkdir(parents=True, exist_ok=True)
    subprocess.run(["gh", "release", "download", TAG, "--repo", "shahzaibz481-hue/Bubu-studio", "--pattern", "look-clip-*.tar", "--dir", str(work), "--clobber"], check=True)
    for k in range(want["shards"]):
        with tarfile.open(work / f"look-clip-{k:02d}.tar") as t: t.extractall(work / "f", filter="data")
    mp4, jpg = work / f"{want['name']}.mp4", work / f"{want['name']}.jpg"; join(work / "f", DATA / want["sound"], want["fps"], want["frames"], mp4)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(want["cover_at"]), "-i", str(mp4), "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "3", str(jpg)], check=True)
    subprocess.run(["gh", "release", "upload", TAG, str(mp4), str(jpg), "--repo", "shahzaibz481-hue/Bubu-studio", "--clobber"], check=True)
    path = DATA / "test_videos.json"; new = row(want, want["frames"] / want["fps"], datetime.now(timezone.utc).isoformat()); rows = [r for r in json.loads(path.read_text()) if r["id"] != new["id"]]
    path.write_text(json.dumps((rows + [new])[-20:], ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
