"""Bubu Studio 2.0 — Duration Rules (3-4 min) & Weekly Long-Topic Episode Splitter."""
from __future__ import annotations
import math, uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any

MAIN_DOC_MIN_SECONDS = 180
MAIN_DOC_TARGET_SECONDS = 210
MAIN_DOC_MAX_SECONDS = 240
LONG_TOPIC_SPLIT_THRESHOLD_SECONDS = 480

def calculate_adaptive_video_bitrate_kbps(duration_seconds: float, target_size_mb: float = 80.0, audio_bitrate_kbps: int = 160) -> int:
    total_kbps = (target_size_mb * 1024 * 8) / duration_seconds
    return max(1800, min(3800, int(round(total_kbps - audio_bitrate_kbps))))

def plan_documentary_episodes(topic_title: str, category_slug: str, estimated_seconds: int, start_date: datetime, content_type: str = "main_documentary", series_topic_id: str | None = None) -> list[dict[str, Any]]:
    if content_type != "main_documentary":
        return [{"series_topic_id": series_topic_id or f"short-{uuid.uuid4().hex[:8]}", "part_number": 1, "total_parts": 1, "title": topic_title, "category_slug": category_slug, "target_duration_seconds": estimated_seconds, "scheduled_date": start_date.strftime("%Y-%m-%d"), "is_continuation": False, "repeat_full_intro": False, "continuation_hook": None}]
    sid = series_topic_id or f"topic-{start_date.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6]}"
    if estimated_seconds < LONG_TOPIC_SPLIT_THRESHOLD_SECONDS:
        t = max(MAIN_DOC_MIN_SECONDS, min(MAIN_DOC_MAX_SECONDS, estimated_seconds or MAIN_DOC_TARGET_SECONDS))
        return [{"episode_id": f"{sid}-p1", "series_topic_id": sid, "part_number": 1, "total_parts": 1, "title": topic_title, "category_slug": category_slug, "target_duration_seconds": t, "scheduled_date": start_date.strftime("%Y-%m-%d"), "weekday_name": start_date.strftime("%A"), "is_continuation": False, "repeat_full_intro": False, "continuation_hook": None}]
    parts = max(2, math.ceil(estimated_seconds / MAIN_DOC_MAX_SECONDS))
    per = max(MAIN_DOC_MIN_SECONDS, min(MAIN_DOC_MAX_SECONDS, round(estimated_seconds / parts)))
    return [{
        "episode_id": f"{sid}-p{p}", "series_topic_id": sid, "part_number": p, "total_parts": parts,
        "title": f"{topic_title} — Part {p} of {parts}", "category_slug": category_slug,
        "target_duration_seconds": per, "scheduled_date": (start_date + timedelta(days=7 * (p - 1))).strftime("%Y-%m-%d"),
        "weekday_name": (start_date + timedelta(days=7 * (p - 1))).strftime("%A"),
        "is_continuation": p > 1, "repeat_full_intro": False,
        "continuation_hook": f"Next week in Part {p + 1}, we continue the story." if p < parts else None,
        "previous_part_id": f"{sid}-p{p - 1}" if p > 1 else None,
    } for p in range(1, parts + 1)]

def can_publish_episode(episode: dict[str, Any], all_episodes: list[dict[str, Any]]) -> tuple[bool, str]:
    n = int(episode.get("part_number", 1))
    if n <= 1:
        return True, "Part 1 eligible when approved."
    prev = next((e for e in all_episodes if e.get("series_topic_id") == episode.get("series_topic_id") and int(e.get("part_number", 0)) == n - 1), None)
    if not prev or prev.get("status") != "published":
        return False, f"Blocked: Part {n} cannot publish before Part {n - 1}."
    return True, f"Part {n} eligible."
