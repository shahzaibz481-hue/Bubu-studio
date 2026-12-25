"""Strict MP4 technical QC for documentary review output (not publishing)."""
from __future__ import annotations
import json, subprocess
from pathlib import Path
from typing import Any

from documentary_v2.standards import MAIN_MAX_SECONDS, MAIN_MIN_SECONDS

MAX_FILE_SIZE_MB = 100.0

def probe_mp4(mp4_path: Path) -> dict[str, Any]:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=30)
        if proc.returncode != 0: return {"_error": proc.stderr.strip() or "ffprobe failed"}
        return json.loads(proc.stdout)
    except Exception as exc: return {"_error": str(exc)}

def validate_facebook_mp4(mp4_path: Path, *, content_type: str = "main_documentary",
    min_duration_sec: float = MAIN_MIN_SECONDS, max_duration_sec: float = MAIN_MAX_SECONDS,
    max_size_mb: float = MAX_FILE_SIZE_MB, target_min_mb: float | None = None,
    target_max_mb: float | None = None) -> dict[str, Any]:
    """Legacy name retained for compatibility; validates media only and never uploads."""
    if not mp4_path.exists() or mp4_path.stat().st_size == 0:
        return {"valid": False, "error": "MP4 missing or empty.", "checks": {}}
    effective_max = min(max_size_mb, target_max_mb) if target_max_mb is not None else max_size_mb
    size = mp4_path.stat().st_size / (1024 * 1024)
    probe = probe_mp4(mp4_path)
    if "_error" in probe: return {"valid": False, "error": probe["_error"], "checks": {}}
    streams, fmt = probe.get("streams", []), probe.get("format", {})
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(fmt.get("duration", 0.0))
    codec = video.get("codec_name") if video else None
    pix = video.get("pix_fmt") if video else None
    w, h = (int(video.get("width", 0)), int(video.get("height", 0))) if video else (0, 0)
    n, d = ((video.get("r_frame_rate", "0/1") if video else "0/1").split("/") + ["1"])[:2]
    fps = float(n) / (float(d) or 1.0)
    audio_codec = audio.get("codec_name") if audio else None
    sample_rate = int(audio.get("sample_rate", 0)) if audio else 0
    is_short = content_type in {"short", "short_form", "youtube_short", "pilot"}
    expected = (1080, 1920) if is_short else (1920, 1080)
    checks = {
        "video_codec_h264": codec == "h264", "pixel_format_yuv420p": pix == "yuv420p",
        "resolution": (w, h) == expected, "fps_24": abs(fps - 24.0) <= 0.5,
        "audio_codec_aac": audio_codec == "aac", "audio_sample_rate_44k_or_48k": sample_rate in {44100, 48000},
        "file_size_max_100_mb": size <= effective_max,
    }
    if is_short: checks["duration_30_to_60_sec"] = 30 <= duration <= 60
    else: checks["duration_3_to_4_min"] = min_duration_sec <= duration <= max_duration_sec
    return {"valid": all(checks.values()), "size_mb": round(size, 2), "max_size_mb": effective_max,
        "duration_seconds": round(duration, 2), "video_codec": codec, "pix_fmt": pix,
        "resolution": f"{w}x{h}", "fps": round(fps, 2), "audio_codec": audio_codec,
        "sample_rate": sample_rate, "checks": checks}
