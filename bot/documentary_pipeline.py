#!/usr/bin/env python3
"""Documentary review queue quality gate. Never publishes content."""
from __future__ import annotations
import argparse, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "docs" / "documentary-queue.json"
REQUIRED = ("id", "title", "video", "script", "sources", "captions", "thumbnail")
REVIEWABLE = {"rendered", "needs_review"}

def load_queue():
    if not QUEUE.exists():
        return {"version": 1, "items": []}
    data = json.loads(QUEUE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("Queue must be an object containing an items array")
    return data

def save_queue(data):
    tmp = QUEUE.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(QUEUE)

def safe_asset(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Asset path is empty")
    p = (ROOT / value).resolve()
    p.relative_to(ROOT.resolve())
    return p

def probe_video(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True
    )
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video:
        raise ValueError("No video stream found")
    return {
        "width": int(video.get("width", 0)), "height": int(video.get("height", 0)),
        "duration": float(data.get("format", {}).get("duration", 0)),
        "has_audio": audio is not None,
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name") if audio else None,
    }

def validate_item(item):
    errors = []
    if not isinstance(item, dict):
        return ["Queue item must be an object"]
    for key in REQUIRED:
        if not item.get(key):
            errors.append(f"Missing {key}")
    if errors:
        return errors
    for key in ("script", "captions", "thumbnail"):
        try:
            p = safe_asset(item[key])
            if not p.is_file():
                errors.append(f"{key} file does not exist")
        except (ValueError, OSError):
            errors.append(f"{key} path is invalid or outside repository")
    try:
        video_path = safe_asset(item["video"])
        if not video_path.is_file():
            errors.append("Video file does not exist")
        else:
            meta = probe_video(video_path)
            item["technical_check"] = meta
            if meta["width"] < 1920 or meta["height"] < 1080:
                errors.append("Video must be at least 1920x1080")
            if meta["duration"] < 30:
                errors.append("Video is shorter than 30 seconds")
            if not meta["has_audio"]:
                errors.append("Video has no audio stream")
    except (ValueError, OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        errors.append(f"Video validation failed: {exc}")
    sources = item.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("At least one research source is required")
    elif any(not isinstance(s, str) or urlparse(s).scheme not in ("http", "https") or not urlparse(s).netloc for s in sources):
        errors.append("Every research source must be a valid HTTP(S) URL")
    if item.get("status") not in REVIEWABLE | {"approved", "rejected", "published"}:
        errors.append("Invalid workflow status")
    return errors

def set_status(item_id, status):
    data = load_queue()
    for item in data["items"]:
        if item.get("id") != item_id:
            continue
        if status == "approved":
            if item.get("status") not in REVIEWABLE:
                raise SystemExit(f"Cannot approve item in status {item.get('status')!r}")
            errors = validate_item(item)
            if errors:
                raise SystemExit("Cannot approve: " + "; ".join(errors))
            item["status"] = "approved"
            item["approved_at"] = datetime.now(timezone.utc).isoformat()
        elif status == "rejected":
            if item.get("status") not in REVIEWABLE:
                raise SystemExit(f"Cannot reject item in status {item.get('status')!r}")
            item["status"] = "rejected"
            item["rejected_at"] = datetime.now(timezone.utc).isoformat()
        else:
            raise SystemExit("Unsupported decision")
        save_queue(data)
        print(f"{item_id}: {status}")
        return
    raise SystemExit(f"Queue item not found: {item_id}")

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    for action in ("approve", "reject"):
        p = sub.add_parser(action)
        p.add_argument("item_id")
    args = parser.parse_args()
    if args.command == "validate":
        data = load_queue()
        failures = 0
        seen = set()
        for item in data["items"]:
            item_id = item.get("id") if isinstance(item, dict) else None
            errors = validate_item(item)
            if not item_id or item_id in seen:
                errors.append("Missing or duplicate item ID")
            seen.add(item_id)
            print(f"{item_id or '<unknown>'}: {'PASS' if not errors else 'FAIL'}")
            for error in errors:
                print(f"  - {error}")
            failures += bool(errors)
        sys.exit(1 if failures else 0)
    set_status(args.item_id, "approved" if args.command == "approve" else "rejected")

if __name__ == "__main__":
    main()
