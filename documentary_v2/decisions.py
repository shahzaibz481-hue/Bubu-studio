"""Apply owner decisions that the dashboard files as small JSON notes in `data/doc_v2/decisions/inbox/`.

GitHub itself authenticates the person (only accounts with write access can commit); the workflow
passes the committer's login and only the repository owner is accepted. An approval lets the separate
posting workflow post the video; this module holds no credentials and posts nothing itself.
The dashboard assistant files its commands the same way ({"command": ...}): next topic, topics to avoid,
posting or production on and off, an early start, and which posts the
owner has made with ChatGPT.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso
from documentary_v2.standards import blocking_reasons
from documentary_v2.weekly_planner import WeeklyPlanner

ACTIONS = {"approve", "reject", "revision"}
COMMANDS = {"topic", "avoid", "posting", "production", "start", "posted"}
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
SETTINGS = "studio_settings.json"
SITES = {"youtube": r"https://((www|m)\.)?(youtube\.com|youtu\.be)/[\w./?=&%-]+$", "tiktok": r"https://((www|vm|vt)\.)?tiktok\.com/[\w./?=&%@-]+$", "instagram": r"https://(www\.)?instagram\.com/[\w./?=&%-]+$"}
PID = re.compile(r"^[A-Za-z0-9._-]{3,120}$")


def settings(data: Path) -> dict[str, Any]:
    f = data / SETTINGS
    return {"posting": True, "production": True, **(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})}


def run_command(data: Path, d: dict[str, Any]) -> None:
    planner = WeeklyPlanner(data / "weekly_schedule.json"); c = d["command"]
    if c == "topic": planner.update_day(d["day"], manual_topic=d["topic"], status="locked" if d["topic"] else "ai_research")
    elif c == "avoid": planner.add_avoid_topic(d["topic"])
    elif c in ("posting", "production"): atomic_write_json(data / SETTINGS, {**settings(data), c: d["on"]})
    elif c == "posted":
        from documentary_v2.publisher import posted_by_owner
        posted_by_owner(data, d["video"], d["urls"])


def parse(path: Path) -> dict[str, Any]:
    if path.stat().st_size > 8000: raise ValueError("decision file is too large")
    d = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(d, dict) and d.get("command") in COMMANDS:
        out: dict[str, Any] = {"command": d["command"]}; topic = re.sub(r"\s+", " ", str(d.get("topic", ""))).strip()
        if d["command"] in ("topic", "avoid"):
            if len(topic) > 80 or re.search(r"[<>{}\\]", topic) or (d["command"] == "avoid" and len(topic) < 3): raise ValueError("not a usable topic")
            out["topic"] = topic
        if d["command"] == "topic":
            if d.get("day") not in DAYS: raise ValueError("unknown day")
            out["day"] = d["day"]
        if d["command"] in ("posting", "production"):
            if not isinstance(d.get("on"), bool): raise ValueError("on must be true or false")
            out["on"] = d["on"]
        if d["command"] == "posted":
            urls = d.get("urls"); video = str(d.get("video", ""))
            if not PID.match(video) or not isinstance(urls, dict) or not urls or not set(urls) <= set(SITES): raise ValueError("not a valid posting note")
            for k, u in urls.items():
                if u and not (isinstance(u, str) and len(u) < 300 and re.match(SITES[k], u)): raise ValueError(f"not a {k} link")
            out.update(video=video, urls={k: u or "" for k, u in urls.items()})
        return out
    if not isinstance(d, dict) or d.get("decision") not in ACTIONS or not PID.match(str(d.get("video", ""))): raise ValueError("not a valid decision note")
    return {"decision": d["decision"], "video": d["video"], "note": str(d.get("note", ""))[:2000]}


def parts_of(mgr: ApprovalManager, main_id: str, decision: str) -> list[str]:
    """The six parts are cut from the main documentary, so its decision covers those not yet decided on."""
    states = {"ready_for_review"} if decision == "approve" else {"ready_for_review", "approved"}
    return [i["production_id"] for i in mgr._load() if i.get("mode") == "clip" and i.get("main_production_id") == main_id and i.get("status") in states and not (decision == "approve" and blocking_reasons(i))]


def apply_inbox(data: Path, actor: str, owner: str) -> list[dict[str, Any]]:
    """Process every waiting note once. Each result, accepted or refused, is kept in the audit log."""
    box, done, mgr, out = data / "decisions" / "inbox", data / "decisions" / "processed", ApprovalManager(data / "review_queue.json"), []
    done.mkdir(parents=True, exist_ok=True)
    for f in sorted(box.glob("*.json")):
        res: dict[str, Any] = {"file": f.name, "actor": actor, "timestamp": utc_now_iso()}
        try:
            if actor.lower() != owner.lower(): raise PermissionError(f"{actor} is not the owner")
            d = parse(f); res.update(d)
            if "command" in d:
                run_command(data, d); res["result"] = "recorded"; mgr._append(data / "command_log.json", res); shutil.move(str(f), done / f.name); out.append(res); continue
            act = {"approve": mgr.approve, "reject": mgr.reject, "revision": mgr.request_revision}[d["decision"]]; act(d["video"], actor, d["note"]); res["result"] = "recorded"; res["parts"] = 0
            for part in parts_of(mgr, d["video"], d["decision"]): act(part, actor, "Decided together with the main documentary"); res["parts"] += 1
        except Exception as exc:
            res.update(result="refused", reason=str(exc)); mgr._append(data / "refused_decisions.json", res)
        shutil.move(str(f), done / f.name); out.append(res)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/doc_v2"); ap.add_argument("--actor", required=True); ap.add_argument("--owner", required=True); a = ap.parse_args(argv)
    for r in apply_inbox(Path(a.data), a.actor, a.owner): print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
