"""Bubu Studio 2.0 — Free Platform-Specific SEO & Dynamic Posting Scheduler."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

WEEKLY_QUOTAS: dict[str, dict[str, Any]] = {
    "youtube_long": {"per_week": 3, "aspect": "16:9", "resolution": "1920x1080"},
    "youtube_shorts": {"per_week": 14, "aspect": "9:16", "resolution": "1080x1920"},
    "tiktok": {"per_day": 8, "per_week": 56, "min_spacing_hours": 3, "aspect": "9:16"},
    "instagram": {"preserve_existing_quota": True, "aspect": "9:16"},
    "facebook": {"preserve_existing_quota": True, "aspect": "16:9 / 9:16"},
}


def recommend_dynamic_posting_time(platform: str, historical_posts: list[dict[str, Any]], timezone_offset_hours: int = 5) -> dict[str, Any]:
    relevant = [p for p in historical_posts if p.get("platform") == platform and p.get("published_at")]
    if len(relevant) < 3:
        return {"platform": platform, "is_provisional_test": True, "recommended_local_hour": None, "note": "Insufficient verified analytics (<3 posts). Using rotating test schedule.", "sample_size": len(relevant)}
    hour_scores: dict[int, list[float]] = defaultdict(list)
    for post in relevant:
        try:
            dt = datetime.fromisoformat(str(post["published_at"]).replace("Z", "+00:00"))
        except ValueError:
            continue
        local_dt = dt.astimezone(timezone(timedelta(hours=timezone_offset_hours)))
        score = float(post.get("views", 0)) * 0.4 + float(post.get("retention_rate", 0)) * 100 * 0.35 + float(post.get("engagement_rate", 0)) * 100 * 0.25
        hour_scores[local_dt.hour].append(score)
    if not hour_scores:
        return {"platform": platform, "is_provisional_test": True, "recommended_local_hour": None, "note": "No valid timestamps found in historical posts.", "sample_size": 0}
    avg_by_hour = {h: sum(vals) / len(vals) for h, vals in hour_scores.items()}
    best_hour = max(avg_by_hour, key=lambda h: avg_by_hour[h])
    return {"platform": platform, "is_provisional_test": False, "recommended_local_hour": best_hour, "recommended_window": f"{best_hour:02d}:00–{(best_hour + 1) % 24:02d}:00 (UTC+{timezone_offset_hours})", "sample_size": len(relevant), "note": "Derived from verified historical views, retention, and engagement."}


def build_platform_seo(topic_title: str, category_title: str, hook_urdu: str, summary: str, keywords: list[str], sources: list[dict[str, str]], historical_posts: list[dict[str, Any]] | None = None, *, title_ur: str = "", chapters: list[tuple[float, str]] | None = None) -> dict[str, Any]:
    """Titles, descriptions, hashtags and captions written separately for each platform."""
    hist, ur = historical_posts or [], title_ur or topic_title
    kw = [k.strip() for k in keywords if k.strip()][:12]
    tag = lambda n, *extra: " ".join(dict.fromkeys([f"#{k.replace(' ', '').replace('*', '')}" for k in kw[:n]] + list(extra)))
    src = "\n".join(f"- {s['title']}: {s['url']}" for s in sources if s.get("url"))
    marks = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {name}" for t, name in chapters or [])
    when = lambda p: recommend_dynamic_posting_time(p, hist)
    return {
        "youtube": {"title": f"{ur} | {topic_title}"[:100], "description": f"{hook_urdu}\n\n{summary}\n\n{marks + chr(10) * 2 if marks else ''}ماخذ / Sources:\n{src}\n\n{tag(5, '#UrduDocumentary')}", "tags": kw + ["Urdu Documentary", category_title], "schedule": when("youtube")},
        "youtube_shorts": {"title": f"{ur} #Shorts"[:100], "description": f"{hook_urdu}\n\n{topic_title}\n\n{tag(4, '#Shorts', '#Urdu')}", "tags": kw, "aspect_ratio": "9:16", "schedule": when("youtube_shorts")},
        "tiktok": {"caption": f"{hook_urdu} {tag(4, '#urdu', '#documentary', '#learnontiktok')}"[:2200], "min_spacing_hours": 3, "daily_target": 8, "aspect_ratio": "9:16", "schedule": when("tiktok")},
        "instagram": {"caption": f"{ur}\n\n{hook_urdu}\n\n{topic_title}\n\n{tag(8, '#urdu', '#reels', '#documentary')}"[:2200], "aspect_ratio": "9:16", "schedule": when("instagram")},
        "facebook": {"title": ur[:250], "caption": f"{hook_urdu}\n\n{summary}\n\nماخذ / Sources:\n{src}\n\n{tag(3)}", "aspect_ratio": "16:9 / 9:16", "schedule": when("facebook")},
    }
