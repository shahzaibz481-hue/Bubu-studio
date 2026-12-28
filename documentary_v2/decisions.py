"""Apply owner decisions. The dashboard sends each one as a GitHub issue; `from_issue` turns it into small JSON notes in
`data/doc_v2/decisions/inbox/` (a note committed there by hand works too).

GitHub itself authenticates the person who opened the issue or made the commit; the workflow
passes that login and only the repository owner is accepted. An approval lets the separate
posting workflow post the video; this module holds no credentials and posts nothing itself.
The dashboard assistant files its commands the same way ({"command": ...}): next topic, topics to avoid,
posting (everywhere or on one platform) or production on and off, an early start, and which posts the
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
PLATFORMS = ("youtube", "tiktok", "instagram", "facebook")
SITES = {"youtube": r"https://((www|m)\.)?(youtube\.com|youtu\.be)/[\w./?=&%-]+$", "tiktok": r"https://((www|vm|vt)\.)?tiktok\.com/[\w./?=&%@-]+$", "instagram": r"https://(www\.)?instagram\.com/[\w./?=&%-]+$"}
PID = re.compile(r"^[A-Za-z0-9._-]{3,120}$")


def settings(data: Path) -> dict[str, Any]:
    f = data / SETTINGS
    return {"posting": True, "production": True, "off": [], **(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})}


def run_command(data: Path, d: dict[str, Any]) -> None:
    planner = WeeklyPlanner(data / "weekly_schedule.json"); c = d["command"]
    if c == "topic": planner.update_day(d["day"], manual_topic=d["topic"], status="locked" if d["topic"] else "ai_research")
    elif c == "avoid": planner.add_avoid_topic(d["topic"])
    elif c == "posting" and d.get("platform"):      # one platform's agent rests, the others go on
        now = settings(data); off = set(now["off"]) - {d["platform"]} | (set() if d["on"] else {d["platform"]}); atomic_write_json(data / SETTINGS, {**now, "off": sorted(off)})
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
            if d["command"] == "posting" and d.get("platform") is not None:
                if d["platform"] not in PLATFORMS: raise ValueError("unknown platform")
                out["platform"] = d["platform"]
        if d["command"] == "posted":
            urls = d.get("urls"); video = str(d.get("video", ""))
            if not PID.match(video) or not isinstance(urls, dict) or not urls or not set(urls) <= set(SITES): raise ValueError("not a valid posting note")
            for k, u in urls.items():
                if u and not (isinstance(u, str) and len(u) < 300 and re.match(SITES[k], u)): raise ValueError(f"not a {k} link")
            out.update(video=video, urls={k: u or "" for k, u in urls.items()})
        return out
    if not isinstance(d, dict) or d.get("decision") not in ACTIONS or not PID.match(str(d.get("video", ""))): raise ValueError("not a valid decision note")
    return {"decision": d["decision"], "video": d["video"], "note": str(d.get("note", ""))[:2000], **({"alone": True} if d.get("alone") is True else {})}


def from_issue(data: Path, issue: dict[str, Any]) -> int:
    """File the decisions of one dashboard issue. "approve": [ids] names every ticked video, so a part left out stays undecided."""
    text = str(issue.get("body") or ""); m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if not m or len(text) > 60000: raise ValueError("this issue holds no decision")
    d = json.loads(m.group(1)); ids = d.get("approve") if isinstance(d, dict) else None
    if ids is not None and (not isinstance(ids, list) or not 0 < len(ids) <= 200): raise ValueError("not a valid approval")
    posted = d.get("posted") if isinstance(d, dict) else None      # ChatGPT's whole answer: {video: {platform: link}}
    if posted is not None and (not isinstance(posted, dict) or not 0 < len(posted) <= 50): raise ValueError("not a valid posting note")
    notes = [{"command": "posted", "video": v, "urls": u} for v, u in posted.items()] if posted else [d] if ids is None else [{"video": i, "decision": "approve", "note": "", "alone": True} for i in ids]
    box = data / "decisions" / "inbox"; box.mkdir(parents=True, exist_ok=True)
    for k, n in enumerate(notes): atomic_write_json(box / f"issue-{int(issue['number']):06d}-{k:03d}.json", n)
    return len(notes)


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
            for part in [] if d.get("alone") else parts_of(mgr, d["video"], d["decision"]): act(part, actor, "Decided together with the main documentary"); res["parts"] += 1
        except Exception as exc:
            res.update(result="refused", reason=str(exc)); mgr._append(data / "refused_decisions.json", res)
        shutil.move(str(f), done / f.name); out.append(res)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/doc_v2"); ap.add_argument("--actor", required=True); ap.add_argument("--owner", required=True); ap.add_argument("--issue", help="JSON of the dashboard issue, as GitHub gives it"); a = ap.parse_args(argv)
    if a.issue:
        issue = json.loads(Path(a.issue).read_text(encoding="utf-8")); a.actor = issue["user"]["login"]      # who opened it, as signed in on GitHub
        if a.actor.lower() != a.owner.lower() or issue.get("author_association") != "OWNER": print("Refused: this issue was not opened by the owner."); return 0
        try: from_issue(Path(a.data), issue)
        except (ValueError, KeyError, TypeError) as exc: print(f"Nothing recorded: {exc}"); return 0
    for r in apply_inbox(Path(a.data), a.actor, a.owner): print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
