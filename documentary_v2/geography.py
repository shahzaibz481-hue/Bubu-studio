"""Country shapes for every map and globe, and the rules for places on which Pakistan has an official position.

The owner posts from Pakistan and asked for the Government of Pakistan's official map everywhere: Jammu and Kashmir,
Gilgit-Baltistan and Junagadh belong to Pakistan's shape (Natural Earth's published "Pakistan point of view").
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
Shape = list[list[list[tuple[float, float]]]]   # polygons, each an outline and its holes, as (longitude, latitude)


def _world() -> list[tuple[str, Shape]]:
    d = json.loads((ASSETS / "countries-50m.json").read_text()); sx, sy = d["transform"]["scale"]; tx, ty = d["transform"]["translate"]; arcs = []
    for a in d["arcs"]:
        x = y = 0; pts = []
        for dx, dy in a: x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    def ring(ids):
        out = []
        for i in ids: seg = arcs[i] if i >= 0 else arcs[~i][::-1]; out += seg if not out else seg[1:]
        return out
    res = []
    for g in d["objects"]["countries"]["geometries"]:
        polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"] if g["type"] == "MultiPolygon" else []
        res.append((g["properties"]["name"], [[ring(r) for r in p] for p in polys]))
    return res


def topology() -> list[tuple[str, Shape]]:
    """Every country, with the official shapes in place of the general ones. There is no way to draw a map without them."""
    own = json.loads((ASSETS / "official-map.json").read_text()); shapes = {n: [[[tuple(c) for c in r] for r in p] for p in v] for n, v in own["countries"].items()}; world = _world()
    if missing := set(shapes) - {n for n, _ in world}: raise RuntimeError(f"The official map does not fit the country file: {missing}")
    return [(n, shapes.get(n, v)) for n, v in world if n not in own["drop"]]


# The free writer reads foreign sources, which word these matters differently. So it leaves them out: a film about them is the owner's own choice.
DISPUTED = re.compile(r"\b(kashmir|ladakh|gilgit|baltistan|siachen|junagadh|manavadar|sir creek|aksai chin|kargil|line of control|indo[- ]pak\w*|durand line)\b", re.I)


def needs_owner(text: str) -> bool: return bool(DISPUTED.search(text))
