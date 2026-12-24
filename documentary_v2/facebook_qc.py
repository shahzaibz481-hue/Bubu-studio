"""Bubu Studio 2.0 — 3-4 Min Duration, File-Size (60-100 MB) & Facebook Compatibility QC."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


def probe_mp4(mp4_path: Path) -> dict[str, Any]:
    cmd = [
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(mp4_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=20)
    if proc.returncode != 0:
        return {"_error": proc.stderr.strip() or "ffprobe failed"}
    return json.loads(proc.stdout)


def validate_facebook_mp4(
    mp4_path: Path,
    *,
    content_type: str = "main_documentary",
    min_duration_sec: float = 180.0,
    max_duration_sec: float = 240.0,
    target_min_mb: float = 60.0,
    target_max_mb: float = 100.0,
) -> dict[str, Any]:
    """Validate real MP4 streams & Facebook upload compatibility specs."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        return {"valid": False, "error": "MP4 missing or empty.", "checks": {}}

    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    probe = probe_mp4(mp4_path)
    if "_error" in probe:
        return {"valid": False, "error": probe["_error"], "checks": {}}

    streams = probe.get("streams", [])
    fmt = probe.get("format", {})
    vs = next((s for s in streams if s.get("codec_type") == "video"), None)
    aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(fmt.get("duration", 0.0))

    v_codec = vs.get("codec_name") if vs else None
    pix_fmt = vs.get("pix_fmt") if vs else None
    w = int(vs.get("width", 0)) if vs else 0
    h = int(vs.get("height", 0)) if vs else 0
    n, d = ((vs.get("r_frame_rate", "0/1") if vs else "0/1").split("/") + ["1"])[:2]
    fps = float(n) / (float(d) or 1.0)
    a_codec = aus.get("codec_name") if aus else None
    sample_rate = int(aus.get("sample_rate", 0)) if aus else 0

    checks: dict[str, bool] = {
        "video_codec_h264": v_codec == "h264",
        "pixel_format_yuv420p": pix_fmt == "yuv420p",
        "resolution_1920x1080": (w == 1920 and h == 1080),
        "fps_24": abs(fps - 24.0) <= 0.5,
        "audio_codec_aac": a_codec == "aac",
        "audio_sample_rate_44k_or_48k": sample_rate in {44100, 48000},
        "file_size_under_facebook_limit": size_mb <= 4096.0,
    }
    if content_type == "main_documentary":
        checks["duration_3_to_4_min"] = min_duration_sec <= duration <= max_duration_sec
        size_in_target = target_min_mb <= size_mb <= target_max_mb
    else:
        size_in_target = True

    return {
        "valid": all(checks.values()),
        "size_mb": round(size_mb, 2),
        "size_in_target_60_100_mb": size_in_target,
        "duration_seconds": round(duration, 2),
        "video_codec": v_codec,
        "pix_fmt": pix_fmt,
        "resolution": f"{w}x{h}",
        "fps": round(fps, 2),
        "audio_codec": a_codec,
        "sample_rate": sample_rate,
        "checks": checks,
    }
