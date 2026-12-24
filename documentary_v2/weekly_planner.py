"""Bubu Studio 2.0 — Editable Weekly Topic Schedule & Manual Override Planner."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from documentary_v2.checkpoint_manager import atomic_write_json

DEFAULT_WEEKLY_SCHEDULE: dict[str, Any] = {
    "version": "2.1", "avoid_topics": [],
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
    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path
    def load(self) -> dict[str, Any]:
        return json.loads(self.config_path.read_text(encoding="utf-8")) if self.config_path.exists() else json.loads(json.dumps(DEFAULT_WEEKLY_SCHEDULE))
    def save(self, schedule: dict[str, Any]) -> None:
        atomic_write_json(self.config_path, schedule)
    def resolve_day_plan(self, day_name: str) -> dict[str, Any]:
        e = self.load()["days"][day_name]
        use_manual = bool(e.get("manual_topic")) and e.get("status") in {"locked", "approved"}
        return {**e, "day_name": day_name, "use_manual_topic": use_manual}
