"""Bubu Studio 2.0 — Free Platform-Specific SEO & Dynamic Posting Scheduler.

No AI: fixed search rules, YouTube's own search suggestions and the real views of earlier posts.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from documentary_v2.standards import YOUTUBE_NAME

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


# Words that may stand beside the subject in a search phrase. Anything else (other creators' names, films, songs) is
# left out: a tag that is not about the video is misleading and YouTube punishes it.
PLAIN = set("a an and the of in on at by to for from with about is was were are did does how what when where who why which urdu hindi documentary documentaries history historical story real true facts fact explained full film video kahani information mystery science animation 3d map timeline summary".split())
STOP = set("the and with from that this their into over company history documentary story".split())


def _words(text: str) -> list[str]: return re.findall(r"[a-z0-9]+", text.lower())


def relevant_phrases(found: list[str], subject: str, keywords: list[str]) -> list[str]:
    """Keep only real searches that are about this very subject, most searched first."""
    own = [w for w in _words(subject) if len(w) > 3 and w not in STOP] or _words(subject); allowed = PLAIN | set(_words(" ".join([subject, *keywords]))); out: list[str] = []
    for p in found:
        p = re.sub(r"\s+", " ", str(p)).strip().lower(); ws = _words(p)
        if 2 <= len(ws) <= 8 and len(p) <= 60 and " ".join(ws) == p.replace("-", " ").replace("'", "") and set(ws) <= allowed and sum(w in ws for w in own) >= min(2, len(own)) and p not in out: out.append(p)
    return out


def search_phrases(subject: str, keywords: list[str], fetch: Callable[[str], list[str]] | None = None) -> list[str]:
    """What people really type into YouTube about this subject: its own search suggestions. Free, no key, no AI."""
    def ask(q: str) -> list[str]:
        url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode({"client": "firefox", "ds": "yt", "hl": "en", "gl": "PK", "q": q})
        with urllib.request.urlopen(url, timeout=15) as r: return [x for x in json.loads(r.read().decode("utf-8", "replace"))[1] if isinstance(x, str)]
    found: list[str] = []
    for q in (subject, f"{subject} documentary", f"{subject} urdu", f"{subject} hindi", *keywords[:2]):
        try: found += (fetch or ask)(q)
        except (OSError, ValueError, IndexError, TypeError) as exc: print(f"[seo] no suggestions for {q!r}: {exc!r}"[:160])
    return relevant_phrases(found, subject, keywords)[:12]


def _tags(items: list[str], limit: int = 460) -> list[str]:
    """YouTube allows 500 characters of tags in all."""
    out: list[str] = []
    for t in items:
        t = t.strip()
        if t and t.lower() not in (x.lower() for x in out) and sum(len(x) + 3 for x in out) + len(t) <= limit: out.append(t)
    return out[:20]


def _fit(limit: int, *choices: str) -> str: return next((c for c in choices if len(c) <= limit), choices[-1][:limit])


def with_channel(text: str) -> str:
    """A YouTube description with the channel's name in it, once, before the list of sources."""
    line = f"Subscribe to {YOUTUBE_NAME} for a new documentary every day."
    if line in text: return text
    return text.replace("\n\nSources\n", f"\n{line}\n\nSources\n", 1) if "\n\nSources\n" in text else f"{text.rstrip()}\n\n{line}"


def build_platform_seo(topic_title: str, category_title: str, hook: str, summary: str, keywords: list[str], sources: list[dict[str, str]], historical_posts: list[dict[str, Any]] | None = None, *, chapters: list[tuple[float, str]] | None = None, mode: str = "main", part: tuple[int, int] = (0, 0), subject: str = "", searches: list[str] | None = None, native: tuple[str, ...] = (), scene: str = "", question: str = "", after: str = "") -> dict[str, Any]:
    """English titles, descriptions, hashtags and tags written separately for each platform. The narration is Urdu, which
    Hindi speakers follow as well; `native` is the opening line in Urdu and Hindi script, for people who search in those letters. `scene` names what one part is about, so that no two parts read the same.
    `question` is a question the film itself asks: answers in the comments carry a post further than anything written about it."""
    hist = historical_posts or []; kw = [k.strip() for k in keywords if k.strip()][:12]; subject = subject or (kw[0] if kw else topic_title); found = searches or []; name = f"{topic_title} | Part {part[0]}/{part[1]}" if mode == "clip" else topic_title
    named = subject.lower() in topic_title.lower() or any(w in _words(topic_title) for w in _words(subject) if len(w) > 3 and w not in STOP)   # the subject must be in the title: that is what people search
    word = lambda k: "#" + "".join(w[:1].upper() + w[1:] for w in re.sub(r"[^A-Za-z0-9 ]", "", k).split())
    tag = lambda n, *extra: " ".join(list(dict.fromkeys(t for t in [*extra, *(word(k) for k in [subject, *kw])] if len(t) <= 31))[:n])
    src = "\n".join(f"- {s['title']}: {s['url']}" for s in sources if s.get("url")); named_at = [(t, n) for t, n in chapters or [] if n]; named_at = [(0.0, "Introduction"), *named_at] if named_at and named_at[0][0] >= 1 else named_at   # YouTube reads chapters only when the list begins at 0:00
    marks = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {n}" for t, n in named_at)
    follow = f"Follow so you do not miss Part {part[0] + 1}{': ' + after if after else ''}." if mode == "clip" and part[0] < part[1] else "Follow for a new documentary every day."; when = lambda p: recommend_dynamic_posting_time(p, hist); note = "Narration: Urdu. Subtitles: English."
    lead = f"{subject}: {scene or topic_title}" if mode == "clip" or not subject.lower() in topic_title.lower() else topic_title; lead += f" | Part {part[0]}/{part[1]}" if mode == "clip" else ""   # TikTok and Instagram search weigh the first words most
    about = f"{subject} documentary in Urdu / Hindi: real facts, sources below."; own = "\n".join(x for x in native if x); ask = f"{question} Tell us in the comments." if question else "Which part surprised you most? Tell us in the comments."
    long_title = _fit(100, *([] if named else [f"{topic_title} | {subject} Urdu Hindi Documentary", f"{topic_title} | {subject} Urdu Documentary"]), f"{topic_title} | Urdu Hindi Documentary", f"{topic_title} | Urdu Documentary", topic_title)
    short_title = _fit(100, *([] if named else [f"{topic_title} | {subject} #Shorts"]), f"{topic_title} #Shorts", f"{topic_title[:91]} #Shorts")
    tags = _tags([subject, f"{subject} documentary", f"{subject} urdu", f"{subject} hindi", *found, *kw, "Urdu documentary", "documentary in Urdu", category_title])
    out = {
        "youtube": {"title": long_title, "description": f"{hook}\n{about}\n\n{summary}\n\n{own + chr(10) * 2 if own else ''}{note}\n\n{'Chapters' + chr(10) + marks + chr(10) * 2 if marks else ''}{ask}\n\nSources\n{src}\n\n{tag(5, word(subject), '#UrduDocumentary', '#Documentary')}", "tags": tags, "schedule": when("youtube")},
        "youtube_shorts": {"title": short_title, "description": f"{hook}\n{about}\n\n{ask}\n\n{own + chr(10) * 2 if own else ''}{note}\n\nSources\n{src}\n\n{tag(4, '#Shorts', word(subject), '#UrduDocumentary')}", "tags": tags, "aspect_ratio": "9:16", "schedule": when("youtube_shorts")},
        "tiktok": {"caption": f"{lead}\n\n{hook}\n{subject} documentary in Urdu / Hindi.\n\n{ask}\n{follow}\n\n{tag(5, word(subject), '#documentary', '#urdu')}"[:2200], "min_spacing_hours": 1.5, "daily_target": 8, "aspect_ratio": "9:16", "schedule": when("tiktok")},
        "instagram": {"caption": f"{lead}\n\n{hook}\n{subject} documentary in Urdu / Hindi.\n\n{ask}\n{follow}\n\n{tag(5, word(subject), '#documentary', '#urdu')}"[:2200], "aspect_ratio": "9:16", "schedule": when("instagram")},   # TikTok and Instagram allow five hashtags
        "facebook": {"title": name[:250], "caption": f"{hook}\n{about}\n\n{summary}\n\n{ask}\n\n{own + chr(10) * 2 if own else ''}{note}\n\nSources\n{src}\n\n{tag(4, word(subject), '#documentary', '#urdu')}", "aspect_ratio": "16:9 / 9:16", "schedule": when("facebook")},
    }
    for k in ("youtube", "youtube_shorts"): out[k]["description"] = with_channel(out[k]["description"])
    return {**out, "subject": subject, "searches": found, "checks": seo_checks(out, subject, mode)}


def comment_question(lines: list[dict[str, Any]]) -> str:
    """The last question the narration asks, if it is short enough to answer in a comment."""
    asked = [q.strip() for x in lines for q in re.findall(r"[^.?!]+\?", x["en"]) if 3 <= len(q.split()) <= 14]; return asked[-1] if asked else ""


def seo_checks(seo: dict[str, Any], subject: str, mode: str) -> list[dict[str, Any]]:
    """The search rules every video is measured against; shown on the dashboard."""
    y = seo["youtube" if mode == "main" else "youtube_shorts"]; first = "\n".join(y["description"].split("\n")[:2]).lower(); near = lambda text: any(w in _words(text) for w in _words(subject) if len(w) > 3 and w not in STOP) or subject.lower() in text.lower(); hashtags = lambda t: re.findall(r"#\w+", t); rows = [
        ("The subject is in the title", near(y["title"])), ("The title fits (100 characters)", 15 <= len(y["title"]) <= 100), ("The subject is in the first two lines", subject.lower() in first),
        ("8 or more search tags, within 500 characters", len(y["tags"]) >= 8 and sum(len(t) + 3 for t in y["tags"]) <= 500), ("3 to 5 hashtags on YouTube", 3 <= len(hashtags(y["description"])) <= 5),
        ("5 or fewer hashtags on TikTok and Instagram", all(3 <= len(hashtags(seo[p]["caption"])) <= 5 for p in ("tiktok", "instagram"))), ("The subject is in the first words on TikTok and Instagram", all(near(seo[p]["caption"].split("\n")[0]) for p in ("tiktok", "instagram"))), ("A question invites comments", all("?" in seo[p]["caption"] for p in ("tiktok", "instagram", "facebook")) and "?" in y["description"]), ("Sources are linked", "https://" in y["description"])]
    if mode == "main": rows.append(("Chapters start at 0:00", "\n0:00 " in y["description"]))
    return [{"name": n, "passed": bool(ok)} for n, ok in rows]


def best_slots(slots: tuple[str, ...], posts: list[dict[str, Any]], offset_hours: int = 5) -> tuple[str, ...]:
    """The day's posting times, the ones with the most real views first. Unmeasured times keep their place until every time has two posts."""
    seen: dict[str, list[int]] = {s: [] for s in slots}
    for p in posts:
        t = datetime.fromisoformat(p["published_at"]).astimezone(timezone(timedelta(hours=offset_hours))).strftime("%H:%M")
        if t in seen: seen[t].append(int(p.get("views") or 0))
    if any(len(v) < 2 for v in seen.values()): return slots
    return tuple(sorted(slots, key=lambda s: -sum(seen[s]) / len(seen[s])))
