"""Write a new, sourced documentary and two Shorts with free tools only.

topic (reader interest + history) -> verified facts -> outline -> narration in Urdu/English/Hindi ->
line-by-line fact check -> 3D scene plan. A fact is used only if its supporting sentence is found,
word for word, in the source. Subjects with too many facts are split into numbered parts.
"""
from __future__ import annotations

import json
import math
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from documentary_v2 import everyday, geography, hindustani, knowledge, letters, packs, research as R
from documentary_v2.episode_planner import plan_documentary_episodes
from documentary_v2.topic_engine import TopicCandidate, evaluate_candidate, load_topic_history, normalize_title

STR = {"type": "string"}
SCENES = {
    "ancient_city": "streets, houses and people of an ancient brick city", "excavation": "archaeologists digging, buried walls and pottery", "desert_pyramid": "pyramids and desert", "great_bath": "large ancient water tank", "ocean_ship": "a ship on a stormy sea", "mountains": "high mountains at dawn", "mountains:volcano": "a volcano", "mountains:polar": "ice, polar land",
    "modern_city": "modern skyscrapers at dusk, business, traffic", "factory": "industrial machines and production", "archive": "old books, papers and a lamp: documents, letters, investigations", "globe": "the turning Earth seen from space", "planet": "a planet with a spacecraft", "radio_dishes": "radio telescopes under the night sky", "black_hole": "a black hole", "star_orbits": "stars circling a centre", "spacetime": "bending of space", "merger": "two black holes merging"}
FIT = {"history-civilizations": ("ancient_city", "excavation", "desert_pyramid", "archive", "ocean_ship", "mountains", "globe", "great_bath"), "mystery-unsolved": ("archive", "ocean_ship", "mountains", "mountains:polar", "globe", "excavation", "desert_pyramid", "radio_dishes"), "science-universe": ("planet", "globe", "radio_dishes", "star_orbits", "spacetime", "black_hole", "merger", "archive"),
       "real-stories-events": ("archive", "ocean_ship", "modern_city", "mountains", "mountains:polar", "mountains:volcano", "globe", "factory"), "business-billionaires": ("modern_city", "factory", "archive", "ocean_ship", "globe"), "hidden-world-geography": ("mountains", "mountains:volcano", "mountains:polar", "ocean_ship", "globe", "desert_pyramid", "excavation", "archive")}
WANTED = {"history-civilizations": "ancient cities, empires, monuments, inventions of the past", "mystery-unsolved": "real unsolved historical mysteries, lost ships, unexplained places (no conspiracy theories)", "science-universe": "planets, space missions, physics and astronomy discoveries", "real-stories-events": "famous real expeditions, disasters, rescues and engineering events that ended before 2010", "business-billionaires": "histories of famous companies, trade routes and industries (not the private lives of living people)", "hidden-world-geography": "extreme, remote or strange real places on Earth"}
STYLE = "You write the narration of a true documentary that people cannot stop listening to. It is spoken by one voice to one listener. Tell a story, never list facts: somebody wants something, something stands in the way, it gets worse, it ends. Short spoken lines of 5 to 20 words, very short ones beside longer ones, words a twelve year old knows. Every line follows from the one before (but, so, then, because of that) and tells something new and concrete that one can picture. A name or a technical word comes with who or what it is. The listener is spoken to now and then ('Now think: ...'). A question only where the next line answers it, at most one in a chapter. Never: greetings, words about the film or the story itself, empty lines such as 'everything changed', a feeling, motive, person, sentence, cause or number that the facts do not give, an unnamed 'explorer', 'traveller' or 'man' made up as a hero, or the words I, my, our. If no person is named in the facts, the story follows the thing itself."
PARTS_AT = 60      # one subject is one whole story; only a subject with more verified facts than this becomes two films


def arr(item: dict[str, Any], lo: int, hi: int) -> dict[str, Any]: return {"type": "array", "items": item, "minItems": lo, "maxItems": hi}
def obj(**p: Any) -> dict[str, Any]: return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}
LINE = obj(en=STR, facts=arr({"type": "integer"}, 0, 4))


def log(*a: Any) -> None: print(f"[writer {time.strftime('%H:%M:%S')}]", *a, flush=True)


# ------------------------------------------------------------------ topic
REFUSED: list[str] = []      # subjects of the topic bank that could not carry a film; the caller stores them


def fresh_grief(art: dict[str, Any], now: datetime) -> bool:
    """A deadly event of the last eight years is news and not yet a story: its facts still change, and its families watch."""
    about = f"{art['title']} {art.get('description', '')}"; years = [int(y) for y in re.findall(r"\b20\d\d\b", about)]
    return bool(years) and max(years) > now.year - 8 and bool(re.search(r"crash|accident|disaster|attack|shooting|bombing|\bwar\b|murder|killing|flood|earthquake|fire\b|sinking|stampede|collapse|flight \d", about, re.I))


def choose(w: Any, slug: str, history: list[dict[str, Any]], avoided: Any, manual: str = "", bank: tuple[str, ...] = ()) -> list[tuple[dict[str, Any], list[dict[str, str]]]]:
    """Up to three researched subjects, best first. `bank` comes from Wikipedia's categories, already in order of real interest."""
    if manual: names = [manual]
    elif bank:      # Wikipedia's categories wander off now and then, so the model reads the list once before anything is researched
        got = w.json(f"Category of today's documentary: {WANTED.get(slug, slug)}.\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(bank, 1)) + "\n\nbest: the numbers of the 5 subjects that make the best film for this category, the best first. A good one is a single event, expedition, discovery, accident, building, animal or strange place with a true story for all ages: something happened to somebody, it got worse or stranger, and it ended.\nunfit: the numbers of broad or general subjects (such as volcano or natural disaster), countries, states, regions, cities, empires, wars, whole companies without one dramatic turn, lists, people without one adventure, fiction, religion, current politics, and of tragedies whose court cases still go on.", obj(best=arr({"type": "integer"}, 1, 5), unfit=arr({"type": "integer"}, 0, len(bank))), temperature=0, max_tokens=300)
        best = [i for i in dict.fromkeys(got["best"]) if 1 <= i <= len(bank)]; unfit = {i for i in got["unfit"]} - set(best); names = [bank[i - 1] for i in best]; names += [n for i, n in enumerate(bank, 1) if i not in unfit and n not in names]; REFUSED.extend(n for i, n in enumerate(bank, 1) if i in unfit); log(f"best of {len(bank)} listed subjects: {', '.join(names)}")
    else:
        past = [str(h.get("topic", "")) for h in history][-60:]
        names = w.json(f"List 14 different subjects for a documentary. Category: {WANTED.get(slug, slug)}. Each must be the exact title of a long English Wikipedia article about one specific place, object, event or mission, with a surprising story and clear visuals. No living people, no wars still going on, no general topics.\nAlready made, do not repeat: {'; '.join(past) or 'none'}", obj(titles=arr(STR, 14, 14)), temperature=.9, max_tokens=500)["titles"]
    out = []
    for n in dict.fromkeys(names):
        if len(out) == (3 if not manual else 1): break
        if avoided(n): continue
        try: art = R.article(n)
        except (OSError, ValueError, KeyError): continue      # no answer now is not the subject's fault
        if not art or avoided(art["title"]): continue
        if fresh_grief(art, datetime.now()): log(f"skipped {art['title']}: people still mourn, and courts still ask"); REFUSED.extend([n] if n in bank else []); continue
        size = sum(len(t) for _, t in art["sections"]); second: list[dict[str, str]] = []; cited = len({R.urlparse(u).netloc for u in art["links"] if R.trusted(u)})
        if any(packs.same_subject(art["title"], str(h.get("subject", ""))) for h in history if h.get("status") not in {"failed_qc", "superseded"} and packs.resting(h)): continue
        c = TopicCandidate(art["title"], slug, art["description"], [{"title": "Wikipedia", "url": art["url"]}, {"title": "Cited", "url": art["url"] + "#References"}], {"storytelling": min(100, 50 + size / 900), "verified_sources": min(100, cited * 14), "visual_potential": 90 if art["coordinates"] else 65})
        if size >= 9000 and cited and evaluate_candidate(c, history)["eligible"]: second = R.second_sources(art)
        if second: out.append((art, second)); log(f"subject {art['title']}: {size} characters, {cited} trusted sites cited")
        else: log(f"skipped {art['title']}: too short, or no trusted second source could be opened"); REFUSED.extend([n] if n in bank else [])
    return out


# ------------------------------------------------------------------ facts
def collect_facts(w: Any, art: dict[str, Any], second: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Facts whose supporting sentence really exists in the source, in the article's own order."""
    passages: list[tuple[str, str, str]] = []; room = 8
    for h, t in art["sections"]:
        for i in range(0, min(len(t), 9600), 3200):
            if len(t[i:i + 3200]) > 400: passages.append(("wiki", h, t[i:i + 3200]))
    if len(passages) > room:      # an article explains much that is no story; the machine has time for some passages only
        got = w.json(f"A film will tell the true story of {art['title']}. Below are the passages of an article, each with its first words. Choose the {room} that tell what happened, step by step, and to whom. Leave out technical descriptions, later films and books, lists and names.\n" + "\n".join(f"{i}. {h}: {t[:170]!r}" for i, (_, h, t) in enumerate(passages, 1)), obj(passages=arr({"type": "integer"}, room, room)), temperature=0, max_tokens=120)["passages"]
        keep = {i for i in got if 1 <= i <= len(passages)} | {1}; keep |= set([i for i in range(1, len(passages) + 1) if i not in keep][:max(0, room - len(keep))]); passages = [x for i, x in enumerate(passages, 1) if i in keep]
    for n, s in enumerate(second[:2]): i = max(0, s["text"].lower().find(art["title"].split("(")[0].strip().lower()) - 200); passages.append((f"src{n + 1}", s["title"], s["text"][i:i + 3200]))
    facts: list[dict[str, Any]] = []; schema = obj(facts=arr(obj(claim=STR, quote=STR, certainty={"type": "string", "enum": ["established", "estimate", "disputed"]}), 0, 7))
    for sid, head, text in passages:
        got = w.json(f"Subject: {art['title']}. Section: {head}.\nFrom the passage, take up to 7 facts that a storyteller needs, in the order in which they stand: what happened, who did what, what stood in the way, how it ended, with the numbers that one can picture. No definitions and no paperwork. claim: one short, plain, self-contained English sentence with digits for numbers and with the names of the people. quote: the exact words of the passage that prove it, copied without any change, at most 30 words. certainty: 'estimate' when the text says about, estimated or up to; 'disputed' when it is a theory or scholars disagree; else 'established'. Ignore menus and adverts.\n\nPASSAGE:\n{text}", schema, temperature=.1, max_tokens=1100)["facts"]; kept = 0
        for f in got:
            if not R.quote_holds(f["claim"], f["quote"], text) or any(packs.SequenceMatcher(None, f["claim"].lower(), o["claim"].lower()).ratio() > .72 for o in facts): continue
            src = [sid] + [f"src{n + 1}" for n, s in enumerate(second) if f"src{n + 1}" != sid and R.also_in(f["claim"], s["text"])]; facts.append({"id": len(facts) + 1, "claim": f["claim"].strip(), "quote": f["quote"], "sources": src, "status": f["certainty"], "section": head}); kept += 1
        log(f"{sid} / {head[:40]}: {kept} of {len(got)} facts verified")
    told = set().union(*(R.numbers(f["claim"]) for f in facts)) if facts else set()
    for f in art.get("wikidata", {}).get("facts", []):      # figures on which Wikidata and the article agree
        if not R.numbers(f["claim"]) <= told: facts.append({"id": len(facts) + 1, **f, "sources": ["wikidata", "wiki"], "status": "established", "section": "Wikidata"})
    return facts


def show(facts: list[dict[str, Any]], words: bool = False) -> str: return "\n".join(f"{f['id']}. {f['claim']}" + (f" (the source: \"{f['quote']}\")" if words and f.get("quote") else "") + ("" if f["status"] == "established" else f" [{f['status']}: say so]") for f in facts)


# ------------------------------------------------------------------ narration
EMPTY = re.compile(r"\b(this|the|our) film\b|next (part|chapter|step)|already said|said (this )?already|just think|think about it|story behind|only the beginning|just the beginning|surprising fact|is an estimate|what happened next|something new|(is|became|become|got|grew) (very |so )?(big|huge|large)\.?$|moving on new paths|answers itself|game of money|where will (all )?this go|a huge secret|now before you|did all this happen|a new journey (began|started)|time changed and|just a small dream|not just .{3,40} but a (very )?(big|great)|look at these things|where is all this going|part of (our|everyone.s) (daily )?lives|this story (begins|starts|started)|do you know how|everything changed|stunned to see|based on (true |real )?facts", re.I)


HOLLOW = re.compile(r"(?:(?:and|so|then|but|now)[, ]+)*what (?:was|is|were) (?:it|that|this|there|strange|inside|hidden inside)\?$|(?:(?:and|so|then|but)[, ]+)*what (?:happened|did (?:he|she|they) (?:say|find|see|do))\?$", re.I)      # Zaib, 30 December 2026: the storytelling was not right; the same question stood in every chapter


WE = re.compile(r"\b(I|[Mm]y|[Mm]e|[Oo]urs?|[Mm]yself)\b")
CAPITAL = re.compile(r"(?<![.!?:] )(?<!^)(?<!\")\b[A-Z][a-z]{2,}")
KNOWN = set("January February March April May June July August September October November December Monday Tuesday Wednesday Thursday Friday Saturday Sunday Earth Moon Sun God English American British French German Russian Chinese Indian Pakistani European Asian African Dutch Spanish Italian Japanese Roman Greek Now Then But And So".split())


def line_faults(line: dict[str, Any], allowed: set[str], source: str) -> str:
    """What is wrong with one English line, found without asking anybody."""
    en = line["en"].strip()
    if extra := {n for n in R.numbers(en) if n not in allowed}: return f"the number {', '.join(sorted(extra))} is not in the facts"
    if new := [n for n in dict.fromkeys(CAPITAL.findall(en)) if n not in KNOWN and n.lower() not in source]: return f"the name {', '.join(new)} is not in the facts"
    if geography.needs_owner(en): return "leave this place out; the owner decides about it"
    if WE.search(re.sub(r"[\"'“].*?[\"'”](?!\w)", "", en)): return "nobody tells this about himself; say who it was, from the facts"
    if packs.VAGUE.search(en): return "it says nothing in particular; name the person, thing, place or number from the facts"
    if EMPTY.search(en): return "an empty phrase, or words about the film itself; tell what happened instead"
    if HOLLOW.match(en): return "every film asks this; say what was seen, done or feared instead"
    return "too long, say it in at most 20 words" if len(en.split()) > 28 else ""


def ground(facts: list[dict[str, Any]]) -> str:
    """Every question about one film begins with the same words, so the machine reads them once and not twenty times."""
    return f"{STYLE}\n\nFACTS, the only things that may be told:\n{show(facts)}\n\n"


PICKY = re.compile(r"['\"](a )?(massive|huge|big|giant|small|tiny|suddenly|sudden|slowly|quickly|quietly|silently|silent|quiet|just|only|simply|even|still|finally|now|then|soon|strange|heavy|long|short|cold|dark|deep|high|low|new|old|empty|broken|simple)['\"]", re.I)          # an ordinary word is no invented fact, though the model calls it one


def checked(w: Any, lines: list[dict[str, Any]], facts: list[dict[str, Any]]) -> dict[int, str]:
    """Second reading by the model as a strict fact checker; returns only the unsupported lines and what is wrong with them."""
    r = w.json(ground(facts) + "Now you are a strict fact checker. List every script line that tells something the facts do not support: a person, a motive, a feeling, words somebody said, a cause, a size, a time or an event that is not there, or an exaggeration. These are fine: questions, reflections, comparisons and turns of speech that nobody would take for a report of an event, ordinary adjectives and adverbs (big, suddenly, slowly), and simple conclusions from the facts. why: what is not in the facts, in at most 15 words. An empty list means that all is right.\nLINES:\n" + "\n".join(f"{i}. {x['en']}" for i, x in enumerate(lines, 1)), obj(wrong=arr(obj(line={"type": "integer"}, why=STR), 0, len(lines))), temperature=0, max_tokens=700)["wrong"]
    return {x["line"]: str(x["why"]).strip()[:160] for x in r if 1 <= x["line"] <= len(lines) and not PICKY.search(str(x["why"]))}


def told(line: dict[str, Any], before: list[dict[str, Any]]) -> bool:
    """Has the film said this already? The same wording, or the same figures about the same thing. The opening may point at what is told later (`tease`)."""
    plain = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower()); a = plain(line["en"]); names = {x for x in a.split() if len(x) > 4}
    return any(packs.retold(line["en"], o["en"]) or packs.SequenceMatcher(None, a, plain(o["en"])).ratio() > .68 or (not o.get("tease") and (n := R.numbers(line["en"])) and n <= R.numbers(o["en"]) and len(names & set(plain(o["en"]).split())) >= .6 * max(1, len(names))) for o in before)


def stems(text: str) -> set[str]: return {x[:5] for x in re.findall(r"[a-z]{4,}", text.lower())} - {"with", "that", "this", "from", "have", "were", "they", "their", "there", "which", "then", "than", "into", "when", "what", "been", "about", "after", "befor"}


def plainly_there(line: dict[str, Any], facts: list[dict[str, Any]]) -> bool:
    """Most words of the line stand in one single fact. The model as a checker refuses such lines now and then; figures and names were looked at before."""
    a = stems(line["en"]); return len(a) > 2 and any(len(a & stems(f["claim"] + " " + f.get("quote", ""))) >= .7 * len(a) for f in facts)


def untold(facts: list[dict[str, Any]], lines: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Facts that no line has told yet, not in these words and not in other ones. Naming one is what gets a small model off the fact it keeps repeating."""
    pairs = [stems(a["en"] + " " + b["en"]) for a, b in zip(lines, lines[1:] or lines)]
    return [f for f in facts if not told({"en": f["claim"]}, lines) and not any(len((s := stems(f["claim"])) & p) >= .65 * len(s) for p in pairs)]


def answers_nothing(line: dict[str, str], previous: dict[str, str] | None) -> bool:
    """"No, ..." and "Yes, ..." make sense only straight after a question."""
    return bool(re.match(r"(yes|no),", line["en"].strip(), re.I)) and not (previous and previous["en"].strip().endswith("?"))


def asks(line: dict[str, str]) -> bool:
    return line["en"].strip().endswith("?")


def count(lines: list[dict[str, Any]]) -> int: return sum(len(x["en"].split()) for x in lines)


def mend(w: Any, lines: list[dict[str, Any]], facts: list[dict[str, Any]], before: list[dict[str, Any]], title: str, lo: int, start: bool = False, hold: str = "", own: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """One chapter or Short, in English, until every line is sourced and says something new. Good lines stay, a line that stays wrong goes,
    and what is still missing is filled with the verified facts themselves (`own`: those of this part), so no subject is lost over one chapter."""
    allowed = set().union(*(R.numbers(f["claim"] + " " + f.get("quote", "")) for f in facts)); source = " ".join(f["claim"] + " " + f.get("quote", "") for f in facts).lower() + " " + title.lower(); passed: set[str] = set(); own = own or facts
    known = lambda i: before + lines[:i]
    for attempt in range(4):
        faults: dict[int, str] = {}
        for i, x in enumerate(lines, 1):
            if told(x, known(i - 1)): faults[i] = "already told"
            elif answers_nothing(x, (known(i - 1) or [None])[-1]): faults[i] = "it answers a question that nobody asked"
            elif asks(x) and (asks((known(i - 1) or [{"en": ""}])[-1]) or sum(map(asks, known(i - 1))) > .2 * len(before + lines)): faults[i] = "too many questions; tell what happened"
            elif i == 1 and start and (hook := everyday.weak_hook({"en": x["en"], "ur": ""})): faults[i] = hook
            elif x["en"] not in passed and (why := line_faults(x, allowed, source)): faults[i] = why
        fresh = [i for i, x in enumerate(lines, 1) if i not in faults and x["en"] not in passed]
        if fresh:
            wrong = checked(w, [lines[i - 1] for i in fresh], facts)
            for k, i in enumerate(fresh, 1):
                if k in wrong and not plainly_there(lines[i - 1], facts): faults[i] = f"not in the facts: {wrong[k]}"
                else: passed.add(lines[i - 1]["en"])
        good = [x for i, x in enumerate(lines, 1) if i not in faults]; spare = [f for f in untold(own, before + good) if f["claim"] not in hold]
        if faults: log("rewrite:", "; ".join(f"{lines[i - 1]['en']} ({y})" for i, y in faults.items())[:700])
        if not faults or attempt == 3: lines = good; break
        gone = [i for i in sorted(faults) if faults[i] == "already told"][len(spare):]          # nothing new is left to put there
        if gone: lines = [x for i, x in enumerate(lines, 1) if i not in gone]; faults = {i - sum(g < i for g in gone): y for i, y in faults.items() if i not in gone}
        if not faults: break
        bad = sorted(faults); numbered = "\n".join(f"{i}. {'(write this one)' if i in faults else x['en']}" for i, x in enumerate(lines, 1)); wish = iter(spare)
        got = w.json(ground(facts) + f"{hold}\nWhat the listener heard before: {' '.join(x['en'] for x in before[-4:]) or 'nothing'}\nThis part of '{title}':\n{numbered}\n\nWrite the missing lines, in this order, so that each one fits between its neighbours:\n" + "\n".join(f"line {i}: " + (f"tell that {f['claim']}" if (f := next(wish, None)) else "one short plain sentence that follows from the line before") + f". The old one was refused: {lines[i - 1]['en']} ({faults[i]})" for i in bad), obj(lines=arr(LINE, len(bad), len(bad))), temperature=.5 + .1 * attempt, max_tokens=900)["lines"]
        for i, x in zip(bad, got): lines[i - 1] = x
    spare = [f for f in untold(own, before + lines) if f["claim"] not in hold]
    while lo - count(lines) > 6 and spare:      # a verified fact is a true sentence already
        f = spare.pop(0); x = {"en": f["claim"].rstrip(".") + ".", "facts": [f["id"]]}
        if not line_faults(x, allowed, source) and not told(x, before + lines): at = len(lines) - 1; at -= at > 0 and asks(lines[at - 1]); lines.insert(min(len(lines), max(1 if start else 0, at)), x); log("a fact fills the gap:", x["en"])
    return lines


# ------------------------------------------------------------------ 3D scene plan
def data_shots(art: dict[str, Any], w: Any, facts: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Map, timeline and chart built only from verified coordinates, years and figures."""
    out: dict[str, dict[str, Any]] = {}; by = {f["id"]: f for f in facts}
    if art["coordinates"]:
        name = art["title"].split("(")[0].split(",")[0].strip()[:28]; lat, lon = art["coordinates"]; out["map3d"] = {"center": [lat, lon], "span": 26, "markers": [{"label": name, "lat": lat, "lon": lon, "main": True}]}
    dated = [f for f in facts if re.search(r"\b(1[0-9]{3}|20[0-2][0-9]|[1-9][0-9]{2,3} BCE?)\b", f["claim"])]
    if len(dated) >= 3:
        ev = w.json(f"Choose 3 or 4 key dated events for a timeline. year: digits only as in the fact. label: 2 to 4 English words. fact: the fact number.\n{show(dated)}", obj(events=arr(obj(year=STR, label=STR, bce={"type": "boolean"}, fact={"type": "integer"}), 3, 4)), temperature=.1, max_tokens=500)["events"]
        ok = {e["year"]: e for e in ev if e["fact"] in by and e["year"].isdigit() and e["year"] in R.numbers(by[e["fact"]]["quote"]) and e["bce"] == bool(re.search(rf"{e['year']} ?B\.?C", by[e["fact"]]["claim"] + by[e["fact"]]["quote"])) and packs.LATIN.search(e["label"])}
        if len(ok) >= 3: out["timeline"] = {"events": [{"when": e["year"] + (" BCE" if e["bce"] else ""), "label": e["label"][:32]} for e in sorted(ok.values(), key=lambda e: -int(e["year"]) if e["bce"] else int(e["year"]))]}
    figured = [f for f in facts if len(R.numbers(f["quote"])) >= 1]
    if figured:
        ch = w.json(f"Is there a fair comparison of 2 to 4 numbers that share the SAME unit and kind (all lengths, all people, all prices)? Years are not allowed. If yes give the chart, if not set possible to false. unit: short Latin symbol such as m, km, or empty. title and labels in English, 1 to 3 words.\n{show(figured)}", obj(possible={"type": "boolean"}, title=STR, unit=STR, items=arr(obj(label=STR, value={"type": "number"}, fact={"type": "integer"}), 0, 4)), temperature=0, max_tokens=500); items = ch["items"] if ch["possible"] else []
        good = [i for i in items if i["fact"] in by and i["value"] > 0 and f"{i['value']:g}" in {f"{float(n):g}" for n in R.numbers(by[i["fact"]]["quote"]) if n.count(".") < 2} and packs.LATIN.search(i["label"])]
        if len(good) >= 2 and len(good) == len(items) and len(ch["unit"]) <= 4 and not all(1000 <= i["value"] <= 2030 for i in good): vals = [i["value"] for i in good]; out["bars"] = {"title": ch["title"][:40], "values": vals, "labels": [i["label"][:22] for i in good], "unit": ch["unit"], **({"scale": "log"} if max(vals) / min(vals) > 40 else {})}
    if art.get("wikidata", {}).get("bars"): out["compare"] = art["wikidata"]["bars"]
    return out


def shot(name: str, used: dict[str, int], weight: float = 1.0, params: dict[str, Any] | None = None) -> dict[str, Any]:
    scene, _, style = name.partition(":"); cam = used.get(scene, 0); used[scene] = cam + 1
    return {"scene": scene, "cam": cam, "weight": weight, "params": params or ({"style": style} if style else {})}


def scene_plan(w: Any, slug: str, pieces: list[tuple[str, int]]) -> list[list[str]]:
    """Which 3D scenes suit each chapter, chosen from scenes this studio can really build."""
    menu = {k: SCENES[k] for k in FIT.get(slug, tuple(SCENES))}
    r = w.json("Choose 3D scenes for each part of a film. Pick only names from this list; the first scene must match the part best; vary the scenes.\n" + "\n".join(f"{k}: {v}" for k, v in menu.items()) + "\nPARTS:\n" + "\n".join(f"{i + 1}. {t[:260]}" for i, (t, _) in enumerate(pieces)), obj(parts=arr(arr({"type": "string", "enum": list(menu)}, 2, 3), len(pieces), len(pieces))), temperature=.2, max_tokens=700)["parts"]
    return [list(dict.fromkeys(p)) for p in r]


# ------------------------------------------------------------------ whole pack
ARC = ("hook: inside the strangest moment, with the person it happens to", "how this person came there, what they wanted and what stood against them", "the first step: what they did, built or found", "the moment everything turns, with its biggest numbers", "the price: what went wrong, or who did not believe them", "how it ended for this person and for the others", "what is left of it today, back to the person or thing of the first moment, and a closing thought that answers the opening")


OPENINGS = {"number": "Open on the biggest true number of the facts.", "question": "Open with a question about the strangest fact that nobody can leave unanswered.", "scene": "Open inside one moment: what happens, what is seen or heard, as the facts tell it."}


def opening() -> str:
    """How the next script begins: the kind of first sentence that kept most viewers, or the one whose turn it is to be tested."""
    try: kind = json.loads((Path(__file__).resolve().parents[1] / "data" / "doc_v2" / "growth.json").read_text())["next_film"]["hook_kind"]
    except (OSError, ValueError, KeyError, TypeError): return ""
    return OPENINGS.get(kind, "")


def example() -> str:
    """The first chapters of a script written by hand: a small model learns the tone from hearing it, not from rules."""
    p = json.loads((letters.PACKS / "kodak-invented-its-own-end.json").read_text(encoding="utf-8")) if (letters.PACKS / "kodak-invented-its-own-end.json").exists() else {"chapters": []}
    return "\n".join(" ".join(x["en"] for x in c["lines"]) for c in p["chapters"][:3])


def outline(w: Any, art: dict[str, Any], facts: list[dict[str, Any]], plan: dict[str, Any], secret: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Which fact is told where: every fact once, in the order of events. Without this a small model tells the same three facts in every chapter."""
    by = {f["id"]: f for f in facts}
    got = w.json(ground(facts) + f"Plan the film '{plan['title_en']}' about {art['title']}, which follows {plan['lead']}, in 7 chapters: " + "; ".join(f"{i}) {a}" for i, a in enumerate(ARC, 1)) + ".\nChapter 1 shows the strangest moment. From chapter 2 on the story runs in the order in which things happened, up to how it ended and what is left. facts: 4 or 5 fact numbers of that chapter, in the order of telling, each fact in one chapter only; leave out facts that nobody can picture. title_en: 2 to 5 words. ends_on: what the listener is left waiting for at its end, at most 12 words.", obj(chapters=arr(obj(title_en=STR, facts=arr({"type": "integer"}, 3, 6), ends_on=STR), 7, 7)), temperature=.3, max_tokens=900)["chapters"]
    seen: set[int] = set(); chapters = []
    for k, c in enumerate(got):
        ids = [i for i in dict.fromkeys(c["facts"]) if i in by and i not in seen and not (secret and i == secret["id"])]; seen |= set(ids) if k else set(); chapters.append({**c, "facts": ids})          # the opening only points at its facts, so they may come again
    if secret: chapters[6]["facts"].append(secret["id"]); seen.add(secret["id"])
    left = [f["id"] for f in facts if f["id"] not in seen]
    for k, c in enumerate(chapters):
        while len(c["facts"]) < 4 and left:          # the nearest one in the article
            here = c["facts"][0] if c["facts"] else round((k + .5) * len(facts) / 7); i = min(left, key=lambda i: abs(i - here)); left.remove(i); c["facts"].append(i)
    return chapters


def write_story(w: Any, art: dict[str, Any], facts: list[dict[str, Any]], plan: dict[str, Any], secret: dict[str, Any] | None, tail: str) -> list[dict[str, Any]]:
    """Chapter after chapter, each with its own facts, knowing what was told and what comes next."""
    by = {f["id"]: f for f in facts}; plans = outline(w, art, facts, plan, secret); hold = f"Kept for chapter 7, never told before it: {secret['claim']}" if secret else ""; log("; ".join(f"{c['title_en']} {c['facts']}" for c in plans)); facts = [f for f in facts if any(f["id"] in c["facts"] for c in plans)]          # the rest is not needed any more, and a shorter list is read faster
    chapters: list[dict[str, Any]] = []; before: list[dict[str, Any]] = []; tone = f"The tone, from another film (its facts are not yours):\n{example()}\n\n"
    for k, c in enumerate(plans):
        own = [by[i] for i in c["facts"]] or facts[:4]; owed = max(0, 76 * k - count(before)); nxt = plans[k + 1] if k < 6 else None
        first = ("The first line is the hook of the whole film: the single strangest true thing, in 6 to 14 plain words, no date, no greeting." + (" " + opening()).rstrip() + " The second line is another true thing that makes it stranger. The third takes us to the place and the time." + (f" One line hints that something odd is still to come about this, without telling it: {secret['claim']}" if secret else "")) if not k else "Its first line is a turn, a danger or an odd true detail."
        last = f"Its last line is short and makes one need what comes next ({c['ends_on']}), without telling it: {'; '.join(by[i]['claim'] for i in nxt['facts'][:2] if i in by)}" if nxt else "Near the end comes the secret the film has kept: " + (secret or own[-1])["claim"] + " The very last line is a quiet thought that answers the opening and stays with the listener."
        lines = w.json(ground(facts) + tone + f"The film '{plan['title_en']}' follows {plan['lead']}.{tail}\nTold so far: {' '.join(x['en'] for x in before[-14:]) or 'nothing yet'}\n\nWrite chapter {k + 1} of 7, '{c['title_en']}' ({ARC[k]}): 6 or 7 lines, 80 to 90 words together. It tells these facts, as things that happen one after the other, and nothing that was told so far:\n{show(own, True)}\n{first} {last}\nfacts of a line: the numbers of the facts it tells.", obj(lines=arr(LINE, 6, 7)), temperature=.6, max_tokens=700)["lines"]
        lines = mend(w, lines, facts, before, plan["title_en"], 76 + min(16, owed), start=not k, hold=hold if k < 6 else "", own=own)
        if len(lines) < 3: raise ValueError(f"chapter {k + 1} has only {len(lines)} lines that the facts support")
        used = [by[i] for x in lines for i in x["facts"] if i in by] or own; before += [{**x, "tease": not k} for x in lines]
        chapters.append({"key": f"c{k + 1}", "title_en": c["title_en"], "lines": lines, "sources": sorted({s for f in used for s in f["sources"]})}); log(f"chapter {k + 1}, {count(lines)} words:", " ".join(x["en"] for x in lines))
    return chapters


def write_shorts(w: Any, art: dict[str, Any], facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by = {f["id"]: f for f in facts}; shorts = []; begin = (" " + opening()).rstrip()
    ideas = w.json(ground(facts) + f"Write 2 different vertical Shorts of 35 seconds about {art['title']}: each one single idea, 7 to 9 lines, 90 to 105 words. The first line is the hook: the strangest fact itself in 5 to 12 plain words, no date, no introduction.{begin} The subject is named by the third line. The last line is a strong thought or a question people want to answer. title_en: 4 to 9 English words that make people curious and are true.", obj(shorts=arr(obj(title_en=STR, lines=arr(LINE, 7, 9)), 2, 2)), temperature=.6, max_tokens=1500)["shorts"]
    for k, s in enumerate(ideas):
        log(f"short {k + 1}: {s['title_en']}"); lines = mend(w, s["lines"], facts, [], art["title"], 92, start=True)
        if count(lines) < 70: raise ValueError(f"Short {k + 1} has only {count(lines)} words that the facts support")
        use = [by[i] for x in lines for i in x["facts"] if i in by] or facts[:2]; shorts.append({"slug": re.sub(r"[^a-z0-9]+", "-", s["title_en"].lower()).strip("-")[:50] or f"short-{k + 1}", "title_en": s["title_en"], "lines": lines, "sources": sorted({x for f in use for x in f["sources"]})})
    return shorts


def build(w: Any, slug: str, art: dict[str, Any], second: list[dict[str, str]], facts: list[dict[str, Any]], part: tuple[int, int] = (1, 1)) -> dict[str, Any]:
    """First the whole story in English, checked line by line; then the way people say it here (`hindustani`). Writing three spellings at once
    was more than a free model can do: from 27 to 31 December 2026 it finished nothing."""
    tail = f" This is part {part[0]} of {part[1]}." if part[1] > 1 else ""
    plan = w.json(f"A 3.5 minute documentary about {art['title']} is planned.{tail}\nlead: the one person (or small group) named in the facts whom the listener follows from the first line to the last, with a few words on who they are; if the facts name nobody, the ship, animal, city or thing it all happens to. Never invent anybody.\nlead_name: the word by which the narration calls that person, as written in the facts, or empty. lead_who: engineer for a man in working or office life, commander for an older man who leads, villager for a man of the countryside, none for a woman, a group, a child, a thing, or anybody who lived before 1900.\nsecret: the number of the one true fact that surprises most and can wait until the end.\ntitle_en: a gripping but honest English title of 4 to 9 words that names the subject. summary_en: two sentences. keywords: 6 English search phrases.\nFACTS:\n" + show(facts), obj(lead=STR, lead_name=STR, lead_who={"type": "string", "enum": ["engineer", "commander", "villager", "none"]}, secret={"type": "integer"}, title_en=STR, summary_en=STR, keywords=arr(STR, 6, 6)), temperature=.4, max_tokens=600)
    secret = next((f for f in facts if f["id"] == plan.get("secret")), None) if len(facts) > 14 else None
    chapters = write_story(w, art, facts, plan, secret, tail); shorts = write_shorts(w, art, facts)
    title_hi = hindustani.speak(w, chapters + shorts, plan["title_en"], art["title"])
    if (total := sum(packs.words(c["lines"]) for c in chapters)) < packs.LEAST["film"]: raise ValueError(f"only {total} words, too short for three minutes")
    data = data_shots(art, w, facts)
    if not data: raise ValueError("no map, timeline or chart can be built from verified data")
    looks = scene_plan(w, slug, [(" ".join(x["en"] for x in c["lines"]), 3) for c in chapters + shorts]); used: dict[str, int] = {}; menu = list(FIT.get(slug, tuple(SCENES)))
    for k, c in enumerate(chapters):
        names = looks[k] + [m for m in menu if m not in looks[k]]; c["shots"] = [shot(n, used, 1.2 - .1 * j) for j, n in enumerate(names[:3])]
    for name, at in (("map3d", 1), ("bars", 3), ("timeline", 4)):
        if name in data: chapters[at]["shots"][1 if name != "map3d" else 0] = shot(name, {}, 1.5, data[name])
    if "compare" in data:      # the subject beside the best known things of its kind
        k = 5 if "bars" in data else 3; chapters[k]["shots"][1] = shot("bars", {}, 1.5, data["compare"]); chapters[k]["sources"] = sorted({*chapters[k]["sources"], "wikidata"})
    for k, s in enumerate(shorts):
        names = looks[7 + k] + [m for m in menu if m not in looks[7 + k]]; s["shots"] = [shot(n, used, 1.0) for n in (names[0], names[1], names[0], names[2])]
        if k == 0 and "map3d" in data: s["shots"][1] = shot("map3d", {}, 1.0, data["map3d"])
    host = lambda u: R.urlparse(u).netloc.removeprefix("www."); sources = [{"id": "wiki", "title": f"Wikipedia: {art['title']}", "url": art["url"]}] + [{"id": f"src{i + 1}", "title": f"{host(s['url'])}: {s['title']}"[:120], "url": s["url"]} for i, s in enumerate(second)] + ([{"id": "wikidata", "title": f"Wikidata: {art['title']}", "url": f"https://www.wikidata.org/wiki/{art['wikidata']['qid']}"}] if art.get("wikidata", {}).get("qid") else []); suffix = f"-part-{part[0]}" if part[1] > 1 else ""
    return {"id": re.sub(r"[^a-z0-9]+", "-", plan["title_en"].lower()).strip("-")[:60] + suffix, "subject": art["title"], "category_slug": slug, "title_en": plan["title_en"] + (f" (Part {part[0]} of {part[1]})" if part[1] > 1 else ""), **({"title_hi": title_hi} if title_hi else {}), "summary_en": plan["summary_en"], "keywords": [art["title"], *plan["keywords"]], "sources": sources, "facts": [{k: f[k] for k in ("claim", "quote", "sources", "status")} for f in facts], "chapters": chapters, "shorts": shorts, "origin": "local_model", **({"cast": [{"name": plan["lead_name"].strip(), "who": plan["lead_who"]}]} if plan.get("lead_who") in ("engineer", "commander", "villager") and plan.get("lead_name", "").strip() and any(plan["lead_name"].strip() in f["claim"] for f in facts) else {})}


def write_new_pack(data: Path, day: dict[str, Any], now: datetime, episode: dict[str, Any] | None = None, writer: Any = None, until: float | None = None) -> dict[str, Any]:
    """Return one validated pack. `pack['backlog']` holds later parts when a subject needs more than one film."""
    from documentary_v2 import topic_bank
    from documentary_v2.llm import Writer
    from documentary_v2.weekly_planner import WeeklyPlanner
    history, everything = load_topic_history(data / "topics.json"), packs.load_all(data / "packs"); planner = WeeklyPlanner(data / "weekly_schedule.json"); errors = []
    with (writer or Writer(until)) as w:
        if episode: slug = episode["category_slug"]; jobs = [(episode["material"]["article"], episode["material"]["second"], episode["material"]["facts"], (episode["part_number"], episode["total_parts"]))]
        else: slug = day["category_slug"]; jobs = [(a, s, None, (1, 1)) for a, s in choose(w, slug, history, planner.is_avoided, day["manual_topic"].strip() if day.get("use_manual_topic") else "", tuple(t["title"] for t in topic_bank.next_subjects(data, slug, avoided=planner.is_avoided)))]
        for art, second, facts, part in jobs:
            try:
                backlog: list[dict[str, Any]] = []; meta: dict[str, Any] = {k: episode[k] for k in ("series_topic_id", "episode_id", "part_number", "total_parts")} if episode else {}
                if facts is None:
                    log(f"researching {art['title']}"); art["wikidata"] = knowledge.look_up(art); facts = collect_facts(w, art, second)
                    if len(facts) < 12: raise ValueError(f"only {len(facts)} verified facts")
                    n = math.ceil(len(facts) / PARTS_AT); eps = plan_documentary_episodes(art["title"], slug, 210 if n == 1 else 240 * n, now); n = len(eps); size = math.ceil(len(facts) / n); groups = [facts[i * size:(i + 1) * size] for i in range(n)]; meta = {k: eps[0][k] for k in ("series_topic_id", "episode_id", "part_number", "total_parts")}; part, facts = (1, n), groups[0]
                    small = {k: art[k] for k in ("title", "url", "coordinates", "wikidata")}; backlog = [{**e, "status": "scheduled", "material": {"article": small, "second": [{"title": s["title"], "url": s["url"]} for s in second], "facts": g}} for e, g in zip(eps[1:], groups[1:])]
                pack = {**everyday.mixed_pack(build(w, slug, art, second, facts, part)), **meta}; used = {s for c in pack["chapters"] + pack["shorts"] for s in c["sources"]} | {s for f in pack["facts"] for s in f["sources"]}
                pack["sources"] = [s for s in pack["sources"] if s["id"] in used or s["id"] == "src1"]; bad = packs.validate(pack) or [x for x in [packs.duplicate_reason(pack, everything, history)] if x]
                if bad: raise ValueError("; ".join(bad))
                return {**pack, **({"backlog": backlog} if backlog else {})}
            except (ValueError, RuntimeError, KeyError) as exc: errors.append(f"{art['title']}: {exc}"); REFUSED.append(art["title"]); log("subject dropped:", errors[-1][:400])
    raise SystemExit("No subject passed research and fact checking today:\n- " + "\n- ".join(errors or ["no eligible subject found"]))
