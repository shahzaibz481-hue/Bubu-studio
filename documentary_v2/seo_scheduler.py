"""Bubu Studio 2.0 — Free Platform-Specific SEO & Dynamic Posting Scheduler.

No AI: fixed search rules, YouTube's own search suggestions and the real views of earlier posts.
"""

from __future__ import annotations

import json
import re
import statistics
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from documentary_v2 import seo_learning
from documentary_v2.standards import YOUTUBE_NAME

WEEKLY_QUOTAS: dict[str, dict[str, Any]] = {
    "youtube_long": {"per_week": 7, "aspect": "16:9", "resolution": "1920x1080"},
    "youtube_shorts": {"per_week": 14, "aspect": "9:16", "resolution": "1080x1920"},
    "tiktok": {"per_day": 2, "per_week": 14, "min_spacing_hours": 6.0, "aspect": "9:16"},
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
    if f"Subscribe to {YOUTUBE_NAME} for" in text: return text
    return text.replace("\n\nSources\n", f"\n{line}\n\nSources\n", 1) if "\n\nSources\n" in text else f"{text.rstrip()}\n\n{line}"


def hindi_hook(said: str, name: str, room: int) -> str:
    """A Short's title: as many whole sentences of its Hindi opening line as fit, then the English name. Empty when not even the first sentence fits."""
    ends = [m.end() for m in re.finditer(r"[।?!](?=\s|$)", said)] or ([len(said)] if said else []); fit = [t for e in ends if len(t := f"{said[:e].rstrip(' ।')} | {name}") <= room]; return fit[-1] if fit else ""

EASY = ("Aap ke khayal mein is qisse ka asli zimmedar kaun tha?", "Agar aap is waqt wahan hote, to kya faisla karte?", "Is kahani par aap ko yaqeen hota hai ya koi cheez chhupai gayi hai?", "Part 2 mein kaun sa angle sab se pehle dekhein?")          # for films and parts whose narration asks the viewer nothing


def _hashtags(limit: int, *items: str) -> str:
    """Build a short, relevant hashtag set with case-insensitive duplicate removal."""
    out: list[str] = []; seen: set[str] = set()
    for item in items:
        value = str(item or "").strip()
        key = value.casefold()
        if value.startswith("#") and 2 < len(value) <= 31 and key not in seen:
            out.append(value); seen.add(key)
        if len(out) >= max(0, limit): break
    return " ".join(out)


def build_platform_seo(topic_title: str, category_title: str, hook: str, summary: str, keywords: list[str], sources: list[dict[str, str]], historical_posts: list[dict[str, Any]] | None = None, *, chapters: list[tuple[float, str]] | None = None, mode: str = "main", part: tuple[int, int] = (0, 0), subject: str = "", searches: list[str] | None = None, native: tuple[str, ...] = (), title_hi: str = "", scene: str = "", question: str = "", after: str = "", opening: str = "", style: str = "search", limits: dict[str, dict[str, int]] | None = None, roman: str = "", asked: str = "", tiktok: str = "roman") -> dict[str, Any]:
    """English titles, descriptions, hashtags and tags written separately for each platform. The narration is Urdu, which
    Hindi speakers follow as well; `native` is the opening line in Urdu and Hindi script, for people who search in those letters. `scene` names what one part is about, so that no two parts read the same.
    `roman` is that line in everyday Urdu written with English letters: it opens the posts in the feeds, because the viewer decides there by the first words.
    `question` is a question the film itself asks: answers in the comments carry a post further than anything written about it. `asked` is the same question in everyday Urdu with English letters, for the feeds."""
    hist = historical_posts or []; kw = [k.strip() for k in keywords if k.strip()][:12]; subject = subject or (kw[0] if kw else topic_title); found = searches or []; name = f"{topic_title} | Part {part[0]}/{part[1]}" if mode == "clip" else topic_title
    named = subject.lower() in topic_title.lower() or any(w in _words(topic_title) for w in _words(subject) if len(w) > 3 and w not in STOP)   # the subject must be in the title: that is what people search
    word = lambda k: "#" + "".join(w[:1].upper() + w[1:] for w in re.sub(r"[^A-Za-z0-9 ]", "", k).split())
    tag = lambda n, *extra: _hashtags(n, *extra, *(word(k) for k in [subject, *kw]))          # a keyword in Urdu letters leaves only the sign
    src = "\n".join(f"- {s['title']}: {s['url']}" for s in sources if s.get("url")); named_at = [(t, n) for t, n in chapters or [] if n]; named_at = [(0.0, "Introduction"), *named_at] if named_at and named_at[0][0] >= 1 else named_at   # YouTube reads chapters only when the list begins at 0:00
    marks = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {n}" for t, n in named_at)
    follow = f"Follow so you do not miss Part {part[0] + 1}{': ' + after if after else ''}." if mode == "clip" and part[0] < part[1] else "Follow for a new documentary every day."; when = lambda p: recommend_dynamic_posting_time(p, hist); note = "Narration: Urdu. Subtitles: English."
    lead = f"{subject}: {scene or topic_title}" if mode == "clip" or not subject.lower() in topic_title.lower() else topic_title; lead += f" | Part {part[0]}/{part[1]}" if mode == "clip" else ""   # TikTok and Instagram search weigh the first words most
    about = f"{subject} documentary in Urdu / Hindi: real facts, sources below."; own = "\n".join(x for x in native if x); ask = f"{question} Tell us in the comments." if question else "Which part surprised you most? Tell us in the comments."
    easy = f"{asked or EASY[(part[0] or len(topic_title)) % len(EASY)]} Comment mein batao."          # an open question: Facebook shows posts less that ask for a set word
    lim = limits or seo_learning.rules(); yl, tt, ig, fb = lim["youtube"], lim["tiktok"], lim["instagram"], lim["facebook"]; top = yl["title"]; opens = opening if opening and (any(w in _words(opening) for w in _words(subject) if len(w) > 3 and w not in STOP)) else ""
    about_it = topic_title if named else f"{topic_title} | {subject}"      # the subject is always in the title
    # Of 226 videos of channels like ours, those that said "true story" were hits 70 times in 100, the others 45 (Shorts 69 and 36; December 2026). Only films about something that happened to people say it.
    true_tag = " | True Story" if re.search(r"Real Stor|Myster|Business|Histor", category_title) else ""
    long_titles = {
        "search": _fit(top, *([] if named else [f"{topic_title} | {subject}{true_tag} Urdu Documentary", f"{topic_title} | {subject}{true_tag}", f"{topic_title} | {subject}"]), f"{topic_title}{true_tag} | Urdu Documentary", f"{topic_title}{true_tag}", topic_title),
        "plain": _fit(top, f"{about_it}{true_tag}" if true_tag else about_it, about_it, topic_title),
        "question": _fit(top, *([f"{opening} | {subject}{true_tag}", f"{opening} | {subject}"] if opening else []), *([f"{opens}{true_tag}", opens] if opens else []), f"{topic_title}{true_tag}", topic_title),
        "roman": _fit(top, *([f"{roman} | {subject}{true_tag}", f"{roman} | {subject}"] if roman else []), *([f"{opening} | {subject}{true_tag}", f"{opening} | {subject}"] if opening else []), f"{about_it}{true_tag}" if true_tag else about_it, topic_title),
    }
    short_titles = {
        "search": _fit(top, *([] if named else [f"{topic_title} | {subject}{true_tag}", f"{topic_title} | {subject}"]), f"{topic_title}{true_tag}", topic_title),
        "plain": _fit(top, f"{about_it}{true_tag}" if true_tag else about_it, about_it, topic_title),
        "question": _fit(top, *([f"{opening} | {subject}{true_tag}", f"{opening} | {subject}"] if opening else []), *([f"{opens}{true_tag}", opens] if opens else []), f"{topic_title}{true_tag}", topic_title),
        "roman": _fit(top, *([f"{roman} | {subject}{true_tag}", f"{roman} | {subject}"] if roman else []), *([f"{opening} | {subject}{true_tag}", f"{opening} | {subject}"] if opening else []), f"{about_it}{true_tag}" if true_tag else about_it, topic_title),
    }
    pool = short_titles if mode == "short" else long_titles
    if style == "search" and (roman or opening): style = "roman"
    style = style if style in pool and (opening or style != "question") and (roman or opening or style != "roman") else ("roman" if (roman or opening) else "search")
    long_title, short_title = long_titles.get(style, long_titles["search"]), short_titles.get(style, short_titles["search"])
    tags = _tags([subject, f"{subject} documentary", f"{subject} urdu", f"{subject} hindi", *found, *kw, "Urdu documentary", "documentary in Urdu", category_title], yl["tags"])
    body = lambda room, *blocks: _blocks(room, [b for b in blocks if b]); social = lambda x, *letters: body(x["caption"], f"{roman} | {lead}" if roman else lead, f"{hook}\n{subject} documentary in Urdu / Hindi.", *letters, f"{easy if roman else ask}\n{follow}", tag(x["hashtags"], word(subject), "#documentary", "#urdu", "#hindi"))
    # TikTok had marked all 18 posts as English, although the voice is Urdu, and it recommends by language: its captions became everyday Urdu in English letters. Of the first seven none
    # passed 10 views and TikTok filed four of them under games and cartoons; so most posts of a film open in English again and the views decide (`seo_learning.tiktok_opening`).
    more = f"Part {part[0] + 1} bhi dekho, follow karo." if mode == "clip" and part[0] < part[1] else "Roz ek nayi kahani ke liye follow karo."
    # TikTok refused both posts that carried the line in Urdu and Hindi letters (26 Dec 2026) and took the ones without it.
    out = {
        "youtube": {"title": long_title, "titles": long_titles, "description": body(yl["description"] - 80, f"{hook}\n{about}", (summary, 2), (own, 1), note, "Chapters\n" + marks if marks else "", f"{ask}", f"Sources\n{src}", tag(yl["hashtags"], word(subject), "#UrduDocumentary", "#Documentary")), "tags": tags, "schedule": when("youtube")},
        "youtube_shorts": {"title": short_title, "titles": short_titles, "description": body(yl["description"] - 80, f"{hook}\n{about}", ask, (own, 1), note, f"Sources\n{src}", tag(min(4, yl["hashtags"]), "#Shorts", word(subject), "#UrduDocumentary")), "tags": tags, "aspect_ratio": "9:16", "schedule": when("youtube_shorts")},
        "tiktok": {"caption": body(tt["caption"], f"{roman} | {lead}", "Poori kahani Urdu / Hindi mein, sirf asli facts.", f"{easy}\n{more}", tag(tt["hashtags"], "#documentary", "#truestory", "#urdu", "#history", word(subject))) if roman and tiktok != "english" else body(tt["caption"], lead, f"{hook}\n{subject} documentary in Urdu / Hindi.", f"{ask}\n{follow}", tag(tt["hashtags"], "#documentary", "#truestory", "#urdu", "#history", word(subject))), "min_spacing_hours": 6.0, "daily_target": 2, "aspect_ratio": "9:16", "schedule": when("tiktok")},
        "instagram": {"caption": social(ig, (own, 1)), "aspect_ratio": "9:16", "schedule": when("instagram")},
        "facebook": {"title": name[:fb["title"]], "caption": body(fb["caption"], roman, f"{hook}\n{about}", (summary, 2), easy if roman else ask, (own, 1), note, f"Sources\n{src}", tag(fb["hashtags"], word(subject), "#UrduDocumentary")), "aspect_ratio": "16:9 / 9:16", "schedule": when("facebook")},
    }
    for k in ("youtube", "youtube_shorts"): out[k]["description"] = with_channel(out[k]["description"])
    return {**out, "style": style, "subject": subject, "searches": found, "checks": seo_checks(out, subject, mode, lim)}


def _blocks(room: int, blocks: list[Any]) -> str:
    """Join the blocks of a text. When a platform allows less room, the optional ones (block, order) go first, whole; nothing is cut in the middle while that helps."""
    kept = [b if isinstance(b, tuple) else (b, 0) for b in blocks if (b[0] if isinstance(b, tuple) else b)]
    while len("\n\n".join(b for b, _ in kept)) > room and any(k for _, k in kept): kept.remove(min((b for b in kept if b[1]), key=lambda b: b[1]))
    return "\n\n".join(b for b, _ in kept)[:room]


def opening_question(lines: list[dict[str, Any]]) -> str:
    """A question from the first lines that can stand alone as a title: it names what it asks about."""
    vague = {"this", "that", "it", "they", "he", "she", "its", "his", "her", "their", "these", "those", "there", "here", "so", "but", "and", "then"}
    for x in lines[:5]:
        for q in re.findall(r"[^.?!:]+\?", x["en"]):
            q = q.strip(); ws = _words(q)
            if 4 <= len(ws) <= 11 and not vague & set(ws): return q
    return ""


def comment_question(lines: list[dict[str, Any]]) -> str:
    """The last question the narration puts to the viewer. A question about people in the story ("Was nobody afraid?") is not one that a viewer can answer, and a scrap ("Them, or us?") says nothing outside the film."""
    asked = [q.strip() for x in lines for q in re.findall(r"[^.?!:]+\?", x["en"]) if 5 <= len(q.split()) <= 14 and {"you", "your", "we", "our", "us"} & set(_words(q))]; return asked[-1][:1].upper() + asked[-1][1:] if asked else ""


def comment_question_roman(lines: list[dict[str, Any]]) -> str:
    """`comment_question` as people write it on their phones, from the line that the narrator says."""
    from documentary_v2 import roman
    asked = comment_question(lines).lower()
    for x in reversed(lines) if asked else ():
        if asked in x["en"].lower() and (said := re.findall(r"[^।?!]+\?", x.get("hi", ""))): return roman.line(said[-1].strip(), x.get("ur", ""), x["en"])
    return ""


STRIKING = re.compile(r"\b(\w+est|most|huge|giant|never|nobody|no one|nowhere|died|dead|killed|vanish\w*|disappear\w*|explo\w+|blood|collapsed|washed away|alone|secret|lost|hidden|only|entire|whole|suddenly|thousands?|millions?|billions?|kilomet\w+|met(?:er|re)s)\b", re.I)
LEANING = re.compile(r"^(and|but|so|then|it|its|this|that|they|he|she|the next|about|near|from|no|nowhere|yes|these|those|there was no)\b", re.I)


def striking_line(lines: list[dict[str, Any]], mode: str = "clip") -> dict[str, Any]:
    """The line that makes somebody stop at the post: a number, an extreme or a loss, and understandable alone.
    A film and a Short are written to open on their hook, so there the first line stays unless it is weak (a date). A part cut from the film begins anywhere."""
    from documentary_v2.everyday import weak_hook
    if mode != "clip" and not weak_hook({"ur": "", **lines[0]}): return lines[0]
    def score(at: int, x: dict[str, Any]) -> float:
        en = x["en"]; n = len(en.split()); hits = len({w.lower() for w in STRIKING.findall(en)}) + bool(re.search(r"\b(?!1\d{3}\b|20\d{2}\b)\d[\d,.]*\b", en))
        return min(hits, 3) - 2 * bool(LEANING.match(en)) - 1.5 * (n < 6) - (n > 22) - en.strip().endswith("?") - at * .1
    fit = [(score(i, x), -i, x) for i, x in enumerate(lines[:-1] or lines) if x.get("ur") and not weak_hook(x)]; best = max(fit, key=lambda t: t[:2], default=(0, 0, lines[0])); return best[2] if best[0] > 0 or weak_hook({"ur": "", **lines[0]}) else lines[0]


def seo_checks(seo: dict[str, Any], subject: str, mode: str, limits: dict[str, dict[str, int]] | None = None) -> list[dict[str, Any]]:
    """The search rules every video is measured against; shown on the dashboard."""
    lim = limits or seo_learning.rules(); top = lim["youtube"]["title"]; y = seo["youtube" if mode == "main" else "youtube_shorts"]; first = "\n".join(y["description"].split("\n")[:2]).lower(); near = lambda text: any(w in _words(text) for w in _words(subject) if len(w) > 3 and w not in STOP) or subject.lower() in text.lower(); hashtags = lambda t: re.findall(r"#\w+", t); rows = [
        ("The subject is in the title", near(y["title"])), (f"The title fits ({top} characters)", 15 <= len(y["title"]) <= top), ("The subject is in the first two lines", subject.lower() in first),
        ("8 or more search tags, within 500 characters", len(y["tags"]) >= 8 and sum(len(t) + 3 for t in y["tags"]) <= 500), ("3 to 5 hashtags on YouTube", 3 <= len(hashtags(y["description"])) <= lim["youtube"]["hashtags"]),
        ("No more hashtags than TikTok and Instagram allow", all(1 <= len(hashtags(seo[p]["caption"])) <= lim[p]["hashtags"] for p in ("tiktok", "instagram"))), ("No duplicate hashtags", all(len([h.casefold() for h in hashtags(t)]) == len(set(h.casefold() for h in hashtags(t))) for t in [y["description"], seo["tiktok"]["caption"], seo["instagram"]["caption"], seo["facebook"]["caption"]])), ("The subject is in the first words on TikTok and Instagram", all(near(seo[p]["caption"].split("\n")[0]) for p in ("tiktok", "instagram"))), ("A question invites comments", all("?" in seo[p]["caption"] for p in ("tiktok", "instagram", "facebook")) and "?" in y["description"]), ("Sources are linked", "https://" in y["description"])]
    if mode == "main": rows.append(("Chapters start at 0:00", "\n0:00 " in y["description"]))
    return [{"name": n, "passed": bool(ok)} for n, ok in rows]


def windows(slots: tuple[str, ...], posts: list[dict[str, Any]], turn: int, offset_hours: int = 5) -> tuple[tuple[str, ...], str]:
    """The day's posting times in the order they should be used. Until every time has three posts that are two days old, the times take turns ("test");
    after that the ones with the most views lead ("measured"), and one day in four goes on testing."""
    seen: dict[str, list[int]] = {s: [] for s in slots}
    for p in posts:
        clock = t = datetime.fromisoformat(p["published_at"]).astimezone(timezone(timedelta(hours=offset_hours)))
        t = min(slots, key=lambda s: abs(int(s[:2]) * 60 + int(s[3:]) - t.hour * 60 - t.minute)); far = abs(int(t[:2]) * 60 + int(t[3:]) - clock.hour * 60 - clock.minute)      # the minute changes every day; the views count for the nearest time
        if far <= 35 and p.get("early_views") is not None: seen[t].append(int(p["early_views"]))
    k = turn % len(slots)
    if any(len(v) < 3 for v in seen.values()) or turn // len(slots) % 4 == 3: return slots[k:] + slots[:k], "test"
    return tuple(sorted(slots, key=lambda s: -statistics.median(seen[s]))), "measured"
