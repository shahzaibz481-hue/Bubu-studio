"""Bubu Studio 2.0 — Automatic Quality Control Gate."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

TARGET_WIDTH, TARGET_HEIGHT, TARGET_FPS = 1920, 1080, 24.0


@dataclass
class QCCheck:
    name: str
    passed: bool
    detail: str
    severity: str = "error"


def probe_media(mp4_path: Path) -> dict[str, Any]:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=20)
        if proc.returncode != 0:
            return {"_error": proc.stderr.strip() or "ffprobe failed"}
        return json.loads(proc.stdout)
    except FileNotFoundError:
        return {"_error": "ffprobe_not_installed"}
    except Exception as exc:
        return {"_error": str(exc)}


def run_qc_gate(mp4_path: Path, thumbnail_path: Path | None, subtitles: dict[str, Path], sources: list[dict[str, str]], seo_metadata: dict[str, Any], native_resolution: str, output_resolution: str = "1920x1080", min_scene_variety_score: float = 0.0) -> dict[str, Any]:
    checks: list[QCCheck] = []
    if mp4_path.exists() and mp4_path.stat().st_size > 1024:
        checks.append(QCCheck("mp4_exists", True, f"Size: {mp4_path.stat().st_size} bytes"))
    else:
        checks.append(QCCheck("mp4_exists", False, "MP4 missing or suspiciously small."))
    probe = probe_media(mp4_path) if mp4_path.exists() else {"_error": "missing"}
    if "_error" in probe:
        checks.append(QCCheck("media_probe", False, f"ffprobe unavailable/failed: {probe['_error']}"))
    else:
        streams = probe.get("streams", [])
        vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
        astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if vstream:
            w, h = int(vstream.get("width", 0)), int(vstream.get("height", 0))
            num, den = (vstream.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
            fps = float(num) / (float(den) or 1.0)
            checks.append(QCCheck("resolution_1080p", w == TARGET_WIDTH and h == TARGET_HEIGHT, f"Detected {w}x{h} (target {TARGET_WIDTH}x{TARGET_HEIGHT})"))
            checks.append(QCCheck("fps_24", abs(fps - TARGET_FPS) <= 0.5, f"Detected {fps:.2f} FPS (target {TARGET_FPS})"))
        else:
            checks.append(QCCheck("video_stream", False, "No video stream found."))
        checks.append(QCCheck("audio_stream", astream is not None, "Audio stream present." if astream else "Missing narration/audio stream."))
    is_upscaled = native_resolution != output_resolution
    checks.append(QCCheck("resolution_honesty_logged", bool(native_resolution), f"Native: {native_resolution} | Output: {output_resolution} | Upscaled: {is_upscaled}", severity="warning" if is_upscaled else "error"))
    checks.append(QCCheck("thumbnail_present", bool(thumbnail_path and thumbnail_path.exists() and thumbnail_path.stat().st_size > 0), "Thumbnail verified." if (thumbnail_path and thumbnail_path.exists()) else "Thumbnail missing."))
    for key in ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt"):
        p = subtitles.get(key)
        ok = bool(p and p.exists() and p.stat().st_size > 0)
        checks.append(QCCheck(f"subtitle_{key}", ok, "Present" if ok else f"Missing {key}"))
    valid_sources = [s for s in sources if s.get("url", "").startswith(("http://", "https://"))]
    checks.append(QCCheck("credible_sources", len(valid_sources) >= 2, f"{len(valid_sources)} verified source URLs attached."))
    seo_ok = bool(seo_metadata.get("youtube", {}).get("title") and seo_metadata.get("youtube", {}).get("description"))
    checks.append(QCCheck("seo_metadata", seo_ok, "Platform SEO metadata populated." if seo_ok else "Incomplete YouTube SEO metadata."))
    if min_scene_variety_score > 0:
        checks.append(QCCheck("visual_variety", min_scene_variety_score >= 0.70, f"Scene variety score: {min_scene_variety_score:.2f}"))
    blocking_failures = [c for c in checks if not c.passed and c.severity == "error"]
    return {"qc_passed": len(blocking_failures) == 0, "native_resolution": native_resolution, "output_resolution": output_resolution, "is_upscaled": is_upscaled, "checks": [asdict(c) for c in checks], "blocking_failure_count": len(blocking_failures)}
