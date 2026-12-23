"""Bubu Studio 2.0 — Atomic Checkpoints, Job Locks & Frame Recovery."""
from __future__ import annotations
import hashlib, json, os, uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def atomic_write_json(path: Path, payload: Any) -> None:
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
def job_lock(locks_dir: Path, job_id: str) -> Iterator[Path]:
    locks_dir.mkdir(parents=True, exist_ok=True)
    lp = locks_dir / f"{job_id}.lock"
    fd = os.open(str(lp), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.write(fd, json.dumps({"job_id": job_id, "locked_at": utc_now_iso()}).encode("utf-8"))
        os.close(fd)
        yield lp
    finally:
        if lp.exists():
            lp.unlink()

def generate_production_id(slug: str) -> str:
    return f"doc2-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{slug[:12]}-{uuid.uuid4().hex[:8]}"
