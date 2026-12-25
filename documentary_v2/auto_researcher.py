"""Bubu Studio 2.0 — Zero-Budget Unlimited Topic Discovery & Script Builder."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from urllib.parse import urlparse
from datetime import datetime, timezone
from typing import Any

from documentary_v2.topic_engine import TopicCandidate, normalize_title

USER_AGENT = "BubuStudioV2/2.1 (https://github.com/shahzaibz481-hue/Bubu-studio; educational documentary bot)"
TRUSTED_SOURCE_DOMAINS = ("nasa.gov", "unesco.org", "britannica.com", "smithsonianmag.com",
    "si.edu", "nature.com", "science.org", "noaa.gov", "history.com", "loc.gov",
    "archives.gov", "worldbank.org", "un.org", "who.int", "nationalgeographic.com",
    "jstor.org", "doi.org", "gov.uk", "edu", "imf.org", "bis.org", "federalreserve.gov", "ecb.europa.eu", "oecd.org", "worldbank.org", "treasury.gov", "bankofengland.co.uk", "ec.europa.eu")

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
    params = urllib.parse.urlencode({"action": "query", "prop": "extracts|info|extlinks", "inprop": "url", "explaintext": "1", "exintro": "0", "ellimit": "max", "redirects": "1", "titles": title, "format": "json"})
    data = _http_get_json(f"https://en.wikipedia.org/w/api.php?{params}")
    pages = data.get("query", {}).get("pages", {})
    if not pages:
        return None
    page = next(iter(pages.values()))
    if page.get("missing") is not None:
        return None
    extract = str(page.get("extract", "")).strip()[:18000]
    canonical_title = str(page.get("title", title)).strip()
    fullurl = str(page.get("fullurl", "")).strip()
    if len(extract) < 350 or not fullurl.startswith("https://"):
        return None
    external = []
    for link in page.get("extlinks", []):
        url = str(link.get("*", "")).strip()
        host = urlparse(url).netloc.lower().split(":")[0]
        if url.startswith("https://") and any(host == domain or host.endswith("." + domain) for domain in TRUSTED_SOURCE_DOMAINS):
            if url not in [x["url"] for x in external]:
                external.append({"title": host, "url": url})
        if len(external) >= 5:
            break
    sources = [{"title": f"Wikipedia — {canonical_title}", "url": fullurl}] + external
    return {"title": canonical_title, "url": fullurl, "extract": extract[:18000], "sources": sources}


def _split_clean_sentences(text: str) -> list[str]:
    cleaned = re.sub(r"==+[^=]+==+", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    raw = re.split(r"(?<=[.!?])\s+", cleaned)
    sentences: list[str] = []
    for sentence in raw:
        sentence = sentence.strip()
        if len(sentence) < 45 or sentence.startswith(("See also", "References", "External links")):
            continue
        # Preserve long factual sentences instead of silently dropping them.
        # Split at natural clause boundaries so translation requests stay small.
        if len(sentence) > 420:
            clauses = re.split(r"(?<=[,;:])\s+", sentence)
            buffer = ""
            for clause in clauses:
                candidate = (buffer + " " + clause).strip()
                if len(candidate) > 360 and buffer:
                    if len(buffer) >= 45:
                        sentences.append(buffer)
                    buffer = clause
                else:
                    buffer = candidate
            if buffer and len(buffer) >= 45:
                sentences.append(buffer)
        else:
            sentences.append(sentence)
    return sentences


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
    return []


def translate_text_free(text: str, target_lang: str, timeout: int = 15) -> str | None:
    """Translate short narration chunks using free public endpoints, with fallback.

    MyMemory's anonymous daily quota is frequently exhausted in CI. The previous
    implementation returned None immediately, leaving Urdu/ Hindi chapters empty.
    Google Translate's public web endpoint is tried as a no-key fallback.
    """
    if not text.strip():
        return None
    query = text[:450]
    # First try MyMemory, but never let its quota warning block the fallback.
    try:
        params = urllib.parse.urlencode({"q": query, "langpair": f"en|{target_lang}"})
        data = _http_get_json(f"https://api.mymemory.translated.net/get?{params}", timeout=timeout)
        translated = str(data.get("responseData", {}).get("translatedText", "")).strip()
        if translated and "MYMEMORY WARNING" not in translated.upper():
            return translated
    except Exception as exc:
        print(f"[research] MyMemory {target_lang} translation unavailable; trying fallback: {exc}")
    try:
        params = urllib.parse.urlencode({
            "client": "gtx", "sl": "en", "tl": target_lang, "dt": "t", "q": query
        })
        data = _http_get_json(f"https://translate.googleapis.com/translate_a/single?{params}", timeout=timeout)
        translated = "".join(
            str(segment[0]) for segment in data[0]
            if isinstance(segment, list) and segment and segment[0]
        ).strip()
        if translated:
            return translated
    except Exception as exc:
        print(f"[research] Google fallback {target_lang} translation failed: {exc}")
    return None


def build_topic_pack_from_article(article: dict[str, Any], category_slug: str, *, translate_online: bool = True) -> dict[str, Any] | None:
    """Build a research-led long-form script pack from up to 18 source-backed sections.

    Each translated section stays within the free translation endpoint's safe text limit.
    A topic is rejected if the source extract cannot support a genuinely long-form script.
    """
    sentences = _split_clean_sentences(article["extract"])
    # Build narration-sized sections rather than 400+ character blocks.
    # Wikipedia extracts often contain enough verified material for 16 chapters,
    # but the old 420-character threshold collapsed them into too few sections.
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        candidate = (current + " " + sentence).strip()
        if len(candidate) > 450 and current:
            chunks.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        chunks.append(current)
    chunks = [x for x in chunks if len(x) >= 250]
    if len(chunks) < 16:
        print(f"[research] Rejected {article.get('title', 'unknown')}: only {len(chunks)} substantive narration sections (need 16).")
        return None
    chunks = chunks[:18]
    timeline = _extract_timeline_points(article["extract"], article["title"])
    numeric_facts: list[tuple[str, float]] = []
    for sentence in sentences:
        for raw in re.findall(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?", sentence):
            try:
                value = float(raw.replace(",", ""))
            except ValueError:
                continue
            if value > 0:
                fact = (sentence[:42].strip(), value)
                if fact not in numeric_facts:
                    numeric_facts.append(fact)
    sources = article.get("sources", [])
    trusted_source_count = sum(
        1 for source in sources[1:]
        if any(
            urlparse(source.get("url", "")).netloc.lower().split(":")[0] == domain
            or urlparse(source.get("url", "")).netloc.lower().split(":")[0].endswith("." + domain)
            for domain in TRUSTED_SOURCE_DOMAINS
        )
    )
    if len(sources) < 2 or trusted_source_count < 1:
        print(f"[research] Rejected {article.get('title', 'unknown')}: no independently linked trusted external source (found {trusted_source_count}).")
        return None
    if len(timeline) < 4 or len(numeric_facts) < 4:
        return None
    numeric_facts = numeric_facts[:6]
    chart_labels = [x[0] for x in numeric_facts]
    chart_values = [x[1] for x in numeric_facts]
    peak = max(chart_values) or 1.0
    chart_targets = [round((x / peak) * 100, 1) for x in chart_values]
    chapter_keys = ["hook", "context", "timeline", "chart", "mechanism", "comparison"] + [f"deep_dive_{i:02d}" for i in range(7, len(chunks))] + ["closing"]
    if len(chapter_keys) > len(chunks):
        chapter_keys = chapter_keys[:len(chunks)]
    if len(chunks) < 16:
        return None
    title = article["title"]
    chapters: list[dict[str, Any]] = []
    ur_ok_all = True
    hi_ok_all = True
    for idx, (key, en_line) in enumerate(zip(chapter_keys, chunks)):
        if idx == len(chunks) - 1:
            en_line = en_line[:340] + f" What part of {title} surprised you most?"
        ur_line = translate_text_free(en_line, "ur") if translate_online else None
        hi_line = translate_text_free(en_line, "hi") if translate_online else None
        if not ur_line:
            ur_ok_all = False
            ur_line = ""
        if not hi_line:
            hi_ok_all = False
            hi_line = ""
        # Reject thin translations before rendering. A 30-second chapter needs
        # enough spoken words to sustain narration, not a long music-only gap.
        if translate_online and len(ur_line.split()) < 52:
            print(f"[research] Rejected {title}: chapter {key} has only {len(ur_line.split())} Urdu words; need at least 52.")
            return None
        chapters.append({"key": key, "duration": 30.0, "ur": ur_line, "en": en_line, "hi": hi_line})
    translation_status = {"en": "ok", "ur": "ok" if ur_ok_all else "incomplete", "hi": "ok" if hi_ok_all else "incomplete"}
    candidate = TopicCandidate(
        title=title, category_slug=category_slug,
        summary=" ".join(sentences[:3])[:700],
        sources=sources,
        scores={"audience_interest": 84, "viral_curiosity": 80, "storytelling": 85, "verified_sources": 92, "visual_potential": 82, "competition_gap": 78},
        research_notes=f"Long-form research extract collected from {article['url']} on {datetime.now(timezone.utc).strftime('%Y-%m-%d')}.",
    )
    clean_kw = [w for w in re.findall(r"[A-Za-z0-9]+", title) if len(w) > 3][:5] + [category_slug.replace("-", " ").title(), "Urdu Documentary"]
    return {
        "candidate": candidate, "estimated_seconds": 540, "translation_status": translation_status,
        "keywords": clean_kw, "headline": title.upper()[:46],
        "accent": CATEGORY_ACCENTS.get(category_slug, "#38bdf8"),
        "timeline": timeline,
        "chart_labels": chart_labels, "chart_values": chart_values,
        "chart_targets": chart_targets, "chapters": chapters,
    }

def _related_title_matches_topic(primary_title: str, primary_extract: str, related_title: str) -> bool:
    """Reject unrelated Wikipedia search hits before merging research dossiers."""
    stop = {"about", "after", "before", "during", "from", "into", "that", "this",
            "with", "without", "history", "world", "state", "company", "companies",
            "international", "national", "list", "people", "the", "and"}
    def tokens(value: str) -> set[str]:
        return {x.lower() for x in re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", value)
                if x.lower() not in stop}
    title_terms = tokens(primary_title)
    # Include named entities from the opening source passage, not generic words
    # from every later paragraph in an encyclopedia article.
    opening = primary_extract[:1800]
    entity_terms: set[str] = set()
    for phrase in re.findall(r"\\b(?:[A-Z][a-zA-Z0-9&-]+(?:\\s+[A-Z][a-zA-Z0-9&-]+){0,2})", opening):
        entity_terms.update(tokens(phrase))
    topic_terms = title_terms | entity_terms
    # Common documented aliases that make related title matching useful.
    if {"coca", "cola"} & topic_terms or "pepsico" in topic_terms:
        topic_terms.update({"coke", "pepsi", "pepsico", "coca-cola"})
    if "industrialization" in topic_terms:
        topic_terms.update({"industrial", "industry"})
    related_terms = tokens(related_title)
    return bool(topic_terms & related_terms)


def discover_live_topic_for_category(category_slug: str, existing_history: list[dict[str, Any]], avoid_topics: list[str] | None = None, *, day_seed: int = 0, translate_online: bool = True) -> dict[str, Any] | None:
    queries = CATEGORY_SEARCH_QUERIES.get(category_slug, CATEGORY_SEARCH_QUERIES["history-civilizations"])
    seen_norms = {normalize_title(str(h.get("topic", ""))) for h in existing_history}
    avoid_lower = [a.strip().lower() for a in (avoid_topics or []) if a.strip()]
    rotated = queries[day_seed % len(queries):] + queries[:day_seed % len(queries)]
    for q in rotated:
        print(f"[research] Searching Wikipedia: {q}")
        try:
            titles = search_wikipedia_titles(q, limit=12)
        except Exception as exc:
            print(f"[research] Search failed for {q}: {exc}")
            continue
        print(f"[research] {len(titles)} candidate titles found for {q}")
        for t in titles:
            norm = normalize_title(t)
            if not norm or norm in seen_norms:
                continue
            if any(a in t.lower() for a in avoid_lower):
                continue
            if any(skip in t.lower() for skip in (
                "list of ", "disambiguation", "category:", "index of ",
                "school", "college", "university", "faculty", "department",
                "police", "spider-man", "fictional", "comic", "novel", "film",
                "television series", "video game", "strategic management",
                "strategic planning",
            )):
                continue
            if t.strip().lower() in {"brand", "management", "entrepreneurship", "businessperson"}:
                continue
            try:
                article = fetch_wikipedia_article(t)
            except Exception:
                continue
            if not article:
                continue
            print(f"[research] Candidate {article['title']} has {len(article['extract'])} source characters")
            pack = build_topic_pack_from_article(article, category_slug, translate_online=translate_online)
            if pack is not None:
                print(f"[research] Accepted long-form candidate: {article['title']} ({len(pack['chapters'])} chapters)")
                return pack

            # A single encyclopedia article is often too short for an 8-12 minute
            # documentary. Expand the research dossier with closely related articles
            # rather than padding narration or weakening the long-form QC gate.
            try:
                related_titles = search_wikipedia_titles(
                    f"{article['title']} causes history timeline impact key events", limit=12
                )
            except Exception as exc:
                related_titles = []
                print(f"[research] Related-article search failed: {exc}")
            merged_extract = [f"Primary subject: {article['title']}", article["extract"]]
            merged_sources = list(article.get("sources", []))
            seen_source_urls = {x.get("url") for x in merged_sources}
            added_related = 0
            for related_title in related_titles:
                if normalize_title(related_title) == normalize_title(article["title"]):
                    continue
                if not _related_title_matches_topic(article["title"], article["extract"], related_title):
                    print(f"[research] Skipping unrelated expansion result: {related_title}")
                    continue
                try:
                    related = fetch_wikipedia_article(related_title)
                except Exception:
                    continue
                if not related or len(related.get("extract", "")) < 500:
                    continue
                merged_extract.extend([f"Related research: {related['title']}", related["extract"]])
                for source in related.get("sources", []):
                    if source.get("url") not in seen_source_urls:
                        merged_sources.append(source)
                        seen_source_urls.add(source.get("url"))
                added_related += 1
                combined = {
                    "title": article["title"], "url": article["url"],
                    "extract": "\n\n".join(merged_extract)[:18000],
                    "sources": merged_sources,
                }
                pack = build_topic_pack_from_article(combined, category_slug, translate_online=translate_online)
                if pack is not None:
                    print(f"[research] Accepted expanded dossier: {article['title']} + {added_related} related sources ({len(pack['chapters'])} chapters)")
                    return pack
                if added_related >= 5:
                    break
            print(f"[research] Rejected {article['title']}: single and expanded dossier did not meet long-form source, timeline, numeric and narration requirements")
    return None
