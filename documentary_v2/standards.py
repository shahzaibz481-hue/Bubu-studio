"""Single source of truth for every production and approval rule.

The dashboard mirrors `blocking_reasons` in JavaScript; tests run both against the same cases.
"""
from __future__ import annotations

from typing import Any

MAIN_MIN_SECONDS, MAIN_TARGET_SECONDS, MAIN_MAX_SECONDS = 180.0, 210.0, 240.0
LONG_MIN_SECONDS, LONG_MAX_SECONDS = 480.0, 720.0   # Sunday's long film, for watch time (the owner chose it on 28 Dec 2026)
COLLECTION_MIN_SECONDS, COLLECTION_MAX_SECONDS, COLLECTION_FILE_SIZE_MB = 840.0, 1260.0, 295.0   # the weekly film of five finished stories, YouTube only (owner, 29 Dec 2026)
SHORT_MIN_SECONDS, SHORT_MAX_SECONDS = 30.0, 60.0
CLIP_MIN_SECONDS, CLIP_MAX_SECONDS = 15.0, 60.0   # "Part 1" to "Part 6", cut from the main documentary
MAX_FILE_SIZE_MB, LONG_FILE_SIZE_MB = 100.0, 200.0
FPS = 24
SAMPLE_MIN_SECONDS, SAMPLE_MAX_SECONDS = 12.0, 18.0   # a style clip the owner approves before full production
RESOLUTION = {"main": "1920x1080", "short": "1080x1920", "clip": "1080x1920", "sample": "1920x1080", "collection": "1920x1080"}
SHORTS_PER_MAIN, CLIPS_PER_MAIN = 2, 6
DAILY_MAINS, WEEKLY_MAINS = 1, 7
YOUTUBE_NAME = "Bubu Noir"   # the owner renamed the YouTube channel on 26 Dec 2026; the other accounts keep their names
REPO = "shahzaibz481-hue/Bubu-studio"
RELEASE_BASE = f"https://github.com/{REPO}/releases/download/"


def duration_ok(mode: str, seconds: float, long: bool = False) -> bool:
    if mode == "main" and long:
        return LONG_MIN_SECONDS <= seconds <= LONG_MAX_SECONDS
    if mode == "main":
        return MAIN_MIN_SECONDS <= seconds <= MAIN_MAX_SECONDS
    if mode == "collection":
        return COLLECTION_MIN_SECONDS <= seconds <= COLLECTION_MAX_SECONDS
    if mode == "sample":
        return SAMPLE_MIN_SECONDS <= seconds <= SAMPLE_MAX_SECONDS
    if mode == "clip":
        return CLIP_MIN_SECONDS <= seconds <= CLIP_MAX_SECONDS
    return mode == "short" and SHORT_MIN_SECONDS <= seconds <= SHORT_MAX_SECONDS


def blocking_reasons(item: dict[str, Any]) -> list[str]:
    """Why this video may not be approved. An empty list means every gate is satisfied."""
    out: list[str] = []
    qc, mode = item.get("qc") or {}, item.get("mode", "main")
    try:
        seconds, size = float(item.get("duration_seconds") or 0), float(item.get("size_mb") or 0)
    except (TypeError, ValueError):
        seconds, size = 0.0, 0.0
    if mode not in RESOLUTION:
        return ["unknown_type"]
    if item.get("status") != "ready_for_review": out.append("not_awaiting_review")
    if item.get("is_test_only"): out.append("test_only")
    if item.get("qc_passed") is not True or qc.get("qc_passed") is not True: out.append("qc_failed")
    if any(not c.get("passed") and c.get("severity", "error") == "error" for c in qc.get("checks") or []): out.append("qc_check_failed")
    if item.get("render_engine") != "blender_3d": out.append("not_blender_3d")
    if not str(item.get("video_url") or "").startswith("https://"): out.append("no_video_url")
    long = item.get("long") is True and mode == "main"
    if not 0 < size <= (COLLECTION_FILE_SIZE_MB if mode == "collection" else LONG_FILE_SIZE_MB if long else MAX_FILE_SIZE_MB): out.append("file_size")
    if not duration_ok(mode, seconds, long): out.append("duration")
    if item.get("output_resolution") != RESOLUTION[mode]: out.append("resolution")
    if qc.get("cinematic_3d_verified") is not True: out.append("3d_not_verified")
    if mode == "main" and qc.get("data_graphics_present") is not True: out.append("no_data_graphics")
    if len([s for s in item.get("sources") or [] if str(s.get("url", "")).startswith("https://")]) < (2 if mode in ("main", "collection") else 1): out.append("sources_missing")
    return out
