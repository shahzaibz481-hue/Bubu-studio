"""Publishing is intentionally disabled in Documentary Studio V2.

This compatibility module fails closed so legacy callers cannot upload, schedule,
or post content. Owner approval is only a review decision.
"""
from __future__ import annotations
from typing import Any

DISABLED_MESSAGE = "Publishing is disabled in Documentary Studio V2. No upload or scheduling action was performed."

def audit_platform_connections(env: dict[str, str] | None = None) -> dict[str, Any]:
    return {name: {"connected": False, "missing_secrets": ["publishing_disabled_by_scope"]}
            for name in ("youtube", "youtube_shorts", "tiktok", "instagram", "facebook")}

def check_publish_eligibility(item: dict[str, Any], all_items: list[dict[str, Any]], platform: str) -> tuple[bool, str]:
    return False, DISABLED_MESSAGE

def publish_approved_item(*args: Any, **kwargs: Any) -> dict[str, Any]:
    return {"published": False, "scheduled": False, "upload_started": False, "error": DISABLED_MESSAGE}
