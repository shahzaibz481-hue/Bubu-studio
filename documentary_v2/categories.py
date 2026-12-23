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

WEEKLY_CATEGORIES: dict[int, CategorySlot] = {
    0: CategorySlot(0, "Monday", "history-civilizations", "History & Civilizations"),
    1: CategorySlot(1, "Tuesday", "mystery-unsolved", "Mystery & Unsolved"),
    2: CategorySlot(2, "Wednesday", "science-universe", "Science & Universe"),
    3: CategorySlot(3, "Thursday", "real-stories-events", "Real Stories & Events"),
    4: CategorySlot(4, "Friday", "business-billionaires", "Business & Billionaires"),
    5: CategorySlot(5, "Saturday", "hidden-world-geography", "Hidden World & Geography"),
    6: CategorySlot(6, "Sunday", "weekly-champion", "Weekly Champion"),
}

CHAMPION_WEIGHTS = {"average_views": 0.35, "watch_time": 0.30, "completion_rate": 0.20, "engagement": 0.15}

def get_category_for_date(dt: datetime | None = None) -> CategorySlot:
    target = dt or datetime.now(timezone.utc)
    return WEEKLY_CATEGORIES[target.weekday()]

def select_sunday_champion_category(records: list[dict[str, Any]], ref: datetime | None = None) -> dict[str, Any]:
    now = ref or datetime.now(timezone.utc)
    start = now - timedelta(days=28)
    valid = {WEEKLY_CATEGORIES[d].slug for d in range(6)}
    buckets: dict[str, list[dict[str, Any]]] = {s: [] for s in valid}
    for r in records:
        slug, pub = r.get("category_slug"), r.get("published_at")
        if slug not in valid or not pub:
            continue
        try:
            pdt = datetime.fromisoformat(str(pub).replace("Z", "+00:00"))
        except ValueError:
            continue
        if pdt.tzinfo is None:
            pdt = pdt.replace(tzinfo=timezone.utc)
        if start <= pdt <= now:
            buckets[slug].append(r)
    populated = {k: v for k, v in buckets.items() if v}
    if not populated:
        return {"selected_slug": "history-civilizations", "selected_title": "History & Civilizations", "is_provisional": True, "scores": {}}
    avgs = {s: {
        "average_views": sum(float(i.get("views", 0)) for i in items) / len(items),
        "watch_time": sum(float(i.get("watch_time_minutes", 0)) for i in items) / len(items),
        "completion_rate": sum(float(i.get("completion_rate", 0)) for i in items) / len(items),
        "engagement": sum(float(i.get("engagement_rate", 0)) for i in items) / len(items),
    } for s, items in populated.items()}
    maxima = {k: max((v[k] for v in avgs.values()), default=0.0) or 1.0 for k in CHAMPION_WEIGHTS}
    scores = {s: round(sum((m[k] / maxima[k]) * w for k, w in CHAMPION_WEIGHTS.items()) * 100, 2) for s, m in avgs.items()}
    win = max(scores, key=lambda s: scores[s])
    slot = next(c for c in WEEKLY_CATEGORIES.values() if c.slug == win)
    return {"selected_slug": win, "selected_title": slot.title, "is_provisional": False, "scores": scores}
