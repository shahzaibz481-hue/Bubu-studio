"""Looks after the studio when nobody does: every three hours, without AI and without any paid service.

Restarts what stopped, keeps two weeks of scripts written, moves old records to an archive, and opens one GitHub issue
(GitHub e-mails it to the owner) only for things a program cannot repair. It never approves and never posts.

    python -m documentary_v2.caretaker
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from documentary_v2 import auto_producer as P, collection, packs, standards as S, topic_bank
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso
from documentary_v2.decisions import settings
from documentary_v2.topic_engine import load_topic_history

PIPELINE, WRITER, COLLECTION = "doc-v2-daily-pipeline.yml", "doc-v2-writer.yml", "doc-v2-collection.yml"
KEEP_ON = (PIPELINE, WRITER, "doc-v2-approval-publish.yml", "doc-v2-decisions.yml", "doc-v2-caretaker.yml")
ARCHIVE_DAYS, ISSUE = 60, "Documentary Studio ko aap ki zaroorat hai"
DONE = {"published", "scheduled", "withdrawn", "failed", "check"}


def load(data: Path, name: str) -> list[dict[str, Any]]: return P.load(data / name, [])
def at(t: Any) -> datetime: d = datetime.fromisoformat(str(t)); return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def scripts_ready(data: Path) -> int:
    history = load_topic_history(data / "topics.json"); used = {h.get("pack_id") for h in history if h.get("status") != "superseded"}; everything = packs.load_all(data / "packs"); made = [p for p in everything if p["id"] in used]
    return sum(p["id"] not in used and not p.get("long") and not packs.validate(p) and not packs.duplicate_reason(p, made, history) for p in everything)


def last_film(data: Path) -> datetime | None:
    return max((m for h in load(data, "topics.json") if h.get("status") == "produced" and (m := packs.made_on(h))), default=None)


def look(data: Path, now: datetime, busy: dict[str, int]) -> dict[str, Any]:
    """What to start again and what to tell the owner. `busy`: runs going on or waiting, by workflow."""
    start: list[tuple[str, dict[str, str]]] = []; tell: list[str] = []; on = settings(data)["production"]; rows = load(data, "production_status.json")
    if not busy.get(PIPELINE) and not P.style_gate(data):
        if any((r["status"] == "running" or P.second_try(r, now)) and not r.get("long") for r in rows): start.append((PIPELINE, {"resume": "true"}))                           # its machine died; saved slices are used again
        elif on and 14 <= now.hour < 24 and not P.started_today(data, now): start.append((PIPELINE, {"scheduled": "true"}))      # GitHub skipped the 6 PM clock
    if on and not start and not busy.get(PIPELINE) and 2 <= now.hour < 10 and P.long_work(data, now): start.append((PIPELINE, {"long": "true"}))          # by day the machines are free for Sunday's long film
    if on and (five := collection.choose(data, now)):          # five new films are out: the weekly long film for YouTube, one attempt a day
        if 4 <= now.hour < 7 and not busy.get(COLLECTION): start.append((COLLECTION, {}))
        if (made := load(data, collection.FILE)) and now - max(at(c["at"]) for c in made) > timedelta(days=11): tell.append(f"Hafte ki lambi film {len(five)} kahaniyon se nahi ban saki. GitHub ke Actions mein \"Weekly long film\" dekhein.")
    ready = scripts_ready(data); topics = topic_bank.left(data)
    if (ready < P.RESERVE_DAYS or topic_bank.stale(data, now)) and not busy.get(WRITER): start.append((WRITER, {}))
    if on and ready == 0: tell.append("Koi script tayyar nahi hai. Studio likhne ki koshish kar raha hai, lekin aaj ki documentary late ho sakti hai.")
    film = last_film(data)
    if on and film and now.replace(tzinfo=None) - film > timedelta(days=3): tell.append(f"{(now.replace(tzinfo=None) - film).days} din se koi nayi documentary poori nahi hui.")
    for r in rows:
        if r["status"] == "needs_attention" and not P.second_try(r, now) and now - at(r["updated_at"]) < timedelta(days=3) and not any(x["status"] == "completed" and x.get("title") == r.get("title") for x in rows): tell.append(f"\"{r['title']}\" do koshishon ke baad bhi quality check mein pass nahi hui, is liye approve ke liye nahi aayi.")
    late = [r for r in load(data, "publish_log.json") if r["status"] == "pending" and at(r["publish_at"]) < now - timedelta(hours=30)]
    for p in sorted({r["platform"] for r in late}):
        n = sum(r["platform"] == p for r in late); tell.append(f"{p.title()} par {n} approved video{'s' if n > 1 else ''} post nahi hui. Dashboard par video khol kar \"Post with ChatGPT\" dabayen, ya khud post kar ke \"Mark as posted\" dabayen.")
    bad = [r for r in load(data, "publish_log.json") if r["status"] in ("failed", "check") and at(r["updated_at"]) > now - timedelta(days=7)]
    for r in bad[:6]: tell.append(f"{r['platform'].title()} par \"{r['title']}\" post nahi ho saki: {r['error'] or 'wajah maloom nahi'}")
    until = (P.load(data / "accounts.json", {}).get("facebook") or {}).get("data_until")
    if until and at(until) < now + timedelta(days=14): tell.append(f"Facebook apne numbers {at(until):%d-%m-%Y} ke baad nahi dega. Facebook page ki key dobara banani hai: GitHub mein FACEBOOK_KEY_URDU.md mein tareeqa likha hai.")
    return {"start": start, "tell": tell, "scripts_ready": ready, "topics_left": sum(topics.values()), "lowest_category": min(topics.values()) if topics else 0}


def archive(data: Path, now: datetime) -> int:
    """Move productions older than two months out of the files the dashboard loads. Nothing is deleted but copied subtitles (the release keeps them)."""
    queue, log = load(data, "review_queue.json"), load(data, "publish_log.json"); groups: dict[str, list[dict[str, Any]]] = {}
    for i in queue: groups.setdefault(i.get("main_production_id") or i["production_id"], []).append(i)
    gone: set[str] = set()
    for main, items in groups.items():
        when = packs.made_on({"production_id": main}); ids = {i["production_id"] for i in items}
        if when and now.replace(tzinfo=None) - when > timedelta(days=ARCHIVE_DAYS) and all(r["status"] in DONE and at(r["publish_at"]) < now for r in log if r["production_id"] in ids): gone |= ids
    if not gone: return 0
    month: dict[str, dict[str, list[Any]]] = {}
    for i in queue:
        if i["production_id"] in gone: month.setdefault(f"{packs.made_on({'production_id': i.get('main_production_id') or i['production_id']}):%Y-%m}", {"videos": [], "posts": []})["videos"].append(i)
    for m, box in month.items():
        ids = {i["production_id"] for i in box["videos"]}; box["posts"] = [r for r in log if r["production_id"] in ids]; path = data / "archive" / f"{m}.json"; old = P.load(path, {"videos": [], "posts": []}); atomic_write_json(path, {k: old[k] + box[k] for k in box})
    atomic_write_json(data / "review_queue.json", [i for i in queue if i["production_id"] not in gone]); atomic_write_json(data / "publish_log.json", [r for r in log if r["production_id"] not in gone])
    for pid in gone: shutil.rmtree(data / "subtitles" / pid, ignore_errors=True)
    return len(gone)


# ------------------------------------------------------------------ GitHub
def running(workflow: str) -> int:
    n = 0
    for s in ("queued", "in_progress", "pending", "waiting", "requested"):
        r = P.gh("api", f"repos/{S.REPO}/actions/workflows/{workflow}/runs?branch={P.BRANCH}&status={s}", "-q", ".total_count", check=workflow != COLLECTION); n += int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0          # the weekly film must never stop the daily one
    return n


def tell_owner(tell: list[str]) -> None:
    """One open issue at most: written when something needs the owner, closed by itself when it is solved."""
    rows = json.loads(P.gh("api", f"repos/{S.REPO}/issues?state=open&creator=github-actions[bot]&per_page=100").stdout); mine = next((i for i in rows if i["title"] == ISSUE), None); text = "\n".join(f"- {t}" for t in tell) + f"\n\nDashboard: https://{S.REPO.split('/')[0]}.github.io/{S.REPO.split('/')[1]}/\n\nMasla hal hote hi yeh issue khud band ho jayega."
    if tell and not mine: P.gh("api", f"repos/{S.REPO}/issues", "-f", f"title={ISSUE}", "-f", f"body={text}", "-f", f"assignees[]={S.REPO.split('/')[0]}")
    elif tell and mine["body"] != text: P.gh("api", "-X", "PATCH", f"repos/{S.REPO}/issues/{mine['number']}", "-f", f"body={text}")
    elif mine and not tell: P.gh("api", "-X", "PATCH", f"repos/{S.REPO}/issues/{mine['number']}", "-f", "state=closed")


def old_work(data: Path, now: datetime) -> list[str]:
    """Render checkpoints nobody will continue."""
    live = {P.work_tag(r["production_id"]) for r in load(data, "production_status.json") if r["status"] in ("running", "paused", "needs_attention")}
    rows = json.loads(P.gh("api", f"repos/{S.REPO}/releases?per_page=100").stdout); return [r["tag_name"] for r in rows if r["tag_name"].startswith("doc-v2-work-") and r["tag_name"] not in live and at(r["created_at"].replace("Z", "+00:00")) < now - timedelta(days=10)]


def main() -> int:
    now = datetime.now(timezone.utc); data = P.DATA; r = look(data, now, {w: running(w) for w in (PIPELINE, WRITER, COLLECTION)})
    for w, inputs in r["start"]: print(f"[care] starting {w} {inputs}"); P.gh("workflow", "run", w, "--repo", S.REPO, "--ref", P.BRANCH, *[x for k, v in inputs.items() for x in ("-f", f"{k}={v}")])
    for w in KEEP_ON: P.gh("api", "-X", "PUT", f"repos/{S.REPO}/actions/workflows/{w}/enable", check=False)       # GitHub switches timers off in quiet repositories
    for t in old_work(data, now): print(f"[care] removing old render checkpoint {t}"); P.gh("release", "delete", t, "--repo", S.REPO, "--yes", "--cleanup-tag", check=False)
    tell_owner(r["tell"]); health = {"checked_at": utc_now_iso(), "scripts_ready": r["scripts_ready"], "topics_left": r["topics_left"], "restarted": [w for w, _ in r["start"] if w == PIPELINE], "needs_owner": r["tell"]}
    def save() -> None: print(f"[care] {archive(data, now)} old videos archived"); atomic_write_json(data / "health.json", health)
    P.with_state(save, "doc-v2: studio checked itself"); print(json.dumps(health, ensure_ascii=False, indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main())
