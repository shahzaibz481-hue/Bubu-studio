"""Bubu Studio 2.0 — Atomic Checkpoints, Job Locks & Frame-Level Recovery."""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_production_id(category_slug: str, topic_title: str | None = None) -> str:
    """Stable per-day/topic ID so failed workflow reruns reuse the same checkpoint folder."""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    seed = f"{date_part}:{category_slug}:{topic_title or uuid.uuid4().hex}"
    short = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
    return f"doc2-{date_part}-{category_slug[:12]}-{short}"


def atomic_write_json(path: Path, payload: Any) -> None:
    """Write JSON atomically via temp file + fsync + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f"{path.suffix}.{os.getpid()}.tmp")
    data = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@contextmanager
def job_lock(locks_dir: Path, job_id: str, owner: str = "github-actions") -> Iterator[Path]:
    """Exclusive file lock preventing duplicate runs for the same production ID."""
    locks_dir.mkdir(parents=True, exist_ok=True)
    lock_path = locks_dir / f"{job_id}.lock"
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise RuntimeError(f"Job {job_id} is already locked at {lock_path}") from exc
    try:
        meta = {"job_id": job_id, "owner": owner, "pid": os.getpid(), "locked_at": utc_now_iso()}
        os.write(fd, json.dumps(meta).encode("utf-8"))
        os.close(fd)
        yield lock_path
    finally:
        if lock_path.exists():
            lock_path.unlink()


@dataclass
class ChapterManifest:
    chapter_id: str
    title: str
    start_frame: int
    end_frame: int
    worker: str = "github-cpu"
    status: str = "pending"  # pending | rendering | validated | failed
    frame_checksums: dict[str, str] = field(default_factory=dict)
    attempts: int = 0
    last_error: str | None = None
    updated_at: str = field(default_factory=utc_now_iso)


class CheckpointManager:
    """Manages frame-level, batch-level, and chapter-level checkpoints."""

    def __init__(self, base_dir: Path, production_id: str) -> None:
        self.base_dir = base_dir
        self.production_id = production_id
        self.run_dir = base_dir / production_id
        self.frames_dir = self.run_dir / "frames"
        self.manifest_path = self.run_dir / "manifest.json"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.frames_dir.mkdir(parents=True, exist_ok=True)

    def load_manifest(self) -> dict[str, Any]:
        if not self.manifest_path.exists():
            return {
                "production_id": self.production_id,
                "created_at": utc_now_iso(),
                "updated_at": utc_now_iso(),
                "stage": "queued",
                "final_mp4_validated": False,
                "chapters": {},
            }
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def save_manifest(self, manifest: dict[str, Any]) -> None:
        manifest["updated_at"] = utc_now_iso()
        atomic_write_json(self.manifest_path, manifest)

    def register_chapter(self, chapter: ChapterManifest) -> None:
        manifest = self.load_manifest()
        if chapter.chapter_id not in manifest["chapters"]:
            manifest["chapters"][chapter.chapter_id] = asdict(chapter)
            self.save_manifest(manifest)

    def record_frame(self, chapter_id: str, frame_index: int, frame_path: Path) -> str:
        """Validate a rendered frame is non-empty and record its checksum atomically."""
        if not frame_path.exists() or frame_path.stat().st_size == 0:
            raise ValueError(f"Frame {frame_index} at {frame_path} is missing or empty.")
        checksum = sha256_file(frame_path)
        manifest = self.load_manifest()
        chapter = manifest["chapters"][chapter_id]
        chapter["frame_checksums"][str(frame_index)] = checksum
        chapter["updated_at"] = utc_now_iso()
        self.save_manifest(manifest)
        return checksum

    def find_missing_or_corrupt_frames(
        self,
        chapter_id: str,
        frame_pattern: str = "frame_{idx:05d}.png",
    ) -> list[int]:
        """Detect missing, empty, or checksum-corrupted frames in a chapter."""
        manifest = self.load_manifest()
        chapter = manifest["chapters"][chapter_id]
        start = int(chapter["start_frame"])
        end = int(chapter["end_frame"])
        expected_checksums: dict[str, str] = chapter.get("frame_checksums", {})

        bad_frames: list[int] = []
        for idx in range(start, end + 1):
            fpath = self.frames_dir / frame_pattern.format(idx=idx)
            if not fpath.exists() or fpath.stat().st_size == 0:
                bad_frames.append(idx)
                continue
            saved_hash = expected_checksums.get(str(idx))
            if saved_hash and sha256_file(fpath) != saved_hash:
                bad_frames.append(idx)
        return bad_frames

    def get_resume_frame(self, chapter_id: str, frame_pattern: str = "frame_{idx:05d}.png") -> int | None:
        """Return the exact first missing/invalid frame index, or None if chapter is complete."""
        bad = self.find_missing_or_corrupt_frames(chapter_id, frame_pattern)
        return bad[0] if bad else None

    def mark_chapter_validated(self, chapter_id: str) -> None:
        manifest = self.load_manifest()
        manifest["chapters"][chapter_id]["status"] = "validated"
        manifest["chapters"][chapter_id]["updated_at"] = utc_now_iso()
        self.save_manifest(manifest)

    def mark_final_mp4_validated(self, mp4_path: Path) -> None:
        if not mp4_path.exists() or mp4_path.stat().st_size == 0:
            raise ValueError("Cannot mark missing or empty MP4 as validated.")
        manifest = self.load_manifest()
        manifest["final_mp4_validated"] = True
        manifest["final_mp4_path"] = str(mp4_path)
        manifest["final_mp4_sha256"] = sha256_file(mp4_path)
        manifest["stage"] = "ready_for_review"
        self.save_manifest(manifest)

    def safe_cleanup_temp_frames(self) -> bool:
        """Only remove temporary frames AFTER final MP4 has passed validation."""
        manifest = self.load_manifest()
        if not manifest.get("final_mp4_validated"):
            return False
        for item in self.frames_dir.iterdir():
            if item.is_file():
                item.unlink()
        return True
