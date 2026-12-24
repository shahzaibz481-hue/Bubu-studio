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


def build_platform_seo(topic_title: str, category_title: str, hook_urdu: str, summary: str, keywords: list[str], sources: list[dict[str, str]], historical_posts: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    hist = historical_posts or []
    clean_kw = [k.strip() for k in keywords if k.strip()][:12]
    tags_hash = " ".join(f"#{k.replace(' ', '')}" for k in clean_kw[:6])
    src_lines = "\n".join(f"- {s['title']}: {s['url']}" for s in sources if s.get("url"))
    return {
        "youtube": {"title": f"{topic_title} | {category_title} Documentary (Urdu)", "description": f"{hook_urdu}\n\n{summary}\n\nSources & References:\n{src_lines}\n\n{tags_hash}", "tags": clean_kw, "thumbnail_concept": f"High-contrast focal visual for '{topic_title}' with bold 3-word Urdu hook overlay.", "schedule": recommend_dynamic_posting_time("youtube", hist)},
        "youtube_shorts": {"title": f"{topic_title} — Shocking Fact #Shorts", "caption": f"{hook_urdu}\n\nFull documentary on our channel. #Shorts {tags_hash}", "aspect_ratio": "9:16", "schedule": recommend_dynamic_posting_time("youtube_shorts", hist)},
        "tiktok": {"caption": f"{hook_urdu} — Watch till the end! {tags_hash} #UrduDocumentary #DidYouKnow", "min_spacing_hours": 3, "daily_target": 8, "aspect_ratio": "9:16", "schedule": recommend_dynamic_posting_time("tiktok", hist)},
        "instagram": {"caption": f"{topic_title}\n\n{summary[:240]}...\n\nSave & share this story.\n{tags_hash}", "aspect_ratio": "9:16", "schedule": recommend_dynamic_posting_time("instagram", hist)},
        "facebook": {"caption": f"{topic_title} ({category_title})\n\n{hook_urdu}\n\n{summary}\n\nSources:\n{src_lines}", "aspect_ratio": "16:9", "schedule": recommend_dynamic_posting_time("facebook", hist)},
    }
