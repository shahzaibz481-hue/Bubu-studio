"""Bubu Studio 2.0 — Approval-First Publishing State Machine."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso

class ApprovalManager:
    def __init__(self, queue_path: Path) -> None:
        self.queue_path = queue_path

    def _load(self) -> list[dict[str, Any]]:
        if not self.queue_path.exists():
            return []
        try:
            d = json.loads(self.queue_path.read_text(encoding="utf-8"))
            return d if isinstance(d, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def submit_for_review(self, item: dict[str, Any]) -> dict[str, Any]:
        if not item.get("qc_passed"):
            raise ValueError("QC must pass before review.")
        items = self._load()
        rec = {**item, "status": "ready_for_review", "locked": False, "submitted_at": utc_now_iso()}
        items.append(rec)
        atomic_write_json(self.queue_path, items)
        return rec

    def approve(self, production_id: str, reviewer: str = "owner") -> dict[str, Any]:
        items = self._load()
        for item in items:
            if item.get("production_id") == production_id:
                item["status"] = "approved"
                item["locked"] = True
                item["approved_at"] = utc_now_iso()
                item["approved_by"] = reviewer
                atomic_write_json(self.queue_path, items)
                return item
        raise KeyError(f"Unknown production_id: {production_id}")
