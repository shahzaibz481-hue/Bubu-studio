"""Bubu Studio 2.0 — Weekly Master Categories & Sunday Champion Scorer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any


@dataclass(frozen=True)
class CategorySlot:
    weekday: int
    day_name: str
    slug: str
    title: str
    themes: tuple[str, ...]


WEEKLY_CATEGORIES: dict[int, CategorySlot] = {
    0: CategorySlot(0, "Monday", "history-civilizations", "History & Civilizations", ("Ancient civilizations", "Historical empires", "Historical personalities", "Wars and discoveries", "Historical inventions", "Important historical events")),
    1: CategorySlot(1, "Tuesday", "mystery-unsolved", "Mystery & Unsolved", ("Unsolved mysteries", "Lost treasures", "Strange discoveries", "Historical mysteries", "Unanswered questions", "Mysterious locations")),
    2: CategorySlot(2, "Wednesday", "science-universe", "Science & Universe", ("Space", "Black holes", "Planets", "Human body", "Scientific discoveries", "Future technology")),
    3: CategorySlot(3, "Thursday", "real-stories-events", "Real Stories & Events", ("Real incidents", "Survival stories", "Disasters", "Investigations", "Extraordinary human stories", "Documented real-life events")),
    4: CategorySlot(4, "Friday", "business-billionaires", "Business & Billionaires", ("Billionaire journeys", "Business empires", "Company histories", "Corporate rivalries", "Financial crises", "Major business decisions")),
    5: CategorySlot(5, "Saturday", "hidden-world-geography", "Hidden World & Geography", ("Hidden places", "Unusual countries", "Remote locations", "Geographical wonders", "Secret infrastructure", "Unexplored environments")),
    6: CategorySlot(6, "Sunday", "weekly-champion", "Weekly Champion", ("Fresh topic from the best-performing master category over the last 28 days",)),
}

CHAMPION_WEIGHTS: dict[str, float] = {"average_views": 0.35, "watch_time": 0.30, "completion_rate": 0.20, "engagement": 0.15}


def get_category_for_date(dt: datetime | None = None) -> CategorySlot:
    target = dt or datetime.now(timezone.utc)
    return WEEKLY_CATEGORIES[target.weekday()]


def select_sunday_champion_category(performance_records: list[dict[str, Any]], reference_date: datetime | None = None) -> dict[str, Any]:
    ref = reference_date or datetime.now(timezone.utc)
    window_start = ref - timedelta(days=28)
    valid_slugs = {WEEKLY_CATEGORIES[d].slug for d in range(6)}
    buckets: dict[str, list[dict[str, Any]]] = {slug: [] for slug in valid_slugs}
    for rec in performance_records:
        slug, pub_raw = rec.get("category_slug"), rec.get("published_at")
        if slug not in valid_slugs or not pub_raw:
            continue
        try:
            pub_dt = datetime.fromisoformat(str(pub_raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if pub_dt.tzinfo is None:
            pub_dt = pub_dt.replace(tzinfo=timezone.utc)
        if window_start <= pub_dt <= ref:
            buckets[slug].append(rec)
    populated = {slug: items for slug, items in buckets.items() if items}
    if not populated:
        return {"selected_slug": WEEKLY_CATEGORIES[0].slug, "selected_title": WEEKLY_CATEGORIES[0].title, "is_provisional": True, "reason": "No verified 28-day analytics records found; using provisional Monday fallback.", "window_days": 28, "window_start": window_start.isoformat(), "window_end": ref.isoformat(), "scores": {}}
    raw_avgs = {slug: {"average_views": sum(float(i.get("views", 0)) for i in items) / len(items), "watch_time": sum(float(i.get("watch_time_minutes", 0)) for i in items) / len(items), "completion_rate": sum(float(i.get("completion_rate", 0)) for i in items) / len(items), "engagement": sum(float(i.get("engagement_rate", 0)) for i in items) / len(items)} for slug, items in populated.items()}
    maxima = {k: max((v[k] for v in raw_avgs.values()), default=0.0) or 1.0 for k in CHAMPION_WEIGHTS}
    scores = {slug: round(sum((metrics[k] / maxima[k]) * w for k, w in CHAMPION_WEIGHTS.items()) * 100, 2) for slug, metrics in raw_avgs.items()}
    winner_slug = max(scores, key=lambda s: scores[s])
    winner_slot = next(c for c in WEEKLY_CATEGORIES.values() if c.slug == winner_slug)
    return {"selected_slug": winner_slug, "selected_title": winner_slot.title, "is_provisional": False, "reason": f"Highest 28-day weighted score ({scores[winner_slug]}/100) from verified analytics.", "window_days": 28, "window_start": window_start.isoformat(), "window_end": ref.isoformat(), "scores": scores, "weights": CHAMPION_WEIGHTS}
