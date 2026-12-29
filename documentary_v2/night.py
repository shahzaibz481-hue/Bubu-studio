"""Round after round over the whole studio through a night, on one machine and without any AI.

The ordinary inspection asks the same questions each time. Here every round also takes something else really apart: one
video that is out or waits for approval is loaded from the internet and decoded from its first to its last picture, and
one waiting script is planned as a whole film with a voice of another speed. What is wrong stands in inspection.json.

    python -m documentary_v2.night 17 1.5          seventeen rounds, one every 1.5 minutes
    python -m documentary_v2.night due             says "yes" while data/doc_v2/night.json asks for more rounds than were made
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import inspection as I
from documentary_v2 import packs

SAVE_EVERY, MINUTES = 5, 60          # it never keeps a machine that a film is waiting for


def voice_of(words_per_second: float) -> Callable[..., dict[str, Any]]:
    """A voice that only knows how long a sentence takes."""
    def say(text: str, wav: Path, rate: int = 0, pitch: int = 0, voice: Any = None, hi: str = "") -> dict[str, Any]:
        n = max(1, len(text.split())); d = n / words_per_second / (1 + rate / 100); return {"duration": d, "engine": "test", "marks": [(.1 + i * d / n, .1 + (i + 1) * d / n) for i in range(n)]}
    return say


def plan(pack: dict[str, Any], speed: float) -> list[I.Check]:
    from documentary_v2 import auto_producer as A
    name = f"{pack['subject']} at {speed:.2f} words a second"
    with tempfile.TemporaryDirectory() as t: films = A.storyboard_all(pack, Path(t), voice_of(speed))
    low, high = (1080, 1205) if pack.get("long") else (178, 242); bad = [f"{v['id']} {v['duration']:.0f} s" for v in films if not (low <= v["duration"] <= high if v["mode"] == "main" else 30 <= v["duration"] <= 60)]
    order = [v["id"] for v in films if any(a["end"] > b["start"] + 1e-6 for a, b in zip(v["cues"], v["cues"][1:]))]; lost = [v["id"] for v in films if sum(s["frames"] for s in v["shots"]) != v["frames"]]
    return [("Rehearsal", f"{name}: film and Shorts have the right length", not bad, "; ".join(bad)), ("Rehearsal", f"{name}: captions follow one another", not order, "; ".join(order)), ("Rehearsal", f"{name}: every picture has its place", not lost, "; ".join(lost))]


def decode(item: dict[str, Any]) -> list[I.Check]:
    from documentary_v2 import media_checks as M
    n = item["production_id"][5:]
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "v.mp4"
        with urllib.request.urlopen(urllib.request.Request(item["video_url"], headers={"User-Agent": "BubuStudio-check/1.0"}), timeout=120) as r, f.open("wb") as out:
            while block := r.read(1 << 20): out.write(block)
        a = M.analyse(f, 24)
    return [("Video", f"{n}: every picture can be read", not a["decode_errors"] and abs(a["frames"] - a["expected_frames"]) <= 3, "; ".join(a["decode_errors"][:2]) or f"{a['frames']} of {a['expected_frames']}"), ("Video", f"{n}: never black", not a["black"], f"{a['black']}"), ("Video", f"{n}: the picture never stands still", not a["freeze"], f"{a['freeze']}"),
            ("Video", f"{n}: no silent gap", not a["silence"], f"{a['silence']}"), ("Video", f"{n}: right loudness", -13 <= a["lufs"] <= -6, f"{a['lufs']} LUFS"), ("Video", f"{n}: sound and picture end together", a["av_gap"] <= .15, f"{a['av_gap']:.2f} s apart")]


def deep(n: int, now: datetime) -> list[I.Check]:
    """What round n takes apart."""
    out: list[I.Check] = []; used = {h.get("pack_id") for h in I.load("topics.json", []) if h.get("status") != "superseded"}; waiting = [p for p in packs.load_all(I.DATA / "packs") if p["id"] not in used]
    films = [i for i in reversed(I.load("review_queue.json", [])) if i.get("mode") != "sample" and i["status"] in ("approved", "ready_for_review") and str(i.get("video_url")).startswith("https://")]
    try:
        if waiting: out += plan(waiting[n % len(waiting)], 2.7 + .5 * (n * .618 % 1))
    except Exception as exc: out.append(("Rehearsal", f"{waiting[n % len(waiting)]['subject']}: can be planned", False, f"{type(exc).__name__}: {str(exc)[:200]}"))
    try:
        if films: out += decode(films[n % len(films)])          # one after the other
    except (OSError, urllib.error.URLError) as exc: print(f"[night] {films[n % len(films)]['production_id']} could not be loaded: {type(exc).__name__}")          # the ordinary inspection says whether it opens
    except Exception as exc: out.append(("Video", f"{films[n % len(films)]['production_id'][5:]}: can be checked", False, f"{type(exc).__name__}: {str(exc)[:200]}"))
    return out


def join(r: dict[str, Any], extra: list[I.Check]) -> dict[str, Any]:
    """The inspection with everything the night has taken apart so far."""
    areas = {k: list(v) for k, v in r["areas"].items()}
    for area, _, ok, _ in extra: a = areas.setdefault(area, [0, 0]); a[0] += ok; a[1] += 1
    return {**r, "checks": r["checks"] + len(extra), "passed": r["passed"] + sum(c[2] for c in extra), "areas": areas, "found": r["found"] + [{"area": a, "should": s, "found": f[:240]} for a, s, ok, f in extra if not ok]}


def due() -> bool: return I.load("inspection.json", {}).get("rounds", 0) < I.load("night.json", {}).get("until_round", 0)


def main() -> int:
    if sys.argv[1] == "due": print("yes" if due() else "no"); return 0
    from documentary_v2.auto_producer import BRANCH, in_actions
    rounds, gap = int(sys.argv[1]), float(sys.argv[2]) * 60; begun = time.time(); seen: dict[str, I.Check] = {}; unsaved = 0; all_history: list[list[Any]] = []; before = I.load("inspection.json", {}).get("rounds", 0)
    for n in range(rounds):
        if time.time() - begun > MINUTES * 60: print("[night] the machine's time is over"); break
        if in_actions() and n: subprocess.run(["git", "fetch", "-q", "origin", BRANCH]); subprocess.run(["git", "reset", "-q", "--hard", f"origin/{BRANCH}"])
        now = datetime.now(timezone.utc); r = I.look(now)
        for c in deep(before + n, now): seen[c[1]] = c
        r = join(r, list(seen.values())); unsaved += 1; all_history.append([r["checked_at"], r["passed"], r["checks"]]); print(f"[night] round {before + n + 1}: {r['passed']} of {r['checks']} right; " + " | ".join(f"{f['should']} -> {f['found'][:90]}" for f in r["found"]), flush=True)
        if unsaved >= SAVE_EVERY or n == rounds - 1:
            I.save(r, unsaved, all_history[-unsaved:]); unsaved = 0
        time.sleep(max(0, begun + (n + 1) * gap - time.time()) if n < rounds - 1 else 0)
    if unsaved: I.save(r, unsaved, all_history[-unsaved:])
    return 0


if __name__ == "__main__": raise SystemExit(main())
