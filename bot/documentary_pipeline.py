#!/usr/bin/env python3
"""Documentary pipeline gates for Bubu Studio.

This module deliberately separates render readiness from owner approval.
It never publishes content. Publishing must be performed by an authorized
platform connector after an owner-approved queue item is read back.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "docs" / "documentary-queue.json"
REQUIRED = ("video", "script", "sources", "captions", "thumbnail")


def load_queue() -> dict:
    if not QUEUE.exists():
        return {"version": 1, "items": []}
    return json.loads(QUEUE.read_text(encoding="utf-8"))


def save_queue(data: dict) -> None:
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    tmp = QUEUE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(QUEUE)


def probe_video(path: Path) -> dict:
    cmd = ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video:
        raise ValueError("No video stream found")
    return {
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "duration": float(data.get("format", {}).get("duration", 0)),
        "has_audio": audio is not None,
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name") if audio else None,
    }


def asset_path(value: str) -> Path:
    candidate = (ROOT / value).resolve()
    if not candidate.is_relative_to(ROOT.resolve()):
        raise ValueError("Asset path escapes repository root")
    return candidate


def validate_item(item: dict) -> list[str]:
    errors = []
    for key in REQUIRED:
        if not item.get(key):
            errors.append(f"Missing {key}")
    for key in ("script", "captions", "thumbnail"):
        if item.get(key):
            try:
                if not asset_path(str(item[key])).is_file():
                    errors.append(f"{key} file does not exist")
            except ValueError as exc:
                errors.append(f"Invalid {key} path: {exc}")
    try:
        video_path = asset_path(str(item.get("video", "")))
    except ValueError as exc:
        errors.append(f"Invalid video path: {exc}")
        return errors
    if not video_path.is_file():
        errors.append("Video file does not exist")
        return errors
    try:
        meta = probe_video(video_path)
        if meta["width"] < 1920 or meta["height"] < 1080:
            errors.append("Video must be at least 1920x1080")
        if meta["duration"] < 30:
            errors.append("Video is shorter than 30 seconds")
        if not meta["has_audio"]:
            errors.append("Video has no audio stream")
        item["technical_check"] = meta
    except (OSError, subprocess.CalledProcessError, ValueError, json.JSONDecodeError) as exc:
        errors.append(f"Video probe failed: {exc}")
    if not isinstance(item.get("sources"), list) or not item.get("sources"):
        errors.append("At least one research source is required")
    elif any(not isinstance(source, str) or not source.startswith("https://") for source in item["sources"]):
        errors.append("Every research source must be an HTTPS URL")
    if item.get("status") not in ("rendered", "needs_review", "approved", "rejected", "published"):
        errors.append("Invalid workflow status")
    return errors


def set_status(item_id: str, status: str) -> None:
    data = load_queue()
    for item in data["items"]:
        if item.get("id") != item_id:
            continue
        if status == "approved":
            errors = validate_item(item)
            if errors:
                raise SystemExit("Cannot approve: " + "; ".join(errors))
            item["status"] = "approved"
            item["approved_at"] = datetime.now(timezone.utc).isoformat()
        elif status == "rejected":
            item["status"] = "rejected"
            item["rejected_at"] = datetime.now(timezone.utc).isoformat()
        else:
            raise SystemExit("Unsupported status")
        save_queue(data)
        print(f"{item_id}: {status}")
        return
    raise SystemExit(f"Queue item not found: {item_id}")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    approve = sub.add_parser("approve")
    approve.add_argument("item_id")
    reject = sub.add_parser("reject")
    reject.add_argument("item_id")
    args = parser.parse_args()

    if args.command == "validate":
        data = load_queue()
        failures = 0
        for item in data["items"]:
            errors = validate_item(item)
            print(f"{item.get('id')}: {'PASS' if not errors else 'FAIL'}")
            for error in errors:
                print(f"  - {error}")
            failures += bool(errors)
        sys.exit(1 if failures else 0)
    elif args.command == "approve":
        set_status(args.item_id, "approved")
    elif args.command == "reject":
        set_status(args.item_id, "rejected")


if __name__ == "__main__":
    main()
