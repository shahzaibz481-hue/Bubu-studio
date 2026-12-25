"""Bubu Studio 2.0 — Editable Weekly Topic Schedule & Owner Override Planner."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from documentary_v2.checkpoint_manager import atomic_write_json


DEFAULT_WEEKLY_SCHEDULE: dict[str, Any] = {
    "version": "2.1",
    "avoid_topics": [],
    "days": {
        "Monday": {"category_slug": "history-civilizations", "category_title": "History & Civilizations", "manual_topic": None, "status": "ai_research", "is_continuation": False},
        "Tuesday": {"category_slug": "mystery-unsolved", "category_title": "Mystery & Unsolved", "manual_topic": None, "status": "ai_research", "is_continuation": False},
        "Wednesday": {"category_slug": "science-universe", "category_title": "Science & Universe", "manual_topic": None, "status": "ai_research", "is_continuation": False},
        "Thursday": {"category_slug": "real-stories-events", "category_title": "Real Stories & Events", "manual_topic": None, "status": "ai_research", "is_continuation": False},
        "Friday": {"category_slug": "business-billionaires", "category_title": "Business & Billionaires", "manual_topic": None, "status": "ai_research", "is_continuation": False},
        "Saturday": {"category_slug": "hidden-world-geography", "category_title": "Hidden World & Geography", "manual_topic": None, "status": "ai_research", "is_continuation": False},
        "Sunday": {"category_slug": "weekly-champion", "category_title": "Weekly Champion", "manual_topic": None, "status": "ai_research", "is_continuation": False},
    },
}


class WeeklyPlanner:
    """Allows owner-editable categories, locked manual topics, continuations, and avoid-lists."""

    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path

    def load(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return json.loads(json.dumps(DEFAULT_WEEKLY_SCHEDULE))
        return json.loads(self.config_path.read_text(encoding="utf-8"))

    def save(self, schedule: dict[str, Any]) -> None:
        atomic_write_json(self.config_path, schedule)

    def update_day(
        self,
        day_name: str,
        *,
        category_slug: str | None = None,
        category_title: str | None = None,
        manual_topic: str | None = None,
        status: str | None = None,
        is_continuation: bool | None = None,
    ) -> dict[str, Any]:
        sched = self.load()
        if day_name not in sched["days"]:
            raise KeyError(f"Unknown weekday: {day_name}")
        if status is not None and status not in {"locked", "approved", "ai_research"}:
            raise ValueError(f"Invalid day status: {status}")

        entry = sched["days"][day_name]
        if category_slug is not None:
            entry["category_slug"] = category_slug
        if category_title is not None:
            entry["category_title"] = category_title
        if manual_topic is not None:
            entry["manual_topic"] = manual_topic
        if status is not None:
            entry["status"] = status
        if is_continuation is not None:
            entry["is_continuation"] = is_continuation

        self.save(sched)
        return entry

    def add_avoid_topic(self, topic: str) -> None:
        sched = self.load()
        if topic.strip() and topic.strip().lower() not in {t.lower() for t in sched["avoid_topics"]}:
            sched["avoid_topics"].append(topic.strip())
            self.save(sched)

    def is_avoided(self, topic_title: str) -> bool:
        sched = self.load()
        norm = topic_title.strip().lower()
        return any(a.lower() in norm for a in sched.get("avoid_topics", []))

    def resolve_day_plan(self, day_name: str) -> dict[str, Any]:
        sched = self.load()
        entry = sched["days"][day_name]
        manual = entry.get("manual_topic")
        use_manual = bool(manual) and entry.get("status") in {"locked", "approved"}
        return {
            **entry,
            "day_name": day_name,
            "use_manual_topic": use_manual,
            "selected_mode": "owner_override" if use_manual else "ai_research",
        }
