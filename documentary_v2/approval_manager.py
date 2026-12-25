"""Approval-only state manager. No publishing, uploading, or scheduling code exists here."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso

MIN_MAIN_SECONDS, MAX_MAIN_SECONDS, MAX_FILE_SIZE_MB = 180.0, 240.0, 100.0

class ApprovalManager:
    def __init__(self, queue_path: Path) -> None:
        self.queue_path = Path(queue_path)
        self.data_dir = self.queue_path.parent
        self.decision_log_path = self.data_dir / "decision_log.json"
        self.revision_tasks_path = self.data_dir / "revision_tasks.json"

    def _load(self) -> list[dict[str, Any]]:
        if not self.queue_path.exists(): return []
        data = json.loads(self.queue_path.read_text(encoding="utf-8"))
        if not isinstance(data, list): raise ValueError("Review queue must be a JSON array.")
        return data

    def _save(self, items: list[dict[str, Any]]) -> None:
        atomic_write_json(self.queue_path, items)

    def _append(self, path: Path, value: dict[str, Any]) -> None:
        rows = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        if not isinstance(rows, list): raise ValueError(f"{path.name} must contain a JSON array.")
        rows.append(value); atomic_write_json(path, rows)

    def _find(self, items: list[dict[str, Any]], production_id: str) -> dict[str, Any]:
        for item in items:
            if item.get("production_id") == production_id: return item
        raise KeyError(f"Unknown production_id: {production_id}")

    def _decision(self, item: dict[str, Any], action: str, reviewer: str, notes: str) -> dict[str, Any]:
        row = {"production_id": item["production_id"], "action": action, "reviewer": reviewer,
            "notes": notes, "timestamp": utc_now_iso(), "publishing_enabled": False, "publishing_triggered": False}
        item.setdefault("decision_history", []).append(row)
        item["publishing_enabled"] = False; item["publishing_triggered"] = False
        self._append(self.decision_log_path, row)
        return row

    def submit_for_review(self, item: dict[str, Any]) -> dict[str, Any]:
        if item.get("is_test_only") or item.get("mode") in {"pilot", "test"}:
            raise ValueError("Pilot/test videos cannot enter the production approval queue.")
        if not item.get("qc_passed"): raise ValueError("QC must pass before review.")
        duration = float(item.get("duration_seconds") or 0)
        mode = item.get("mode", "main")
        if mode == "main" and not MIN_MAIN_SECONDS <= duration <= MAX_MAIN_SECONDS:
            raise ValueError(f"Each main documentary part must be 180-240 seconds; split complete topics into numbered parts rather than omitting information. Received {duration:.2f}s.")
        if mode == "short" and not 30.0 <= duration <= 60.0:
            raise ValueError(f"Short-form video must be 30-60 seconds; received {duration:.2f}s.")
        if mode == "short" and item.get("output_resolution") != "1080x1920":
            raise ValueError("Short-form video must be vertical 1080x1920.")
        size = float(item.get("size_mb") or 0)
        if size > MAX_FILE_SIZE_MB: raise ValueError("Video exceeds 100 MB maximum.")
        if item.get("render_engine") != "blender_3d": raise ValueError("Main documentary requires Blender 3D.")
        qc = item.get("qc") or {}
        if mode == "main" and not (qc.get("cinematic_3d_verified") and qc.get("data_graphics_present")):
            raise ValueError("QC must explicitly verify cinematic 3D and data graphics.")
        pid = item.get("production_id")
        if not pid: raise ValueError("production_id is required.")
        items = self._load()
        if any(x.get("production_id") == pid for x in items): raise ValueError(f"Duplicate production ID: {pid}")
        record = {**item, "is_test_only": False, "status": "ready_for_review", "locked": False,
            "publishing_enabled": False, "publishing_triggered": False,
            "submitted_at": utc_now_iso(), "decision_history": []}
        items.append(record); self._save(items); return record

    def approve(self, production_id: str, reviewer: str = "owner", notes: str = "") -> dict[str, Any]:
        items = self._load(); item = self._find(items, production_id)
        if item.get("status") != "ready_for_review": raise ValueError("Only ready_for_review videos can be approved.")
        if not item.get("qc_passed") or item.get("render_engine") != "blender_3d":
            raise ValueError("Approval blocked: QC or Blender 3D verification missing.")
        mode = item.get("mode", "main")
        duration = float(item.get("duration_seconds") or 0)
        if mode == "main":
            qc = item.get("qc") or {}
            if not MIN_MAIN_SECONDS <= duration <= MAX_MAIN_SECONDS or not qc.get("cinematic_3d_verified") or not qc.get("data_graphics_present"):
                raise ValueError("Approval blocked: main documentary part must be 180-240 seconds and pass strict 3D/data QC.")
        elif mode == "short":
            if not 30.0 <= duration <= 60.0 or item.get("output_resolution") != "1080x1920":
                raise ValueError("Approval blocked: short-form duration or vertical resolution failed.")
        else:
            raise ValueError(f"Unsupported approval mode: {mode}.")
        item.update({"status": "approved", "locked": True, "approved_at": utc_now_iso(), "approved_by": reviewer})
        self._decision(item, "approve", reviewer, notes); self._save(items); return item

    def reject(self, production_id: str, reviewer: str = "owner", reason: str = "") -> dict[str, Any]:
        items = self._load(); item = self._find(items, production_id)
        if item.get("status") not in {"ready_for_review", "qc_failed", "revision_requested"}: raise ValueError("Invalid rejection state.")
        item.update({"status": "rejected", "locked": False})
        self._decision(item, "reject", reviewer, reason); self._save(items); return item

    def request_revision(self, production_id: str, reviewer: str = "owner", feedback: str = "") -> dict[str, Any]:
        items = self._load(); item = self._find(items, production_id)
        if item.get("status") not in {"ready_for_review", "qc_failed", "rejected", "revision_requested"}: raise ValueError("Invalid revision state.")
        item.update({"status": "revision_requested", "locked": False})
        decision = self._decision(item, "request_revision", reviewer, feedback)
        self._append(self.revision_tasks_path, {"production_id": production_id, "feedback": feedback,
            "status": "open", "created_at": decision["timestamp"], "created_by": reviewer})
        self._save(items); return item
