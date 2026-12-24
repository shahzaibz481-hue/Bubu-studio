"""Bubu Studio 2.0 — Free Platform-Specific SEO & Dynamic Posting Scheduler."""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

def recommend_dynamic_posting_time(platform: str, posts: list[dict[str, Any]], tz_offset: int = 5) -> dict[str, Any]:
    rel = [p for p in posts if p.get("platform") == platform and p.get("published_at")]
    if len(rel) < 3:
        return {"platform": platform, "is_provisional_test": True, "recommended_local_hour": None, "sample_size": len(rel)}
    buckets: dict[int, list[float]] = defaultdict(list)
    for p in rel:
        try:
            dt = datetime.fromisoformat(str(p["published_at"]).replace("Z", "+00:00"))
        except ValueError:
            continue
        hr = dt.astimezone(timezone(timedelta(hours=tz_offset))).hour
        buckets[hr].append(float(p.get("views", 0)) * 0.4 + float(p.get("retention_rate", 0)) * 35 + float(p.get("engagement_rate", 0)) * 25)
    best = max(buckets, key=lambda h: sum(buckets[h]) / len(buckets[h])) if buckets else None
    return {"platform": platform, "is_provisional_test": best is None, "recommended_local_hour": best, "sample_size": len(rel)}

def build_platform_seo(topic_title: str, category_title: str, hook_urdu: str, summary: str, keywords: list[str], sources: list[dict[str, str]]) -> dict[str, Any]:
    tags = " ".join(f"#{k.replace(' ', '')}" for k in keywords[:6])
    src_txt = "\n".join(f"- {s['title']}: {s['url']}" for s in sources if s.get("url"))
    return {
        "youtube": {"title": f"{topic_title} | {category_title} (Urdu)", "description": f"{hook_urdu}\n\n{summary}\n\nSources:\n{src_txt}\n\n{tags}", "tags": keywords[:12]},
        "youtube_shorts": {"title": f"{topic_title} #Shorts", "caption": f"{hook_urdu} #Shorts {tags}"},
        "tiktok": {"caption": f"{hook_urdu} {tags} #UrduDocumentary", "daily_target": 8, "min_spacing_hours": 3},
        "instagram": {"caption": f"{topic_title}\n{summary[:220]}...\n{tags}"},
        "facebook": {"caption": f"{topic_title} ({category_title})\n\n{hook_urdu}\n\n{summary}\n\n{src_txt}"},
    }
