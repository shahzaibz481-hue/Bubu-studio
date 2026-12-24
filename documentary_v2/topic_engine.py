"""Bubu Studio 2.0 — Daily Topic Scoring & Deduplication."""
from __future__ import annotations
import json, re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

WEIGHTS = {"audience_interest": 0.25, "viral_curiosity": 0.20, "storytelling": 0.20, "verified_sources": 0.15, "visual_potential": 0.10, "competition_gap": 0.10}

def norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]+", " ", t.lower())).strip()

@dataclass
class TopicCandidate:
    title: str
    category_slug: str
    summary: str
    sources: list[dict[str, str]]
    scores: dict[str, float]
    def weighted_score(self) -> float:
        return round(sum(max(0.0, min(100.0, float(self.scores.get(k, 0)))) * w for k, w in WEIGHTS.items()), 2)

def select_best_topic(candidates: list[TopicCandidate], history_path: Path) -> dict[str, Any]:
    hist = json.loads(history_path.read_text(encoding="utf-8")) if history_path.exists() else []
    seen = {norm(str(h.get("topic", ""))) for h in hist}
    eligible = [
        {"candidate": asdict(c), "weighted_score": c.weighted_score()}
        for c in candidates
        if len([s for s in c.sources if s.get("url", "").startswith(("http://", "https://"))]) >= 2
        and norm(c.title) not in seen
        and float(c.scores.get("storytelling", 0)) >= 50
        and float(c.scores.get("visual_potential", 0)) >= 45
    ]
    eligible.sort(key=lambda x: x["weighted_score"], reverse=True)
    return {"selected": eligible[0] if eligible else None, "eligible_count": len(eligible)}
