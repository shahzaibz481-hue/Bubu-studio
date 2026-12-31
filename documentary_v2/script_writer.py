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

from documentary_v2 import everyday, geography, knowledge, packs, research as R, urdu_numbers, spoken
from documentary_v2.episode_planner import plan_documentary_episodes
from documentary_v2.topic_engine import TopicCandidate, evaluate_candidate, load_topic_history, normalize_title

STR = {"type": "string"}
SCENES = {
    "ancient_city": "streets, houses and people of an ancient brick city", "excavation": "archaeologists digging, buried walls and pottery", "desert_pyramid": "pyramids and desert", "great_bath": "large ancient water tank", "ocean_ship": "a ship on a stormy sea", "mountains": "high mountains at dawn", "mountains:volcano": "a volcano", "mountains:polar": "ice, polar land",
    "modern_city": "modern skyscrapers at dusk, business, traffic", "factory": "industrial machines and production", "archive": "old books, papers and a lamp: documents, letters, investigations", "globe": "the turning Earth seen from space", "planet": "a planet with a spacecraft", "radio_dishes": "radio telescopes under the night sky", "black_hole": "a black hole", "star_orbits": "stars circling a centre", "spacetime": "bending of space", "merger": "two black holes merging"}
FIT = {"history-civilizations": ("ancient_city", "excavation", "desert_pyramid", "archive", "ocean_ship", "mountains", "globe", "great_bath"), "mystery-unsolved": ("archive", "ocean_ship", "mountains", "mountains:polar", "globe", "excavation", "desert_pyramid", "radio_dishes"), "science-universe": ("planet", "globe", "radio_dishes", "star_orbits", "spacetime", "black_hole", "merger", "archive"),
       "real-stories-events": ("archive", "ocean_ship", "modern_city", "mountains", "mountains:polar", "mountains:volcano", "globe", "factory"), "business-billionaires": ("modern_city", "factory", "archive", "ocean_ship", "globe"), "hidden-world-geography": ("mountains", "mountains:volcano", "mountains:polar", "ocean_ship", "globe", "desert_pyramid", "excavation", "archive")}
WANTED = {"history-civilizations": "ancient cities, empires, monuments, inventions of the past", "mystery-unsolved": "real unsolved historical mysteries, lost ships, unexplained places (no conspiracy theories)", "science-universe": "planets, space missions, physics and astronomy discoveries", "real-stories-events": "famous real expeditions, disasters, rescues and engineering events that ended before 2010", "business-billionaires": "histories of famous companies, trade routes and industries (not the private lives of living people)", "hidden-world-geography": "extreme, remote or strange real places on Earth"}
STYLE = "ur is narration in the everyday Urdu people speak in Pakistan, never formal or literary: warm, clear, short sentences, no headings. Tell a story, do not list facts: begin inside a moment with a person, a place or a danger, let each sentence make the listener want the next one, use turns such as لیکن، پھر، اسی لیے, mix very short sentences with longer ones, speak to the listener now and then (ذرا سوچیں). Never invent feelings, words or details that the facts do not give. Write Urdu words in Urdu script. Talk exactly as an educated young person in Karachi or Lahore tells friends a story: plain daily words (شروع not آغاز, لیکن not تاہم, بہت بڑا not عظیم), and the common English words that everybody really uses in Urdu talk (company, business, team, plan, market, experts, temperature, volcano, record), never a rare or written Urdu word and never a whole English phrase. Names and such English words are in English letters. The narration is like a radio play: short lines of 4 to 18 words, a pause where it hurts, and at most one short question in the chapter, one that the person in the story faces at that moment (such as کیا لوگ وہاں سے بھاگ گئے؟), answered by the very next line; most chapters need none, because what happens to the person makes the listener go on. Every line tells something new; never repeat a line, never fill space with empty phrases such as 'think about it' or 'the story behind it is interesting', never talk about the film itself. Example: لوگ سمندر کی طرف دیکھتے ہیں، لیکن وہاں کوئی جہاز نہیں ہے۔ پھر یہ آواز آئی کہاں سے؟ Write every number in digits, exactly the same digits and size word in ur and en (1.65 ارب = 1.65 billion). hi is NOT a translation: it is the very same spoken words as ur, word for word, only written in Devanagari with correct vowels and nukta (ज़, ख़, ग़, फ़, क़); names and English words are written as they sound (company = कंपनी); no Sanskrit Hindi words (शुरू not आरंभ, मुल्क not राष्ट्र). en is plain English with digits. en and hi must say exactly what ur says."
PARTS_AT = 27      # verified facts one 180-240 second film can carry without dropping anything


def arr(item: dict[str, Any], lo: int, hi: int) -> dict[str, Any]: return {"type": "array", "items": item, "minItems": lo, "maxItems": hi}
def obj(**p: Any) -> dict[str, Any]: return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}
LINE = obj(ur=STR, en=STR, hi=STR)


def log(*a: Any) -> None: print(f"[writer {time.strftime('%H:%M:%S')}]", *a, flush=True)


# ------------------------------------------------------------------ topic
REFUSED: list[str] = []      # subjects of the topic bank that could not carry a film; the caller stores them


def choose(w: Any, slug: str, history: list[dict[str, Any]], avoided: Any, manual: str = "", bank: tuple[str, ...] = ()) -> list[tuple[dict[str, Any], list[dict[str, str]]]]:
    """Up to three researched subjects, best first. `bank` comes from Wikipedia's categories, already in order of real interest."""
    if manual: names = [manual]
    elif bank:      # Wikipedia's categories wander off now and then, so the model reads the list once before anything is researched
        fit = set(w.json(f"Category of today's documentary: {WANTED.get(slug, slug)}. Which of these subjects belong to this category and give one concrete, visual, surprising true story that suits all ages? It must be one event, expedition, discovery, accident, building, animal or strange place that can be told as a story: something happened to somebody, it got worse or stranger, and it ended. Leave out broad topics, countries, states, regions, cities, empires, wars, whole companies without one dramatic turn, lists, people, fiction, religion and current politics.\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(bank, 1)), obj(numbers=arr({"type": "integer"}, 0, len(bank))), temperature=0, max_tokens=300)["numbers"])
        names = [n for i, n in enumerate(bank, 1) if i in fit]; REFUSED.extend(n for i, n in enumerate(bank, 1) if i not in fit); log(f"{len(names)} of {len(bank)} listed subjects fit: {', '.join(names)}")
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
    passages: list[tuple[str, str, str]] = []; room = 7
    for h, t in art["sections"]:
        for i in range(0, min(len(t), 6400), 3200):
            if len(t[i:i + 3200]) > 400: passages.append(("wiki", h, t[i:i + 3200]))
    step = max(1, len(passages) / room); passages = [passages[int(i * step)] for i in range(min(room, len(passages)))]
    for n, s in enumerate(second[:2]): i = max(0, s["text"].lower().find(art["title"].split("(")[0].strip().lower()) - 200); passages.append((f"src{n + 1}", s["title"], s["text"][i:i + 3200]))
    facts: list[dict[str, Any]] = []; schema = obj(facts=arr(obj(claim=STR, quote=STR, certainty={"type": "string", "enum": ["established", "estimate", "disputed"]}), 0, 6))
    for sid, head, text in passages:
        got = w.json(f"Subject: {art['title']}. Section: {head}.\nFrom the passage, take up to 6 facts that matter most for a documentary about this subject. claim: one short, self-contained English sentence with digits for numbers. quote: the exact words of the passage that prove it, copied without any change, at most 30 words. certainty: 'estimate' when the text says about, estimated or up to; 'disputed' when it is a theory or scholars disagree; else 'established'. Ignore menus and adverts.\n\nPASSAGE:\n{text}", schema, temperature=.1, max_tokens=1100)["facts"]; kept = 0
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


def line_faults(lines: list[dict[str, str]], allowed: set[str]) -> list[str]:
    out = []
    for i, x in enumerate(lines, 1):
        if not packs.spoken_urdu(x["ur"]): out.append(f"line {i}: ur must be Urdu in Urdu script with only some English words")
        if not packs.HINDI.search(x["hi"]) or packs.URDU.search(x["hi"]): out.append(f"line {i}: hi must be only Devanagari")
        extra = {n for n in R.numbers(x["en"]) | R.numbers(x["ur"].translate(urdu_numbers.ASCII)) if n not in allowed}
        if extra: out.append(f"line {i}: the number {', '.join(sorted(extra))} is not in the facts")
        elif why := urdu_numbers.differs(x["ur"], x["en"]): out.append(f"line {i}: {why}")
        plain = re.findall(r"(?<![A-Za-z])[a-z][a-z-]+", x["ur"])      # names have capitals; these are ordinary English words
        if len(plain) > max(1, len(x["ur"].split()) / 5): out.append(f"line {i}: too much English in ur ({', '.join(plain)}); say most of it in everyday Urdu")
        if geography.needs_owner(x["en"]): out.append(f"line {i}: leave this place out; the owner decides about it")
        if re.search(r"\brevenue|\bearnings", x["en"], re.I) and "منافع" in x["ur"]: out.append(f"line {i}: revenue is کمائی in Urdu, not منافع (profit)")
        if why := everyday.stiff(x["ur"]): out.append(f"line {i}: {why}")
        if odd := spoken.foreign(x["ur"], x["hi"]): out.append(f"line {i}: {', '.join(odd[:4])} in hi is not a word of ur; write the very same words in Devanagari")
        elif spoken.same_words(x["ur"], x["hi"]) < .66: out.append(f"line {i}: hi must be the same words as ur, only in Devanagari letters, not a Hindi translation")
        if packs.VAGUE.search(x["en"]): out.append(f"line {i}: it says nothing in particular; name the person, thing, place or number from the facts")
        if EMPTY.search(x["en"]): out.append(f"line {i}: an empty phrase, or words about the film itself; tell what happened instead")
        if HOLLOW.match(x["en"].strip()): out.append(f"line {i}: every film asks this; say what the person saw, did or feared instead")
        if len(x["ur"].split()) > 30: out.append(f"line {i}: too long, split it")
    return out


def checked(w: Any, lines: list[dict[str, str]], facts: list[dict[str, Any]]) -> dict[int, str]:
    """Second reading by the model as a strict fact checker; returns the unsupported lines and what is wrong with them."""
    r = w.json("You are a strict fact checker. For every script line decide: ok = true only if each factual statement in it is supported by the facts, the Urdu and the English say the same thing, and nothing is exaggerated. Questions, greetings and plain reflections without a new factual claim are ok.\nFACTS:\n" + show(facts) + "\nLINES:\n" + "\n".join(f"{i}. UR: {x['ur']} | EN: {x['en']}" for i, x in enumerate(lines, 1)), obj(lines=arr(obj(line={"type": "integer"}, ok={"type": "boolean"}, why=STR), len(lines), len(lines))), temperature=0, max_tokens=900)["lines"]
    return {x["line"]: str(x["why"]).strip()[:160] for x in r if not x["ok"] and 1 <= x["line"] <= len(lines)}


def lost(w: Any, lines: list[dict[str, str]], before: list[dict[str, str]]) -> dict[int, str]:
    """A third reading as somebody who hears it for the first time: where would this person lose the thread?"""
    r = w.json("You hear this part of a documentary for the first time and know nothing about its subject. You are honest and quickly bored. List every line where you lose the thread: it is unclear who or what 'he', 'it', 'they' or 'this' is; the line does not follow from the one before; a name or technical word comes without saying who or what it is; it only lists something nobody can picture. why: what is missing, in at most 15 words. An empty list is the best result.\n" + ("What you heard just before: " + " ".join(x["en"] for x in before[-3:]) + "\n" if before else "") + "LINES:\n" + "\n".join(f"{i}. {x['en']}" for i, x in enumerate(lines, 1)), obj(lines=arr(obj(line={"type": "integer"}, why=STR), 0, 3)), temperature=0, max_tokens=300)["lines"]
    return {x["line"]: str(x["why"]).strip()[:140] for x in r if 1 <= x["line"] <= len(lines)}


def told(line: dict[str, str], before: list[dict[str, str]]) -> bool:
    """Has the film said this already? The same wording, or the same figures about the same thing."""
    plain = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower()); a = plain(line["en"]); names = {x for x in a.split() if len(x) > 4}
    return any(packs.retold(line["en"], o["en"]) or packs.SequenceMatcher(None, a, plain(o["en"])).ratio() > .68 or packs.SequenceMatcher(None, line["ur"], o["ur"]).ratio() > .8 or ((n := R.numbers(line["en"])) and n <= R.numbers(o["en"]) and len(names & set(plain(o["en"]).split())) >= .6 * max(1, len(names))) for o in before)


def untold(facts: list[dict[str, Any]], lines: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Facts that no line has told yet. Naming one is what gets a small model off the fact it keeps repeating."""
    return [f for f in facts if not told({"en": f["claim"], "ur": ""}, lines)]


def answers_nothing(line: dict[str, str], previous: dict[str, str] | None) -> bool:
    """"No, ..." and "Yes, ..." make sense only straight after a question."""
    return bool(re.match(r"(yes|no),", line["en"].strip(), re.I)) and not (previous and previous["en"].strip().endswith("?"))


def asks(line: dict[str, str]) -> bool:
    return line["en"].strip().endswith("?")


def write_lines(w: Any, task: str, facts: list[dict[str, Any]], lo: int, hi: int, n: tuple[int, int], before: list[dict[str, str]] | None = None) -> list[dict[str, str]]:
    """Narration for one chapter or Short: right length, clean script, every figure and claim sourced.

    Good lines are kept. Only the refused ones are written again, a short part gets more lines, and a line that stays wrong is left out."""
    allowed = set().union(*(R.numbers(f["claim"] + " " + f["quote"]) for f in facts)); before = before or []
    base = f"{STYLE}\nUse ONLY these facts, invent nothing, do not add numbers, names or causes that are not here:\n{show(facts, True)}\n\n{task}\nLength: {lo} to {hi} Urdu words in total, in {n[0]} to {n[1]} lines."
    lines = w.json(base, obj(lines=arr(LINE, *n)), temperature=.55, max_tokens=1900)["lines"]; passed: set[str] = set(); tries: dict[int, int] = {}
    heard = False; key = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False); numbered = lambda: "\n".join(f"{i}. {json.dumps(x, ensure_ascii=False)}" for i, x in enumerate(lines, 1))
    for attempt in range(8):
        faults: dict[int, str] = {}; spare = untold(facts, before + lines)
        for i, x in enumerate(lines, 1):
            if told(x, before + lines[:i - 1]): faults[i] = "a line before it already tells this; " + (f"tell only this instead: {spare.pop(0)['claim']}" if spare else "ask the listener a short question about what was just told instead")      # also for lines that passed: an added line can be a copy
            elif answers_nothing(x, (before + lines[:i - 1] or [None])[-1]): faults[i] = "it answers a question that nobody asked; say it as a plain sentence"
            elif asks(x) and (sum(map(asks, lines[:i - 1])) >= 3 or asks((before + lines[:i - 1] or [{"en": ""}])[-1])): faults[i] = "one question after another says nothing; tell this as a plain sentence instead: " + (spare.pop(0)["claim"] if spare else "the most surprising part of what was just told, and what it led to")
            elif i == 1 and (not before or task.startswith("Write chapter") or task.startswith("Write the narration of a 35 second Short")) and (hook := everyday.weak_hook(x)): faults[i] = hook
            elif key(x) not in passed and (why := line_faults([x], allowed)): faults[i] = "; ".join(f.split(": ", 1)[1] for f in why)
        fresh = [i for i, x in enumerate(lines, 1) if i not in faults and key(x) not in passed]
        if fresh:
            wrong = checked(w, [lines[i - 1] for i in fresh], facts)
            for k, i in enumerate(fresh, 1):
                if k in wrong: faults[i] = f"not supported by the facts, or Urdu and English differ ({wrong[k]})"
                else: passed.add(key(lines[i - 1]))
        if not faults and not heard and attempt < 6: heard = True; faults = {i: f"a new listener loses the thread here ({y}); say it so that it follows from the line before and names who or what it is about" for i, y in lost(w, lines, before).items()}
        if faults:
            log("rewrite:", "; ".join(f"line {i}: {y}" for i, y in faults.items())[:900]); out = [i for i in faults if tries.get(i, 0) >= 2]
            if out: lines = [x for i, x in enumerate(lines, 1) if i not in out]; tries = {}; continue      # it will not come right: the part does without it
            bad = sorted(faults); got = w.json(base + "\n\nThe narration so far:\n" + numbered() + "\n\nWrite only these lines again, in this order, so that they fit between their neighbours:\n" + "\n".join(f"line {i}: {faults[i]}" for i in bad), obj(lines=arr(LINE, len(bad), len(bad))), temperature=.5 + .06 * attempt, max_tokens=1500)["lines"]
            for i, x in zip(bad, got): lines[i - 1] = x; tries[i] = tries.get(i, 0) + 1
            continue
        count = packs.words([{"ur": urdu_numbers.spoken(x["ur"])} for x in lines])
        if count < lo * .92 and len(lines) < n[1] + 3:
            more = max(1, min(3, round((lo - count) / 14))); log(f"{count} words, {lo} wanted: {more} more")
            got = w.json(base + "\n\nThe narration so far:\n" + numbered() + f"\n\nIt is too short. Write {more} more line(s) of 12 to 18 Urdu words to stand just before the last line, with something from the facts that is not said yet, or a question or thought that makes the listener curious." + ("\nNot said yet:\n" + show(spare[:4]) if spare else ""), obj(lines=arr(LINE, more, more)), temperature=.6 + .05 * attempt, max_tokens=900)["lines"]; at = max(0, len(lines) - 1); lines[at:at] = got; tries = {}; continue
        while count > hi * 1.15 and len(lines) > n[0]:      # cut a line from the middle, never the opening or the end
            cut = min(range(1, len(lines) - 1), key=lambda i: abs(count - len(lines[i]["ur"].split()) - (lo + hi) / 2)); lines.pop(cut); count = packs.words([{"ur": urdu_numbers.spoken(x["ur"])} for x in lines])
        break
    kept: list[dict[str, str]] = []      # the tries can end with a copy, or an answer without its question, still inside
    for x in lines:
        if key(x) in passed and not told(x, before + kept) and not answers_nothing(x, (before + kept or [None])[-1]): kept.append(x)
    good = [{**x, "ur": urdu_numbers.spoken(x["ur"])} for x in kept]
    if packs.words(good) >= lo * (.9 if lo > 90 else .68): log("written:", " ".join(x["ur"] for x in good)); return good      # `build` makes up for a short chapter
    raise ValueError("no version of this part passed the fact check")


def write_part(w: Any, task: str, use: list[dict[str, Any]], facts: list[dict[str, Any]], lo: int, hi: int, n: tuple[int, int], before: list[dict[str, str]] | None = None) -> tuple[list[dict[str, str]], list[dict[str, Any]]]:
    """The narration and the facts behind it. Two or three facts can be too little to say, so a refused part gets its neighbours too:
    one hard chapter must not throw away two hours of research."""
    try: return write_lines(w, task, use, lo, hi, n, before), use
    except ValueError: log("once more, with more facts to tell")
    at = use[0]["id"]; more = sorted((f for f in facts if f not in use), key=lambda f: abs(f["id"] - at))[:max(3, 7 - len(use))]; use = use + more
    return write_lines(w, task + " Say each fact plainly, close to its wording.", use, lo, hi, n, before), use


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


def build(w: Any, slug: str, art: dict[str, Any], second: list[dict[str, str]], facts: list[dict[str, Any]], part: tuple[int, int] = (1, 1)) -> dict[str, Any]:
    ids = [f["id"] for f in facts]; by = {f["id"]: f for f in facts}; tail = f" This is part {part[0]} of {part[1]}." if part[1] > 1 else ""
    plan = w.json(f"Plan a 3.5 minute Urdu documentary about {art['title']}.{tail} Its 7 chapters are: " + "; ".join(f"{i + 1}) {a}" for i, a in enumerate(ARC)) + ".\nlead: the one person (or small group) named in the facts whom the listener follows from the first line to the last, with a few words on who they are; if the facts name nobody, the ship, city or thing it all happens to.\nlead_name: the word by which the narration calls that person, as written in the facts, or empty. lead_who: engineer for a man in working or office life, commander for an older man who leads, villager for a man of the countryside, none for a woman, a group, a child, a thing, or anybody who lived before 1900.\nsecret: the number of the one true fact that surprises most and can wait: chapter 1 hints at it, only chapter 7 tells it.\nGive each chapter 2 to 5 fact numbers; use every fact in the chapter where it fits best; a fact may appear twice only if chapter 1 teases it. title_en: a gripping but honest English title of 4 to 9 words that names the subject. chapter titles: 2 to 5 English words. summary_en: two sentences. keywords: 6 English search phrases.\nFACTS:\n" + show(facts), obj(lead=STR, lead_name=STR, lead_who={"type": "string", "enum": ["engineer", "commander", "villager", "none"]}, secret={"type": "integer"}, title_en=STR, summary_en=STR, keywords=arr(STR, 6, 6), chapters=arr(obj(title_en=STR, facts=arr({"type": "integer"}, 2, 6)), 7, 7)), temperature=.4, max_tokens=1000)
    chosen = [[i for i in dict.fromkeys(c["facts"]) if i in by] for c in plan["chapters"]]; missing = [i for i in ids if not any(i in c for c in chosen)]
    for i in missing: min(chosen[1:], key=lambda c: (len(c), abs((c[0] if c else i) - i))).append(i)     # nothing verified is dropped
    secret = by.get(plan.get("secret"))
    if secret and len(facts) > 14:          # kept from the listener until the end; the first chapter only points at it
        for k, c in enumerate(chosen): chosen[k] = [i for i in c if i != secret["id"]] or c
        chosen[6].append(secret["id"])
    else: secret = None
    chapters = []; said = ""; lead = f" The film follows {plan['lead']}: tell this chapter as the next thing that happens to them, through what they see and do according to the facts, not as a list about the subject." if plan.get("lead") else ""
    for k, (c, idx) in enumerate(zip(plan["chapters"], chosen)):
        use = [by[i] for i in idx] or facts[:3]; log(f"chapter {k + 1}: {len(use)} facts")
        owed = min(12, max(0, 70 * k - sum(packs.words(x["lines"]) for x in chapters)))      # words the chapters so far fell short by
        lines, use = write_part(w, f"Film: {plan['title_en']}. Write chapter {k + 1} of 7: {ARC[k]}." + (f" The previous chapter ended with: {said}" if said else " The very first sentence is the hook: the single most shocking or strange fact of the whole film, best one with a huge or unbelievable number from the facts, in 6 to 14 plain words, or a question about it that nobody can leave unanswered. No date, no greeting, no introduction." + (" " + opening()).rstrip() + " The second line is a second hook: another true thing that makes the first one stranger. The third line takes us to the place and the time." + (f" The last line but one points at a secret without telling it: that something is still to come about this: {secret['claim']}. Never say here what it is." if secret else "")) + lead + " Do not repeat the previous chapter." + (" The first line is a hook of its own: a turn, a danger or an odd true detail, never an introduction." if k else "") + (f" The third line from the end gives the secret the film has kept since its first minute: {secret['claim']}" if secret and k == 6 else "") + (" The last line is a cliffhanger of at most 10 words that makes the listener need the next chapter, using only the facts." if k < 6 else " End with a thought that stays with the listener."), use, facts, 70 + owed, 82 + owed, (4, 7), [x for c in chapters for x in c["lines"]]); said = lines[-1]["ur"]
        chapters.append({"key": f"c{k + 1}", "title_en": c["title_en"], "lines": lines, "sources": sorted({s for f in use for s in f["sources"]})})
    ideas = w.json(f"Plan 2 different vertical Shorts from this film. Each has one single idea, its own hook and 2 to 4 fact numbers. title_en: 4 to 9 English words that make people curious and are true.\nFACTS:\n{show(facts)}", obj(shorts=arr(obj(title_en=STR, facts=arr({"type": "integer"}, 2, 4)), 2, 2)), temperature=.5, max_tokens=700)["shorts"]; shorts = []
    begin = (" " + opening()).rstrip()
    for k, s in enumerate(ideas):
        use = [by[i] for i in dict.fromkeys(s["facts"]) if i in by] or facts[k:k + 3]; log(f"short {k + 1}: {s['title_en']}")
        lines, use = write_part(w, f"Write the narration of a 35 second Short called '{s['title_en']}' about {art['title']}. The very first sentence is the hook: the strangest fact itself, best one with an unbelievable number from the facts, in 5 to 12 plain words, no date and no introduction.{begin} Name the subject by the third line. End with a question or a strong last thought.", use, facts, 95, 112, (6, 9))
        shorts.append({"slug": re.sub(r"[^a-z0-9]+", "-", s["title_en"].lower()).strip("-")[:50] or f"short-{k + 1}", "title_en": s["title_en"], "lines": lines, "sources": sorted({x for f in use for x in f["sources"]})})
    if (total := sum(packs.words(c["lines"]) for c in chapters)) < 445: raise ValueError(f"only {total} words, too short for three minutes")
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
    return {"id": re.sub(r"[^a-z0-9]+", "-", plan["title_en"].lower()).strip("-")[:60] + suffix, "subject": art["title"], "category_slug": slug, "title_en": plan["title_en"] + (f" (Part {part[0]} of {part[1]})" if part[1] > 1 else ""), "summary_en": plan["summary_en"], "keywords": [art["title"], *plan["keywords"]], "sources": sources, "facts": [{k: f[k] for k in ("claim", "quote", "sources", "status")} for f in facts], "chapters": chapters, "shorts": shorts, "origin": "local_model", **({"cast": [{"name": plan["lead_name"].strip(), "who": plan["lead_who"]}]} if plan.get("lead_who") in ("engineer", "commander", "villager") and plan.get("lead_name", "").strip() and any(plan["lead_name"].strip() in f["claim"] for f in facts) else {})}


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
