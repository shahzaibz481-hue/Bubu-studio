"""Strict Documentary Studio V2 QC gate.

Main documentaries require 3-4 minutes and genuine Blender 3D rendering.
A 2D fallback is a blocking failure, never a silent substitute.
"""
from __future__ import annotations
import json, subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from documentary_v2.standards import duration_ok, LONG_FILE_SIZE_MB, LONG_MAX_SECONDS, LONG_MIN_SECONDS, MAIN_MAX_SECONDS, MAIN_MIN_SECONDS, SHORT_MAX_SECONDS, SHORT_MIN_SECONDS

TARGET_WIDTH, TARGET_HEIGHT, TARGET_FPS = 1920, 1080, 24.0
MAX_FILE_SIZE_MB = 100.0
TRUSTED_SOURCE_DOMAINS = ("nasa.gov", "unesco.org", "britannica.com", "smithsonianmag.com",
    "si.edu", "nature.com", "science.org", "noaa.gov", "history.com", "loc.gov",
    "archives.gov", "worldbank.org", "un.org", "who.int", "nationalgeographic.com",
    "jstor.org", "doi.org", "gov.uk", "edu", "nobelprize.org", "eso.org", "esa.int", "nsf.gov", "imf.org", "bis.org", "oecd.org", "europa.eu", "federalreserve.gov", "treasury.gov", "bbc.co.uk", "bbc.com", "metmuseum.org", "britishmuseum.org", "usgs.gov",
    "fbi.gov", "scientificamerican.com", "rmg.co.uk", "ieee.org")          # the investigating police itself, a science magazine since 1845, the Royal Museums Greenwich, the engineers' own society
MIN_MAIN_DURATION_SEC, MAX_MAIN_DURATION_SEC = MAIN_MIN_SECONDS, MAIN_MAX_SECONDS
MIN_SHORT_DURATION_SEC, MAX_SHORT_DURATION_SEC = SHORT_MIN_SECONDS, SHORT_MAX_SECONDS

@dataclass
class QCCheck:
    name: str
    passed: bool
    detail: str
    severity: str = "error"

def probe_media(mp4_path: Path) -> dict[str, Any]:
    cmd = ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=30)
        if proc.returncode != 0: return {"_error": proc.stderr.strip() or "ffprobe failed"}
        return json.loads(proc.stdout)
    except FileNotFoundError: return {"_error": "ffprobe_not_installed"}
    except Exception as exc: return {"_error": str(exc)}

def run_qc_gate(mp4_path: Path, thumbnail_path: Path | None, subtitles: dict[str, Path],
    sources: list[dict[str, str]], seo_metadata: dict[str, Any], native_resolution: str,
    output_resolution: str = "1920x1080", *, measured: list[tuple[str, bool | None, str]] | None = None, advice: list[tuple[str, bool, str]] | None = None,
    is_main_production: bool = True, is_sample: bool = False, is_clip: bool = False, is_long: bool = False, voice_narrated: bool = True, music_present: bool = True,
    translation_status: dict[str, str] | None = None, category_title: str = "",
    production_id: str = "", existing_production_ids: set[str] | None = None,
    render_engine: str = "unknown", data_graphics_present: bool = False,
    cinematic_3d_verified: bool | None = None, blender_chapters_rendered: int = 0,
    total_chapters: int = 0) -> dict[str, Any]:
    checks: list[QCCheck] = []; most = LONG_FILE_SIZE_MB if is_long else MAX_FILE_SIZE_MB
    exists = mp4_path.exists() and mp4_path.is_file() and mp4_path.stat().st_size > 1024
    size_mb = mp4_path.stat().st_size / (1024 * 1024) if exists else 0.0
    checks.append(QCCheck("mp4_exists", exists, f"MP4 {'exists' if exists else 'missing/empty'}: {mp4_path}"))
    checks.append(QCCheck("file_size_max_285mb" if is_long else "file_size_max_100mb", exists and size_mb <= most,
        f"Size {size_mb:.2f} MB; maximum {most:.0f} MB."))
    probe = probe_media(mp4_path) if exists else {"_error": "missing_or_empty"}
    duration = 0.0
    if "_error" in probe:
        checks.append(QCCheck("media_probe", False, f"ffprobe failed: {probe['_error']}"))
    else:
        streams, fmt = probe.get("streams", []), probe.get("format", {})
        try: duration = float(fmt.get("duration", 0.0))
        except (TypeError, ValueError): duration = 0.0
        if is_sample:
            checks.append(QCCheck("duration_sample_12_to_18_sec", duration_ok("sample", duration), f"Detected {duration:.2f}s; required 12-18s."))
        elif is_clip:
            checks.append(QCCheck("duration_part_15_to_60_sec", duration_ok("clip", duration), f"Detected {duration:.2f}s; required 15-60s."))
        elif is_main_production:
            low, high = (LONG_MIN_SECONDS, LONG_MAX_SECONDS) if is_long else (MIN_MAIN_DURATION_SEC, MAX_MAIN_DURATION_SEC); ok = low <= duration <= high
            checks.append(QCCheck("duration_18_to_20_min" if is_long else "duration_3_to_4_min", ok,
                f"Detected {duration:.2f}s; required {low:.0f}-{high:.0f}s."))
        else:
            ok = MIN_SHORT_DURATION_SEC <= duration <= MAX_SHORT_DURATION_SEC
            checks.append(QCCheck("duration_short_30_to_60_sec", ok,
                f"Detected {duration:.2f}s; required {MIN_SHORT_DURATION_SEC:.0f}-{MAX_SHORT_DURATION_SEC:.0f}s."))
        vs = next((s for s in streams if s.get("codec_type") == "video"), None)
        aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if vs:
            w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
            n, d = (vs.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
            fps = float(n) / (float(d) or 1.0)
            expected = (1920, 1080) if is_main_production else (1080, 1920)
            checks.append(QCCheck("resolution", (w, h) == expected, f"Detected {w}x{h}; required {expected[0]}x{expected[1]}."))
            checks.append(QCCheck("fps_24", abs(fps - TARGET_FPS) <= 0.5, f"Detected {fps:.2f} FPS."))
        else: checks.append(QCCheck("video_stream", False, "No video stream found."))
        checks.append(QCCheck("audio_stream", aus is not None, "Audio stream present." if aus else "Missing audio stream."))
    checks.append(QCCheck("narration_present", bool(voice_narrated),
        "Urdu narration present." if voice_narrated else "Narration missing."))
    checks.append(QCCheck("background_music_present", bool(music_present),
        "Background score present." if music_present else "Background score missing."))
    thumb_ok = bool(thumbnail_path and thumbnail_path.is_file() and thumbnail_path.stat().st_size > 0)
    checks.append(QCCheck("thumbnail_present", thumb_ok, "Thumbnail verified." if thumb_ok else "Thumbnail missing."))
    required_subs = ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt") if is_main_production else ("ur_vtt",)
    for key in required_subs:
        p = subtitles.get(key); ok = bool(p and p.is_file() and p.stat().st_size > 0)
        checks.append(QCCheck(f"subtitle_{key}", ok, "Present." if ok else f"Missing {key}."))
    if translation_status is not None and is_main_production:
        incomplete = [lang for lang, status in translation_status.items() if status != "ok"]
        checks.append(QCCheck("translation_complete", not incomplete,
            "All requested translations complete." if not incomplete else f"Incomplete: {', '.join(incomplete)}"))
    valid_sources = [s for s in sources if str(s.get("url", "")).startswith(("http://", "https://"))]
    trusted_sources = [s for s in valid_sources if (lambda host: any(host == d or host.endswith("." + d) for d in TRUSTED_SOURCE_DOMAINS))(urlparse(str(s.get("url", ""))).netloc.lower().split(":")[0])]
    sources_ok = len(valid_sources) >= (2 if is_main_production else 1) and len(trusted_sources) >= (1 if is_main_production else 0)
    checks.append(QCCheck("credible_sources", sources_ok,
        f"{len(valid_sources)} source URLs supplied; {len(trusted_sources)} from trusted domains. Requires {2 if is_main_production else 1}+ sources, and 1 trusted for main films."))
    seo_ok = bool(seo_metadata.get("youtube", {}).get("title") and seo_metadata.get("youtube", {}).get("description"))
    checks.append(QCCheck("seo_metadata", seo_ok, "YouTube SEO present." if seo_ok else "SEO title/description missing."))
    checks.append(QCCheck("category_set", bool(category_title.strip()), f"Category: {category_title or 'MISSING'}"))
    is_dup = bool(production_id and existing_production_ids and production_id in existing_production_ids)
    checks.append(QCCheck("no_duplicate_production_id", not is_dup, "Production ID unique." if not is_dup else f"Duplicate ID: {production_id}"))
    blender_ok = (render_engine == "blender_3d" and cinematic_3d_verified is True
        and total_chapters > 0 and blender_chapters_rendered == total_chapters)
    checks.append(QCCheck("cinematic_3d_verified", blender_ok,
        f"Renderer={render_engine}; Blender shots={blender_chapters_rendered}/{total_chapters}; explicit verification={cinematic_3d_verified}."))
    checks.append(QCCheck("data_graphics_present", bool(data_graphics_present) if is_main_production else True,
        "Data-driven graphics declared present." if data_graphics_present else "Main documentary data graphics not verified."))
    # Results measured from the finished file. None = the tool was unavailable: reported, not passed.
    for name, ok, detail in measured or []:
        checks.append(QCCheck(name, bool(ok), detail, "error" if ok is not None else "warning"))
    for name, ok, detail in advice or []: checks.append(QCCheck(name, bool(ok), detail, "warning"))          # the director's questions, kept apart from the technical checks
    failures = [c for c in checks if not c.passed and c.severity == "error"]
    return {"qc_passed": not failures, "native_resolution": native_resolution,
        "output_resolution": output_resolution, "duration_seconds": round(duration, 2),
        "render_engine": render_engine, "is_main_production": is_main_production,
        "cinematic_3d_verified": blender_ok,
        "data_graphics_present": bool(data_graphics_present),
        "checks": [asdict(c) for c in checks], "blocking_failure_count": len(failures)}
