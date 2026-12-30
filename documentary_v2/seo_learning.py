"""Search texts that improve by themselves: every title pattern is tried, measured by the real views of the films that
carry it, and the better one is used more. No AI, no key, no paid tool.

The platforms' limits live in data/doc_v2/seo_rules.json, so a changed limit is a changed number there, not new code.
A missing or damaged file, or a senseless number, falls back to the values below.
"""
from __future__ import annotations

import json
import statistics
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

RULES: dict[str, dict[str, int]] = {
    "youtube": {"title": 100, "description": 4900, "tags": 460, "hashtags": 5},
    "tiktok": {"caption": 2200, "hashtags": 5},
    "instagram": {"caption": 2200, "hashtags": 5},
    "facebook": {"title": 250, "caption": 5000, "hashtags": 2},
}
BOUNDS = {"title": (40, 500), "description": (500, 20000), "tags": (100, 2000), "hashtags": (1, 30), "caption": (150, 20000)}
STYLES = {"main": ("hindi", "search", "plain", "question"), "short": ("hindi", "search", "plain", "question")}      # see `titles` in seo_scheduler
HINDI_FIRST = {"main": 28, "short": 28}        # two weeks of Shorts (owner, 28 Dec 2026) and four weeks of films (owner, 29 Dec 2026) open in Hindi letters; after that real views decide
ENOUGH = 3              # films per pattern before patterns are compared
SETTLED = 48            # hours after which the views of two films can be compared
EXPLORE = 4             # one film in four keeps testing the other patterns, because tastes change
RECENT = 60             # only the latest films count, so that an old success does not rule for ever


def rules(data: Path | None = None) -> dict[str, dict[str, int]]:
    out = {p: dict(v) for p, v in RULES.items()}
    try: own = json.loads(((data or Path("data/doc_v2")) / "seo_rules.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return out
    for p, limits in (own.items() if isinstance(own, dict) else ()):
        if p in out and isinstance(limits, dict): out[p].update({k: v for k, v in limits.items() if k in out[p] and isinstance(v, int) and not isinstance(v, bool) and BOUNDS[k][0] <= v <= BOUNDS[k][1]})
    return out


def settled(rows: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    """Films old enough to be compared, oldest first, with their views two days after they went out."""
    return sorted((r for r in rows if r.get("platform", "youtube") == "youtube" and r.get("mode") == mode and r.get("early_views") is not None), key=lambda r: r["published_at"])[-RECENT:]


def scores(rows: list[dict[str, Any]], mode: str) -> dict[str, dict[str, Any]]:
    by: dict[str, list[int]] = {s: [] for s in STYLES[mode]}
    for r in settled(rows, mode):
        if r.get("style") in by: by[r["style"]].append(int(r["early_views"]))
    return {s: {"films": len(v), "typical_views": statistics.median(v) if v else None} for s, v in by.items()}      # the median: one lucky film proves nothing


def pick_style(rows: list[dict[str, Any]], mode: str, turn: int) -> str:
    """The title pattern of the next film. `turn` counts the films made so far."""
    styles = STYLES[mode]; found = scores(rows, mode)
    if "hindi" in found and found["hindi"]["films"] < HINDI_FIRST[mode]: return "hindi"
    if any(x["films"] < ENOUGH for x in found.values()): return styles[turn % len(styles)]
    ranked = sorted(styles, key=lambda s: -found[s]["typical_views"])
    return ranked[1 + (turn // EXPLORE) % (len(ranked) - 1)] if turn % EXPLORE == EXPLORE - 1 else ranked[0]


def tiktok_opening(rows: list[dict[str, Any]], stats: dict[str, Any], turn: int) -> str:
    """"english" or "roman" (everyday Urdu in English letters): the first words of a TikTok caption. Inside one film the parts take turns, so both kinds get the same subject on the same day;
    only such films are compared, by their views after a day. The clearly better one (half as many views more) then gets three posts in four."""
    films: dict[str, dict[str, list[int]]] = {}
    for r in rows:
        x = (stats.get("videos") or {}).get(str(r.get("url") or "").rstrip("/").rsplit("/", 1)[-1])
        if r.get("platform") != "tiktok" or r.get("mode") != "clip" or not x or (n := (x.get("by_age") or {}).get("24")) is None: continue
        films.setdefault(r["production_id"].rsplit("-part-", 1)[0], {}).setdefault("roman" if "Poori kahani" in r.get("text", "") else "english", []).append(n)
    both = [f for f in films.values() if len(f) == 2][-10:]; mean = {k: statistics.mean(n for f in both for n in f[k]) for k in ("english", "roman")} if len(both) >= ENOUGH else {}
    best = max(mean, key=mean.get) if mean and max(mean.values()) >= 1.5 * max(1, min(mean.values())) else ""; other = {"english": "roman", "roman": "english"}
    best = best or "english"; return other[best] if turn % 4 == 0 else best      # before there is a comparison: all 12 posts that opened in Roman Urdu stayed at 10 views or less, 8 of 22 English ones passed 28 (30 December 2026)


def next_style(style: str, mode: str) -> str:
    styles = STYLES[mode]; return styles[(styles.index(style) + 1) % len(styles)] if style in styles else styles[0]


def needs_new_title(row: dict[str, Any], rows: list[dict[str, Any]], now: datetime) -> bool:
    """A film with less than half the usual views after three days gets another title, once, within its first two weeks."""
    age = now - datetime.fromisoformat(row["published_at"]); like = [int(r["early_views"]) for r in settled(rows, row["mode"]) if r["production_id"] != row["production_id"]]
    return bool(timedelta(days=3) <= age <= timedelta(days=14) and len(like) >= 5 and row.get("early_views") is not None and row["early_views"] < statistics.median(like) / 2)


def remember(new: list[dict[str, Any]], old: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Keep the first count taken after two days; it never changes afterwards."""
    before = {(r["production_id"], r["platform"]): r for r in old}
    for r in new:
        was = before.get((r["production_id"], r["platform"]), {}); r["early_views"] = was.get("early_views")
        if r["early_views"] is None and timedelta(hours=SETTLED) <= now - datetime.fromisoformat(r["published_at"]) <= timedelta(hours=SETTLED + 48): r["early_views"] = r["views"]
    fresh = {r["platform"] for r in new}; return [r for r in old if r["platform"] not in fresh] + new      # a platform that did not answer today keeps its last numbers
