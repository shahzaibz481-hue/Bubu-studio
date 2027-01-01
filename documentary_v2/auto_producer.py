"""Documentary Studio V2: autonomous, resumable production.

Stages: research -> script -> fact check -> storyboard -> voice -> 3D render -> assembly ->
quality check -> hosting -> review queue. Every stage is recorded in `production_status.json`.
Finished narration and rendered slices are stored in a GitHub pre-release, so a failed run
continues from the last completed slice. Videos only enter the review queue here; `publisher.py` posts
what the owner approved.

    python -m documentary_v2.auto_producer plan        # choose/write a script, speak it, storyboard it
    python -m documentary_v2.auto_producer render --chunk 5
    python -m documentary_v2.auto_producer finish --group main
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import looks, packs, places, roman, seo_learning, standards as S
from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.categories import WEEKLY_CATEGORIES, get_category_for_date, select_sunday_champion_category
from documentary_v2.checkpoint_manager import atomic_write_json, generate_production_id, utc_now_iso
from documentary_v2.decisions import settings
from documentary_v2.seo_scheduler import build_platform_seo, comment_question, comment_question_roman, opening_question, search_phrases, striking_line
from documentary_v2.slicing import span
from documentary_v2.topic_engine import load_topic_history, record_topic_history
from documentary_v2.weekly_planner import WeeklyPlanner

BRANCH = "documentary-studio-v2"
RAW = f"https://raw.githubusercontent.com/{S.REPO}/{BRANCH}/"
SUBS = "data/doc_v2/subtitles"   # small text files; the dashboard player can only load them from here
DATA = Path("data/doc_v2")
STAGES = ("research", "script", "fact_check", "storyboard", "voice", "render", "assembly", "quality_check", "hosting", "review")
CHUNK_FRAMES = 170          # at 80 seconds a frame under four hours; 260 once needed six, and a machine gets five and a third
MAX_ATTEMPTS = 4
LONG_CHUNK, MACHINES, LONG_ENDS = 130, 18, (12, 40)          # a late long film rests from 5:40 PM on weekdays, when the daily film needs the machines
RESERVE_DAYS = 30      # scripts kept ready. Zaib, 31 December 2026: the films may never stop; a month gives time to repair the writer
RETELL_DAYS = 90       # the owner's rule: a subject may return after three months, in another video


# ------------------------------------------------------------------ small helpers
def load(path: Path, default: Any) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def in_actions() -> bool:
    return os.environ.get("GITHUB_ACTIONS") == "true"


def git(*a: str, check: bool = True) -> str:
    return subprocess.run(["git", *a], check=check, capture_output=True, text=True).stdout.strip()


def with_state(change: Callable[[], Any], message: str) -> Any:
    """Apply a data change on top of the newest branch state and push it, retrying on races.

    `change` re-runs after a conflict, so an owner decision made meanwhile is never overwritten.
    """
    if not in_actions(): return change()
    git("config", "user.name", "github-actions[bot]"); git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    for attempt in range(8):
        git("fetch", "-q", "origin", BRANCH); git("reset", "-q", "--hard", f"origin/{BRANCH}")
        result = change(); git("add", "-A", str(DATA))
        if not git("diff", "--cached", "--name-only"): return result
        git("commit", "-q", "-m", message)
        if subprocess.run(["git", "push", "-q", "origin", f"HEAD:{BRANCH}"]).returncode == 0: return result
        time.sleep(3 + attempt * 4)
    raise RuntimeError("Could not save production state after 8 attempts.")


def set_stage(pid: str, stage: str, state: str, **extra: Any) -> None:
    """`state` is this stage (running, done, failed); a `status` keyword changes the whole production."""
    path = DATA / "production_status.json"; rows = load(path, []); row = next((r for r in rows if r["production_id"] == pid), None)
    if row is None: row = {"production_id": pid, "started_at": utc_now_iso(), "status": "running", "attempts": 0, "stages": {}, "log": []}; rows.append(row)
    fields = {k: v for k, v in extra.items() if k != "error"}; row.update(fields, updated_at=utc_now_iso())
    row["stages"][stage] = {"status": state, "at": utc_now_iso(), **({"error": str(extra["error"])[:600]} if extra.get("error") else {})}
    if state == "failed": row["log"] = (row["log"] + [{"at": utc_now_iso(), "stage": stage, "error": str(extra.get("error", ""))[:600]}])[-20:]
    atomic_write_json(path, rows[-40:])


def get_category_title_for_slug(slug: str, fallback: str) -> str:
    return next((c.title for c in WEEKLY_CATEGORIES.values() if c.slug == slug), fallback)


# ------------------------------------------------------------------ choosing what to make
def consume_due_backlog_episode(backlog_path: Path, queue_path: Path, today: str) -> dict[str, Any] | None:
    """First scheduled later part that is due and whose previous part is already in the review queue."""
    backlog = load(backlog_path, []); queue = load(queue_path, []); ready = {str(i.get("episode_id")) for i in queue if i.get("status") in {"ready_for_review", "approved", "published"}}
    for ep in backlog:
        prev = ep.get("previous_part_id")
        if ep.get("status") == "scheduled" and str(ep.get("scheduled_date", "9999")) <= today and (not prev or prev in ready):
            ep["status"] = "in_progress"; atomic_write_json(backlog_path, backlog); return ep
    return None


def _store_continuation_backlog(backlog_path: Path, episodes: list[dict[str, Any]]) -> None:
    if len(episodes) <= 1: return
    rows = load(backlog_path, []); known = {e.get("episode_id") for e in rows}
    atomic_write_json(backlog_path, rows + [{**e, "status": "scheduled"} for e in episodes[1:] if e.get("episode_id") not in known])


def studio_day(now: datetime) -> datetime:
    """The Pakistan date on which a production night begins: 6 PM until the next morning is one studio day."""
    return now.astimezone(timezone.utc) - timedelta(hours=7)


def sunday_category(data: Path, now: datetime) -> str:
    """Category of the film that got the most views in the last seven days, all its posts on all platforms together; before posts have views, of the most read subject on Wikipedia."""
    since = now - timedelta(days=7); films: dict[str, dict[str, Any]] = {}; six = {WEEKLY_CATEGORIES[d].slug for d in range(6)}
    for r in load(data / "performance.json", []):
        if not r.get("views") or r.get("category_slug") not in six or datetime.fromisoformat(r["published_at"]) < since: continue
        x = films.setdefault(re.sub(r"-(short|part)-\d+$", "", r.get("production_id") or r["category_slug"]), {"views": 0, "category_slug": r["category_slug"]}); x["views"] += r["views"]
    if films: best = max(films, key=lambda k: films[k]["views"]); print(f"[sunday] views of the last seven days: { {k: v['views'] for k, v in films.items()} }, so Sunday belongs to {films[best]['category_slug']}"); return films[best]["category_slug"]
    made = [h for h in load_topic_history(data / "topics.json") if h.get("subject") and h.get("status") in ("produced", "in_production") and (d := packs.made_on(h)) and d >= since.replace(tzinfo=None) - timedelta(days=1)]
    if made:
        from documentary_v2 import research
        def readers(h: dict[str, Any]) -> int:
            try: return research.monthly_views(h["subject"])
            except (OSError, ValueError, KeyError): return 0
        return max(made, key=readers)["category_slug"]
    return select_sunday_champion_category([], now)["selected_slug"]


def day_plan(data: Path, now: datetime) -> dict[str, Any]:
    """The category of the film begun now, or the owner's locked topic. Every topic is posted on its own day, so the film of tomorrow's topic is made this evening (owner, 29 December)."""
    day = studio_day(now) + timedelta(days=1); plan = WeeklyPlanner(data / "weekly_schedule.json").resolve_day_plan(day.strftime("%A")); slug = plan.get("category_slug") or get_category_for_date(day).slug
    if slug == "weekly-champion": slug = sunday_category(data, now)
    return {**plan, "category_slug": slug}


def next_ready_pack(data: Path, plan: dict[str, Any], long: bool = False) -> dict[str, Any] | None:
    """A validated, not yet produced script: the owner's choice, then today's category, then any other one."""
    everything = packs.load_all(data / "packs"); history = load_topic_history(data / "topics.json"); used = {h.get("pack_id") for h in history if h.get("status") != "superseded"}; planner = WeeklyPlanner(data / "weekly_schedule.json"); ok = []
    for p in everything:
        if (p.get("long") is True) != long or p["id"] in used or planner.is_avoided(p["title_en"]) or packs.validate(p) or packs.duplicate_reason(p, [o for o in everything if o["id"] in used], history): continue
        ok.append(p)
    if plan.get("use_manual_topic"):
        wanted = plan["manual_topic"].strip().lower(); return next((p for p in ok if wanted == p.get("requested_topic", "").lower() or wanted in p["title_en"].lower() or wanted in p["subject"].lower()), None)
    stock = load(data / "picture_stock.json", {}); ok.sort(key=lambda p: (p["category_slug"] != plan["category_slug"], looks.thin(p["id"], stock), p.get("origin") != "curated", p.get("priority", 5))); return ok[0] if ok else None


def told_long_ago(data: Path, now: datetime) -> dict[str, Any] | None:
    """The last way out on a day without any script: the film made longest ago, at least three months, is drawn again with new places and pictures, so that the day is not empty."""
    history = load_topic_history(data / "topics.json"); made: dict[str, datetime] = {}; planner = WeeklyPlanner(data / "weekly_schedule.json"); everything = {p["id"]: p for p in packs.load_all(data / "packs")}
    for h in history:
        if h.get("status") != "superseded" and (when := packs.made_on(h)): root = everything.get(h.get("pack_id"), {}).get("remake_of") or h.get("pack_id"); made[root] = max(when, made.get(root, when))
    for old in sorted((k for k, when in made.items() if now.replace(tzinfo=None) - when >= timedelta(days=RETELL_DAYS)), key=made.get):
        p = everything.get(old)
        if p and not p.get("long") and not planner.is_avoided(p["title_en"]) and not packs.validate(p): return {**p, "id": f"{old}-again-{now:%Y%m%d}", "remake_of": old, "title_en": f"{p['title_en']}: Told Again", "priority": 5}
    return None


def second_try(row: dict[str, Any], now: datetime) -> bool:
    """A film that the quality check refused is put together once more: its slices are saved, and the reason may have passed (a slice joined wrongly, a model that did not load)."""
    return row["status"] == "needs_attention" and row["attempts"] < 2 and now - datetime.fromisoformat(row["updated_at"]) < timedelta(days=2)


def started_today(data: Path, now: datetime) -> bool:
    """One documentary a day: has today's already been started or finished? On Saturday the long film is the day's documentary; on Sunday the daily one waits until it is drawn."""
    rows = load(data / "production_status.json", []); day = studio_day(now).weekday(); long = [r for r in rows if r.get("long")]
    if day in (5, 6) and any(r["status"] in ("running", "paused") for r in long) or day == 5 and any(r["status"] == "completed" and now - datetime.fromisoformat(r["updated_at"]) < timedelta(days=1) for r in long): return True
    return any(not r.get("long") and r["status"] not in ("cancelled", "failed") and studio_day(datetime.fromisoformat(r["started_at"])).date() == studio_day(now).date() for r in rows)


def long_window(now: datetime, begun: bool = True) -> datetime | None:
    """Until when the long film may be drawn at this moment, or None. It begins on Saturday at 6 PM in Pakistan, when the week's views are in, and is posted on Sunday (owner's rule, 29 December).
    Until Monday evening it has the machines for itself; if it is still not ready then, it goes on by day and leaves the evenings to the daily films."""
    day, hour = now.weekday(), now.hour + now.minute / 60; evening = LONG_ENDS[0] + LONG_ENDS[1] / 60; end = lambda days: (now + timedelta(days=days)).replace(hour=LONG_ENDS[0], minute=LONG_ENDS[1], second=0, microsecond=0)
    if day == 5 and hour >= 13: return end(2)
    if day == 6 and (begun or hour < 6): return end(1)
    return end(0) if begun and (hour < evening if day == 0 else 2 <= hour < evening) else None


def long_work(data: Path, now: datetime) -> bool:
    """Is there a long film to go on with, or this week's to begin?"""
    rows = [r for r in load(data / "production_status.json", []) if r.get("long")]
    if any(r["status"] in ("running", "paused") for r in rows): return long_window(now) is not None
    if not long_window(now, begun=False) or any(r["status"] == "completed" and now - datetime.fromisoformat(r["updated_at"]) < timedelta(days=2) for r in rows): return False          # one a week
    slug = sunday_category(data, now); pack = next_ready_pack(data, {"category_slug": slug}, long=True); return pack is not None and pack["category_slug"] == slug


def slices_today(data: Path, now: datetime) -> int:
    """How many slices of the long film can be finished in the time it has now, by the time the last films really took."""
    pace = [60 * i["render_evidence"]["machine_minutes"] / i["render_evidence"]["frames"] for i in load(data / "review_queue.json", []) if i.get("mode") == "main" and (i.get("render_evidence") or {}).get("machine_minutes")][-3:]
    one = max(pace, default=60.0) * LONG_CHUNK * 1.25 + 900; end = long_window(now); return MACHINES * int(max(0, (end - now).total_seconds()) // one) if end else 0


# ------------------------------------------------------------------ GitHub pre-release used as checkpoint storage
def gh(*a: str, check: bool = True) -> subprocess.CompletedProcess:
    for attempt in range(5):
        p = subprocess.run(["gh", *a], capture_output=True, text=True)
        if p.returncode == 0 or not check: return p
        time.sleep(4 * 2 ** attempt)
    raise RuntimeError(f"gh {' '.join(a[:3])} failed: {p.stderr[-600:]}")


def work_tag(pid: str) -> str:
    return f"doc-v2-work-{pid}"


def assets(tag: str) -> dict[str, int]:
    p = gh("release", "view", tag, "--repo", S.REPO, "--json", "assets", check=False)
    return {a["name"]: a["size"] for a in json.loads(p.stdout)["assets"]} if p.returncode == 0 else {}


def ensure_release(tag: str, title: str, notes: str) -> None:
    if gh("release", "view", tag, "--repo", S.REPO, check=False).returncode: gh("release", "create", tag, "--repo", S.REPO, "--prerelease", "--latest=false", "--target", BRANCH, "--title", title, "--notes", notes)


def upload(tag: str, *files: Path) -> None:
    gh("release", "upload", tag, *map(str, files), "--repo", S.REPO, "--clobber")


def download(tag: str, pattern: str, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True); gh("release", "download", tag, "--repo", S.REPO, "--pattern", pattern, "--dir", str(folder), "--clobber")


# ------------------------------------------------------------------ stage 1-5: plan
def staged(plan: dict[str, Any], pack: dict[str, Any]) -> None:
    """The cameras of a film: every view follows the words spoken while it stands."""
    from documentary_v2 import filmic
    plan.update(filmic=True, shots=filmic.direct(filmic.cover(plan["shots"], plan["lines"], plan["fps"], plan["mode"] == "short"), plan["cues"], plan["fps"], pack, " ".join(x["en"] for x in plan["lines"])))


def storyboard_all(pack: dict[str, Any], folder: Path, say: Callable[..., dict[str, Any]]) -> list[dict[str, Any]]:
    from documentary_v2 import filmic, storyboard as B
    jobs = [("main", "main", pack["chapters"], pack["title_en"])] + [(f"short-{i:02d}", "short", [s], s["title_en"]) for i, s in enumerate(pack["shorts"], 1)]; out = []
    for k, (vid, mode, sections, title) in enumerate(jobs):
        plan = B.layout(sections, mode, B.narrate(sections, mode, folder / "audio" / vid, say, long=mode == "main" and pack.get("long") is True), seed=11 + 100 * k); filmic.on(DATA) and bool((pack.get("look") or {}).get("fine")) and staged(plan, pack); plan.update(id=vid, title=title, tint=(pack.get("look") or {}).get("tint")); out.append(plan); print(f"[plan] {vid}: {plan['duration']:.1f}s, {plan['frames']} frames, {len(plan['shots'])} shots, pace {plan['speech_rate']:+d}%", flush=True)
    return out


def make_chunks(videos: list[dict[str, Any]], size: int = CHUNK_FRAMES) -> list[dict[str, Any]]:
    out = []
    for v in videos:
        n = max(1, round(v["frames"] / size)); out += [{"id": len(out) + i, "video": v["id"], "shard": i, "shards": n, "group": "shorts" if v["mode"] == "short" else "main"} for i in range(n)]
    return out


def cmd_sample(a: argparse.Namespace) -> int:
    """A 12-18 second clip made exactly like the full films, for the owner to approve the style."""
    from documentary_v2 import storyboard as B, voice
    pack = load(DATA / "samples" / f"{a.pack}.json", None); work = Path(a.work); bundle = work / "bundle"; pid = f"{a.pack}-{datetime.now(timezone.utc):%Y%m%d%H%M}"
    v = B.layout(pack["chapters"], "sample", B.narrate(pack["chapters"], "sample", bundle / "audio" / "sample", voice.say), seed=11); v.update(id="sample", title=pack["title_en"]); prod = {"production_id": pid, "sample": True, "voice_spelling": SPELLING, "pack": pack, "videos": [v], "chunks": make_chunks([v], 20)}; atomic_write_json(bundle / "production.json", prod); print(f"[sample] {v['duration']:.1f}s, {v['frames']} frames")
    if in_actions():
        with tarfile.open(work / "bundle.tar.gz", "w:gz") as t: t.add(bundle, "bundle")
        ensure_release(work_tag(pid), "Work in progress: style sample", "Temporary render checkpoints. Removed automatically."); upload(work_tag(pid), work / "bundle.tar.gz")
    return output(pid=pid, chunks_main=[c["id"] for c in prod["chunks"]], chunks_shorts=[])


def style_gate(data: Path) -> str:
    """Full production waits while the newest style sample is not approved. Returns the reason, or ''."""
    if (wait := load(data / "finer_look.json", {}).get("wait_until")) and datetime.now(timezone.utc) < datetime.fromisoformat(wait): return "the owner is looking at a clip of the new look"      # ends by itself, so that no day goes without a film
    if (hold := load(data / "production_hold.json", {})).get("hold") is not True: return ""
    last = next((r for r in reversed(load(data / "review_queue.json", [])) if r.get("mode") == "sample"), None)
    return "" if last and last["status"] == "approved" else hold.get("reason", "waiting for the owner to approve the style sample")


def lengthen(pid: str, prod: dict[str, Any], pack: dict[str, Any], work: Path) -> None:
    """The script of the long film got more chapters while it was drawn. If they do not fit, the film goes on as it was planned."""
    from documentary_v2 import longer, voice
    tag, bundle, trial = work_tag(pid), work / "bundle", work / "longer"; shutil.rmtree(trial, ignore_errors=True); shutil.copytree(bundle, trial / "bundle"); drawn = {c["id"] for c in prod["chunks"] if f"{slice_name(pid, c['id'])}.mp4" in assets(tag)}
    new, look = longer.grow(prod, pack, trial / "bundle", voice.say, drawn, LONG_CHUNK, looks.load(DATA / "looks.json"), tries=3); atomic_write_json(trial / "bundle" / "production.json", new); v = new["videos"][0]; print(f"[plan] longer: {v['duration']:.0f}s, {v['frames']} frames, {len(drawn)} drawn slices kept, {len(new['chunks'])} in all")
    with tarfile.open(work / "bundle.tar.gz", "w:gz") as t: t.add(trial / "bundle", "bundle")
    upload(tag, work / "bundle.tar.gz"); shutil.rmtree(bundle); (trial / "bundle").rename(bundle); with_state(lambda: looks.remember(DATA / "looks.json", look), f"doc-v2: longer script of {pid}")


def restyle(prod: dict[str, Any], pid: str) -> dict[str, Any]:
    """A planned film in the newest look. Shots whose picture does not change keep the drawing they have: `before` names the film that holds it."""
    from documentary_v2 import finer, places
    for v in prod["videos"]:
        at, fps = 0, v["fps"]
        for s in v["shots"]:
            a, b = at / fps, (at + s["frames"]) / fps; at += s["frames"]; p = s.get("params") or {}
            if not isinstance(p.get("fine"), dict): continue
            words = " ".join(x["en"] for x in v["lines"] if x["start"] < b - .3 and x["end"] > a + .3); h = finer.hour(words) if s["scene"] in finer.OPEN and p.get("sky") != "night" and places.has_sky(places.name_of(s)) else ""
            s["params"] = {**p, "fine": {**finer.told(s["scene"], words), **p["fine"], "cinema": 1}, **({"sky": h} if h else {})}
    return {**prod, "before": prod["production_id"], "production_id": pid}


def drawn_before(prod: dict[str, Any], v: dict[str, Any], c: dict[str, Any], frames: Path, work: Path) -> int:
    """Take the frames of unchanged shots (pictures, charts, maps) out of the slice that the earlier version of this film has."""
    if not prod.get("before"): return 0
    name = f"part_{c['id']:03d}"; s, e = span(v, c); same, at = [], 0
    for x in v["shots"]:
        if not isinstance((x.get("params") or {}).get("fine"), dict): same += range(max(s, at), min(e, at + x["frames"]))
        at += x["frames"]
    if not same or not {f"{name}.mp4", f"{name}.json"} <= assets(work_tag(prod["before"])).keys(): return 0
    old = work / "before"; download(work_tag(prod["before"]), f"{name}.*", old); row = load(old / f"{name}.json", {})
    if (row.get("start"), row.get("end")) != (s, e): return 0
    box = work / f"{name}_before"; box.mkdir(parents=True, exist_ok=True); frames.mkdir(parents=True, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(old / f"{name}.mp4"), "-q:v", "1", "-qmin", "1", "-start_number", str(s), str(box / "f_%06d.jpg")], check=True)
    if len(list(box.glob("f_*.jpg"))) != e - s: return 0
    for f in same: (box / f"f_{f:06d}.jpg").replace(frames / f"f_{f:06d}.jpg")
    print(f"[render] {len(same)} of {e - s} frames of {name} are unchanged", flush=True); return len(same)


def old_look(prod: dict[str, Any]) -> bool:
    """Was a long film planned before the owner approved the finer look (29 December: "sab new look kr do")? Nothing of it has been shown or posted yet."""
    return load(DATA / "finer_look.json", {}).get("approved") is True and not (prod["pack"].get("look") or {}).get("fine")


def cmd_plan(a: argparse.Namespace) -> int:
    from documentary_v2 import longer, voice
    long = getattr(a, "long", False)
    if a.pack.startswith("style-sample"): return cmd_sample(a)
    if reason := style_gate(DATA): print(f"[plan] on hold: {reason}"); return output(chunks_main=[], chunks_shorts=[], pid="")
    now, work = datetime.now(timezone.utc), Path(a.work); pid = pack = wanted = None
    if a.scheduled and not a.pack and settings(DATA)["production"] and long_work(DATA, now) and not any(not r.get("long") and (r["status"] in ("running", "paused") or second_try(r, now)) for r in load(DATA / "production_status.json", [])): long = True; print("[plan] this evening belongs to Sunday's long film")
    status = [r for r in load(DATA / "production_status.json", []) if bool(r.get("long")) == long]; live = next((r for r in status if ((r["status"] in ("running", "paused") or second_try(r, now)) and not a.pack) or (a.pack and a.pack == r.get("pack_id") and r["status"] not in ("completed", "failed", "superseded"))), None)
    if live and live["attempts"] >= MAX_ATTEMPTS * (3 if long else 1):
        with_state(lambda: set_stage(live["production_id"], "review", "failed", status="failed", error=f"stopped after {MAX_ATTEMPTS} attempts"), "doc-v2: stop production after repeated failures"); live = None
    if live: pid = live["production_id"]; pack = load(DATA / "packs" / f"{live['pack_id']}.json", None); print(f"[plan] resuming {pid}")
    elif getattr(a, "resume", False): print("[plan] nothing is unfinished"); return output(chunks_main=[], chunks_shorts=[], pid="")          # a restart never begins another film
    elif long:
        if not settings(DATA)["production"] or not long_work(DATA, now) or not slices_today(DATA, now): print("[plan] no long film to draw now"); return output(chunks_main=[], chunks_shorts=[], pid="")
        pack = next_ready_pack(DATA, {"category_slug": sunday_category(DATA, now)}, long=True)          # the story follows the week's views
    elif a.pack: pack = load(DATA / "packs" / f"{a.pack}.json", None)
    else:
        if a.scheduled and started_today(DATA, now): print("[plan] today's documentary is already made"); return output(chunks_main=[], chunks_shorts=[], pid="")
        if a.scheduled and not settings(DATA)["production"]: print("[plan] the owner has paused production"); return output(chunks_main=[], chunks_shorts=[], pid="")
        day = day_plan(DATA, now); pack = next_ready_pack(DATA, day); wanted = day if pack and day.get("use_manual_topic") else None
        if pack is None and day.get("use_manual_topic"): print(f"[plan] the script about {day['manual_topic']} is not ready yet; it stays planned"); pack = next_ready_pack(DATA, {**day, "use_manual_topic": False})
        if pack is None:
            from documentary_v2 import script_writer
            try: pack = script_writer.write_new_pack(DATA, day, now, consume_due_backlog_episode(DATA / "episode_backlog.json", DATA / "review_queue.json", now.strftime("%Y-%m-%d")), until=time.time() + 200 * 60)
            except (Exception, SystemExit) as exc:          # whatever goes wrong with the writer, the day gets its film
                store_refused(); print(f"[plan] no new script today: {exc!r}"); pack = told_long_ago(DATA, now)
                if pack is None: raise
    if not pack: raise SystemExit("No script available.")
    later = pack.pop("backlog", [])
    problems = packs.validate(pack)
    if problems: raise SystemExit("Script rejected:\n- " + "\n- ".join(problems))
    pid = pid or generate_production_id(pack["category_slug"], pack["title_en"] + (f"#{a.pack}" if a.pack else ""))
    def begin() -> None:
        if not (DATA / "packs" / f"{pack['id']}.json").exists(): atomic_write_json(DATA / "packs" / f"{pack['id']}.json", pack)
        for s in ("research", "script", "fact_check"): set_stage(pid, s, "done", title=pack["title_en"], pack_id=pack["id"], category_slug=pack["category_slug"], status="running", **({"long": True} if long else {}))
        rows = load(DATA / "production_status.json", []); row = next(r for r in rows if r["production_id"] == pid); row["attempts"] += 1; atomic_write_json(DATA / "production_status.json", rows)
        record_topic_history(DATA / "topics.json", {"production_id": pid, "pack_id": pack["id"], "topic": pack["title_en"], "category_slug": pack["category_slug"], "subject": pack["subject"], "series_topic_id": pack.get("series_topic_id"), "status": "in_production", "sources": pack["sources"]})
        if wanted: WeeklyPlanner(DATA / "weekly_schedule.json").update_day(wanted["day_name"], manual_topic="", status="ai_research")   # a chosen topic is made once
        _store_continuation_backlog(DATA / "episode_backlog.json", [{}, *later]); backlog = load(DATA / "episode_backlog.json", [])
        for ep in backlog:
            if ep["episode_id"] == pack.get("episode_id"): ep["status"] = "in_progress"
        if backlog: atomic_write_json(DATA / "episode_backlog.json", backlog)
    with_state(begin, f"doc-v2: start {pid}")
    bundle = work / "bundle"; bundle.mkdir(parents=True, exist_ok=True); tag = work_tag(pid); before = next((r["production_id"] for r in reversed(load(DATA / "production_status.json", [])) if a.pack and r.get("status") == "superseded" and r.get("new_look") and r.get("pack_id") == a.pack), "")
    try:
        if in_actions() and long and "bundle.tar.gz" in assets(tag) and old_look(fetch_bundle(pid, work)): print("[plan] the owner wants this film in the finer look: it is planned and drawn anew"); gh("release", "delete", tag, "--repo", S.REPO, "--yes", "--cleanup-tag"); shutil.rmtree(bundle); bundle.mkdir(parents=True); (work / "bundle.tar.gz").unlink(missing_ok=True)
        if in_actions() and "bundle.tar.gz" in assets(tag): prod = fetch_bundle(pid, work); print("[plan] reusing saved narration and storyboard"); longer.grown(prod, pack) and lengthen(pid, prod, pack, work)
        elif before and "bundle.tar.gz" in assets(work_tag(before)):          # the owner wants a film that is half drawn in the newest look: same script, voice and pictures
            prod = restyle(fetch_bundle(before, work), pid); atomic_write_json(bundle / "production.json", prod); print(f"[plan] {before} again in the newest look")
            with tarfile.open(work / "bundle.tar.gz", "w:gz") as t: t.add(bundle, "bundle")
            ensure_release(tag, f"Work in progress: {pack['title_en']}", "Temporary render checkpoints for Documentary Studio V2. Removed automatically when the videos are finished."); upload(tag, work / "bundle.tar.gz")
            with_state(lambda: atomic_write_json(DATA / "looks.json", [{**r, "pid": pid} if r["pid"] == before else r for r in load(DATA / "looks.json", [])]), f"doc-v2: look of {pid}")
        else:
            pack, look = looks.dress(pack, bundle, looks.load(DATA / "looks.json"), pid, tries=3 if in_actions() else 1, new_places=load(DATA / "new_look.json", {}).get("approved") is True, fine=load(DATA / "finer_look.json", {}).get("approved") is True)      # a new look goes into no film before the owner has said yes
            with_state(lambda: looks.remember(DATA / "looks.json", look), f"doc-v2: look of {pid}"); videos = storyboard_all(pack, bundle, voice.say); prod = {"production_id": pid, "voice_spelling": SPELLING, "pack": pack, "videos": videos, "chunks": make_chunks(videos, LONG_CHUNK if long else CHUNK_FRAMES)}; atomic_write_json(bundle / "production.json", prod)
            if in_actions():
                with tarfile.open(work / "bundle.tar.gz", "w:gz") as t: t.add(bundle, "bundle")
                ensure_release(tag, f"Work in progress: {pack['title_en']}", "Temporary render checkpoints for Documentary Studio V2. Removed automatically when the videos are finished."); upload(tag, work / "bundle.tar.gz")
    except Exception as exc:
        with_state(lambda: set_stage(pid, "voice", "failed", error=exc), f"doc-v2: voice failed {pid}"); raise
    prod = load(bundle / "production.json", {}); have = assets(tag) if in_actions() else {}; todo = [c for c in prod["chunks"] if f"{slice_name(pid, c['id'])}.mp4" not in have]
    if long: todo = sorted(todo, key=lambda c: c["group"] != "main")[:slices_today(DATA, now)]; print(f"[plan] {len(todo)} slices of the long film before the daily film begins")
    def planned() -> None:
        for s in ("storyboard", "voice"): set_stage(pid, s, "done")
        set_stage(pid, "render", "running", slices=len(prod["chunks"]))
    with_state(planned, f"doc-v2: storyboard ready {pid}")
    return output(pid=pid, long="true" if long else "", behind="true" if live and not long and not started_today(DATA, now) else "false", chunks_main=[c["id"] for c in todo if c["group"] == "main"], chunks_shorts=[c["id"] for c in todo if c["group"] == "shorts"])


def cmd_write(a: argparse.Namespace) -> int:
    """Keep a finished script for each day of the next month, so the nightly start never waits for writing.

    Writes one after another until the reserve is full or the time is up; an unfinished script goes on in the next run."""
    from documentary_v2.llm import OutOfTime
    lane, lanes = getattr(a, "lane", 0), getattr(a, "lanes", 1); until = lane_until(lane, datetime.now(timezone.utc), a.minutes); more = True
    if until <= time.time(): print("[write] the machines are drawing tonight's film; this writer rests"); return output(more="")
    try:
        while more and time.time() < until: more = write_one(until, lane, lanes)
    except OutOfTime: print("[write] time is up; the next run goes on from here"); more = True
    return output(more="true" if more else "")      # empty, not "false": with several writers GitHub keeps the last answer that is not empty


def lane_until(lane: int, now: datetime, minutes: float) -> float:
    """When this writer stops. Only the first one goes on while a film is drawn (13:00 to 22:00 UTC): GitHub lends 20 machines and the film uses 18."""
    end = now + timedelta(minutes=minutes)
    if lane:
        stop = now.replace(hour=12, minute=50, second=0, microsecond=0)
        if now.hour >= 22: stop += timedelta(days=1)
        end = min(end, stop)
    return end.timestamp()


def store_refused() -> None:
    from documentary_v2 import script_writer, topic_bank
    names = list(dict.fromkeys(script_writer.REFUSED)); script_writer.REFUSED.clear()
    if names: with_state(lambda: [topic_bank.refuse(DATA, n) for n in names], "doc-v2: subjects without enough sourced facts set aside")


def write_one(until: float, lane: int = 0, lanes: int = 1) -> bool:
    """Write the next missing script. False when every coming day has one. Several writers share the categories, so no two take the same subject."""
    from documentary_v2 import script_writer
    now = datetime.now(timezone.utc); history = load_topic_history(DATA / "topics.json"); everything = packs.load_all(DATA / "packs"); used = {h.get("pack_id") for h in history if h.get("status") != "superseded"}
    stock = load(DATA / "picture_stock.json", {}); spare = [p["category_slug"] for p in everything if p["id"] not in used and not p.get("long") and not looks.thin(p["id"], stock) and not packs.validate(p) and not packs.duplicate_reason(p, [o for o in everything if o["id"] in used], history, now)]; day = None
    for d in range(0 if not started_today(DATA, now) else 1, RESERVE_DAYS + 1):
        want = day_plan(DATA, now + timedelta(days=d)); want = want if d < 7 else {**want, "use_manual_topic": False}
        if sorted({c.slug for c in WEEKLY_CATEGORIES.values()} | {want["category_slug"]}).index(want["category_slug"]) % lanes != lane: continue
        if want.get("use_manual_topic"):
            if next_ready_pack(DATA, want): continue
            day = want; break
        if want["category_slug"] in spare: spare.remove(want["category_slug"])
        else: day = want; break
    if day is None: print("[write] every coming day already has a script"); return False
    chosen = day["manual_topic"] if day.get("use_manual_topic") else ""
    try: pack = script_writer.write_new_pack(DATA, day, now, None if chosen or lane else consume_due_backlog_episode(DATA / "episode_backlog.json", DATA / "review_queue.json", now.strftime("%Y-%m-%d")), until=until)
    except SystemExit as exc:
        more = bool(script_writer.REFUSED); store_refused()
        if not chosen and more: print(exc); return True      # those subjects are set aside; the next ones get their turn
        if chosen:   # say why on the dashboard, and let the other days go on
            print(exc); with_state(lambda: (WeeklyPlanner(DATA / "weekly_schedule.json").update_day(day["day_name"], manual_topic="", status="ai_research"), atomic_write_json(DATA / "command_log.json", [*load(DATA / "command_log.json", []), {"command": "topic", "topic": chosen, "day": day["day_name"], "result": "refused", "reason": str(exc)[:300], "timestamp": utc_now_iso()}])), "doc-v2: chosen topic could not be written"); return True
        raise
    if chosen: pack["requested_topic"] = chosen
    later = pack.pop("backlog", [])
    def save() -> None:
        atomic_write_json(DATA / "packs" / f"{pack['id']}.json", pack); _store_continuation_backlog(DATA / "episode_backlog.json", [{}, *later]); rows = load(DATA / "episode_backlog.json", [])
        if any(e.get("episode_id") == pack.get("episode_id") for e in rows): atomic_write_json(DATA / "episode_backlog.json", [{**e, "status": "in_progress"} if e.get("episode_id") == pack.get("episode_id") else e for e in rows])      # written once
    with_state(save, f"doc-v2: new script {pack['id']}"); store_refused(); print(f"[write] {pack['title_en']} ({pack['category_slug']})"); return True


def cmd_scout(a: argparse.Namespace) -> int:
    """Look on the internet for pictures of every waiting script. One with too few is told last, and the writer writes another in its place."""
    until = time.time() + min(a.minutes, 40) * 60; used = {h.get("pack_id") for h in load_topic_history(DATA / "topics.json") if h.get("status") != "superseded"}; waiting = [p for p in packs.load_all(DATA / "packs") if p["id"] not in used and not p.get("remake_of")]
    for p in waiting:
        stock = load(DATA / "picture_stock.json", {}); old = stock.get(p["id"], {}); again = not old or old["pictures"] < looks.ENOUGH and (old.get("tries", 1) < 3 or bool(old.get("busy")))      # a poor answer may only have been a busy site
        if not again or time.time() > until: continue
        row = looks.scout(p); row.update(tries=old.get("tries", 0) + (not row.get("busy")), looked_at=utc_now_iso()); print(f"[scout] {p['title_en']}: {row['pictures']} pictures {row['seen']}")
        with_state(lambda: atomic_write_json(DATA / "picture_stock.json", {**load(DATA / "picture_stock.json", {}), p["id"]: row}), f"doc-v2: pictures found for {p['id']}")
    return 0


def output(**kv: Any) -> int:
    lines = [f"{k}={json.dumps(v) if not isinstance(v, str) else v}" for k, v in kv.items()]; print("\n".join(lines))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")
    return 0


def slice_name(pid: str, chunk_id: int) -> str:
    """File name of a rendered slice. A slice listed under `redo` in production_status.json ({"5": 2}) is rendered again as part_005_v2; the old file stays."""
    row = next((r for r in load(DATA / "production_status.json", []) if r["production_id"] == pid), {}); again = (row.get("redo") or {}).get(str(chunk_id)); return f"part_{chunk_id:03d}" + (f"_v{again}" if again else "")


def fetch_bundle(pid: str, work: Path) -> dict[str, Any]:
    if not (work / "bundle" / "production.json").exists():
        download(work_tag(pid), "bundle.tar.gz", work)
        with tarfile.open(work / "bundle.tar.gz") as t: t.extractall(work, filter="data")
    prod = load(work / "bundle" / "production.json", {}); row = next((r for r in load(DATA / "production_status.json", []) if r["production_id"] == pid), {})
    for v in prod.get("videos", []):          # `swap` in the status row shows another picture in one shot: {"main:5-4": {"file": "look/p03d.jpg", "credit": "..."}}; `redo` renders its slice again
        for s in v["shots"]: s["params"] = {**(s.get("params") or {}), **(row.get("swap") or {}).get(f"{v['id']}:{s['id']}", {})}
    return prod


SPELLING = 2          # 2: the narrator says z as z (spoken.real_z)


def correct_voice(prod: dict[str, Any], work: Path, videos: list[dict[str, Any]]) -> int:
    """A film whose voice was made before the last correction of the spelling: say the lines concerned again, each exactly as long as before.
    The pictures stay. A line that does not fit keeps its old recording."""
    from documentary_v2 import storyboard as B, voice
    if prod.get("voice_spelling", 1) >= SPELLING or not voice.VOICE.startswith("en-"): return 0      # only that narrator had the wrong z, and no film changes its narrator half way
    try: import edge_tts  # noqa: F401
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "edge-tts"], check=False)
    from documentary_v2.revoice import fit
    done = 0
    for v in videos:
        sections = [prod["pack"]["shorts"][int(v["id"][-2:]) - 1]] if v["mode"] == "short" else prod["pack"]["chapters"]; folder = work / "bundle" / "audio" / v["id"]
        for x in v["lines"]:
            i, j = map(int, x["wav"][:5].split("_")); lines = sections[i]["lines"]
            if not re.search("\u095b|ज\u093c", x.get("hi", "")): continue
            new = folder / f"new_{x['wav']}"
            try: fit(x["ur"], new, x["end"] - x["start"], {k: n for k, n in B.tone(x["ur"], j == 0, j == len(lines) - 1).items() if k != "pace"} | {"hi": x["hi"]}); new.replace(folder / x["wav"]); done += 1
            except Exception as exc: print(f"::warning::{v['id']} {x['wav']} keeps its first recording: {type(exc).__name__}: {str(exc)[:160]}")
    print(f"[voice] {done} lines said again with the right z"); return done


# ------------------------------------------------------------------ stage 6: render one slice
def save_frames(pid: str, name: str, frames: Path, piece: int = 0) -> None:
    """The frames of an unfinished slice go into the work release, so that the next machine only draws what is missing."""
    done = sorted(frames.glob("f_??????.jpg")); pack = frames.parent / f"rest_{name}_{piece:02d}.tar"
    if not done: return
    with tarfile.open(pack, "w") as t: [t.add(f, f.name) for f in done]
    upload(work_tag(pid), pack); print(f"[render] {len(done)} drawn frames of {name} saved", flush=True)


def saved_frames(pid: str, name: str, frames: Path) -> int:
    tag = work_tag(pid)
    if not any(x.startswith(f"rest_{name}_") for x in assets(tag)): return 0
    frames.mkdir(parents=True, exist_ok=True); box = frames.parent / f"{name}_rest"; download(tag, f"rest_{name}_*.tar", box)
    for f in sorted(box.glob("*.tar")):
        with tarfile.open(f) as t: t.extractall(frames, filter="data")
    n = len(list(frames.glob("f_??????.jpg"))); print(f"[render] {n} frames of {name} were already drawn", flush=True); return n


def cmd_left(a: argparse.Namespace) -> int:
    """The slices of today's documentary that no machine has finished yet (time limit, a machine that died)."""
    work = Path(a.work); prod = fetch_bundle(a.pid, work); have = assets(work_tag(a.pid)) if in_actions() else {}
    return output(chunks=[] if prod["pack"].get("long") is True else [c["id"] for c in prod["chunks"] if c["group"] == "main" and f"{slice_name(a.pid, c['id'])}.mp4" not in have])


def cmd_render(a: argparse.Namespace) -> int:
    from documentary_v2 import render_shard as R
    work = Path(a.work); prod = fetch_bundle(a.pid, work); c = prod["chunks"][a.chunk]; name = slice_name(a.pid, c["id"])
    if in_actions() and not a.again and {f"{name}.mp4", f"{name}.json"} <= assets(work_tag(a.pid)).keys(): print(f"[render] {name} already finished"); return 0
    v = next(x for x in prod["videos"] if x["id"] == c["video"]); s, e = span(v, c); frames = work / "frames" / name; t0 = time.time()
    from documentary_v2 import scenes_real; scenes_real.ROOT[0] = work / "bundle"
    kept = drawn_before(prod, v, c, frames, work) if in_actions() else 0
    if in_actions() and max(kept, saved_frames(a.pid, name, frames)) >= e - s and a.pieces == 1: (frames / f"f_{e - 1:06d}.jpg").unlink(missing_ok=True)          # the machine that joins a slice draws at least one frame: the record of the 3D engine comes from a real drawing
    if a.pieces > 1:          # one of several machines on the same slice: it only draws and saves its share
        n = e - s; left = R.render(v, s + n * a.piece // a.pieces, s + n * (a.piece + 1) // a.pieces, frames, t0 + a.minutes * 60)
        if in_actions(): save_frames(a.pid, name, frames, a.piece)
        return 75 if left else 0
    if R.render(v, s, e, frames, t0 + a.minutes * 60):
        if in_actions(): save_frames(a.pid, name, frames)
        print("[render] time limit reached; saved frames continue in the next run"); return 75
    import bpy
    R.encode(frames, s, e, v["fps"], work / f"{name}.mp4"); atomic_write_json(work / f"{name}.json", {**c, "start": s, "end": e, "blender": bpy.app.version_string, "engine": bpy.context.scene.render.engine if s < e else "", "seconds": round(time.time() - t0), "bytes": (work / f"{name}.mp4").stat().st_size})
    if in_actions(): upload(work_tag(a.pid), work / f"{name}.mp4", work / f"{name}.json")
    return 0


# ------------------------------------------------------------------ stage 7-10: assemble, check, host, queue
def soundtrack(pack: dict[str, Any], v: dict[str, Any], work: Path, out: Path) -> list[float]:
    """Write voice.wav and mix.wav for the whole video. Returns the start time of every shot."""
    from documentary_v2 import composer, foley, sound_mix, story_set
    audio = work / "bundle" / "audio" / v["id"]; sound_mix.voice_track([(x["start"], audio / x["wav"]) for x in v["lines"]], v["duration"], out / "voice.wav"); at, cuts, amb = 0, [], []
    for s in v["shots"]: cuts.append(at / v["fps"]); amb.append((at / v["fps"], (at + s["frames"]) / v["fps"], "rain" if ((s.get("params") or {}).get("fine") or {}).get("rain") else story_set.OUTSIDE.get((s.get("params") or {}).get("land"), "") if s["scene"] == "story_set" else s["scene"])); at += s["frames"]
    short = v["mode"] == "short"; played = composer.play(v["duration"], pack["category_slug"], v["chapter_starts"][1:], f"{pack['id']}:{v['id']}", short, out)
    alone = load(DATA / "new_look.json", {}).get("music_only") is True      # the owner, 30 December 2026: one voice, the background music, and softly the sound of the place where a scene has one; no whooshes
    sound_mix.write_wav(out / "effects.wav", sound_mix.score(v["duration"], pack["category_slug"], [] if alone else cuts[1:], [] if alone else v["chapter_starts"][1:], [] if alone else amb, 2.0 if short else 1.0, notes=played is None)); sound_mix.mix(out / "voice.wav", out / "effects.wav", out / "mix.wav", played, (sound_mix.air(v["duration"], amb) + (foley.track(v["duration"], v["shots"], v["fps"]) if v.get("filmic") else 0)) if alone else None)
    return cuts


def assemble(prod: dict[str, Any], v: dict[str, Any], work: Path, out: Path) -> dict[str, Any]:
    """Join slices, mix sound, burn captions, make the poster. Returns paths and render evidence."""
    from documentary_v2 import filmic, graphics, pace, parts as parts_module, storyboard
    film = bool(v.get("filmic"))
    out.mkdir(parents=True, exist_ok=True); parts = [c for c in prod["chunks"] if c["video"] == v["id"]]; names = [slice_name(prod.get("production_id", ""), c["id"]) for c in parts]; meta = [load(work / f"{n}.json", {}) for n in names]
    if [m.get("shard") for m in meta] != list(range(len(parts))) or sum(m["end"] - m["start"] for m in meta) != v["frames"]: raise RuntimeError(f"{v['id']}: rendered slices are incomplete")
    pack = prod["pack"]; (out / "list.txt").write_text("".join("file '{}'\n".format((work / f"{n}.mp4").resolve()) for n in names)); picture = out / "picture.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(out / "list.txt"), "-c", "copy", str(picture)], check=True)
    cuts = soundtrack(pack, v, work, out)
    sec = pack["shorts"][int(v["id"][-2:]) - 1] if v["mode"] == "short" else None; used = [s for s in pack["sources"] if sec is None or s["id"] in sec["sources"]]
    credit = "Sources: " + ", ".join(dict.fromkeys(s["title"].split(":")[0] for s in used[:3])); close = parts_module.close_up(); storyboard.write_ass(v, v["title"], credit, out / "captions.ass", close=close); subs = storyboard.write_subtitles(v, out); video = out / f"{v['id']}.mp4"; rate = f"{min(6000, int((268 if pack.get('long') and v['mode'] == 'main' else 92) * 8192 / v['duration'] - 200))}k"   # always below the 100 MB limit
    moves = pace.moves(v["shots"], [x["start"] for x in v["lines"]], v["fps"], 0, v["frames"], (v["width"], v["height"]), parts_module.quick_open(), parts_module.lively_open()) if v["mode"] == "short" and not film else ""; size = (v["width"], v["height"]); colours = filmic.natural(size) if film else pace.vivid(size, v["fps"]) + pace.depth(size, v["fps"]); rush = "" if film else pace.rush(v["shots"], 0, v["frames"], size)
    fonts = str(graphics.ASSETS).replace(":", r"\:"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(picture), "-i", str(out / "mix.wav"), "-vf", f"{colours}{pace.bright_start(v['shots'], v['fps'], 0, v['frames'])}{moves}{rush}ass={out / 'captions.ass'}:fontsdir={fonts}", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", rate, "-bufsize", "8M", "-pix_fmt", "yuv420p", "-r", str(v["fps"]), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{v['duration']:.3f}", "-movflags", "+faststart", str(video)], check=True)
    whole = v["mode"] == "main"; when = graphics.best_moment(picture, v, out, 0, v["duration"], cover=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{when:.2f}", "-i", str(picture), "-vf", (filmic.natural(size) if film else pace.vivid(size, v["fps"]))[:-1], "-frames:v", "1", str(out / "still.png")], check=True); thumb = graphics.make_cover(out / "still.png", *graphics.cover_words(pack, v["title"]), out / f"{v['id']}.jpg", under=graphics.cover_under(pack), person=graphics.person_side(v, when)) if whole else graphics.make_thumbnail(out / "still.png", graphics.poster_words(v["title"]) if close else v["title"], out / f"{v['id']}.jpg", portrait=v["mode"] == "short")
    return {"video": video, "thumb": thumb, "subs": subs, "voice": out / "voice.wav", "render": meta, "sources": used, "section": sec, "picture": picture, "mix": out / "mix.wav", "credit": credit}


def check(prod: dict[str, Any], v: dict[str, Any], r: dict[str, Any], seo: dict[str, Any], category: str) -> dict[str, Any]:
    from documentary_v2 import media_checks as M
    from documentary_v2.qc_gate import run_qc_gate
    a = M.analyse(r["video"], v["fps"]); main = v["mode"] == "main"; sync = M.caption_sync(r["voice"], v["cues"]); clear = (True, "Checked on the whole documentary") if v["mode"] == "clip" else M.narration_clarity(r["voice"], " ".join(x["ur"] for x in v["lines"])); changes = M.scene_changes(r["video"]); real = [m for m in r["render"] if m.get("engine") == "CYCLES" and str(m.get("blender", "")).startswith("5.")]; shots = v.get("shots", []); shown = sorted({s["scene"] for s in shots} & packs.DATA_SCENES)
    clip = v["mode"] == "clip"; measured = [("no_corrupted_frames", not a["decode_errors"] and abs(a["frames"] - a["expected_frames"]) <= 2, f"{a['frames']} of {a['expected_frames']} frames decode cleanly" if not a["decode_errors"] else a["decode_errors"][0]),
        ("no_black_screens", not a["black"], "No black screen of half a second or more" if not a["black"] else f"Black for {max(a['black']):.1f}s"), ("animation_and_movement", not a["freeze"], "Picture never stands still for 2.5s" if not a["freeze"] else f"Frozen for {max(a['freeze']):.1f}s"),
        ("visual_variety", changes >= {"main": 12, "short": 3, "clip": 2, "sample": 3}[v["mode"]], f"{changes} clearly different pictures"), ("audio_video_sync", a["av_gap"] <= .15, f"Sound and picture lengths differ by {a['av_gap']:.2f}s"), ("no_silent_gaps", not a["silence"], "No silent gaps" if not a["silence"] else f"Silent for {max(a['silence']):.1f}s"),
        ("loudness", -12 <= a["lufs"] <= -7, f"{a['lufs']:.1f} LUFS"), ("caption_sync", *sync), ("narration_clarity", *clear)]
    if v["mode"] != "clip":     # the parts are cut from the documentary, which is checked here
        r["marks"] = looks.frames_of(r["picture"]); share, which = looks.likeness(r["marks"], looks.load(DATA / "looks.json"), prod["production_id"]); measured.append(("own_pictures", share <= looks.LIMIT, f"{share:.0%} of the pictures look like an earlier film" + (f" ({which})" if which else "")))
    if shots and prod["pack"].get("look", {}).get("new_places", True): built = places.share(shots); least = .45 if clip else .5; measured.append(("modelled_3d", built >= least, f"{built:.0%} of the running time is modelled 3D, the rest photographs of the subject shown in 3D space"))      # a slideshow does not pass
    if v.get("filmic") and not clip:
        from documentary_v2 import filmic
        notes = filmic.creative(v, prod["pack"])
    else: notes = []
    return run_qc_gate(r["video"], r["thumb"], r["subs"], r["sources"], seo, S.RESOLUTION[v["mode"]], S.RESOLUTION[v["mode"]], measured=measured, advice=notes, is_main_production=v["mode"] in ("main", "sample"), is_sample=v["mode"] == "sample", is_clip=clip, is_long=main and prod["pack"].get("long") is True, voice_narrated=sync[0], music_present=a["lufs"] > -40, translation_status={k: "ok" if all(x.get(k) for x in v["lines"]) else "incomplete" for k in ("ur", "en", "hi")}, category_title=category, production_id=prod["production_id"], render_engine="blender_3d" if len(real) == len(r["render"]) else "unverified", data_graphics_present=bool(shown), cinematic_3d_verified=len(real) == len(r["render"]), blender_chapters_rendered=max(1, len(shots)) if len(real) == len(r["render"]) else 0, total_chapters=max(1, len(shots)))


def verify_url(url: str, size: int) -> None:
    """The hosted file must really be reachable by anyone and complete."""
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-1023"}), timeout=30) as r:
                total = int((r.headers.get("Content-Range") or f"/{r.headers.get('Content-Length', 0)}").split("/")[-1])
                if total == size and b"ftyp" in r.read(64): return
        except OSError: pass
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Hosted video is not reachable or incomplete: {url}")


def record_for(prod: dict[str, Any], v: dict[str, Any], r: dict[str, Any], qc: dict[str, Any], seo: dict[str, Any], category: str, base: str) -> dict[str, Any]:
    pack, main = prod["pack"], v["mode"] in ("main", "sample"); clip = v["mode"] == "clip"; pid = prod["production_id"]; ids = {s["id"] for s in r["sources"]}
    return {"production_id": pid if main else f"{pid}-{v['id']}", "main_production_id": pid, "pack_id": pack["id"], "mode": v["mode"], **({"long": True} if v["mode"] == "main" and pack.get("long") else {}), "title": f"{pack['title_en']} | Part {v['part']}/{v['parts']}" if clip else pack["title_en"] if main else r["section"]["title_en"], **({"part": v["part"], "parts": v["parts"]} if clip else {}), "on_screen_language": "English", "summary": pack["summary_en"], "language": "Urdu", "category": category, "category_slug": pack["category_slug"],
        "duration_seconds": qc["duration_seconds"], "size_mb": round(r["video"].stat().st_size / 1048576, 2), "output_resolution": S.RESOLUTION[v["mode"]], "native_resolution": S.RESOLUTION[v["mode"]], "fps": v["fps"], "render_engine": qc["render_engine"], "render_evidence": {"software": f"Blender {r['render'][0].get('blender')}", "frames": v["frames"], "machine_minutes": round(sum(m["seconds"] for m in r["render"]) / 60)},
        "video_path": f"data/doc_v2/runs/{pid}/{r['video'].name}", "video_url": base + r["video"].name, "thumbnail_url": base + r["thumb"].name, "subtitle_urls": {k: f"{RAW}{SUBS}/{pid}/{v['id']}_{p.name}" for k, p in r["subs"].items()}, "audio": {"engine": ", ".join(v["voice_engines"]), "voice_narrated": True}, "sources": r["sources"], "facts": [f for f in pack["facts"] if ids & set(f["sources"])],
        "chapters": [{"start": round(t, 1), "title": n} for t, n in zip(v["chapter_starts"], v["chapter_titles"])] if main else [], "seo": seo, "qc_passed": qc["qc_passed"], "qc": qc, "script_origin": pack.get("origin", "local_model"), "pictures": pack.get("pictures", []), **{k: pack.get(k) for k in ("series_topic_id", "episode_id", "part_number", "total_parts")}}


def add_pictures(seo: dict[str, Any], pictures: list[dict[str, Any]]) -> None:
    """Name the makers of the pictures under the sources, as their licences ask, as far as the platform leaves room."""
    makers = list(dict.fromkeys(p["credit"].removesuffix(", Wikimedia Commons") for p in pictures if not p["credit"].startswith("public domain")))
    if not makers: return
    for platform, room in (("youtube", 4700), ("youtube_shorts", 4700)):
        text = seo[platform]["description"]; line = "\n\nPictures (Wikimedia Commons): "
        for m in makers:
            if len((text + line + m).encode()) < room: line += m + "; "
        seo[platform]["description"] = text + line.rstrip("; ")


def add_models(seo: dict[str, Any], shots: list[dict[str, Any]]) -> None:
    """Name the makers of the 3D models on every platform: their licence (CC BY 4.0) asks for it wherever the video is shown."""
    from documentary_v2 import library
    if not (makers := library.makers(shots)): return
    for platform, field, room in (("youtube", "description", 4900), ("youtube_shorts", "description", 4900), ("facebook", "caption", 6000), ("instagram", "caption", 2150), ("tiktok", "caption", 2150)):
        if field not in seo.get(platform, {}): continue
        text = seo[platform][field]; line = "\n\n3D models (Sketchfab, CC BY 4.0, adapted): "
        for m in makers:
            if len((text + line + m).encode()) < room: line += m + "; "
        if line.endswith("; "): seo[platform][field] = text + line.rstrip("; ")


def all_delivered(prod: dict[str, Any]) -> bool:
    """True once the documentary and every Short of this production are in the review queue."""
    have = {x["production_id"] for x in load(DATA / "review_queue.json", [])}; pid = prod["production_id"]
    return all((pid if v["mode"] == "main" else f"{pid}-{v['id']}") in have for v in prod["videos"])


def cmd_finish(a: argparse.Namespace) -> int:
    from documentary_v2 import graphics, parts
    work = Path(a.work); pid = a.pid; prod = fetch_bundle(pid, work); group = a.group; videos = [v for v in prod["videos"] if (v["mode"] != "short") == (group == "main")]; category = get_category_title_for_slug(prod["pack"]["category_slug"], "Documentary"); tag = f"doc-v2-{pid}"; base = f"{S.RELEASE_BASE}{tag}/"; stage = "assembly"; records, failures = [], []; marks: list[str] = []
    if in_actions() and not prod.get("sample") and not a.again and {pid if v["mode"] == "main" else f"{pid}-{v['id']}" for v in videos} <= {x["production_id"] for x in load(DATA / "review_queue.json", [])}: print(f"[finish] {group}: already in review"); return 0          # a restart for the other half of the film
    if long := prod["pack"].get("long") is True:
        have = assets(work_tag(pid)) if in_actions() else {}; open_ = [c for c in prod["chunks"] if c["video"] in {v["id"] for v in videos} and f"{slice_name(pid, c['id'])}.mp4" not in have]
        if in_actions() and open_: print(f"[finish] {len(open_)} slices of the long film are still to be drawn"); return 0
    try:
        if in_actions(): download(work_tag(pid), "part_*", work); correct_voice(prod, work, videos)
        if in_actions(): ensure_release(tag, prod["pack"]["title_en"], "Review copy from Documentary Studio V2. Not published on any social platform.")
        jobs: list[tuple[dict[str, Any], dict[str, Any] | None]] = [(v, None) for v in videos]
        subject = prod["pack"].get("subject") or prod["pack"]["title_en"]; [v.update(subject=subject) for v in videos]; searches = search_phrases(subject, prod["pack"]["keywords"]) if in_actions() else []; print(f"[seo] {len(searches)} real searches about {subject}: {', '.join(searches)}")
        seen = load(DATA / "performance.json", []); made = [r for r in load(DATA / "publish_log.json", []) if r["platform"] == "youtube" and r["status"] not in ("withdrawn", "failed")]
        style_for = lambda v: seo_learning.pick_style(seen, v["mode"], sum(r["mode"] == v["mode"] for r in made) + (int(v["id"][-1]) - 1 if v["mode"] == "short" else 0)) if v["mode"] in seo_learning.STYLES else "search"      # the two Shorts of a day try two patterns
        while jobs:
            v, r = jobs.pop(0); stage = "assembly"; r = r or assemble(prod, v, work, work / "out" / v["id"]); lines = v["lines"]; sec = r["section"]; chap = list(zip(v["chapter_starts"], v["chapter_titles"])) if v["mode"] == "main" else None
            catch = striking_line(lines, v["mode"]); seo = build_platform_seo(sec["title_en"] if sec else prod["pack"]["title_en"], category, catch["en"], prod["pack"]["summary_en"] if not sec else " ".join(x["en"] for x in lines[1:3]), prod["pack"]["keywords"], r["sources"], chapters=chap, mode=v["mode"], part=(v.get("part", 0), v.get("parts", 0)), subject=subject, searches=searches, scene=v.get("scene", ""), after=v.get("next", ""), question=comment_question(lines), asked=comment_question_roman(lines), opening=opening_question(lines), tiktok=seo_learning.tiktok_opening(load(DATA / "publish_log.json", []), load(DATA / "tiktok_stats.json", {}), v.get("part") or int(v["id"][-1]) if v["mode"] != "main" else 0), style=style_for(v), title_hi=prod["pack"].get("title_hi", "") if v["mode"] == "main" else "", native=(catch.get("ur", ""), catch.get("hi", "")), roman=roman.line(catch["hi"], catch.get("ur", ""), catch["en"]) if catch.get("hi") else ""); print(f"[seo] {v['id']}: {sum(c['passed'] for c in seo['checks'])} of {len(seo['checks'])} search rules met" + "".join(f"; not met: {c['name']}" for c in seo["checks"] if not c["passed"])); add_pictures(seo, prod["pack"].get("pictures", [])); add_models(seo, v.get("shots") or prod["videos"][0].get("shots") or []); stage = "quality_check"; qc = check(prod, v, r, seo, category); bad = [f"{c['name']}: {c['detail']}" for c in qc["checks"] if not c["passed"] and c["severity"] == "error"]; print(f"[qc] {v['id']}: {'PASS' if qc['qc_passed'] else 'FAIL ' + '; '.join(bad)}", flush=True); atomic_write_json(work / "out" / v["id"] / "qc.json", qc)
            if not qc["qc_passed"]: failures.append(f"{v['id']}: {'; '.join(bad)}"); continue
            if v["mode"] == "main": jobs += [(p["plan"], {**r, **p, "section": None}) for p in parts.build(v, r["picture"], r["mix"], r["voice"], work / "out", r["credit"], graphics.ASSETS, long)][:S.CLIPS_PER_MAIN]          # of a long film only the first six are posted
            if r.get("marks") and v["mode"] == "main": marks = r["marks"]
            stage = "hosting"; named = []
            for p in r["subs"].values(): q = p.with_name(f"{v['id']}_{p.name}"); shutil.copy(p, q); named.append(q)
            if in_actions(): upload(tag, r["video"], r["thumb"], *named); verify_url(base + r["video"].name, r["video"].stat().st_size)
            records.append(record_for(prod, v, r, qc, seo, category, base))
        if clips := sorted((x for x in records if x["mode"] == "clip"), key=lambda x: x["part"]):          # Facebook shows every film in a tall frame
            from documentary_v2 import tall
            try:
                film, out = next(x for x in records if x["mode"] == "main"), work / "out"; names = sorted(p.name for p in out.glob("part-*") if p.is_dir()) if long else [f"part-{x['part']:02d}" for x in clips]
                made = tall.make([(out / n / f"{n}.mp4", next((out / n).glob("*subtitles_en.vtt")).read_text(encoding="utf-8")) for n in names], next(p for p in (out / "main").glob("main*.mp4")), film["chapters"], subject, "", out / f"{tall.NAME}.mp4", film["fps"])
                if wrong := tall.faults(made, film["duration_seconds"]): raise RuntimeError(", ".join(wrong))
                if in_actions(): upload(tag, made); verify_url(base + made.name, made.stat().st_size); film["tall_video_url"] = base + made.name
                print(f"[tall] {made.name} passed", flush=True)
            except Exception as exc: print(f"::warning::No tall film for Facebook, the wide one is used: {type(exc).__name__}: {str(exc)[:200]}")
    except Exception as exc:
        if not prod.get("sample") and not a.again: with_state(lambda e=exc, s=stage: set_stage(pid, s, "failed", error=e), f"doc-v2: {stage} failed {pid}"); raise
    def deliver_sample() -> None:
        copy_subtitles()
        for x in records: ApprovalManager(DATA / "review_queue.json").submit_for_review(x)
    def copy_subtitles() -> None:
        folder = Path(SUBS) / pid; folder.mkdir(parents=True, exist_ok=True)
        for x in records:
            for u in x["subtitle_urls"].values(): name = u.rsplit("/", 1)[1]; shutil.copy(work / "out" / name.split("_")[0] / name, folder / name)
    if prod.get("sample"):
        if records: with_state(deliver_sample, f"doc-v2: style sample {pid} ready for review")
        if in_actions() and not failures: gh("release", "delete", work_tag(pid), "--repo", S.REPO, "--yes", "--cleanup-tag", check=False)
        return 1 if failures else 0
    def deliver() -> None:
        copy_subtitles()
        if marks: looks.remember(DATA / "looks.json", {"pid": pid, "title": prod["pack"]["title_en"], "marks": marks})
        mgr = ApprovalManager(DATA / "review_queue.json"); have = {x["production_id"] for x in load(DATA / "review_queue.json", [])}
        for x in records:
            if x["production_id"] not in have: mgr.submit_for_review(x)
        rows = load(DATA / "review_queue.json", [])
        for old in rows:   # put together again before the owner decided: the same entry, with the new texts and numbers
            new = next((x for x in records if x["production_id"] == old["production_id"]), None)
            if new and a.again and old["status"] == "ready_for_review": old.update(new)
        for old in rows:   # an earlier failed attempt at the same subject is replaced, never approved
            if old["production_id"] in prod["pack"].get("replaces", []) and records and group == "main": old.update(status="superseded", superseded_by=pid)
        atomic_write_json(DATA / "review_queue.json", rows); hist = load_topic_history(DATA / "topics.json")
        for h in hist:
            if h.get("production_id") == pid and group == "main" and records: h["status"] = "produced"
            if h.get("production_id") in prod["pack"].get("replaces", []) and records: h["status"] = "superseded"
        atomic_write_json(DATA / "topics.json", hist)
        for s in ("render", "assembly", "hosting") if records else ("render", "assembly"): set_stage(pid, s, "done" if group == "shorts" or s != "render" else "running")
        set_stage(pid, "quality_check", "failed" if failures else "done", error=" | ".join(failures) or None); done = not failures and all_delivered(prod); set_stage(pid, "review", "done" if records else "failed", **({"status": "completed"} if done else {"status": "needs_attention"} if failures else {}))
    with_state(deliver, f"doc-v2: deliver {group} of {pid} to review")
    if in_actions() and not failures and all_delivered(prod): gh("release", "delete", work_tag(pid), "--repo", S.REPO, "--yes", "--cleanup-tag", check=False)
    return 1 if failures else 0


def cmd_preview(a: argparse.Namespace) -> int:
    """Put what is finished so far on the dashboard under Test Videos. The production itself is not touched."""
    from documentary_v2 import graphics, partial_preview, storyboard
    pid = a.pid or load(DATA / "preview_request.json", {}).get("production_id", ""); work = Path(a.work); prod = fetch_bundle(pid, work); v = next(x for x in prod["videos"] if x["mode"] != "short"); pack = prod["pack"]
    if in_actions(): download(work_tag(pid), "part_*", work)
    chunks = [c for c in prod["chunks"] if c["video"] == v["id"]]; meta = [m for c in chunks if (work / f"part_{c['id']:03d}.mp4").exists() and (m := load(work / f"part_{c['id']:03d}.json", None))]
    if not meta: raise SystemExit("No slice of this film is finished yet.")
    out = work / "preview"; out.mkdir(parents=True, exist_ok=True); soundtrack(pack, v, work, out); storyboard.write_ass(v, v["title"], "Sources: " + ", ".join(dict.fromkeys(s["title"].split(":")[0] for s in pack["sources"][:3])), out / "captions.ass"); groups = partial_preview.runs(meta); video = partial_preview.build(v, groups, work, out, graphics.ASSETS); seconds = sum(m["end"] - m["start"] for m in meta) / v["fps"]
    name = f"{pid}-{len(meta):02d}-of-{len(chunks):02d}"; final, thumb = out / f"{name}.mp4", out / f"{name}.jpg"; shutil.copy(video, final)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{seconds * .6:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=960:-2", "-q:v", "3", str(thumb)], check=True); print(f"[preview] {name}: {seconds:.0f}s in {len(groups)} stretches")
    tag = "doc-v2-test-videos"; base = f"{S.RELEASE_BASE}{tag}/"
    if in_actions(): ensure_release(tag, "Test videos", "Unfinished previews for the owner. Not reviewed and not published."); upload(tag, final, thumb); verify_url(base + final.name, final.stat().st_size)
    def save() -> None:
        path = DATA / "test_videos.json"; rows = [r for r in load(path, []) if r["production_id"] != pid]
        atomic_write_json(path, (rows + [{"id": f"test-{pid}", "production_id": pid, "title": pack["title_en"], "parts_done": len(meta), "parts_total": len(chunks), "duration_seconds": round(seconds, 1), "video_url": base + final.name, "thumbnail_url": base + thumb.name, "created_at": utc_now_iso()}])[-20:])
    with_state(save, f"doc-v2: test video of {pid}, {len(meta)} of {len(chunks)} parts")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("command", nargs="?", default="plan"); ap.add_argument("--work", default="/tmp/docv2"); ap.add_argument("--pid", default=""); ap.add_argument("--pack", default=""); ap.add_argument("--chunk", type=int, default=0); ap.add_argument("--group", choices=("main", "shorts"), default="main"); ap.add_argument("--minutes", type=float, default=320); ap.add_argument("--piece", type=int, default=0); ap.add_argument("--pieces", type=int, default=1); ap.add_argument("--lane", type=int, default=0); ap.add_argument("--lanes", type=int, default=1); ap.add_argument("--scheduled", action="store_true"); ap.add_argument("--long", action="store_true"); ap.add_argument("--resume", action="store_true"); ap.add_argument("--again", action="store_true"); a = ap.parse_args(argv)
    if in_actions() and os.environ.get("GITHUB_REF") != f"refs/heads/{BRANCH}":
        # The old daily job on `main` calls this module without a command. It must stay harmless.
        print("Documentary Studio V2 produces only from its own branch. Nothing was changed."); return 0
    commands = {"plan": cmd_plan, "write": cmd_write, "scout": cmd_scout, "render": cmd_render, "left": cmd_left, "finish": cmd_finish, "preview": cmd_preview}
    if a.command not in commands: ap.error(f"unknown command {a.command!r}")
    return commands[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
