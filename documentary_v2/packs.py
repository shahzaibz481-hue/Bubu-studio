"""Script packs: loading, strict validation and duplicate prevention."""
from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from documentary_v2.topic_engine import normalize_title

DATA_SCENES = {"bars", "timeline", "map3d"}
SCENE_NAMES = {"ancient_city", "drain", "great_bath", "excavation", "desert_pyramid", "map3d", "bars", "timeline", "black_hole", "infall", "star_orbits", "spacetime", "merger", "radio_dishes", "globe", "ocean_ship", "mountains", "modern_city", "factory", "archive", "planet"}
MAX_SIMILARITY = 0.55
URDU, HINDI, LATIN = re.compile(r"[\u0600-\u06ff]"), re.compile(r"[\u0900-\u097f]"), re.compile(r"[A-Za-z]{3,}")


def words(lines: list[dict[str, str]], lang: str = "ur") -> int:
    return sum(len(x[lang].split()) for x in lines)


def text_of(pack: dict[str, Any]) -> str:
    return " ".join(x["ur"] for c in pack.get("chapters", []) for x in c["lines"])


def validate(pack: dict[str, Any]) -> list[str]:
    """Return every problem that makes a pack unfit for production."""
    bad: list[str] = []
    for key in ("id", "title_ur", "title_en", "category_slug", "summary_en", "keywords"):
        if not pack.get(key): bad.append(f"missing {key}")
    ids = {s.get("id") for s in pack.get("sources", []) if str(s.get("url", "")).startswith("https://")}
    if len(ids) < 2: bad.append("fewer than two sources")
    if len(pack.get("facts", [])) < 5: bad.append("fewer than five sourced facts")
    for f in pack.get("facts", []):
        if not set(f.get("sources", [])) <= ids or not f.get("sources"): bad.append(f"fact without a listed source: {f.get('claim')}")
        if f.get("status") not in {"established", "estimate", "disputed"}: bad.append(f"fact without a certainty label: {f.get('claim')}")
    ch = pack.get("chapters", [])
    if len(ch) != 7: bad.append(f"{len(ch)} chapters, expected 7")
    if not DATA_SCENES & {s["scene"] for c in ch for s in c["shots"]}: bad.append("no map, chart or timeline")
    if len({s["scene"] for c in ch for s in c["shots"]}) < 4: bad.append("fewer than four different 3D scenes")
    for c in ch + pack.get("shorts", []):
        name = c.get("key") or c.get("slug")
        if not c["lines"] or not c["shots"]: bad.append(f"{name}: empty")
        if not c.get("sources") or not set(c["sources"]) <= ids: bad.append(f"{name}: no source")
        for s in c["shots"]:
            if s["scene"] not in SCENE_NAMES: bad.append(f"{name}: unknown scene {s['scene']}")
        for x in c["lines"]:
            if not URDU.search(x.get("ur", "")) or HINDI.search(x["ur"]) or LATIN.search(x["ur"]): bad.append(f"{name}: narration is not clean Urdu: {x.get('ur')}")
            if not HINDI.search(x.get("hi", "")): bad.append(f"{name}: Hindi subtitle missing")
            if not LATIN.search(x.get("en", "")): bad.append(f"{name}: English subtitle missing")
    return bad


def similarity(a: str, b: str) -> float:
    """Shared five-word phrases (0-1), robust to reordering."""
    grams = lambda t: {tuple(w[i:i + 5]) for w in [t.split()] for i in range(len(w) - 4)}
    x, y = grams(a), grams(b)
    return len(x & y) / max(1, min(len(x), len(y)))


def duplicate_reason(pack: dict[str, Any], others: list[dict[str, Any]], history: list[dict[str, Any]]) -> str | None:
    """Reject a topic, title or script that has already been produced successfully."""
    t = normalize_title(pack["title_en"])
    for h in history:
        if h.get("status") in {"failed_qc", "superseded"} or h.get("pack_id") == pack["id"]: continue
        if SequenceMatcher(None, t, normalize_title(str(h.get("topic", "")))).ratio() > .85: return f"title already produced: {h.get('topic')}"
    mine = text_of(pack)
    for o in others:
        if o["id"] == pack["id"]: continue
        if normalize_title(o["title_en"]) == t: return f"same title as {o['id']}"
        if similarity(mine, text_of(o)) > MAX_SIMILARITY: return f"script too similar to {o['id']}"
    return None


def load_all(folder: Path) -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]
