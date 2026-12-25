"""Documentary duration planning: 3-4 minute main films, separate short-form clips."""
from __future__ import annotations
import math, uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Any

from documentary_v2.standards import MAIN_MAX_SECONDS, MAIN_MIN_SECONDS, MAIN_TARGET_SECONDS

MAIN_DOC_MIN_SECONDS = int(MAIN_MIN_SECONDS)
MAIN_DOC_TARGET_SECONDS = int(MAIN_TARGET_SECONDS)
MAIN_DOC_MAX_SECONDS = int(MAIN_MAX_SECONDS)
# Anything longer than one complete film becomes numbered parts; nothing is cut to fit.
LONG_TOPIC_SPLIT_THRESHOLD_SECONDS = MAIN_DOC_MAX_SECONDS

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
    def __post_init__(self):
        if not self.episode_id:
            self.episode_id = f"{self.series_topic_id}-p{self.part_number}"

def calculate_adaptive_video_bitrate_kbps(duration_seconds: float, target_size_mb: float = 80.0,
    audio_bitrate_kbps: int = 160, min_video_kbps: int = 900, max_video_kbps: int = 2200) -> int:
    if duration_seconds <= 0: raise ValueError("duration_seconds must be positive.")
    total_kilobits = target_size_mb * 1024 * 8
    return max(min_video_kbps, min(max_video_kbps, int(round(total_kilobits / duration_seconds - audio_bitrate_kbps))))

def plan_documentary_episodes(topic_title: str, category_slug: str, estimated_seconds: int,
    start_date: datetime, content_type: str = "main_documentary", series_topic_id: str | None = None) -> list[dict[str, Any]]:
    if content_type != "main_documentary":
        return [{"series_topic_id": series_topic_id or f"short-{uuid.uuid4().hex[:8]}",
            "part_number": 1, "total_parts": 1, "title": topic_title, "category_slug": category_slug,
            "target_duration_seconds": estimated_seconds, "scheduled_date": start_date.strftime("%Y-%m-%d"),
            "weekday_name": start_date.strftime("%A"), "is_continuation": False, "repeat_full_intro": False,
            "continuation_hook": None, "content_type": content_type}]
    sid = series_topic_id or f"topic-{start_date.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6]}"
    estimate = max(MAIN_DOC_MIN_SECONDS, min(MAIN_DOC_MAX_SECONDS, int(estimated_seconds or MAIN_DOC_TARGET_SECONDS)))
    if estimated_seconds <= LONG_TOPIC_SPLIT_THRESHOLD_SECONDS:
        return [asdict(PlannedEpisode(sid, 1, 1, topic_title, category_slug, estimate,
            start_date.strftime("%Y-%m-%d"), start_date.strftime("%A"), False, False, None))]
    count = max(2, math.ceil(estimated_seconds / MAIN_DOC_MAX_SECONDS))
    per_part = max(MAIN_DOC_MIN_SECONDS, min(MAIN_DOC_MAX_SECONDS, round(estimated_seconds / count)))
    episodes = []
    for part in range(1, count + 1):
        date = start_date + timedelta(days=7 * (part - 1))
        episodes.append(PlannedEpisode(sid, part, count, f"{topic_title} — Part {part} of {count}",
            category_slug, per_part, date.strftime("%Y-%m-%d"), date.strftime("%A"), part > 1, False,
            f"Next week in Part {part + 1}, we continue the investigation." if part < count else None,
            f"{sid}-p{part - 1}" if part > 1 else None))
    return [asdict(x) for x in episodes]

def can_publish_episode(episode: dict[str, Any], all_episodes: list[dict[str, Any]]) -> tuple[bool, str]:
    part = int(episode.get("part_number", 1))
    if part <= 1: return True, "Part 1 is eligible for owner review when QC passes."
    sid = episode.get("series_topic_id")
    previous = next((x for x in all_episodes if x.get("series_topic_id") == sid and int(x.get("part_number", 0)) == part - 1), None)
    if not previous: return False, f"Previous episode Part {part - 1} for series {sid} not found."
    if previous.get("status") != "approved": return False, f"Blocked: Part {part} requires previous part approval (status: {previous.get('status')})."
    return True, f"Part {part - 1} is approved; Part {part} is eligible for production review."
