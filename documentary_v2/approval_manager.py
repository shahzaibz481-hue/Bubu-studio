"""Bubu Studio 2.0 — Approval-First Publishing State Machine (V2.2).

Strict production queue protection:
- Pilot/test videos are hard-blocked from entering `review_queue.json`.
- Only validated 3-4 min (180-240s) main documentaries <= 100 MB can enter production review.
- Never allows duplicate production IDs or unapproved publishing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso

VALID_STATUSES = {
    "queued", "researching", "scripting", "narration", "rendering", "editing",
    "subtitles", "validation", "test_only", "ready_for_review", "approved",
    "rejected", "revision_requested", "scheduled", "published", "failed", "recovering",
}


class ApprovalManager:
    def __init__(self, queue_path: Path) -> None:
        self.queue_path = queue_path

    def _load(self) -> list[dict[str, Any]]:
        if not self.queue_path.exists():
            return []
        try:
            data = json.loads(self.queue_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def _save(self, items: list[dict[str, Any]]) -> None:
        atomic_write_json(self.queue_path, items)

    def submit_for_review(self, item: dict[str, Any]) -> dict[str, Any]:
        """Add a validated 3-4 min production documentary to the owner's review queue."""
        if item.get("is_test_only") or item.get("mode") in {"pilot", "test"}:
            raise ValueError("TEST ONLY pilot videos cannot enter the production approval queue.")
        if not item.get("qc_passed"):
            raise ValueError("Documentary cannot enter review queue without passing QC.")
        size_mb = item.get("size_mb")
        if size_mb is not None and float(size_mb) > 100.0:
            raise ValueError(f"Documentary size {size_mb} MB exceeds the 100 MB maximum limit.")
        dur = item.get("duration_seconds")
        if item.get("mode") == "main" and dur is not None and not (180.0 <= float(dur) <= 240.0):
            raise ValueError(f"Main documentary duration {dur}s must be between 180s and 240s.")

        items = self._load()
        prod_id = item["production_id"]
        if any(x.get("production_id") == prod_id for x in items):
            raise ValueError(f"Production ID {prod_id} is already in the review queue.")
        record = {
            **item,
            "is_test_only": False,
            "status": "ready_for_review",
            "locked": False,
            "submitted_at": utc_now_iso(),
            "decision_history": [],
            "publication_records": {},
        }
        items.append(record)
        self._save(items)
        return record

    def approve(self, production_id: str, reviewer: str = "owner", notes: str = "") -> dict[str, Any]:
        items = self._load()
        for item in items:
            if item.get("production_id") == production_id:
                if item.get("is_test_only"):
                    raise ValueError("TEST ONLY video cannot be approved for publishing.")
                if item.get("status") == "published":
                    raise ValueError("Already published; duplicate publishing blocked.")
                item["status"] = "approved"
                item["locked"] = True
                item["approved_at"] = utc_now_iso()
                item["approved_by"] = reviewer
                item["decision_history"].append({"action": "approve", "by": reviewer, "notes": notes, "at": utc_now_iso()})
                self._save(items)
                return item
        raise KeyError(f"Unknown production_id: {production_id}")

    def reject(self, production_id: str, reviewer: str = "owner", reason: str = "") -> dict[str, Any]:
        items = self._load()
        for item in items:
            if item.get("production_id") == production_id:
                item["status"] = "rejected"
                item["locked"] = False
                item["decision_history"].append({"action": "reject", "by": reviewer, "notes": reason, "at": utc_now_iso()})
                self._save(items)
                return item
        raise KeyError(f"Unknown production_id: {production_id}")

    def request_revision(self, production_id: str, reviewer: str = "owner", feedback: str = "") -> dict[str, Any]:
        items = self._load()
        for item in items:
            if item.get("production_id") == production_id:
                item["status"] = "revision_requested"
                item["locked"] = False
                item["decision_history"].append({"action": "request_revision", "by": reviewer, "notes": feedback, "at": utc_now_iso()})
                self._save(items)
                return item
        raise KeyError(f"Unknown production_id: {production_id}")

    def record_publication(
        self,
        production_id: str,
        platform: str,
        publication_id: str | None,
        success: bool,
        error: str | None = None,
        post_url: str | None = None,
    ) -> dict[str, Any]:
        items = self._load()
        for item in items:
            if item.get("production_id") == production_id:
                if not item.get("locked") or item.get("status") not in {"approved", "scheduled", "published"}:
                    raise PermissionError("Cannot publish an unapproved video.")
                existing = item["publication_records"].get(platform)
                if existing and existing.get("status") == "published":
                    raise ValueError(f"Duplicate publish blocked for {production_id} on {platform}.")
                item["publication_records"][platform] = {
                    "status": "published" if (success and publication_id) else "failed",
                    "publication_id": publication_id if success else None,
                    "post_url": post_url if success else None,
                    "error": error,
                    "at": utc_now_iso(),
                }
                if success and publication_id:
                    item["status"] = "published"
                self._save(items)
                return item
        raise KeyError(f"Unknown production_id: {production_id}")
