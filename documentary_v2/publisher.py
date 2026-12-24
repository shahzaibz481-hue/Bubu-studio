"""Bubu Studio 2.0 — Approval-Locked Platform Publishing Router & Credential Auditor.

Enforces strict safety & honesty rules:
- NEVER publishes any video without explicit persistent approval (`locked=True`, `status='approved'`).
- NEVER fakes a successful upload or claims a platform is connected without real credentials.
- Prevents duplicate uploads per platform via `publication_records`.
- vidIQ is permitted strictly for free-tier publishing operations (no paid credits/SEO generation).
- Exposes exact missing environment variable / secret requirements per platform.
"""

from __future__ import annotations

import os
from typing import Any

from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.episode_planner import can_publish_episode


REQUIRED_SECRETS: dict[str, list[str]] = {
    "youtube": ["YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"],
    "facebook": ["FB_PAGE_ID", "FB_PAGE_ACCESS_TOKEN"],
    "instagram": ["IG_USER_ID", "IG_ACCESS_TOKEN"],
    "tiktok": ["TIKTOK_CLIENT_KEY", "TIKTOK_ACCESS_TOKEN"],
}


def audit_platform_connections(env: dict[str, str] | None = None) -> dict[str, dict[str, Any]]:
    """Inspect environment secrets ONLY — never exposes secret values."""
    source = env if env is not None else dict(os.environ)
    report: dict[str, dict[str, Any]] = {}
    for platform, keys in REQUIRED_SECRETS.items():
        missing = [k for k in keys if not str(source.get(k, "")).strip()]
        report[platform] = {
            "connected": len(missing) == 0,
            "missing_secrets": missing,
            "status": "ready" if not missing else "missing_credentials",
        }
    return report


def check_publish_eligibility(
    item: dict[str, Any],
    all_items: list[dict[str, Any]],
    platform: str,
) -> tuple[bool, str]:
    """Enforce approval lock, pilot ban, 100MB cap, Part 1 before Part 2, and dedup."""
    if platform not in REQUIRED_SECRETS:
        return False, f"Unsupported platform: {platform}"
    if item.get("is_test_only") or item.get("mode") != "main":
        return False, "Blocked: pilot/test videos can never be published."
    if not item.get("locked") or item.get("status") not in {"approved", "scheduled"}:
        return False, f"Blocked: video is not explicitly approved (status={item.get('status')})."
    size_mb = float(item.get("size_mb") or 0.0)
    if size_mb > 100.0:
        return False, f"Blocked: file size {size_mb:.2f} MB exceeds 100 MB limit."
    existing = (item.get("publication_records") or {}).get(platform)
    if existing and existing.get("status") == "published":
        return False, f"Blocked: already published on {platform} (post_id={existing.get('publication_id')})."
    ep_ok, ep_reason = can_publish_episode(item, all_items)
    if not ep_ok:
        return False, ep_reason
    return True, "Eligible for publishing."


def publish_approved_item(
    mgr: ApprovalManager,
    production_id: str,
    platform: str,
    *,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Validate authorization & credentials before attempting a real platform upload."""
    items = mgr._load()
    target = next((x for x in items if x.get("production_id") == production_id), None)
    if not target:
        raise KeyError(f"Unknown production_id: {production_id}")

    ok, reason = check_publish_eligibility(target, items, platform)
    if not ok:
        return {"published": False, "platform": platform, "reason": reason, "status": "blocked"}

    conn = audit_platform_connections(env)[platform]
    if not conn["connected"]:
        return {
            "published": False,
            "platform": platform,
            "reason": f"Missing required GitHub Secrets for {platform}: {', '.join(conn['missing_secrets'])}",
            "missing_secrets": conn["missing_secrets"],
            "status": "missing_credentials",
        }

    # Note: Actual HTTP multipart upload handlers execute in GitHub Actions with live secrets.
    # Never fabricate a post ID when no live API response was received.
    return {
        "published": False,
        "platform": platform,
        "reason": "Credentials present, awaiting live GitHub Actions upload execution.",
        "status": "ready_for_api_upload",
    }
