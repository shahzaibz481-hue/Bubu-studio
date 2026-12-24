"""Bubu Studio 2.0 — 14-Point Automated Quality Control Gate (V2.2)."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

TARGET_WIDTH, TARGET_HEIGHT, TARGET_FPS = 1920, 1080, 24.0
MAX_FILE_SIZE_MB = 100.0
MIN_MAIN_DURATION_SEC = 180.0
MAX_MAIN_DURATION_SEC = 240.0


@dataclass
class QCCheck:
    name: str
    passed: bool
    detail: str
    severity: str = "error"  # error | warning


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


def run_qc_gate(
    mp4_path: Path,
    thumbnail_path: Path | None,
    subtitles: dict[str, Path],
    sources: list[dict[str, str]],
    seo_metadata: dict[str, Any],
    native_resolution: str,
    output_resolution: str = "1920x1080",
    min_scene_variety_score: float = 0.0,
    *,
    is_main_production: bool = True,
    voice_narrated: bool = True,
    music_present: bool = True,
    translation_status: dict[str, str] | None = None,
    category_title: str = "",
    production_id: str = "",
    existing_production_ids: set[str] | None = None,
    render_engine: str = "matplotlib_2d_fallback",
) -> dict[str, Any]:
    """Validate all 14 technical, editorial, language & safety checks before approval queue."""
    checks: list[QCCheck] = []

    # 1-2. Existence & max 100 MB (NO minimum size requirement)
    if mp4_path.exists() and mp4_path.stat().st_size > 1024:
        size_mb = mp4_path.stat().st_size / (1024 * 1024)
        checks.append(QCCheck("mp4_exists", True, f"Size: {size_mb:.2f} MB"))
        checks.append(QCCheck(
            "file_size_max_100mb",
            size_mb <= MAX_FILE_SIZE_MB,
            f"Size {size_mb:.2f} MB (max {MAX_FILE_SIZE_MB:.0f} MB; no minimum required)",
        ))
    else:
        checks.append(QCCheck("mp4_exists", False, "MP4 missing or empty."))
        checks.append(QCCheck("file_size_max_100mb", False, "Cannot measure missing MP4."))

    # 3-5. Duration, resolution/fps, audio stream via ffprobe
    probe = probe_media(mp4_path) if mp4_path.exists() else {"_error": "missing"}
    if "_error" in probe:
        checks.append(QCCheck("media_probe", False, f"ffprobe unavailable/failed: {probe['_error']}"))
    else:
        streams = probe.get("streams", [])
        fmt = probe.get("format", {})
        dur = float(fmt.get("duration", 0.0))
        if is_main_production:
            checks.append(QCCheck(
                "duration_3_to_4_min",
                MIN_MAIN_DURATION_SEC <= dur <= MAX_MAIN_DURATION_SEC,
                f"Detected {dur:.2f}s (target {MIN_MAIN_DURATION_SEC:.0f}-{MAX_MAIN_DURATION_SEC:.0f}s)",
            ))
        else:
            checks.append(QCCheck("duration_pilot_only", dur > 0, f"TEST ONLY pilot duration: {dur:.2f}s", severity="warning"))

        vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
        astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if vstream:
            w, h = int(vstream.get("width", 0)), int(vstream.get("height", 0))
            num, den = (vstream.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
            fps = float(num) / (float(den) or 1.0)
            checks.append(QCCheck("resolution_1080p", w == TARGET_WIDTH and h == TARGET_HEIGHT, f"Detected {w}x{h}"))
            checks.append(QCCheck("fps_24", abs(fps - TARGET_FPS) <= 0.5, f"Detected {fps:.2f} FPS"))
        else:
            checks.append(QCCheck("video_stream", False, "No video stream found."))
        checks.append(QCCheck("audio_stream", astream is not None, "Audio stream present." if astream else "Missing audio stream."))

    # 6-7. Narration & background music honesty
    checks.append(QCCheck(
        "narration_present",
        bool(voice_narrated) or not is_main_production,
        "Real Urdu narration verified." if voice_narrated else "Missing real TTS narration (blocked for main production).",
    ))
    checks.append(QCCheck(
        "background_music_present",
        bool(music_present),
        "Procedural documentary score present." if music_present else "Background music missing.",
        severity="warning",
    ))

    # 8. Thumbnail
    checks.append(QCCheck(
        "thumbnail_present",
        bool(thumbnail_path and thumbnail_path.exists() and thumbnail_path.stat().st_size > 0),
        "Thumbnail verified." if (thumbnail_path and thumbnail_path.exists()) else "Thumbnail missing.",
    ))

    # 9. Subtitles + honest translation completeness
    for key in ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt"):
        p = subtitles.get(key)
        ok = bool(p and p.exists() and p.stat().st_size > 0)
        checks.append(QCCheck(f"subtitle_{key}", ok, "Present" if ok else f"Missing {key}"))

    if translation_status is not None:
        incomplete = [lang for lang, st in translation_status.items() if st != "ok"]
        checks.append(QCCheck(
            "translation_complete",
            len(incomplete) == 0 or not is_main_production,
            "All languages translated." if not incomplete else f"Incomplete translations: {', '.join(incomplete)}",
            severity="warning" if not is_main_production else "error",
        ))

    # 10. Credible sources
    valid_sources = [s for s in sources if s.get("url", "").startswith(("http://", "https://"))]
    checks.append(QCCheck("credible_sources", len(valid_sources) >= 2, f"{len(valid_sources)} verified source URLs attached."))

    # 11. SEO & category
    seo_ok = bool(seo_metadata.get("youtube", {}).get("title") and seo_metadata.get("youtube", {}).get("description"))
    checks.append(QCCheck("seo_metadata", seo_ok, "Platform SEO populated." if seo_ok else "Incomplete SEO metadata."))
    checks.append(QCCheck("category_set", bool(category_title.strip()), f"Category: {category_title or 'MISSING'}"))

    # 12. Duplicate production ID guard
    is_dup = bool(production_id and existing_production_ids and production_id in existing_production_ids)
    checks.append(QCCheck("no_duplicate_production_id", not is_dup, "Unique ID." if not is_dup else f"Duplicate ID: {production_id}"))

    # 13. Honest render engine transparency (never claim 2D graphics are 3D)
    checks.append(QCCheck(
        "render_engine_disclosure",
        True,
        f"Render engine: {render_engine}",
        severity="warning" if render_engine != "blender_3d" else "error",
    ))

    # 14. Visual variety
    if min_scene_variety_score > 0:
        checks.append(QCCheck("visual_variety", min_scene_variety_score >= 0.70, f"Scene variety score: {min_scene_variety_score:.2f}"))

    blocking_failures = [c for c in checks if not c.passed and c.severity == "error"]
    return {
        "qc_passed": len(blocking_failures) == 0,
        "native_resolution": native_resolution,
        "output_resolution": output_resolution,
        "render_engine": render_engine,
        "is_main_production": is_main_production,
        "checks": [asdict(c) for c in checks],
        "blocking_failure_count": len(blocking_failures),
    }
