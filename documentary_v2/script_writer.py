"""Write a new, sourced documentary and two Shorts with free tools only.

topic (reader interest + history) -> verified facts -> outline -> narration in Urdu/English/Hindi ->
line-by-line fact check -> 3D scene plan. A fact is used only if its supporting sentence is found,
word for word, in the source. Subjects with too many facts are split into numbered parts.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from documentary_v2 import everyday, geography, hindustani, knowledge, letters, packs, research as R
from documentary_v2.topic_engine import TopicCandidate, evaluate_candidate, load_topic_history, normalize_title

STR = {"type": "string"}
SCENES = {
    "ancient_city": "streets, houses and people of an ancient brick city", "excavation": "archaeologists digging, buried walls and pottery", "desert_pyramid": "pyramids and desert", "great_bath": "large ancient water tank", "ocean_ship": "a ship on a stormy sea", "mountains": "high mountains at dawn", "mountains:volcano": "a volcano", "mountains:polar": "ice, polar land",
    "modern_city": "modern skyscrapers at dusk, business, traffic", "factory": "industrial machines and production", "archive": "old books, papers and a lamp: documents, letters, investigations", "globe": "the turning Earth seen from space", "planet": "a planet with a spacecraft", "radio_dishes": "radio telescopes under the night sky", "black_hole": "a black hole", "star_orbits": "stars circling a centre", "spacetime": "bending of space", "merger": "two black holes merging"}
FIT = {"history-civilizations": ("ancient_city", "excavation", "desert_pyramid", "archive", "ocean_ship", "mountains", "globe", "great_bath"), "mystery-unsolved": ("archive", "ocean_ship", "mountains", "mountains:polar", "globe", "excavation", "desert_pyramid", "radio_dishes"), "science-universe": ("planet", "globe", "radio_dishes", "star_orbits", "spacetime", "black_hole", "merger", "archive"),
       "real-stories-events": ("archive", "ocean_ship", "modern_city", "mountains", "mountains:polar", "mountains:volcano", "globe", "factory"), "business-billionaires": ("modern_city", "factory", "archive", "ocean_ship", "globe"), "hidden-world-geography": ("mountains", "mountains:volcano", "mountains:polar", "ocean_ship", "globe", "desert_pyramid", "excavation", "archive")}
WANTED = {"history-civilizations": "ancient cities, empires, monuments, inventions of the past", "mystery-unsolved": "real unsolved historical mysteries, lost ships, unexplained places (no conspiracy theories)", "science-universe": "planets, space missions, physics and astronomy discoveries", "real-stories-events": "famous real expeditions, disasters, rescues and engineering events that ended before 2010", "business-billionaires": "histories of famous companies, trade routes and industries (not the private lives of living people)", "hidden-world-geography": "extreme, remote or strange real places on Earth"}
STYLE = "You write the narration of a true documentary that people cannot stop listening to. It is spoken by one voice to one listener. Tell a story, never list facts: somebody wants something, something stands in the way, it gets worse, it ends. Short spoken lines of 5 to 20 words, very short ones beside longer ones, words a twelve year old knows. Every line follows from the one before (but, so, then, because of that) and tells something new and concrete that one can picture. A name or a technical word comes with who or what it is. The listener is spoken to now and then ('Now think: ...'). A question only where the next line answers it, at most one in a chapter. Never: greetings, words about the film or the story itself, empty lines such as 'everything changed', a feeling, motive, person, sentence, cause or number that the facts do not give, an unnamed 'explorer', 'traveller' or 'man' made up as a hero, or the words I, my, our. If no person is named in the facts, the story follows the thing itself."


def arr(item: dict[str, Any], lo: int, hi: int) -> dict[str, Any]: return {"type": "array", "items": item, "minItems": lo, "maxItems": hi}
def obj(**p: Any) -> dict[str, Any]: return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}
LINE = obj(en=STR, quote=STR)


def log(*a: Any) -> None: print(f"[writer {time.strftime('%H:%M:%S')}]", *a, flush=True)


# ------------------------------------------------------------------ topic
REFUSED: list[str] = []      # subjects of the topic bank that could not carry a film; the caller stores them


def fresh_grief(art: dict[str, Any], now: datetime) -> bool:
    """A deadly event of the last eight years, or an unsolved loss or crime of the last thirty, is not yet a story: its facts still change, and its families watch."""
    about = f"{art['title']} {art.get('description', '')}"; years = [int(y) for y in re.findall(r"\b20\d\d\b", about)]
    first = " ".join(x for _, x in art.get("sections", [])[:1])[:1500]; text = f"{about} {first}"
    if years and max(years) > now.year - 30 and re.search(r"disappear|went missing|murder|killing|massacre|shooting|bombing|hijack|abduct|terror", text, re.I): return True          # families still search, and living people are suspected
    deadly = bool(re.search(r"crash|accident|disaster|attack|shooting|bombing|\bwar\b|murder|killing|flood|earthquake|fire\b|sinking|sank|capsiz|stampede|collapse|flight \d", text, re.I))
    return bool(years) and deadly and (max(years) > now.year - 8 or max(years) > now.year - 25 and bool(re.search(r"\b(killed|died|dead|deaths?|deadly|drowned)\b", text, re.I)) and not re.search(r"no (one|deaths|fatalities)|nobody (was killed|died)", text, re.I))


CRUEL = re.compile(r"cannibal|anthropophag|human (flesh|meat)|(ate|eat|eating) (the )?(dead|hearts|bodies|corpses)|meat of the dead|eating (?:\w+ ){0,6}(?:corpses|bodies|remains|dead|died)|survival cannib|suicide|(killed|hanged|hanging) (him|her)self|\brap(e|ed|ist)\b|sexual|tortur|genocid|behead|decapitat|dismember", re.I)      # not for all ages, and every platform holds such a film back
TRADE = re.compile(r"compan|business|\bbank|money|market|found(ed|er)|factory|brand|invest|product|\bsold\b|\bsales?\b|fraud|price|trade|illion|merchant|patent|industr", re.I)


ACCUSED = re.compile(r"espionage|\bspying\b|backdoors?\b|state security|intelligence agenc|re-education|uyghur|forced labou?r|sanctions?\b|mass surveillance|national security|trade war", re.I)      # a quarrel between states about a living company: only accusations, and no story


def not_for_us(art: dict[str, Any], slug: str) -> str:
    """A subject that a list names but that is no film for everybody, or none for this day."""
    first = f"{art['title']} {art.get('description', '')} " + " ".join(x for _, x in art["sections"][:1])[:4000]
    if m := CRUEL.search(first): return f"not for all ages ({m[0]})"
    if slug == "business-billionaires" and len({m.lower() for m in ACCUSED.findall(first)}) >= 2: return "politics between states, and accusations against a living company"
    if slug == "business-billionaires" and len(TRADE.findall(first)) < 3: return "no story of business"
    return ""


def choose(w: Any, slug: str, history: list[dict[str, Any]], avoided: Any, manual: str = "", bank: tuple[str, ...] = ()) -> list[tuple[dict[str, Any], list[dict[str, str]]]]:
    """Up to three researched subjects, best first. `bank` comes from Wikipedia's categories, already in order of real interest."""
    if manual: names = [manual]
    elif bank:      # Wikipedia's categories wander off now and then, so the model reads the list once before anything is researched
        got = w.json(f"Category of today's documentary: {WANTED.get(slug, slug)}.\n" + "\n".join(f"{i}. {n}" for i, n in enumerate(bank, 1)) + "\n\nbest: the numbers of the 5 subjects that make the best film for this category, the best first. A good one is a single event, expedition, discovery, accident, building, animal or strange place with a true story for all ages: something happened to somebody, it got worse or stranger, and it ended.\nunfit: the numbers of broad or general subjects (such as volcano or natural disaster), countries, states, regions, cities, empires, wars, whole companies without one dramatic turn, lists, people without one adventure, affairs that consist of numbers, laws, courts and accounts (such as a stock market crash or an accounting scandal), fiction, kinds and models of cars, ships, planes, weapons and other products, sports results, religion, current politics, and of tragedies whose court cases still go on.", obj(best=arr({"type": "integer"}, 1, 5), unfit=arr({"type": "integer"}, 0, len(bank))), temperature=0, max_tokens=300)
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
        if why := not_for_us(art, slug): log(f"skipped {art['title']}: {why}"); REFUSED.extend([n] if n in bank else []); continue
        size = sum(len(t) for _, t in art["sections"]); second: list[dict[str, str]] = []; cited = len({R.urlparse(u).netloc for u in art["links"] if R.trusted(u)})
        if any(packs.same_subject(art["title"], str(h.get("subject", ""))) for h in history if h.get("status") not in {"failed_qc", "superseded"} and packs.resting(h)): continue
        c = TopicCandidate(art["title"], slug, art["description"], [{"title": "Wikipedia", "url": art["url"]}, {"title": "Cited", "url": art["url"] + "#References"}], {"storytelling": min(100, 50 + size / 900), "verified_sources": min(100, cited * 14), "visual_potential": 90 if art["coordinates"] else 65})
        if size >= 9000 and cited and evaluate_candidate(c, history)["eligible"]: second = R.second_sources(art)
        if second: out.append((art, second)); log(f"subject {art['title']}: {size} characters, {cited} trusted sites cited")
        else: log(f"skipped {art['title']}: too short, or no trusted second source could be opened"); REFUSED.extend([n] if n in bank else [])
    return out


# ------------------------------------------------------------------ source
SIZE, PARTS = 2600, 6      # letters of one passage, and how many of them make a film: chapters 2 to 7


def pieces(text: str, size: int = SIZE) -> list[str]:
    """A section cut at the ends of its sentences."""
    out = [""]
    for s in re.split(r"(?<=[.!?]) +(?=[A-Z\"“])|\n+", text):
        if len(out[-1]) + len(s) > size and len(out[-1]) > size * .5: out.append("")
        out[-1] = (out[-1] + " " + s).strip()
    if len(out) > 1 and len(out[-1]) < size * .3: tail = out.pop(); out[-1] += " " + tail
    return out


KINDS = {"tells events of the story as they happen": 6, "tells who the people are or how it began": 4, "tells what came after": 3, "explains a cause, a machine or a method": 1, "is not needed for the story": -9}


def passages(w: Any, art: dict[str, Any]) -> list[str]:
    """The passages of the article that tell what happened, in the article's own order, which is nearly always the order of events."""
    every = [(h, x) for h, t in art["sections"] if h != "Introduction" for x in pieces(t) if len(x) > 500]
    if len(every) < PARTS: raise ValueError(f"only {len(every)} passages, too little for a film")
    if len(every) > PARTS:
        got = w.json(f"A film will tell the true story of {art['title']}: {art['sections'][0][1][:600]}\n\nBelow are the passages of an article about it, each with its first words. kind: what the passage does. grips: 1 to 10, how much a listener would hold the breath at what happens in it; technical, legal and business details get 1 to 3.\n" + "\n".join(f"{i}. {h}: {x[:350]!r}" for i, (h, x) in enumerate(every, 1)), obj(**{f"passage{i}": obj(kind={"type": "string", "enum": list(KINDS)}, grips={"type": "integer"}) for i in range(1, len(every) + 1)}), temperature=0, max_tokens=60 * len(every) + 40)
        worth = lambda i: KINDS[got[f"passage{i + 1}"]["kind"]] + max(1, min(10, got[f"passage{i + 1}"]["grips"])); rank = sorted(range(len(every)), key=lambda i: (-worth(i), i)); every = [every[i] for i in sorted(rank[:PARTS])]
    log("passages: " + "; ".join(h for h, _ in every)); return [x for _, x in every]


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
    if CRUEL.search(en): return "not for all ages; leave it out and tell what was done or seen instead"
    if geography.needs_owner(en): return "leave this place out; the owner decides about it"
    if WE.search(re.sub(r"[\"'“].*?[\"'”](?!\w)", "", en)): return "nobody tells this about himself; say who it was, from the facts"
    if packs.VAGUE.search(en): return "it says nothing in particular; name the person, thing, place or number from the facts"
    if EMPTY.search(en): return "an empty phrase, or words about the film itself; tell what happened instead"
    if HOLLOW.match(en): return "every film asks this; say what was seen, done or feared instead"
    return "too long, say it in at most 20 words" if len(en.split()) > 28 else ""


def ground(text: str) -> str:
    """Every question about one part begins with the same words, so the machine reads them once."""
    return f"{STYLE}\n\nThe tone, from another film (its facts are not yours):\n{example()}\n\nSOURCE, the only thing that may be told:\n{text}\n\n"




def new_words(line: str, text: str) -> list[str]:
    """Words of the line that do not stand in the source in any form: most are only plainer words, but an invented detail is always among them."""
    known = stems(text); return [m for m in dict.fromkeys(re.findall(r"[A-Za-z]{4,}", line)) if stems(m) - known]


HARMLESS = set("a an the and or to of in on at by for with massive huge big giant small tiny suddenly sudden slowly quickly quietly silently silent quiet just only simply even still finally now then soon strange heavy long short deep high low old whole dead across through away became turned landed tried into onto off down over without no filled full commercial passenger flight aircraft airplane jet truck car ship boat house building city town river sea ocean ground sky air worker plane pilot man people part parts left took said used big great terrible fast".split())          # plain words that bring no fact with them


def checked(w: Any, lines: list[dict[str, Any]], text: str) -> dict[int, tuple[str, str]]:
    """Second reading: for every line the model first copies the sentence that carries it, then says what the line adds to it, and takes that out.
    Asked only for a list of wrong lines, it either refused plain words or let "frozen ground" in July pass (trial of 31 December 2026). Returns the wrong lines: what is invented, and the line without it."""
    form = obj(**{f"line{i}": obj(proof=STR, adds=STR, right={"type": "boolean"}, fixed=STR) for i in range(1, len(lines) + 1)}); listed = "\n".join(f"{i}. {x['en']}" + (f"  [not words of the source: {', '.join(n)}]" if (n := new_words(x["en"], text)) else "") for i, x in enumerate(lines, 1))
    r = w.json(ground(text) + "Now you are a fact checker. For every line of the script: proof: copy the words of the source that it retells, at most 30, or write none. adds: whatever the line tells that the source does not: a reason or an aim, a feeling, a state of things or weather, a person, spoken words, an event, another order or another doer; write none if it only says the same in plainer words. right: false when the line adds something of that kind or tells it differently; true when it is the source in plainer or more general words (a metal rod for a dipstick, a distant city for a named one), a question, or a thought that claims nothing new. fixed: empty if right; otherwise the same line, a whole and natural sentence in plain words, changed as little as possible so that it tells only what the source says, without abbreviations, codes or long official names. Look above all at the words marked as not from the source.\n\nLINES:\n" + listed, form, temperature=0, max_tokens=200 * len(lines) + 100)
    out = {}
    for i, line in enumerate(lines, 1):
        x = r[f"line{i}"]; adds = str(x["adds"]).strip(); new = re.sub(r" *\[not words.*", "", str(x["fixed"])).strip(); words = re.findall(r"[a-z]+", adds.lower())
        if x["right"] and (not new or new == line["en"].strip() or not new_words(line["en"], text)) or words and set(words) <= HARMLESS: continue
        out[i] = ((adds if adds.lower() not in ("", "none") else "the source tells it differently")[:160], new)
    return out


def repaired(line: dict[str, Any], new: str, text: str, allowed: set[str], source: str) -> dict[str, Any] | None:
    """The checker's own small repair, taken when it is a plain sentence that brings no new words."""
    x = {**line, "en": new}; return x if len(new.split()) > 3 and new != line["en"] and set(new_words(new, text)) <= set(new_words(line["en"], text)) and not re.search(r"\b[A-Z]{3,}", new) and not line_faults(x, allowed, source) else None


def told(line: dict[str, Any], before: list[dict[str, Any]]) -> bool:
    """Has the film said this already? The same wording, or the same figures about the same thing. The opening may point at what is told later (`tease`)."""
    plain = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower()); a = plain(line["en"]); names = {x for x in a.split() if len(x) > 4}
    return any(packs.retold(line["en"], o["en"]) or packs.SequenceMatcher(None, a, plain(o["en"])).ratio() > .68 or (not o.get("tease") and (n := R.numbers(line["en"])) and n <= R.numbers(o["en"]) and len(names & set(plain(o["en"]).split())) >= .6 * max(1, len(names))) for o in before)


def stems(text: str) -> set[str]: return {x[:5] for x in re.findall(r"[a-z]{4,}", text.lower())} - {"with", "that", "this", "from", "have", "were", "they", "their", "there", "which", "then", "than", "into", "when", "what", "been", "about", "after", "befor"}


def plainly_there(line: dict[str, Any], text: str) -> bool:
    """Most words of the line stand close together in the source. The model as a checker refuses such lines now and then; figures and names were looked at before."""
    a = stems(line["en"]); s = [stems(x) for x in re.split(r"(?<=[.!?])\s+", text)]; return len(a) > 2 and any(len(a & (x | y)) >= .75 * len(a) for x, y in zip(s, s[1:] or s))


def retold(line: dict[str, Any], before: list[dict[str, Any]]) -> bool:
    """Said already in other words: nearly all it says stands in one line or two neighbours."""
    a = stems(line["en"]); s = [stems(x["en"]) for x in before if not x.get("tease")]; return len(a) > 3 and any(len(a & (x | y)) >= .8 * len(a) for x, y in zip(s, s[1:] or s))


def answers_nothing(line: dict[str, str], previous: dict[str, str] | None) -> bool:
    """"No, ..." and "Yes, ..." make sense only straight after a question."""
    return bool(re.match(r"(yes|no),", line["en"].strip(), re.I)) and not (previous and previous["en"].strip().endswith("?"))


def asks(line: dict[str, str]) -> bool:
    return line["en"].strip().endswith("?")


def count(lines: list[dict[str, Any]]) -> int: return sum(len(x["en"].split()) for x in lines)


NOBODY = re.compile(r"(?:(?:And|But|So|Then|Now|Later),? )?(?:He|She|His|Her|They|Their)\b", re.I)          # on 1 January 2027 a chapter said "he" for a dead climber, and a Short gave his death to another man who lives


def mend(w: Any, lines: list[dict[str, Any]], text: str, before: list[dict[str, Any]], title: str, lo: int, start: bool = False, names: str = "", later: tuple[dict[str, Any], ...] = ()) -> list[dict[str, Any]]:
    """One chapter or Short, in English, until every line is sourced and says something new. Good lines stay, a line that stays wrong goes."""
    allowed, source, passed = R.numbers(text), f"{text} {title} {names}".lower(), set(); known = lambda i: before + lines[:i]; grown = 0
    for attempt in range(5):
        for x in lines: x["en"] = re.sub(r"^Now think: *(\w)", lambda m: m[1].upper(), x["en"].strip()) if any("now think" in o["en"].lower() for o in before) else x["en"].strip()
        faults: dict[int, str] = {}
        for i, x in enumerate(lines, 1):
            if told(x, known(i - 1)) or retold(x, known(i - 1)): faults[i] = "already told"
            elif later and (told(x, list(later)) if i > 1 else False): faults[i] = "a later chapter says it in the same words; say it shorter and in other words"
            elif answers_nothing(x, (known(i - 1) or [None])[-1]): faults[i] = "it answers a question that nobody asked"
            elif asks(x) and (asks((known(i - 1) or [{"en": ""}])[-1]) or sum(map(asks, known(i - 1))) > .15 * len(before + lines)): faults[i] = "too many questions; tell what happened"
            elif i == 1 and NOBODY.match(x["en"]): faults[i] = "nobody knows yet who that is; begin with the name of the person from the source"
            elif i == 1 and start and (hook := everyday.weak_hook({"en": x["en"], "ur": ""})): faults[i] = hook
            elif x["en"] not in passed and (why := line_faults(x, allowed, source)): faults[i] = why
        fresh = [i for i, x in enumerate(lines, 1) if i not in faults and x["en"] not in passed]
        if fresh:
            wrong = checked(w, [lines[i - 1] for i in fresh], text)
            for k, i in enumerate(fresh, 1):
                old = lines[i - 1]
                if k in wrong and not plainly_there(old, text):
                    why, new = wrong[k]; better = repaired(old, new, text, allowed, source)
                    if better and not told(better, [*known(i - 1), *(later if i > 1 else ())]) and not (i == 1 and start and everyday.weak_hook({"en": new, "ur": ""})): log(f"repaired: {old['en']} -> {new}"); lines[i - 1] = better; passed.add(new)
                    else: faults[i] = f"not in the source: {why}"
                else: passed.add(old["en"])
        if faults: log("rewrite:", "; ".join(f"{lines[i - 1]['en']} ({y})" for i, y in faults.items())[:700])
        good = [x for i, x in enumerate(lines, 1) if i not in faults]; short = lo - count(good)
        if attempt == 4 or not faults and (short <= 10 or grown > 1): lines = good; break
        ask = ground(text) + f"What the listener heard before: {' '.join(x['en'] for x in before[-5:]) or 'nothing'}\nThis part of '{title}':\n"
        if faults and attempt < 2 or start and 1 in faults and attempt < 4:
            bad = sorted(faults); numbered = "\n".join(f"{i}. {'(write this one)' if i in faults else x['en']}" for i, x in enumerate(lines, 1))
            got = w.json(ask + numbered + "\n\nWrite the missing lines, in this order, so that each fits between its neighbours and tells something of the source that is not told yet:\n" + "\n".join(f"line {i}, refused before: {lines[i - 1]['en']} ({faults[i]})" for i in bad), obj(lines=arr(LINE, len(bad), len(bad))), temperature=.5 + .1 * attempt, max_tokens=900)["lines"]
            for i, x in zip(bad, got): lines[i - 1] = x
            continue
        lines = good
        if lo - count(lines) > 10:
            grown += 1; more = max(1, min(4, round((lo - count(lines)) / 13))); numbered = "\n".join(f"{i}. {x['en']}" for i, x in enumerate(lines, 1))
            got = w.json(ask + (numbered or "(nothing yet)") + f"\n\nIt is too short. Write {more} more line(s) of 10 to 18 words with things of the source that are not told yet. after: the number of the line that each new one follows, in the order in which things happened.", obj(lines=arr(obj(en=STR, quote=STR, after={"type": "integer"}), more, more)), temperature=.6, max_tokens=700)["lines"]
            for x in sorted(got, key=lambda x: -x["after"]): lines.insert(max(1 if start else 0, min(len(lines), x["after"])), {"en": x["en"], "quote": x.get("quote", "")})
    return lines


def example() -> str:
    """Two chapters of a script written by hand: a small model learns the tone from hearing it, not from rules."""
    f = letters.PACKS / "kodak-invented-its-own-end.json"; p = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"chapters": []}
    return "\n".join(" ".join(x["en"] for x in c["lines"]) for c in p["chapters"][1:3])


def hooks(w: Any, art: dict[str, Any], story: str, names: str) -> list[dict[str, Any]]:
    """First sentences for the film and its Shorts, best first. Asked for a whole opening at once, the model began with "A technician found a broken sensor"."""
    got = w.json(ground(story) + f"Write 6 different first sentences for a video about {art['title']} that make a stranger stop scrolling. The first three tell the central event itself, the reason why the world still remembers this story, each in another way; the other three tell the strangest other things. Each tells one true thing of the source that sounds impossible, terrible or absurd, whole and clear for somebody who knows nothing: 7 to 14 plain words, a doer and a deed, no date, no name except a world-famous one, no technical word, no question. The first words are the deed or the danger itself. Never tell how it ends or whether anybody was saved." + (" " + opening()).rstrip() + " In the manner of: Survivors on a frozen mountain had to eat their dead friends. A man sold the Eiffel Tower, twice. quote: the exact words of the source, at most 20, that prove it.", obj(lines=arr(LINE, 7, 7)), temperature=.8, max_tokens=600)["lines"]
    allowed, source = R.numbers(story), f"{story} {art['title']} {names}".lower(); heard = [x["en"] for x in got]; got = [{**x, "heart": k < 3} for k, x in enumerate(got)]; good = [x for x in got if not everyday.weak_hook({"en": x["en"], "ur": ""}) and not line_faults(x, allowed, source) and not asks(x)]
    wrong = checked(w, good, story) if good else {}; good = [y for i, x in enumerate(good, 1) if (y := x if i not in wrong or plainly_there(x, story) else repaired(x, wrong[i][1], story, allowed, source)) and not everyday.weak_hook({"en": y["en"], "ur": ""})]
    if not good: raise ValueError("no first sentence that the source supports")
    order = w.json("Which of these first sentences makes most people stop scrolling, because it is the hardest to believe? Order all numbers, the strongest first.\n" + "\n".join(f"{i}. {x['en']}" for i, x in enumerate(good, 1)), obj(order=arr({"type": "integer"}, len(good), len(good))), temperature=0, max_tokens=60)["order"] if len(good) > 1 else [1]
    best = [good[i - 1] for i in dict.fromkeys([*order, *range(1, len(good) + 1)]) if 1 <= i <= len(good)]; best.sort(key=lambda x: not x["heart"]); best = [{"en": x["en"], "quote": x["quote"]} for x in best]          # what the film is about comes before its odd details
    log("first sentences:", " | ".join(x["en"] for x in best), "; refused:", " | ".join(x for x in heard if x not in [b["en"] for b in best])); return best


def write_story(w: Any, art: dict[str, Any], texts: list[str]) -> list[dict[str, Any]]:
    """Chapters 2 to 7 retell one passage each, in the order of events; the opening is written last, when the strangest moment is known."""
    chapters: list[dict[str, Any]] = []; before: list[dict[str, Any]] = []; intro = art["sections"][0][1][:1500]; names = intro + " " + " ".join(texts)
    for k, text in enumerate(texts, 2):
        owed = max(0, 78 * (k - 2) - count(before)); place = "the beginning: who these people are and what they wanted" if k == 2 else "the end: how it ended for the people of the story and what is left of it, with a quiet last thought" if k == 7 else "the middle: it gets worse, stranger or bigger"
        got = w.json(ground(text) + f"Told so far: {' '.join(x['en'] for x in before[-12:]) or 'nothing yet'}\n\nRetell the source as chapter {k} of 7 of a film about {art['title']}, {place}. 7 lines, 85 to 95 words together, in the order in which things happened. Take what one can picture: what people did, saw and said, the danger, the numbers that surprise. Leave out exact clock times, codes, abbreviations, model names, organisations and everything told so far. If this part goes back in time, the first line says so (\"To understand it, go back to the evening before.\"); otherwise the first line is a turn or an odd true detail that follows from what was told; every line follows from the one before, and people are named with who they are." + (" The last line leaves something open that makes one need the next chapter." if k < 7 else "") + " quote: the exact words of the source, at most 20, that prove the line; empty for a thought or a question. title_en: 2 to 5 words.", obj(title_en=STR, lines=arr(LINE, 6, 8)), temperature=.6, max_tokens=1100)
        lines = mend(w, got["lines"], text + "\n(About it: " + intro[:500] + ")", before, art["title"], 78 + min(14, owed), names=names)
        if len(lines) < 3: raise ValueError(f"chapter {k} has only {len(lines)} lines that the source supports")
        before += lines; chapters.append({"key": f"c{k}", "title_en": got["title_en"], "lines": lines, "text": text}); log(f"chapter {k}, {count(lines)} words:", " ".join(x["en"] for x in lines))
    story = intro + "\n" + " ".join(x["en"] for x in before); first_lines = hooks(w, art, story, names)
    got = w.json(ground(story) + f"This is the whole film about {art['title']}. Now write its opening, chapter 1 of 7: 6 or 7 lines, 75 to 85 words. The first line is: {first_lines[0]['en']} The second line is another true thing that makes it stranger. Then the moment of the greatest danger or surprise, seen from inside, but not how it ends. The last line but one hints at something odd that comes only at the end of the film. The last line takes us back to where it all began. quote: the exact words of the source, at most 20, that prove the line. title_en: 2 to 5 words.", obj(title_en=STR, lines=arr(LINE, 6, 7)), temperature=.7, max_tokens=1000)
    first = mend(w, [first_lines[0], *(got["lines"] if not told(got["lines"][0], first_lines[:1]) else got["lines"][1:])], story, [], art["title"], 72, start=True, names=names, later=tuple(before)); log(f"chapter 1, {count(first)} words:", " ".join(x["en"] for x in first))
    if len(first) < 3: raise ValueError("no opening that the source supports")
    return [{"key": "c1", "title_en": got["title_en"], "lines": first, "text": story, "hooks": first_lines[1:]}, *chapters]


def write_shorts(w: Any, art: dict[str, Any], chapters: list[dict[str, Any]]) -> list[dict[str, Any]]:
    story = " ".join(x["en"] for c in chapters for x in c["lines"]); ready = chapters[0].pop("hooks", []); shorts = []; names = " ".join(c["text"] for c in chapters)
    ideas = w.json(ground(story) + f"Write 6 independent vertical Shorts of 35 to 45 seconds about {art['title']}. Each must work alone, tell a different true mini-story or surprising fact from beginning to end, and must not be a cut-down version or recap of the main film. Give each 8 lines and 95 to 105 words. The first line is its hook." + "".join(f" Short {k} begins with: {x['en']}" for k, x in enumerate(ready[:6], 1)) + (" Create a distinct hook for any Short without a supplied opening." if len(ready) < 6 else "") + " Name the subject by the third line. Use a concrete detail or number to build tension. Reveal the outcome only in the last two lines. End with a thought or a question worth answering. quote: empty. title_en: 4 to 9 English words, curious and accurate.", obj(shorts=arr(obj(title_en=STR, lines=arr(LINE, 7, 9)), 6, 6)), temperature=.6, max_tokens=4200)["shorts"]
    for k, s in enumerate(ideas):
        lines = mend(w, s["lines"], story, [], art["title"], 92, start=True, names=names); log(f"short {k + 1}, {count(lines)} words: {s['title_en']}:", " ".join(x["en"] for x in lines))
        lines = longer(lines, chapters)
        if count(lines) < 70: raise ValueError(f"Short {k + 1} has only {count(lines)} words that the source supports")
        shorts.append({"slug": re.sub(r"[^a-z0-9]+", "-", s["title_en"].lower()).strip("-")[:50] or f"short-{k + 1}", "title_en": s["title_en"], "lines": lines, "text": names})
    return shorts


ABOUT = re.compile(r"\b(about|around|estimated|roughly|approximately|nearly|almost|up to)\b", re.I)


def sourced(parts: list[dict[str, Any]], second: list[dict[str, str]]) -> list[dict[str, Any]]:
    """The lines that a sentence of the source proves word for word, as the list of facts of the film; every part gets its sources."""
    facts: list[dict[str, Any]] = []
    for p in parts:
        text = p.pop("text"); used: set[str] = set()
        for x in p["lines"]:
            quote = str(x.pop("quote", "")).strip()
            if len(quote.split()) < 3 or not R.quote_holds(x["en"], quote, text): continue
            src = ["wiki"] + [f"src{n + 1}" for n, s in enumerate(second) if R.also_in(x["en"], s.get("text", ""))]; used |= set(src)
            if not any(packs.SequenceMatcher(None, x["en"].lower(), f["claim"].lower()).ratio() > .72 for f in facts): facts.append({"id": len(facts) + 1, "claim": x["en"], "quote": quote, "sources": src, "status": "estimate" if ABOUT.search(quote) else "established"})
        p["sources"] = sorted(used or {"wiki"})
    return facts


# ------------------------------------------------------------------ 3D scene plan
def data_shots(art: dict[str, Any], w: Any, facts: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Map, timeline and chart built only from verified coordinates, years and figures."""
    out: dict[str, dict[str, Any]] = {}; by = {f["id"]: f for f in facts}
    if art["coordinates"]:
        name = art["title"].split("(")[0].split(",")[0].strip()[:28]; lat, lon = art["coordinates"]; out["map3d"] = {"center": [lat, lon], "span": 26, "markers": [{"label": name, "lat": lat, "lon": lon, "main": True}]}
    dated = [f for f in facts if re.search(r"\b(1[0-9]{3}|20[0-2][0-9]|[1-9][0-9]{2,3} BCE?)\b", f["claim"])]
    if len(dated) < 3:          # the story has few years: the article has more
        lines = [s.strip() for _, x in art["sections"] for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", x) if re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b", s) and 30 < len(s) < 260][:24]
        dated = [*dated, *({"id": 1000 + i, "claim": s, "quote": s, "status": "established"} for i, s in enumerate(lines))]; by |= {f["id"]: f for f in dated}
    if len(dated) >= 3:
        ev = w.json(f"Choose 3 or 4 key dated events for a timeline. year: digits only as in the fact. label: 2 to 4 English words. fact: the fact number.\nEach event has another year.\n{show(dated)}", obj(events=arr(obj(year=STR, label=STR, bce={"type": "boolean"}, fact={"type": "integer"}), 3, 4)), temperature=.1, max_tokens=500)["events"]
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
OPENINGS = {"number": "Open on the biggest true number of the facts.", "question": "Open with a question about the strangest fact that nobody can leave unanswered.", "scene": "Open inside one moment: what happens, what is seen or heard, as the facts tell it."}


def opening() -> str:
    """How the next script begins: the kind of first sentence that kept most viewers, or the one whose turn it is to be tested."""
    try: kind = json.loads((Path(__file__).resolve().parents[1] / "data" / "doc_v2" / "growth.json").read_text())["next_film"]["hook_kind"]
    except (OSError, ValueError, KeyError, TypeError): return ""
    return OPENINGS.get(kind, "")


def fill(w: Any, art: dict[str, Any], chapters: list[dict[str, Any]], least: int = 520) -> None:
    """A story that came out too short grows where it is shortest, from the same passage, instead of being thrown away after hours of work."""
    for _ in range(4):
        if sum(count(c["lines"]) for c in chapters) >= least: return
        c = min(chapters[1:], key=lambda c: (c.get("grown", 0), count(c["lines"]))); k = chapters.index(c); c["grown"] = 1; others = [x for i, o in enumerate(chapters) if 0 < i < k for x in o["lines"]]; after = [x for o in chapters[k + 1:] for x in o["lines"]]
        c["lines"] = mend(w, c["lines"], c["text"], others, art["title"], count(c["lines"]) + 38, names=" ".join(o["text"] for o in chapters), later=tuple(after)) or c["lines"]
    for c in chapters: c.pop("grown", None)


LEANS = re.compile(r"(?:He|She|It|They|His|Her|Its|Their|This|That|These|Those|But|So|Then|And|Now|Go back)\b")          # such a line means nothing without the one before it


def longer(lines: list[dict[str, Any]], chapters: list[dict[str, Any]], least: int = 92) -> list[dict[str, Any]]:
    """A Short with too few words takes the next true lines of the chapter that it is closest to, before its last line."""
    mine = stems(" ".join(x["en"] for x in lines))
    for c in sorted(chapters[1:], key=lambda c: -len(mine & stems(" ".join(x["en"] for x in c["lines"])))):
        for x in c["lines"]:
            if count(lines) >= least: return lines
            if not asks(x) and not LEANS.match(x["en"]) and not told(x, lines) and not retold(x, lines): lines = [*lines[:-1], dict(x), lines[-1]]
    return lines


def shorten(chapters: list[dict[str, Any]], most: int = packs.MOST - 10) -> None:
    """A film that got too long loses lines that nothing else needs, from its longest chapters."""
    while sum(packs.words(c["lines"]) for c in chapters) > most:
        free = [(packs.words(c["lines"]), packs.words([c["lines"][i]]), c, i) for c in chapters for i in range(1, len(c["lines"]) - 1) if len(c["lines"]) > 4 and not asks(c["lines"][i]) and not asks(c["lines"][i - 1]) and not LEANS.match(c["lines"][i + 1]["en"])]
        if not free: return
        _, _, c, i = max(free, key=lambda f: f[:2]); del c["lines"][i]


def tidy(chapters: list[dict[str, Any]]) -> None:
    """Take out the single lines for which the whole story would be refused in the end: told twice, or saying nothing. The first line of the film stays, and what repeats it goes."""
    told_so_far: list[str] = []
    for k, c in enumerate(chapters):
        later = [x["en"] for o in chapters[k + 1:] for x in o["lines"]] if k == 0 else []; kept = []
        for i, x in enumerate(c["lines"]):
            hook = k == 0 and i == 0
            if k and not kept and NOBODY.match(x["en"]) and len(c["lines"]) - i > 1: log("left out, nobody is named:", x["en"]); continue
            if not hook and (packs.VAGUE.search(x["en"]) or any(packs.retold(a, x["en"]) for a in told_so_far) or any(packs.retold(x["en"], b) for b in later)) and len(c["lines"]) - i + len(kept) > 3: log("left out:", x["en"]); continue
            kept.append(x); told_so_far.append(x["en"])
        c["lines"] = kept


def build(w: Any, slug: str, art: dict[str, Any], second: list[dict[str, str]]) -> dict[str, Any]:
    """The story in English first, passage by passage as the source tells it and checked line by line; then the way people say it here (`hindustani`).
    Writing three spellings at once from a list of loose facts was more than a free model can do: from 27 to 31 December 2026 it finished nothing."""
    chapters = write_story(w, art, passages(w, art)); tidy(chapters); fill(w, art, chapters); tidy(chapters); shorts = write_shorts(w, art, chapters); story = " ".join(x["en"] for c in chapters for x in c["lines"])
    plan = w.json(f"A documentary about {art['title']} tells this:\n{story}\n\ntitle_en: a gripping but honest English title of 4 to 9 words that names the subject. summary_en: two sentences. keywords: 6 English search phrases. lead_name: the one man whom the film follows most, by the word with which the text calls him, or empty. lead_who: engineer for a man in working or office life, commander for an older man who leads, villager for a man of the countryside, none for a woman, a group, a child, a thing, or anybody who lived before 1900.", obj(title_en=STR, summary_en=STR, keywords=arr(STR, 6, 6), lead_name=STR, lead_who={"type": "string", "enum": ["engineer", "commander", "villager", "none"]}), temperature=.4, max_tokens=500)
    facts = sourced(chapters + shorts, second)
    if len(facts) < 8: raise ValueError(f"only {len(facts)} lines with a word for word source")
    for f in art.get("wikidata", {}).get("facts", []): facts.append({"id": len(facts) + 1, **f, "sources": ["wikidata", "wiki"], "status": "established"})
    title_hi = hindustani.speak(w, chapters + shorts, plan["title_en"], art["title"])
    shorten(chapters)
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
    host = lambda u: R.urlparse(u).netloc.removeprefix("www."); sources = [{"id": "wiki", "title": f"Wikipedia: {art['title']}", "url": art["url"]}] + [{"id": f"src{i + 1}", "title": f"{host(s['url'])}: {s['title']}"[:120], "url": s["url"]} for i, s in enumerate(second)] + ([{"id": "wikidata", "title": f"Wikidata: {art['title']}", "url": f"https://www.wikidata.org/wiki/{art['wikidata']['qid']}"}] if art.get("wikidata", {}).get("qid") else [])
    return {"id": re.sub(r"[^a-z0-9]+", "-", plan["title_en"].lower()).strip("-")[:60], "subject": art["title"], "category_slug": slug, "title_en": plan["title_en"], **({"title_hi": title_hi} if title_hi else {}), "summary_en": plan["summary_en"], "keywords": [art["title"], *plan["keywords"]], "sources": sources, "facts": [{k: f[k] for k in ("claim", "quote", "sources", "status")} for f in facts], "chapters": chapters, "shorts": shorts, "origin": "local_model", **({"cast": [{"name": plan["lead_name"].strip(), "who": plan["lead_who"]}]} if plan.get("lead_who") in ("engineer", "commander", "villager") and plan.get("lead_name", "").strip() and plan["lead_name"].strip() in story else {})}


def write_new_pack(data: Path, day: dict[str, Any], now: datetime, episode: dict[str, Any] | None = None, writer: Any = None, until: float | None = None) -> dict[str, Any]:
    """Return one validated pack: one subject, one whole story."""
    from documentary_v2 import topic_bank
    from documentary_v2.llm import Writer
    from documentary_v2.weekly_planner import WeeklyPlanner
    history, everything = load_topic_history(data / "topics.json"), packs.load_all(data / "packs"); planner = WeeklyPlanner(data / "weekly_schedule.json"); errors = []
    with (writer or Writer(until)) as w:
        slug = (episode or day)["category_slug"]; chosen = episode["material"]["article"]["title"] if episode else day["manual_topic"].strip() if day.get("use_manual_topic") else ""
        for art, second in choose(w, slug, history, planner.is_avoided, chosen, tuple(t["title"] for t in topic_bank.next_subjects(data, slug, avoided=planner.is_avoided))):
            try:
                log(f"researching {art['title']}"); art["wikidata"] = knowledge.look_up(art)
                pack = everyday.mixed_pack(build(w, slug, art, second)); used = {s for c in pack["chapters"] + pack["shorts"] for s in c["sources"]} | {s for f in pack["facts"] for s in f["sources"]}
                pack["sources"] = [s for s in pack["sources"] if s["id"] in used or s["id"] == "src1"]; bad = packs.validate(pack) or [x for x in [packs.duplicate_reason(pack, everything, history)] if x]
                if bad: raise ValueError("; ".join(bad))
                return pack
            except (ValueError, RuntimeError, KeyError) as exc: errors.append(f"{art['title']}: {exc}"); REFUSED.append(art["title"]); log("subject dropped:", errors[-1][:400])
    raise SystemExit("No subject passed research and fact checking today:\n- " + "\n- ".join(errors or ["no eligible subject found"]))
