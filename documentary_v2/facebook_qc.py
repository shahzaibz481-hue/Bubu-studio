"""Bubu Studio 2.0 — 3-4 Min Duration, File-Size (60-100 MB) & Facebook Compatibility QC."""
from __future__ import annotations
import json, subprocess
from pathlib import Path
from typing import Any

def validate_facebook_mp4(mp4_path: Path, *, content_type: str = "main_documentary", min_duration_sec: float = 180.0, max_duration_sec: float = 240.0, target_min_mb: float = 60.0, target_max_mb: float = 100.0) -> dict[str, Any]:
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        return {"valid": False, "error": "MP4 missing or empty.", "checks": {}}
    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)], capture_output=True, text=True, check=False, timeout=20)
    if p.returncode != 0:
        return {"valid": False, "error": p.stderr.strip(), "checks": {}}
    data = json.loads(p.stdout)
    streams = data.get("streams", [])
    vs = next((s for s in streams if s.get("codec_type") == "video"), None)
    aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
    dur = float(data.get("format", {}).get("duration", 0.0))
    n, d = ((vs.get("r_frame_rate", "0/1") if vs else "0/1").split("/") + ["1"])[:2]
    fps = float(n) / (float(d) or 1.0)
    checks = {
        "video_codec_h264": bool(vs and vs.get("codec_name") == "h264"),
        "pixel_format_yuv420p": bool(vs and vs.get("pix_fmt") == "yuv420p"),
        "resolution_1920x1080": bool(vs and int(vs.get("width", 0)) == 1920 and int(vs.get("height", 0)) == 1080),
        "fps_24": abs(fps - 24.0) <= 0.5,
        "audio_codec_aac": bool(aus and aus.get("codec_name") == "aac"),
        "file_size_under_facebook_limit": size_mb <= 4096.0,
    }
    if content_type == "main_documentary":
        checks["duration_3_to_4_min"] = min_duration_sec <= dur <= max_duration_sec
    return {"valid": all(checks.values()), "size_mb": round(size_mb, 2), "size_in_target_60_100_mb": target_min_mb <= size_mb <= target_max_mb, "duration_seconds": round(dur, 2), "checks": checks}
