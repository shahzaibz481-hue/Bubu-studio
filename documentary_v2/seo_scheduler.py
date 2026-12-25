"""Bubu Studio 2.0 — Free Platform-Specific SEO & Dynamic Posting Scheduler."""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

WEEKLY_QUOTAS: dict[str, dict[str, Any]] = {
    "youtube_long": {"per_week": 7, "aspect": "16:9", "resolution": "1920x1080"},
    "youtube_shorts": {"per_week": 14, "aspect": "9:16", "resolution": "1080x1920"},
    "tiktok": {"per_day": 8, "per_week": 56, "min_spacing_hours": 1.5, "aspect": "9:16"},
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


def build_platform_seo(topic_title: str, category_title: str, hook: str, summary: str, keywords: list[str], sources: list[dict[str, str]], historical_posts: list[dict[str, Any]] | None = None, *, chapters: list[tuple[float, str]] | None = None, mode: str = "main", part: tuple[int, int] = (0, 0)) -> dict[str, Any]:
    """English titles, descriptions and hashtags written separately for each platform. The narration is Urdu."""
    hist = historical_posts or []; kw = [k.strip() for k in keywords if k.strip()][:12]; name = f"{topic_title} | Part {part[0]}/{part[1]}" if mode == "clip" else topic_title
    word = lambda k: "#" + "".join(w[:1].upper() + w[1:] for w in re.sub(r"[^A-Za-z0-9 ]", "", k).split())
    tag = lambda n, *extra: " ".join(list(dict.fromkeys([*extra, *(word(k) for k in kw)]))[:n])
    src = "\n".join(f"- {s['title']}: {s['url']}" for s in sources if s.get("url")); marks = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {n}" for t, n in chapters or [] if n)
    follow = f"Part {part[0] + 1} is on this page." if mode == "clip" and part[0] < part[1] else "Follow for a new documentary every day."; when = lambda p: recommend_dynamic_posting_time(p, hist)
    long_title = f"{topic_title} | Urdu Documentary"; long_title = long_title if len(long_title) <= 100 else topic_title[:100]; note = "Narration: Urdu. Subtitles: English."
    return {
        "youtube": {"title": long_title, "description": f"{hook}\n\n{summary}\n\n{note}\n\n{'Chapters' + chr(10) + marks + chr(10) * 2 if marks else ''}Sources\n{src}\n\n{tag(5, '#UrduDocumentary', '#Documentary')}", "tags": list(dict.fromkeys(kw + ["Urdu documentary", "documentary in Urdu", category_title]))[:15], "schedule": when("youtube")},
        "youtube_shorts": {"title": f"{topic_title[:91]} #Shorts", "description": f"{hook}\n\n{note}\n\nSources\n{src}\n\n{tag(4, '#Shorts', '#UrduDocumentary')}", "tags": kw, "aspect_ratio": "9:16", "schedule": when("youtube_shorts")},
        "tiktok": {"caption": f"{name}\n\n{hook}\n\n{follow}\n\n{tag(8, '#documentary', '#urdu', '#LearnOnTikTok')}"[:2200], "min_spacing_hours": 1.5, "daily_target": 8, "aspect_ratio": "9:16", "schedule": when("tiktok")},
        "instagram": {"caption": f"{name}\n\n{hook}\n\n{follow}\n\n{tag(5, '#documentary', '#urdu')}"[:2200], "aspect_ratio": "9:16", "schedule": when("instagram")},   # Instagram allows five hashtags
        "facebook": {"title": name[:250], "caption": f"{hook}\n\n{summary}\n\n{note}\n\nSources\n{src}\n\n{tag(4, '#documentary', '#urdu')}", "aspect_ratio": "16:9 / 9:16", "schedule": when("facebook")},
    }
