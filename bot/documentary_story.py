"""Documentary episode schema validation, separate from the legacy cartoon story schema."""
from __future__ import annotations

REQUIRED_EPISODE = ("id", "category", "language", "title", "hook", "scenes", "sources")
REQUIRED_SCENE = ("start", "end", "narration_ur", "narration_hi", "visual", "on_screen_text")

def validate_episode(episode: dict) -> list[str]:
    errors = [f"missing episode field: {k}" for k in REQUIRED_EPISODE if not episode.get(k)]
    if episode.get("language") not in ("ur", "hi", "ur-hi"):
        errors.append("language must be ur, hi, or ur-hi")
    if not isinstance(episode.get("scenes"), list) or not episode.get("scenes"):
        return errors + ["scenes must be a non-empty list"]
    previous_end = -1
    for i, scene in enumerate(episode["scenes"], 1):
        for key in REQUIRED_SCENE:
            if key not in scene or scene.get(key) is None or scene.get(key) == "":
                errors.append(f"scene {i}: missing {key}")
        try:
            start, end = float(scene["start"]), float(scene["end"])
            if start < 0 or end <= start:
                errors.append(f"scene {i}: invalid time range")
            if start < previous_end:
                errors.append(f"scene {i}: overlaps previous scene")
            previous_end = end
        except (KeyError, TypeError, ValueError):
            errors.append(f"scene {i}: start/end must be numeric")
    if not isinstance(episode.get("sources"), list) or not episode["sources"]:
        errors.append("at least one source URL is required")
    return errors

def release_eligible(episode: dict, quality_report: dict) -> tuple[bool, list[str]]:
    errors = validate_episode(episode)
    from .documentary import quality_gate
    passed, failures = quality_gate(quality_report)
    errors.extend(f"quality check failed: {key}" for key in failures)
    return not errors, errors
