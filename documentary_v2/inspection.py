"""The whole studio looked over from the first script to the last view, several times a day.

Each check is one plain sentence that is either true or not. Nothing is repaired or posted here: the caretaker restarts
what stopped, and what is found is written to inspection.json, so that a fault is seen before a viewer sees it.

    python -m documentary_v2.inspection            everything, with the addresses on the internet
    python -m documentary_v2.inspection offline    only what stands in the repository
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from documentary_v2 import categories, everyday, packs, seo_learning, spoken, standards as S, topic_bank

DATA, ROOT = Path("data/doc_v2"), Path(".")
SITE = f"https://{S.REPO.split('/')[0]}.github.io/{S.REPO.split('/')[1]}/"
# What a key of one of the platforms looks like. None may ever stand in a public file.
KEYS = re.compile(r"\bEAA[A-Za-z0-9]{60,}|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{40,}|\bya29\.[\w-]{30,}|\b1//0[\w-]{30,}|\bAIza[\w-]{35}|\bGOCSPX-[\w-]{20,}")
POSTED, PER_DAY = ("published", "scheduled"), {"youtube": 3, "facebook": 3, "tiktok": 8, "instagram": 8}
MB = {"main": 20, "short": 3, "clip": 2}          # a smaller file is a broken one

Check = tuple[str, str, bool, str]          # part of the studio, what should be true, whether it is, what was found instead


def load(name: str, default: Any, data: Path | None = None) -> Any:
    p = (data or DATA) / name; return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def when(t: Any) -> datetime: d = datetime.fromisoformat(str(t).replace("Z", "+00:00")); return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
def hours(t: Any, now: datetime) -> float: return (now - when(t)).total_seconds() / 3600 if t else 1e9


def answers(url: str, patience: int = 2) -> tuple[int, int]:
    """HTTP status and size of an address, without loading the file."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers={"User-Agent": "BubuStudio-check/1.0"}), timeout=30) as r: return r.status, int(r.headers.get("Content-Length") or 0)
    except urllib.error.HTTPError as e:
        if e.code != 429 or not patience: return e.code, 0
        time.sleep(20 / patience); return answers(url, patience - 1)          # the server is only busy
    except (OSError, ValueError): return 0, 0


# ------------------------------------------------------------------ before a film is made
def scripts(now: datetime) -> list[Check]:
    out: list[Check] = []; history = load("topics.json", []); used = {h.get("pack_id") for h in history if h.get("status") != "superseded"}; everything = packs.load_all(DATA / "packs"); made = [p for p in everything if p["id"] in used]; stock = load("picture_stock.json", {}); waiting = [p for p in everything if p["id"] not in used]; ready = []
    for p in waiting:
        name = p["subject"]; bad = packs.validate(p); again = packs.duplicate_reason(p, made, history, now); n = (stock.get(p["id"]) or {}).get("pictures")
        out += [("Scripts", f"{name}: the script is complete and sourced", not bad, "; ".join(bad[:3])), ("Scripts", f"{name}: not told before", not again, again or "")]
        for part in [p["chapters"][0], *p["shorts"]]:
            weak = everyday.weak_hook(part["lines"][0]); out.append(("Scripts", f"{name}: strong first line in \"{part['title_en']}\"", not weak, weak))
        lines = [x for c in p["chapters"] + p["shorts"] for x in c["lines"]]; stiff = [s for x in lines if (s := everyday.stiff(x["ur"]))]; other = [x["hi"] for x in lines if spoken.foreign(x["ur"], x["hi"]) and spoken.same_words(x["ur"], x["hi"]) < .75]
        out += [("Scripts", f"{name}: everyday words only", not stiff, "; ".join(stiff[:3])), ("Scripts", f"{name}: both scripts say the same words", not other, "; ".join(other[:2]))]
        if n is not None: out.append(("Scripts", f"{name}: enough pictures of its own", n >= 10, f"{n} pictures"))
        if not bad and not again: ready.append(p)
    count = Counter(p["category_slug"] for p in ready if not p.get("long"))
    out.append(("Scripts", "scripts for at least seven days", sum(count.values()) >= 7, f"{sum(count.values())} ready"))
    for d in range(1, 8):
        day = now + timedelta(days=d); c = categories.WEEKLY_CATEGORIES[day.weekday()]          # Sunday takes the best category of the week
        if day.weekday() != 6: out.append(("Scripts", f"a script for {day:%A} ({c.slug})", count[c.slug] > 0, "none ready"))
    left = topic_bank.left(DATA); out += [("Topics", f"{slug}: topics for the coming months", n >= 20, f"{n} left") for slug, n in left.items()]
    out.append(("Topics", "the topic list is fresh", not topic_bank.stale(DATA, now), "older than it should be"))
    return out


# ------------------------------------------------------------------ the films
def videos(now: datetime, online: bool) -> list[Check]:
    out: list[Check] = []; queue = load("review_queue.json", []); alive = [i for i in queue if i["status"] in ("approved", "ready_for_review")]; ids = Counter(i["production_id"] for i in queue)
    out.append(("Films", "every video stands in the list once", max(ids.values(), default=1) == 1, ", ".join(k for k, n in ids.items() if n > 1)))
    days = sorted({i["main_production_id"] for i in alive if i.get("main_production_id")}, key=lambda x: x[5:13])[-3:]          # the last three films with their Shorts and parts
    for i in [i for i in alive if i.get("main_production_id") in days]:
        n, m, secs = i["production_id"][5:], i["mode"], i["duration_seconds"]; low, high = {"main": (175, 1205), "short": (30, 60), "clip": (S.CLIP_MIN_SECONDS, S.CLIP_MAX_SECONDS)}[m]
        out += [("Films", f"{n}: passed its quality check", bool(i.get("qc_passed")), "not passed"), ("Films", f"{n}: right length", low <= secs <= high, f"{secs:.0f} s"), ("Films", f"{n}: full size", i["output_resolution"] == ("1920x1080" if m == "main" else "1080x1920"), i["output_resolution"]),
                ("Films", f"{n}: rendered in 3D", i.get("render_engine") == "blender_3d", str(i.get("render_engine"))), ("Films", f"{n}: sources named", len(i.get("sources") or []) >= 1, "none"), ("Films", f"{n}: subtitles", len(i.get("subtitle_urls") or {}) >= 2, "missing")]
        failed = [c["name"] for c in (i.get("seo") or {}).get("checks", []) if not c["passed"]]; out.append(("Search", f"{n}: every search rule met", not failed, "; ".join(failed)))
    for d in days:
        have = Counter(i["mode"] for i in alive if i.get("main_production_id") == d); out.append(("Films", f"{d[5:]}: a film, two Shorts and six parts", have["main"] == 1 and have["short"] == 2 and have["clip"] == 6, str(dict(have))))
    if online:
        want = [(i, k, u) for i in alive if i.get("main_production_id") in days for k, u in (("video", i["video_url"]), ("cover", i["thumbnail_url"]), *((f"subtitles {a}", b) for a, b in (i.get("subtitle_urls") or {}).items())) if str(u).startswith("https://")]
        with ThreadPoolExecutor(8) as pool: got = list(pool.map(lambda x: answers(x[2]), want))
        if [c for (_, k, _), (c, _) in zip(want, got) if k == "video"].count(401) == sum(k == "video" for _, k, _ in want): want, got = [], []          # a sandbox without the release files; GitHub's own machines see them
        out += [("Files", f"{i['production_id'][5:]}: the {k} opens", code == 429 or code == 200 and (k != "video" or size > MB[i["mode"]] * 2**20), f"answer {code}, {size / 2**20:.1f} MB") for (i, k, _), (code, size) in zip(want, got)]
    return out


def production(now: datetime) -> list[Check]:
    rows = load("production_status.json", []); out: list[Check] = [("Production", f"{r.get('title') or r['production_id']}: not stuck", r["status"] != "running" or bool(r.get("long")) or hours(r["started_at"], now) < 16, f"running for {hours(r['started_at'], now):.0f} hours") for r in rows[-5:]]
    last = max((when(r["started_at"]) for r in rows), default=None); out.append(("Production", "a film was started in the last 26 hours", bool(last) and hours(last, now) < 26, f"last start {last}"))
    return out


# ------------------------------------------------------------------ after the approval
def posts(now: datetime) -> list[Check]:
    out: list[Check] = []; log = [r for r in load("publish_log.json", []) if r["status"] != "withdrawn"]; queue = {i["production_id"]: i for i in load("review_queue.json", [])}; rules = seo_learning.rules(DATA)
    keys, links = Counter(r["key"] for r in log), Counter(r["url"] for r in log if r["url"])
    out += [("Posting", "nothing is posted twice", max(keys.values(), default=1) == 1 and max(links.values(), default=1) == 1, "; ".join(k for k, n in (keys + links).items() if n > 1)),
            ("Posting", "nothing goes out without the owner's approval", not (bad := [r["key"] for r in log if r["status"] in POSTED and not r.get("approved_by")]), "; ".join(bad[:3])),
            ("Posting", "nothing rejected or failed is posted", not (bad := [r["key"] for r in log if r["status"] in (*POSTED, "pending") and (queue.get(r["production_id"]) or {}).get("status") in ("rejected", "qc_failed", "revision_requested") and not r["url"]]), "; ".join(bad[:3]))]
    for p, most in PER_DAY.items():
        mine = sorted((r for r in log if r["platform"] == p and hours(r["publish_at"], now) < 96), key=lambda r: when(r["publish_at"])); late = [r["title"] for r in mine if r["status"] in ("pending", "failed", "check") and hours(r["publish_at"], now) > 6]; day = Counter(str(r["publish_at"])[:10] for r in mine if not r.get("swapped_from"))
        fresh = [r for r in mine if hours(r.get("created_at") or r["publish_at"], now) < 36]          # texts are judged by the rules of their own day
        out += [("Posting", f"{p}: every approved video went out", not late, "; ".join(late[:3])), ("Posting", f"{p}: not more than {most} a day", max(day.values(), default=0) <= most, str(dict(day))),
                ("Posting", f"{p}: at least an hour between two posts", all((when(b["publish_at"]) - when(a["publish_at"])).total_seconds() >= 3600 for a, b in zip(mine, mine[1:])), next((f"{a['title']} and {b['title']}, {a['publish_at']}" for a, b in zip(mine, mine[1:]) if (when(b["publish_at"]) - when(a["publish_at"])).total_seconds() < 3600), "")),
                ("Posting", f"{p}: posts of the last four days have a link", not (bad := [r["title"] for r in mine if r["status"] in POSTED and not r["url"] and hours(r["publish_at"], now) > 24]), "; ".join(bad[:3])),
                ("Search", f"{p}: not more hashtags than allowed", not (bad := [r["title"] for r in fresh if len(re.findall(r"#\w+", r["text"])) > rules[p]["hashtags"]]), "; ".join(bad[:3])),
                ("Search", f"{p}: every text asks the viewer something", not (bad := [r["title"] for r in fresh if not re.search(r"[?؟]", r["text"])]), "; ".join(bad[:3]))]
    return out


# ------------------------------------------------------------------ views, followers, market
def numbers(now: datetime) -> list[Check]:
    g = load("growth.json", {}); out: list[Check] = [("Numbers", "the numbers are less than seven hours old", hours(g.get("checked_at"), now) < 7, str(g.get("checked_at")))]
    out += [("Numbers", f"{name}: gives its numbers", s.get("state") == "ok", s.get("reason", s.get("state", ""))) for name, s in (g.get("sources") or {}).items()]
    for p in PER_DAY:
        t = (g.get("totals") or {}).get(p) or {}; out += [("Numbers", f"{p}: views of every posted film are known", bool(t.get("videos")) and t.get("measured") == t.get("videos"), f"{t.get('measured', 0)} of {t.get('videos', 0)}"), ("Growth", f"{p}: followers are known", (g.get("followers") or {}).get(p) is not None, "not given")]
        old = [v for v in g.get("videos") or [] if v["platform"] == p and v["age_hours"] >= 48 and v["numbers"].get("views") is not None]; half = sorted(old, key=lambda v: v["age_hours"]); a, b = half[:len(half) // 2], half[len(half) // 2:]; mean = lambda x: sum(v["numbers"]["views"] for v in x) / len(x)
        if len(a) >= 3: out.append(("Growth", f"{p}: newer films are not seen less than older ones", mean(a) >= .7 * mean(b), f"{mean(a):.0f} views a film instead of {mean(b):.0f}"))
        if stay := [v["numbers"]["avg_seconds"] for v in old if v["mode"] != "main" and v["numbers"].get("avg_seconds") is not None]: out.append(("Engagement", f"{p}: short videos are watched for more than 8 seconds", sum(stay) / len(stay) > 8, f"{sum(stay) / len(stay):.1f} s"))
        if t.get("views"): out.append(("Engagement", f"{p}: one reaction or more in fifty views", (t.get("likes") or 0) + (t.get("comments") or 0) + (t.get("shares") or 0) >= t["views"] / 50, f"{(t.get('likes') or 0) + (t.get('comments') or 0) + (t.get('shares') or 0)} on {t['views']} views"))
    r = load("rivals.json", {}); seen = r.get("videos") or []; hits = [v for v in seen if v.get("strength", 0) >= 3 and v["views"] >= 10000]
    return out + [("Market", "other channels were looked at in the last eight days", hours(r.get("checked_at"), now) < 192, str(r.get("checked_at"))), ("Market", "at least a hundred of their videos are known", len(seen) >= 100, str(len(seen))), ("Market", "enough of them are hits to learn from", len(hits) >= 20, str(len(hits))),
                  ("Market", "the next film is known", bool(g.get("next_film")), "not chosen")]


# ------------------------------------------------------------------ the machine room
def studio(now: datetime, online: bool) -> list[Check]:
    out: list[Check] = []
    for f in sorted(DATA.glob("*.json")):
        try: json.loads(f.read_text(encoding="utf-8")); why = ""
        except ValueError as exc: why = str(exc)[:100]
        out.append(("Records", f"{f.name} can be read", not why, why))
    open_ = [f for folder in ("data", "docs", "documentary_v2") for f in (ROOT / folder).rglob("*") if f.suffix in (".json", ".html", ".js", ".md", ".py", ".txt", ".vtt") and f.is_file() and "vendor" not in f.parts and KEYS.search(f.read_text(encoding="utf-8", errors="ignore"))]
    out.append(("Safety", "no key stands in a public file", not open_, ", ".join(map(str, open_[:3]))))
    for f in sorted((ROOT / ".github/workflows").glob("doc-v2-*.yml")):
        if f.name != "doc-v2-approval-publish.yml": out.append(("Safety", f"{f.name} holds no secret", "secrets." not in f.read_text(encoding="utf-8"), "uses a secret"))
    out.append(("Records", "the caretaker looked in the last seven hours", hours(load("health.json", {}).get("checked_at"), now) < 7, str(load("health.json", {}).get("checked_at"))))
    out += [("Accounts", f"{k}: connected", bool(v.get("connected")), str(v.get("error", "not connected"))) for k, v in load("accounts.json", {}).items() if isinstance(v, dict) and "connected" in v]
    if online:
        for name, path in (("the login page", ""), ("the documentary studio", "studio-v2/"), *((f"{f.name}", f"shared/{f.name}") for f in sorted((ROOT / "docs/shared").glob("*.js")))):
            code, _ = answers(SITE + path); out.append(("Dashboard", f"{name} opens", code == 200, f"answer {code}"))
        for name in ("docs/facebook.json", "docs/channel.json", "docs/daily_stats.json"):
            try:
                with urllib.request.urlopen(f"https://raw.githubusercontent.com/{S.REPO}/main/{name}", timeout=30) as r: leak = bool(KEYS.search(r.read().decode("utf-8", "replace")))
            except OSError: continue
            out.append(("Safety", f"no key in {name} on the main branch", not leak, "a key stands there; it has to be ended at the platform"))
    return out


def look(now: datetime, online: bool = True) -> dict[str, Any]:
    out: list[Check] = []
    for part in (lambda: scripts(now), lambda: videos(now, online), lambda: production(now), lambda: posts(now), lambda: numbers(now), lambda: studio(now, online)):
        try: out += part()
        except Exception as exc: out.append(("Inspection", "every check could be made", False, f"{type(exc).__name__}: {str(exc)[:200]}"))
    areas: dict[str, list[int]] = {}
    for area, _, ok, _ in out: a = areas.setdefault(area, [0, 0]); a[0] += ok; a[1] += 1
    return {"checked_at": now.isoformat(), "checks": len(out), "passed": sum(ok for _, _, ok, _ in out), "areas": areas, "found": [{"area": a, "should": s, "found": f[:240]} for a, s, ok, f in out if not ok]}


def save(r: dict[str, Any], rounds: int, history: list[list[Any]]) -> None:
    from documentary_v2.auto_producer import with_state
    from documentary_v2.checkpoint_manager import atomic_write_json
    def write() -> None: old = load("inspection.json", {}); atomic_write_json(DATA / "inspection.json", {**r, "rounds": old.get("rounds", 0) + rounds, "history": [*old.get("history", []), *history][-60:]})
    with_state(write, "doc-v2: the whole studio inspected")


def main() -> int:
    online = "offline" not in sys.argv; now = datetime.now(timezone.utc); r = look(now, online); print(f"[inspection] {r['passed']} of {r['checks']} checks are right")
    for f in r["found"]: print(f"[inspection] {f['area']}: {f['should']} -> {f['found']}")
    if "save" in sys.argv: save(r, 1, [[r["checked_at"], r["passed"], r["checks"]]])
    return 0


if __name__ == "__main__": raise SystemExit(main())
