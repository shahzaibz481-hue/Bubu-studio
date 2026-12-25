"""Bubu Studio 2.0 — Zero-Budget Unlimited Topic Discovery & Script Builder."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from documentary_v2.topic_engine import TopicCandidate, normalize_title

USER_AGENT = "BubuStudioV2/2.1 (https://github.com/shahzaibz481-hue/Bubu-studio; educational documentary bot)"

CATEGORY_SEARCH_QUERIES: dict[str, list[str]] = {
    "history-civilizations": [
        "ancient civilization engineering", "historical empire golden age", "ancient wonder architecture",
        "archaeological discovery civilization", "medieval trade route history", "ancient scientific invention",
        "Indus Valley Civilization", "Silk Road history", "Ottoman Empire architecture", "Roman aqueduct engineering",
    ],
    "mystery-unsolved": [
        "unsolved historical mystery", "ancient lost city", "mysterious archaeological artifact",
        "unsolved disappearance expedition", "cryptic ancient manuscript", "lost treasure ship",
        "unexplained natural phenomenon", "ghost ship maritime mystery",
    ],
    "science-universe": [
        "deep space telescope discovery", "exoplanet habitable zone", "neutron star pulsar",
        "quantum physics discovery", "human brain neuroscience breakthrough", "Mars rover discovery",
        "solar eclipse phenomenon", "volcanic supereruption science",
    ],
    "real-stories-events": [
        "remarkable survival story", "historic rescue mission", "aviation incident investigation",
        "Apollo space mission crisis", "expedition Antarctica survival", "bridge engineering disaster",
        "historic maritime rescue",
    ],
    "business-billionaires": [
        "technology company founding history", "corporate rivalry business history", "historic financial crisis",
        "industrial revolution entrepreneur", "global brand origin story", "aviation airline company history",
        "semiconductor industry history",
    ],
    "hidden-world-geography": [
        "remote inhabited island", "extreme desert geography", "deepest cave system world",
        "unusual geographical border", "underwater trench oceanography", "subterranean city architecture",
        "isolated mountain village", "salt flat geological wonder",
    ],
}

CATEGORY_ACCENTS: dict[str, str] = {
    "history-civilizations": "#fbbf24", "mystery-unsolved": "#a78bfa", "science-universe": "#38bdf8",
    "real-stories-events": "#fb7185", "business-billionaires": "#34d399", "hidden-world-geography": "#2dd4bf",
    "weekly-champion": "#f59e0b",
}


def _http_get_json(url: str, timeout: int = 12) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def search_wikipedia_titles(query: str, limit: int = 10) -> list[str]:
    params = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": query, "srnamespace": "0", "srlimit": str(limit), "format": "json"})
    data = _http_get_json(f"https://en.wikipedia.org/w/api.php?{params}")
    return [str(h["title"]) for h in data.get("query", {}).get("search", []) if h.get("title")]


def fetch_wikipedia_article(title: str) -> dict[str, Any] | None:
    params = urllib.parse.urlencode({"action": "query", "prop": "extracts|info", "inprop": "url", "explaintext": "1", "exintro": "0", "exchars": "3800", "redirects": "1", "titles": title, "format": "json"})
    data = _http_get_json(f"https://en.wikipedia.org/w/api.php?{params}")
    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return None
    page = next(iter(pages.values()))
    if page.get("missing") is not None:
        return None
    extract = str(page.get("extract", "")).strip()
    canonical_title = str(page.get("title", title)).strip()
    fullurl = str(page.get("fullurl", "")).strip()
    if len(extract) < 350 or not fullurl.startswith("https://"):
        return None
    return {"title": canonical_title, "url": fullurl, "extract": extract, "britannica_search_url": f"https://www.britannica.com/search?query={urllib.parse.quote(canonical_title)}"}


def _split_clean_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"==+[^=]+==+", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    raw = re.split(r"(?<=[.!?])\s+", cleaned)
    return [s.strip() for s in raw if 45 <= len(s.strip()) <= 220 and not s.strip().startswith(("See also", "References", "External links"))]


def _extract_timeline_points(text: str, fallback_title: str) -> list[tuple[int, str]]:
    year_set: set[int] = set()
    for m in re.finditer(r"\b([0-9]{2,4})\s*(BCE|BC|CE|AD)\b", text, flags=re.IGNORECASE):
        y = int(m.group(1))
        if m.group(2).upper() in {"BCE", "BC"}:
            y = -y
        year_set.add(y)
    for y_str in re.findall(r"\b(1[0-9]{3}|20[0-2][0-9])\b", text):
        year_set.add(int(y_str))
    years = sorted(year_set)
    if len(years) >= 4:
        step = max(1, (len(years) - 1) // 3)
        chosen = sorted(set([years[0], years[min(step, len(years) - 1)], years[min(step * 2, len(years) - 1)], years[-1]]))
        while len(chosen) < 4:
            chosen.append(chosen[-1] + 1)
        return [(y, f"{y}\nKey Event") for y in chosen[:4]]
    return [(1, "Phase 1\nOrigin"), (2, "Phase 2\nDiscovery"), (3, "Phase 3\nTurning Point"), (4, "Phase 4\nModern Record")]


def translate_text_free(text: str, target_lang: str, timeout: int = 8) -> str | None:
    if not text.strip():
        return None
    try:
        params = urllib.parse.urlencode({"q": text[:450], "langpair": f"en|{target_lang}"})
        data = _http_get_json(f"https://api.mymemory.translated.net/get?{params}", timeout=timeout)
        translated = str(data.get("responseData", {}).get("translatedText", "")).strip()
        if translated and "MYMEMORY WARNING" not in translated.upper():
            return translated
    except Exception:
        return None
    return None


def build_topic_pack_from_article(article: dict[str, Any], category_slug: str, *, translate_online: bool = True) -> dict[str, Any] | None:
    sentences = _split_clean_sentences(article["extract"])
    if len(sentences) < 5:
        return None
    while len(sentences) < 7:
        sentences.append(f"Verified historical and factual records for {article['title']} are documented in public encyclopedias.")
    title = article["title"]
    chapter_keys = ["hook", "context", "timeline", "chart", "mechanism", "comparison", "closing"]
    chosen_en = [sentences[0], sentences[1], sentences[2], sentences[3], sentences[4], sentences[5], f"What part of {title} surprised you the most? Share your thoughts in the comments."]
    chapters: list[dict[str, Any]] = []
    ur_ok_all = True
    hi_ok_all = True
    for key, en_line in zip(chapter_keys, chosen_en):
        ur_line = translate_text_free(en_line, "ur") if translate_online else None
        hi_line = translate_text_free(en_line, "hi") if translate_online else None
        if not ur_line:
            ur_ok_all = False
            ur_line = ""  # NEVER substitute English text as fake Urdu
        if not hi_line:
            hi_ok_all = False
            hi_line = ""  # NEVER substitute English text as fake Hindi
        chapters.append({
            "key": key,
            "duration": 30.0,
            "ur": ur_line,
            "en": en_line,
            "hi": hi_line,
        })
    translation_status = {
        "en": "ok",
        "ur": "ok" if ur_ok_all else "incomplete",
        "hi": "ok" if hi_ok_all else "incomplete",
    }
    word_count = len(article["extract"].split())
    estimated_seconds = 510 if word_count >= 1000 else 210
    candidate = TopicCandidate(
        title=title,
        category_slug=category_slug,
        summary=" ".join(sentences[:2])[:420],
        sources=[
            {"title": f"Wikipedia — {title}", "url": article["url"]},
            {"title": f"Encyclopaedia Britannica Search — {title}", "url": article["britannica_search_url"]},
        ],
        scores={"audience_interest": 84, "viral_curiosity": 80, "storytelling": 85, "verified_sources": 92, "visual_potential": 82, "competition_gap": 78},
        research_notes=f"Auto-researched from live Wikipedia API on {datetime.now(timezone.utc).strftime('%Y-%m-%d')}.",
    )
    clean_kw = [w for w in re.findall(r"[A-Za-z0-9]+", title) if len(w) > 3][:5] + [category_slug.replace("-", " ").title(), "Urdu Documentary"]
    return {
        "candidate": candidate,
        "estimated_seconds": estimated_seconds,
        "translation_status": translation_status,
        "keywords": clean_kw,
        "headline": title.upper()[:46],
        "accent": CATEGORY_ACCENTS.get(category_slug, "#38bdf8"),
        "timeline": _extract_timeline_points(article["extract"], title),
        "chart_labels": ["Source\nVerification", "Story\nClarity", "Timeline\nDepth", "Visual\nPotential"],
        "chart_targets": [92, 85, 84, 82],
        "chapters": chapters,
    }


def discover_live_topic_for_category(category_slug: str, existing_history: list[dict[str, Any]], avoid_topics: list[str] | None = None, *, day_seed: int = 0, translate_online: bool = True) -> dict[str, Any] | None:
    queries = CATEGORY_SEARCH_QUERIES.get(category_slug, CATEGORY_SEARCH_QUERIES["history-civilizations"])
    seen_norms = {normalize_title(str(h.get("topic", ""))) for h in existing_history}
    avoid_lower = [a.strip().lower() for a in (avoid_topics or []) if a.strip()]
    rotated = queries[day_seed % len(queries):] + queries[:day_seed % len(queries)]
    for q in rotated[:4]:
        try:
            titles = search_wikipedia_titles(q, limit=12)
        except Exception:
            continue
        for t in titles:
            norm = normalize_title(t)
            if not norm or norm in seen_norms:
                continue
            if any(a in t.lower() for a in avoid_lower):
                continue
            if any(skip in t.lower() for skip in ("list of ", "disambiguation", "category:", "index of ")):
                continue
            try:
                article = fetch_wikipedia_article(t)
            except Exception:
                continue
            if not article:
                continue
            pack = build_topic_pack_from_article(article, category_slug, translate_online=translate_online)
            if pack is not None:
                return pack
    return None
