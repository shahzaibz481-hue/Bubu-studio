"""Free documentary-mode planning utilities.

This module is intentionally isolated from the legacy cartoon pipeline. It does
not publish, call paid services, or silently change YouTube audience settings.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "documentary_mode.json"

WEEKDAY_KEYS = {
    0: "monday", 1: "tuesday", 2: "wednesday", 3: "thursday",
    4: "friday", 5: "saturday",
}


def load_config(path: Path = CONFIG_PATH) -> dict:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def category_for_day(day: date, performance: dict | None = None,
                     history: list[str] | None = None,
                     config: dict | None = None) -> str:
    """Return fixed Mon-Sat category; Sunday uses 28-day performance or rotation."""
    cfg = config or load_config()
    calendar = cfg["category_calendar"]
    if day.weekday() in WEEKDAY_KEYS:
        return calendar[WEEKDAY_KEYS[day.weekday()]]
    if performance:
        ranked = []
        weights = cfg["sunday_selection"]["weights"]
        for key, metrics in performance.items():
            if metrics.get("videos", 0) < cfg["sunday_selection"]["minimum_videos_per_category"]:
                continue
            score = sum(float(metrics.get(metric, 0) or 0) * weight
                        for metric, weight in weights.items())
            ranked.append((score, key))
        if ranked:
            return max(ranked)[1]
    used = history or []
    choices = list(cfg["categories"])
    for key in reversed(used):
        if key in choices and len(choices) > 1:
            choices.remove(key)
    return choices[0]


def quality_gate(report: dict) -> tuple[bool, list[str]]:
    """Block release when any mandatory editorial/technical check is absent or false."""
    required = (
        "hook_first_10_seconds", "verified_facts_and_sources",
        "visuals_match_narration", "meaningful_visual_progression",
        "natural_clear_urdu_hindi_voice", "balanced_audio",
        "accurate_subtitles", "strong_ending", "1080p_render",
        "rights_checked",
    )
    failures = [key for key in required if report.get(key) is not True]
    return not failures, failures


def tiktok_schedule() -> list[str]:
    """Eight local posting windows, exactly three hours apart."""
    return [f"{hour:02d}:00" for hour in range(0, 24, 3)]
