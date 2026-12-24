"""Bubu Studio 2.0 — Duration Enforcement (3-4 min) & Long-Topic Weekly Episode Splitter."""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any


MAIN_DOC_MIN_SECONDS = 180
MAIN_DOC_TARGET_SECONDS = 210
MAIN_DOC_MAX_SECONDS = 240
LONG_TOPIC_SPLIT_THRESHOLD_SECONDS = 480


@dataclass
class PlannedEpisode:
    series_topic_id: str
    part_number: int
    total_parts: int
    title: str
    category_slug: str
    target_duration_seconds: int
    scheduled_date: str
    weekday_name: str
    is_continuation: bool
    repeat_full_intro: bool
    continuation_hook: str | None
    previous_part_id: str | None = None
    episode_id: str = ""

    def __post_init__(self) -> None:
        if not self.episode_id:
            self.episode_id = f"{self.series_topic_id}-p{self.part_number}"


def calculate_adaptive_video_bitrate_kbps(
    duration_seconds: float,
    target_size_mb: float = 80.0,
    audio_bitrate_kbps: int = 160,
    min_video_kbps: int = 1800,
    max_video_kbps: int = 3800,
) -> int:
    if duration_seconds <= 0:
        raise ValueError("duration_seconds must be positive.")
    total_kilobits = target_size_mb * 1024 * 8
    total_kbps = total_kilobits / duration_seconds
    video_kbps = int(round(total_kbps - audio_bitrate_kbps))
    return max(min_video_kbps, min(max_video_kbps, video_kbps))


def plan_documentary_episodes(
    topic_title: str,
    category_slug: str,
    estimated_seconds: int,
    start_date: datetime,
    content_type: str = "main_documentary",
    series_topic_id: str | None = None,
) -> list[dict[str, Any]]:
    if content_type != "main_documentary":
        return [{
            "series_topic_id": series_topic_id or f"short-{uuid.uuid4().hex[:8]}",
            "part_number": 1,
            "total_parts": 1,
            "title": topic_title,
            "category_slug": category_slug,
            "target_duration_seconds": estimated_seconds,
            "scheduled_date": start_date.strftime("%Y-%m-%d"),
            "weekday_name": start_date.strftime("%A"),
            "is_continuation": False,
            "repeat_full_intro": False,
            "continuation_hook": None,
            "content_type": content_type,
        }]

    sid = series_topic_id or f"topic-{start_date.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6]}"
    if estimated_seconds < LONG_TOPIC_SPLIT_THRESHOLD_SECONDS:
        target = max(MAIN_DOC_MIN_SECONDS, min(MAIN_DOC_MAX_SECONDS, estimated_seconds or MAIN_DOC_TARGET_SECONDS))
        ep = PlannedEpisode(
            series_topic_id=sid,
            part_number=1,
            total_parts=1,
            title=topic_title,
            category_slug=category_slug,
            target_duration_seconds=target,
            scheduled_date=start_date.strftime("%Y-%m-%d"),
            weekday_name=start_date.strftime("%A"),
            is_continuation=False,
            repeat_full_intro=False,
            continuation_hook=None,
        )
        return [asdict(ep)]

    num_parts = max(2, math.ceil(estimated_seconds / MAIN_DOC_MAX_SECONDS))
    per_part = max(MAIN_DOC_MIN_SECONDS, min(MAIN_DOC_MAX_SECONDS, round(estimated_seconds / num_parts)))
    episodes: list[PlannedEpisode] = []
    for p in range(1, num_parts + 1):
        sched_dt = start_date + timedelta(days=7 * (p - 1))
        has_next = p < num_parts
        ep = PlannedEpisode(
            series_topic_id=sid,
            part_number=p,
            total_parts=num_parts,
            title=f"{topic_title} — Part {p} of {num_parts}",
            category_slug=category_slug,
            target_duration_seconds=per_part,
            scheduled_date=sched_dt.strftime("%Y-%m-%d"),
            weekday_name=sched_dt.strftime("%A"),
            is_continuation=(p > 1),
            repeat_full_intro=False,
            continuation_hook=(
                f"Next {sched_dt.strftime('%A')} in Part {p + 1}, we uncover what happened next."
                if has_next else None
            ),
            previous_part_id=f"{sid}-p{p - 1}" if p > 1 else None,
        )
        episodes.append(ep)
    return [asdict(e) for e in episodes]


def can_publish_episode(episode: dict[str, Any], all_episodes: list[dict[str, Any]]) -> tuple[bool, str]:
    part_num = int(episode.get("part_number", 1))
    if part_num <= 1:
        return True, "Part 1 is eligible when approved."
    sid = episode.get("series_topic_id")
    prev = next(
        (e for e in all_episodes if e.get("series_topic_id") == sid and int(e.get("part_number", 0)) == part_num - 1),
        None,
    )
    if not prev:
        return False, f"Previous episode Part {part_num - 1} for series {sid} not found."
    if prev.get("status") != "published":
        return False, f"Blocked: Part {part_num} cannot be published before Part {part_num - 1} (status: {prev.get('status')})."
    return True, f"Part {part_num - 1} is published; Part {part_num} is eligible."
