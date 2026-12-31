"""Free, keyless research: Wikipedia, Wikimedia page views and the trusted pages an article cites."""
from __future__ import annotations

import html
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlparse

from documentary_v2.qc_gate import TRUSTED_SOURCE_DOMAINS

WIKI = "https://en.wikipedia.org/w/api.php?"
UA = {"User-Agent": "documentary-research/2.0 (non-commercial educational script research)"}
SKIP = re.compile(r"^(see also|references|notes|external links|further reading|bibliography|sources|gallery|in popular culture|citations|footnotes)$", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


WIKIMEDIA = re.compile(r"https://[\w.-]*\.?(wikipedia|wikidata|wikimedia)\.org/")
PAUSE = 6.3            # Wikimedia answers clients without contact details ten times a minute
_last = [0.0]


def fetch(url: str, timeout: int = 25, limit: int = 3_000_000) -> str: return fetch_bytes(url, timeout, limit).decode("utf-8", "replace")


def fetch_bytes(url: str, timeout: int = 40, limit: int = 40_000_000) -> bytes:
    """One page or picture. Wikimedia's sites are asked slowly, and again after a "too many requests"."""
    if not WIKIMEDIA.match(url): return _open(url, timeout, limit)
    for attempt in range(6):
        time.sleep(max(0.0, _last[0] + PAUSE - time.monotonic())); _last[0] = time.monotonic()
        try: return _open(url, timeout, limit)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 503) or attempt == 5: raise
            wait = exc.headers.get("Retry-After", "") if exc.headers else ""; time.sleep(min(120, int(wait)) if wait.isdigit() else 20 * (attempt + 1))
    raise OSError("unreachable")


def _open(url: str, timeout: int, limit: int) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r: return r.read(limit)


def api(**q: Any) -> dict[str, Any]:
    return json.loads(fetch(WIKI + urllib.parse.urlencode({"format": "json", "formatversion": 2, "action": "query", "redirects": 1, **q})))


def article(title: str) -> dict[str, Any] | None:
    """Exact article (or best search hit): plain text by section, coordinates and cited links."""
    page = api(prop="extracts|coordinates|pageprops|description", titles=title, explaintext=1)["query"]["pages"][0]
    if page.get("missing") or not page.get("extract"):
        hits = api(list="search", srsearch=title, srlimit=1)["query"]["search"]
        if not hits or hits[0]["title"].lower() == title.lower(): return None
        return article(hits[0]["title"])
    if "disambiguation" in page.get("pageprops", {}): return None
    parts = re.split(r"\n==+ *(.+?) *==+\n", "\n" + page["extract"]); secs = [("Introduction", parts[0].strip())] + [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]; c = (page.get("coordinates") or [{}])[0]
    links = [x["url"] for x in api(prop="extlinks", titles=page["title"], ellimit="max")["query"]["pages"][0].get("extlinks", [])]
    return {"title": page["title"], "description": page.get("description", ""), "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page["title"].replace(" ", "_"), safe="()_,-"), "sections": [(h, t) for h, t in secs if len(t) > 200 and not SKIP.match(h)], "coordinates": (c["lat"], c["lon"]) if "lat" in c else None, "links": links}


def monthly_views(title: str) -> int:
    """Real reader interest in the last full 30 days."""
    end = datetime.now(timezone.utc) - timedelta(days=2); start = end - timedelta(days=30)
    try: return sum(x["views"] for x in json.loads(fetch(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{urllib.parse.quote(title.replace(' ', '_'), safe='')}/daily/{start:%Y%m%d}/{end:%Y%m%d}"))["items"])
    except (OSError, ValueError, KeyError): return 0


def trusted(url: str) -> bool:
    host = urlparse(url).netloc.lower().split(":")[0]; return any(host == d or host.endswith("." + d) for d in TRUSTED_SOURCE_DOMAINS)


def page_text(url: str) -> tuple[str, str]:
    raw = fetch(url); t = re.search(r"<title[^>]*>(.*?)</title>", raw, re.S | re.I); body = re.sub(r"(?is)<(script|style|nav|footer|header|noscript|svg)\b.*?</\1>", " ", raw)
    return html.unescape(re.sub(r"\s+", " ", t.group(1))).strip() if t else url, re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()


def second_sources(art: dict[str, Any], want: int = 3, tries: int = 24) -> list[dict[str, str]]:
    """Trusted pages cited by the article that can be opened and really discuss the subject."""
    seen: set[str] = set(); found = []; key = [w for w in re.findall(r"[A-Za-z]{4,}", art["title"].split("(")[0]) if w.lower() not in {"city", "great", "history", "ancient", "first"}] or [art["title"]]
    links = sorted({u.replace("http://", "https://", 1) for u in art["links"] if trusted(u) and not re.search(r"\.(pdf|jpe?g|png|gif|zip)($|\?)|doi\.org|/search", u, re.I)}, key=lambda u: (0 if any(k.lower() in u.lower() for k in key) else 1, len(u)))
    for u in links[:tries]:
        host = urlparse(u).netloc
        if host in seen or len(found) >= want: continue
        try: title, text = page_text(u)
        except (OSError, ValueError, UnicodeError): continue
        if len(text) > 1500 and sum(text.lower().count(k.lower()) for k in key) >= 4 and not re.search(r"404|not found|access denied|just a moment", title, re.I): seen.add(host); found.append({"title": title[:110], "url": u, "text": text[:60000]})
    return found


def numbers(t: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in NUMBER.findall(t)}


def squash(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def quote_holds(claim: str, quote: str, text: str) -> bool:
    """The quote must really be in the source, and every figure in the claim must be in the quote."""
    q = squash(quote); return len(q) >= 25 and q in squash(text) and numbers(claim) <= numbers(quote)


def also_in(claim: str, text: str) -> bool:
    """A second page supports a claim only if its figures and key words appear close together."""
    ws = {w for w in re.findall(r"[a-z]{5,}", claim.lower())}; ns = numbers(claim); low = text.lower()
    if not ns or len(ws) < 3: return False
    first = max(ns, key=len)
    for m in re.finditer(rf"(?<![\d.]){re.escape(first)}(?![\d])", low.replace(",", "")):
        w = low.replace(",", "")[max(0, m.start() - 300):m.end() + 300]
        if ns <= numbers(w) and sum(x in w for x in ws) >= max(3, len(ws) // 2): return True
    return False
