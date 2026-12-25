"""Real numbers from Wikidata (over a billion free statements) for facts and comparison charts. No key, no cost.

Anyone can edit Wikidata, so a number is used only when the subject's own Wikipedia article states it as well.
Wikidata is an extra: when it does not answer, a script is written from the article and its second sources alone.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from typing import Any, Callable

from documentary_v2 import research as R

ITEM = "https://www.wikidata.org/w/api.php?"
SPARQL = "https://query.wikidata.org/sparql?"
METRE, SQM = "Q11573", "Q25343"
UNITS = {METRE: (METRE, 1), "Q828224": (METRE, 1000), "Q3710": (METRE, .3048), "Q253276": (METRE, 1609.344), SQM: (SQM, 1), "Q712226": (SQM, 1e6), "Q35852": (SQM, 1e4), "Q232291": (SQM, 2589988.11), "1": ("", 1), "Q199": ("", 1)}
# property: (chart title, sentence, unit of the normalised value, True when only a dated figure makes sense)
MEASURES: dict[str, tuple[str, str, str, bool]] = {
    "P2044": ("Height above sea level", "{s} stands {v} above sea level.", METRE, False),
    "P2048": ("Height", "The height of {s} is {v}.", METRE, False),
    "P4511": ("Depth", "{s} reaches a depth of {v}.", METRE, False),
    "P2043": ("Length", "The length of {s} is {v}.", METRE, False),
    "P2386": ("Diameter", "The diameter of {s} is {v}.", METRE, False),
    "P2120": ("Radius", "The radius of {s} is {v}.", METRE, False),
    "P2046": ("Area", "The area of {s} is {v}.", SQM, False),
    "P1120": ("Deaths", "{v} people died in {s}.", "", False),
    "P1082": ("Population", "{s} had a population of {v} in {y}.", "", True),
    "P1128": ("Employees", "{s} had {v} employees in {y}.", "", True),
}


def get(url: str, timeout: int = 60) -> Any:
    return json.loads(R.fetch(url, timeout=timeout))


def shown(prop: str, value: float) -> tuple[float, str]:
    """Value and unit as people say them: 6400 m, 6650 km, 31500 km²."""
    unit = MEASURES[prop][2]
    if unit == METRE: return (round(value / 1000, 1), "km") if value >= 10_000 else (round(value, 2), "m")
    if unit == SQM: return (round(value / 1e6, 1), "km²") if value >= 1e6 else (round(value), "m²")
    return round(value), ""


def stated(value: float, unit: str, text: str) -> bool:
    """Does the article itself give this figure in this unit?"""
    names = {"m": r"m\b|met", "km": r"km\b|kilomet", "km²": r"km2|km²|sq\w* k|square k", "m²": r"m2|m²|sq\w* m|square m", "": ""}[unit]
    if value < 10: return False                                  # a small figure matches anything by chance
    for v in {f"{value:.10g}", f"{round(value)}"}:
        for m in re.finditer(rf"(?<![\d.]){re.escape(v)}(?!\d|\.\d)", text := text.replace(",", "")):
            if re.match(rf"\s*[-–]?\s*(?:{names})", text[m.end():m.end() + 14], re.I): return True
    return False


def item_of(title: str) -> str:
    return R.api(prop="pageprops", ppprop="wikibase_item", titles=title)["query"]["pages"][0].get("pageprops", {}).get("wikibase_item", "")


def query(q: str) -> list[dict[str, str]]:
    return [{k: v["value"] for k, v in row.items()} for row in get(SPARQL + urllib.parse.urlencode({"query": q, "format": "json"}))["results"]["bindings"]]


def entity(qid: str) -> dict[str, Any]:
    return get(ITEM + urllib.parse.urlencode({"action": "wbgetentities", "ids": qid, "props": "claims", "format": "json"}))["entities"][qid]["claims"]


def figures(claims: dict[str, Any]) -> dict[str, list[tuple[float, str]]]:
    """{property: [(value in base units, year or '')]}, best rank only; of dated figures only the newest."""
    out: dict[str, list[tuple[float, str]]] = {}
    for p, (_, _, base, dated) in MEASURES.items():
        rows = [s for s in claims.get(p, []) if s["rank"] != "deprecated" and s["mainsnak"].get("datavalue")]; best = [s for s in rows if s["rank"] == "preferred"] or rows; vals = set()
        for s in best:
            v = s["mainsnak"]["datavalue"]["value"]; unit = str(v["unit"]).rsplit("/", 1)[-1]; kind, factor = UNITS.get(unit, ("?", 0)); when = ((s.get("qualifiers") or {}).get("P585") or [{}])[0].get("datavalue", {}).get("value", {}).get("time", "")
            if kind == base and float(v["amount"]) > 0: vals.add((float(v["amount"]) * factor, when[1:5]))
        if dated: vals = {max((v for v in vals if v[1]), key=lambda v: v[1])} if any(v[1] for v in vals) else set()
        if vals: out[p] = sorted(vals)
    return out


def peers(qid: str, prop: str, ask: Callable[[str], list[dict[str, str]]] = query) -> list[tuple[str, str, float]]:
    """The best known things of the same kind with the same measure: (name, article, value)."""
    unit = f"psn:{prop} ?v . ?v wikibase:quantityAmount ?a ; wikibase:quantityUnit wd:{MEASURES[prop][2]}" if MEASURES[prop][2] else f"ps:{prop} ?a"
    rows = ask(f'SELECT ?i ?l ?t ?a ?n WHERE {{ wd:{qid} wdt:P31 ?c . ?i wdt:P31 ?c ; wikibase:sitelinks ?n . FILTER(?n > 45 && ?i != wd:{qid}) ?i p:{prop} ?s . ?s a wikibase:BestRank ; {unit} . ?i rdfs:label ?l FILTER(lang(?l) = "en") ?art schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t }} ORDER BY DESC(?n) LIMIT 14')
    out: dict[str, tuple[str, str, float]] = {}
    for r in rows: out.setdefault(r["i"], (r["l"], r["t"], float(r["a"])))
    return list(out.values())


def article_text(title: str) -> str:
    return R.api(prop="extracts", titles=title, explaintext=1)["query"]["pages"][0].get("extract", "")


def look_up(art: dict[str, Any], *, item: Callable[[str], str] = item_of, claims: Callable[[str], dict[str, Any]] = entity, ask: Callable[[str], list[dict[str, str]]] = query, read: Callable[[str], str] = article_text) -> dict[str, Any]:
    """{'qid', 'facts': [...], 'bars': {...} or None}: figures on which Wikidata and Wikipedia agree."""
    name = art["title"].split("(")[0].strip(); text = " ".join(t for _, t in art["sections"]); out: dict[str, Any] = {"qid": "", "facts": [], "bars": None}
    try:
        out["qid"] = qid = item(art["title"])
        if not qid: return out
        have = {p: said[0] for p, vals in figures(claims(qid)).items() if len(said := [(shown(p, v), y) for v, y in vals if stated(*shown(p, v), text)]) == 1}      # of several figures, the one the article gives
    except (OSError, ValueError, KeyError) as exc: print(f"[wikidata] no answer for {name}: {exc!r}"); return out
    for p, ((v, u), y) in have.items():
        s = MEASURES[p][1].format(s=name, v=f"{v:,.10g} {u}".strip(), y=y); out["facts"].append({"claim": s, "quote": s})
    for p, ((v, u), _) in have.items():
        if MEASURES[p][3]: continue                                   # figures of different years do not make a fair chart
        rows = [(name, v)]
        try:
            for label, title, raw in peers(qid, p, ask):
                pv, pu = shown(p, raw)
                if pu == u and len(label) <= 22 and label.isascii() and label != name and all(pv != r[1] for r in rows) and stated(pv, pu, read(title)): rows.append((label, pv))
                if len(rows) == 4: break
        except (OSError, ValueError, KeyError) as exc: print(f"[wikidata] no comparison for {p}: {exc!r}"); continue
        if len(rows) >= 3:
            vals = [r[1] for r in rows]; out["bars"] = {"title": MEASURES[p][0], "values": vals, "labels": [r[0][:22] for r in rows], "unit": u, "focus": 0, **({"scale": "log"} if max(vals) / min(vals) > 40 else {})}; break
    return out
