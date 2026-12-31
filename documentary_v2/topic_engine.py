"""Bubu Studio 2.0 — Daily Topic Discovery, Weighted Scoring & Deduplication."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


SELECTION_WEIGHTS: dict[str, float] = {
    "audience_interest": 0.25,
    "viral_curiosity": 0.20,
    "storytelling": 0.20,
    "verified_sources": 0.15,
    "visual_potential": 0.10,
    "competition_gap": 0.10,
}

MIN_CREDIBLE_SOURCES = 2
MIN_STORYTELLING_SCORE = 50.0
MIN_VISUAL_SCORE = 45.0


def normalize_title(title: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", title.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


@dataclass
class TopicCandidate:
    title: str
    category_slug: str
    summary: str
    sources: list[dict[str, str]]
    scores: dict[str, float]
    has_fabricated_claims: bool = False
    research_notes: str = ""

    def weighted_score(self) -> float:
        total = 0.0
        for key, weight in SELECTION_WEIGHTS.items():
            val = max(0.0, min(100.0, float(self.scores.get(key, 0.0))))
            total += val * weight
        return round(total, 2)


def evaluate_candidate(candidate: TopicCandidate, existing_history: list[dict[str, Any]]) -> dict[str, Any]:
    reasons: list[str] = []
    valid_sources = [s for s in candidate.sources if s.get("url", "").startswith(("http://", "https://")) and s.get("title")]
    if len(valid_sources) < MIN_CREDIBLE_SOURCES:
        reasons.append(f"Insufficient credible sources ({len(valid_sources)} < {MIN_CREDIBLE_SOURCES}).")
    if candidate.has_fabricated_claims:
        reasons.append("Contains fabricated or unverified claims.")
    if float(candidate.scores.get("storytelling", 0.0)) < MIN_STORYTELLING_SCORE:
        reasons.append(f"Weak storytelling potential (< {MIN_STORYTELLING_SCORE}).")
    if float(candidate.scores.get("visual_potential", 0.0)) < MIN_VISUAL_SCORE:
        reasons.append(f"Insufficient visual/animation potential (< {MIN_VISUAL_SCORE}).")
    norm = normalize_title(candidate.title)
    seen_norms = {normalize_title(str(h.get("topic", ""))) for h in existing_history}
    if norm in seen_norms:
        reasons.append("Duplicate of an existing documentary topic.")
    return {"eligible": len(reasons) == 0, "rejection_reasons": reasons, "weighted_score": candidate.weighted_score(), "candidate": asdict(candidate)}


def select_best_topic(candidates: list[TopicCandidate], history_path: Path) -> dict[str, Any]:
    history = load_topic_history(history_path)
    evaluations = [evaluate_candidate(c, history) for c in candidates]
    eligible = [e for e in evaluations if e["eligible"]]
    rejected = [e for e in evaluations if not e["eligible"]]
    if not eligible:
        return {"selected": None, "evaluated_count": len(evaluations), "eligible_count": 0, "rejected": rejected}
    eligible.sort(key=lambda e: e["weighted_score"], reverse=True)
    return {"selected": eligible[0], "runner_up": eligible[1] if len(eligible) > 1 else None, "evaluated_count": len(evaluations), "eligible_count": len(eligible), "rejected": rejected}


def load_topic_history(path: Path) -> list[dict[str, Any]]:
    """The films made so far. A damaged or lost list never counts as "nothing made yet": the same film could then be made again."""
    if not path.exists():
        films = path.with_name("review_queue.json")
        if films.exists() and '"production_id"' in films.read_text(encoding="utf-8"):
            raise RuntimeError(f"{path} is missing although films exist; bring it back from the git history before a new film begins")
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"{path} is damaged; bring it back from the git history before a new film begins") from exc
    if not isinstance(data, list):
        raise RuntimeError(f"{path} is not a list of films")
    return data


def record_topic_history(path: Path, entry: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    history = load_topic_history(path)
    prod_id = entry.get("production_id")
    updated = False
    for idx, existing in enumerate(history):
        if prod_id and existing.get("production_id") == prod_id:
            history[idx] = entry
            updated = True
            break
    if not updated:
        history.append(entry)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
