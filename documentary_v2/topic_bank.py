"""Years of documentary subjects from Wikipedia's own categories. No AI, no key, no cost.

A subject is kept when its article is long, exists in many languages, is really being read, and is neither about a
living person nor about cruelty. `next_subjects` hands out unused ones; kinds that did well with our viewers come first.

    python -m documentary_v2.topic_bank            # refill the bank when a category runs low
"""
from __future__ import annotations

import json
import math
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

from documentary_v2 import geography, packs, rivals, research as R
from documentary_v2.checkpoint_manager import atomic_write_json, utc_now_iso
from documentary_v2.topic_engine import load_topic_history

BANK, KEEP, LOW = "topic_bank.json", 320, 120      # subjects kept per category; refill below LOW
ENOUGH = 15            # fitting articles directly in a category; with fewer, its subcategories are read as well
MIN_BYTES, MIN_LANGUAGES, MIN_READERS = 30_000, 12, 2_500
SEEDS: dict[str, tuple[str, ...]] = {
    "history-civilizations": ("Ancient cities", "Former empires", "Archaeological sites in Egypt", "Archaeological sites in Turkey", "Archaeological sites in Pakistan", "Archaeological sites in Iraq", "Archaeological sites in Iran", "Archaeological sites in Peru", "Archaeological sites in Mexico", "Archaeological sites in Greece", "Maya sites", "Ancient Roman buildings and structures", "World Heritage Sites in India", "World Heritage Sites in Pakistan", "World Heritage Sites in Italy", "World Heritage Sites in China", "Mughal architecture", "Seven Wonders of the Ancient World", "Archaeological cultures of South Asia", "Bronze Age civilizations", "Forts in Pakistan", "Forts in India", "Castles in Germany", "Lost ancient cities and towns", "Ancient inventions", "Trade routes", "Caliphates", "Mausoleums"),
    "mystery-unsolved": ("Maritime incidents involving ghost ships", "Ghost ships", "Missing ships", "Missing aircraft", "Unexplained disappearances", "Undeciphered writing systems", "Undeciphered historical codes and ciphers", "Megalithic monuments", "Stone circles in England", "Lost cities and towns", "Mythical islands", "Phantom islands", "Mythological places", "Out-of-place artifacts", "Archaeological artifacts", "Geoglyphs", "Unsolved problems in astronomy", "Unsolved problems in physics", "Unidentified sounds", "Lost works of art", "Treasure troves", "Lost buildings and structures", "Shipwrecks in the Atlantic Ocean", "Shipwrecks in the Mediterranean Sea", "Rogue wave incidents", "Impact events", "Atmospheric ghost lights", "Curses", "Colossal statues", "Ancient astronomical observatories", "Extinct languages", "Bog bodies", "Mummies", "Ancient mysteries"),
    "science-universe": ("Missions to Mars", "Missions to the Moon", "Missions to Jupiter", "Missions to Saturn", "Missions to Venus", "Apollo program missions", "Space telescopes", "Moons of Jupiter", "Moons of Saturn", "Planets of the Solar System", "Dwarf planets", "Supermassive black holes", "Black holes", "Galaxies", "Nebulae", "Supernovae", "Stellar evolution", "Comets", "Asteroids visited by spacecraft", "Space stations", "Particle accelerators", "Astronomical observatories", "Radio telescopes", "Physical phenomena", "Atmospheric optical phenomena", "Weather hazards", "Elementary particles", "Physical cosmology", "Exoplanets", "Extinction events", "Hypothetical astronomical objects", "Fundamental physics concepts", "Space Shuttle program", "Solar phenomena", "Human spaceflight programs"),
    "real-stories-events": ("Shipwrecks", "Maritime incidents in 1912", "Aviation accidents and incidents caused by pilot error", "Emergency landings", "Airliner accidents and incidents caused by mechanical failure", "Volcanic eruptions", "Natural disasters", "Megathrust earthquakes", "Tsunamis", "Industrial disasters", "Mining disasters", "Nuclear accidents and incidents", "Exploration of Antarctica", "Expeditions from the United Kingdom", "Arctic expeditions", "Voyages of discovery", "Rescue operations", "Famines", "Pandemics", "Gold rushes", "Space accidents and incidents", "Dam failures", "Bridge disasters", "Avalanches", "Great fires", "Urban fires", "Circumnavigators", "Airships", "Survivors of seafaring accidents or incidents", "Prison escapes", "Heists", "Floods in China", "Ocean liners"),
    "business-billionaires": ("Economic bubbles", "Stock market crashes", "Trading companies", "Chartered companies", "Defunct airlines of the United States", "Accounting scandals", "Corporate scandals", "Companies based in Seattle", "Multinational companies headquartered in the United States", "Multinational companies headquartered in Japan", "Multinational companies headquartered in South Korea", "Multinational companies headquartered in Germany", "Multinational companies headquartered in India", "Multinational companies headquartered in Pakistan", "Multinational companies headquartered in China", "Multinational companies headquartered in Switzerland", "Car manufacturers of Germany", "Car manufacturers of Italy", "Car manufacturers of Japan", "Video game companies of Japan", "Fast-food chains of the United States", "Luxury brands", "Watch manufacturing companies of Switzerland", "Aircraft manufacturers of the United States", "Oil companies of the United States", "Conglomerate companies of the United States", "Conglomerate companies of India", "Conglomerate companies of Pakistan", "Product recalls", "Business rivalries", "Diamond mining companies", "Stock exchanges in Asia", "American industrialists", "Currencies of Asia"),
    "hidden-world-geography": ("Volcanoes of Indonesia", "Decade Volcanoes", "Supervolcanoes", "Active volcanoes", "Deserts of Asia", "Deserts of Africa", "Oceanic trenches", "Caves of Mexico", "Limestone caves", "Sinkholes", "Glaciers of Antarctica", "Subglacial lakes", "Lakes of Russia", "Saline lakes", "Endorheic lakes", "Eight-thousanders", "Mountains of Pakistan", "Glaciers of Pakistan", "Waterfalls of South America", "Canyons and gorges of the United States", "Extreme points of Earth", "Remote islands", "Uninhabited islands", "Volcanic islands", "Ghost towns", "Exclusion zones", "Straits", "Ship canals", "Rainforests", "Biosphere reserves", "Seas of the Arctic Ocean", "Marginal seas of the Pacific Ocean", "Former seas", "Coral reefs", "Rock formations", "Hot springs", "Rivers of Asia", "Rivers of Africa", "Islands of the Indian Ocean", "Peninsulas"),
}
# What happens in the coming years: Wikipedia opens these categories for every new year by itself, so nobody has to add a subject.
YEARLY: dict[str, tuple[str, ...]] = {
    "history-civilizations": ("{y} archaeological discoveries",),
    "mystery-unsolved": ("Maritime incidents in {y}", "{y} archaeological discoveries"),
    "science-universe": ("{y} in spaceflight", "Spacecraft launched in {y}", "{y} in outer space", "{y} in science"),
    "real-stories-events": ("{y} natural disasters", "{y} disasters", "{y} earthquakes", "Maritime incidents in {y}", "Aviation accidents and incidents in {y}", "{y} floods", "{y} fires"),
    "business-billionaires": ("{y} in economic history", "{y} mergers and acquisitions", "Companies established in {y}"),
    "hidden-world-geography": ("Volcanic eruptions in {y}", "{y} earthquakes"),
}
HAPPENED = re.compile(r"\b(20\d\d|earthquake|eruption|tsunami|flood\w*|storm|cyclone|hurricane|typhoon|wildfires?|landslide|avalanche|crash|collision|sinking|shipwreck|capsiz\w+|disaster|accident|rescue|discover\w*|eclipse|comet|asteroid|meteor\w*|spaceflight|spacecraft|space (?:probe|mission|telescope|station|shuttle)|(?:lunar|mars|moon|venus|asteroid) (?:mission|lander|orbiter|rover|probe)|lander|orbiter|rover|satellite|mission|expedition|tomb|hoard)\b", re.I)
POLITICS = re.compile(r"\b(strikes?|airstrikes?|wars?|military|navy|naval|army|corvette|frigate|destroyer|missiles?|drones?|troops|invasion|conflict|protests?|elections?|coup|sanctions|tariffs?|drug|traffick\w+|president\w*|minister|government|referendum|terroris\w*|hijack\w*|hostages?|migrants?|refugees?|epstein|outbreak|epidemic|pandemic|(?:football|rugby|soccer|hockey|basketball|baseball|cricket) \w+|(?:city|family|sports|compact) car|record label|music label|talent|news wiki|reference book|streaming|subscription|publishing|piano)\b", re.I)      # new subjects only: still disputed, or no story
SETTLE = 45            # days a new event waits, until its facts and numbers are settled
NOT_A_FILM = re.compile(r"^(list|lists|index|outline|timeline|glossary|history|geography|economy|demographics|culture|bibliography) of|\((?:\d{4} )?(film|album|song|novel|book|tv series|video game|band|disambiguation|magazine)|\bin (popular culture|fiction)\b", re.I)
CRUEL = re.compile(r"massacre|genocide|holocaust|rape|sexual|porn|terror|shooting|bombing|suicide|murder|serial killer|slave|slavery|concentration camp|execution|lynching|hamas|israel|palestin|gaza|ukrain|kashmir|taliban|isis|al-qaeda|9/11|september 11|blasphem|caste", re.I)
SENSITIVE_KINDS = re.compile(r"living|born \d{4}|politician|prophet|religio", re.I)
OTHER_THINGS = re.compile(r"\b(films?|novels?|novella|short story|play by|opera|musical|album|song|single by|band|comics?|character|television|tv series|episode|video game|franchise|actor|actress|singer|musician|composer|footballer|player|athlete|wrestler|writer|author|poet|painter|artist|lawyer|judge|general|admiral|president|monarch|king of|queen of|emperor|prime minister|saint|apostle|theologian|journalist|activist|sovereign state|country in|state of|province of|county|capital (and|city)|species|genus|breed|family of|wikimedia|topics referred|surname|given name|website|academic|university|terrorist|militant|war in|civil war|insurgency)\b", re.I)
# Never filmed, whatever the numbers say: faith and its figures, and hateful people. A narrator on a kids-branded channel must not go near them.
FAITH = re.compile(r"\b(god|gods|goddess|deity|deities|religion|religious|islam\w*|muslim|muhammad|christian\w*|jesus|jewish|judaism|hindu\w*|sikh\w*|buddha|biblical|bible|testament|gospel|scriptures?|quran|torah|holy|sacred|pilgrimage|mosque|church|temple|synagogue|shrine|relig\w*|theolog\w*|spiritual|sect|cult|creed|prayer|afterlife|abrahamic|mytholog\w*|angel|demon|hell|heaven|scientology|mary|ark of|saints?|nazi|hitler|dictator)\b", re.I)
ORDINARY = re.compile(r"(?<!ancient )(?<!ruined )(?<!former )(?<!lost )(?<!abandoned )\b(city|town|capital|municipality|metropolis) (in|of|and)\b|largest city|\b(territory|region|district|prefecture|island country|continent|language|medication|drug|chemical|colou?r|animal|mammal|plant|cat|dog|beverage|newspaper|magazine|concept|theory|philosoph\w*|practice|disorder|disease|political|politics|dynasty|ethnic group|people)\b", re.I)
THING = re.compile(r"\b(ship|warship|liner|vessel|submarine|airship|aircraft|orbiter|spacecraft|spaceflight|probe|rover|mission|expedition|colony|empire|city-state|civili[sz]ation|bridge|tower)\b", re.I)
PERSON = re.compile(r"\((c\. ?|born |died )?\d{1,4}[^)]*\)|\b(businessman|businesswoman|industrialist|magnate|explorer|astronaut|physicist|astronomer|scientist|engineer|officer|navigator|mountaineer|aviator|socialite|queen|princess|prince|sultan|caliph|pharaoh|ruler|founder|leader of|revolutionary|statesman)\b", re.I)


def ask(**q: Any) -> Iterable[list[dict[str, Any]]]:
    """All details of the first fifty results, following Wikipedia's own continuation."""
    more: dict[str, Any] = {}
    for _ in range(12):
        for attempt in range(4):
            try: r = json.loads(R.fetch(R.WIKI + R.urllib.parse.urlencode({"format": "json", "formatversion": 2, "action": "query", "maxlag": 5, **q, **more}))); break
            except (OSError, ValueError):
                if attempt == 3: return
        if "error" in r: print("[topics] Wikipedia:", str(r["error"])[:200]); time.sleep(10); continue
        yield r.get("query", {}).get("pages", [])
        more = r.get("continue", {})
        if not more or "gsroffset" in more: return      # details of these fifty go on, the next fifty are not needed


def found(search: str) -> list[dict[str, Any]]:
    """The fifty most linked articles of one category search, with all we need to judge them, in one or two requests."""
    out: dict[str, dict[str, Any]] = {}
    for page in ask(generator="search", gsrsearch=search, gsrsort="incoming_links_desc", gsrnamespace=0, gsrlimit=50, prop="info|langlinkscount|description|pageviews|categories", pvipdays=30, clcategories="Category:Living people|Category:All disambiguation pages", cllimit=500):
        for p in page:
            d = out.setdefault(p["title"], {"title": p["title"], "bytes": 0, "languages": 0, "readers": 0, "about": "", "bad": False})
            d["bytes"] = p.get("length", d["bytes"]); d["languages"] = p.get("langlinkscount", d["languages"]); d["about"] = p.get("description", d["about"]); d["bad"] |= bool(p.get("categories") or p.get("missing"))
            if p.get("pageviews"): d["readers"] = sum(v or 0 for v in p["pageviews"].values())
    return list(out.values())


def fit(d: dict[str, Any], slug: str = "", new: bool = False) -> bool:
    """`new`: a recent event has a shorter article in fewer languages."""
    if new and (POLITICS.search(d["title"] + " " + d["about"]) or slug != "business-billionaires" and not HAPPENED.search(d["title"] + " " + d["about"])): return False      # a car model is no happening
    size, languages = (20_000, 8) if new else (MIN_BYTES, MIN_LANGUAGES)
    about, both = d["about"], d["title"] + " " + d["about"]
    if not about or FAITH.search(both) or ORDINARY.search(about) or (PERSON.search(about) and slug != "business-billionaires" and not THING.search(about)): return False      # no description: nothing to judge it by
    return not d["bad"] and d["bytes"] >= size and d["languages"] >= languages and d["readers"] >= MIN_READERS and not NOT_A_FILM.search(d["title"]) and not CRUEL.search(d["title"] + " " + d["about"]) and not SENSITIVE_KINDS.search(d["about"]) and not OTHER_THINGS.search(d["about"])


def collect(slug: str, look: Callable[[str], list[dict[str, Any]]] = found, say: Callable[..., None] = print, more: Iterable[str] = ()) -> list[dict[str, Any]]:
    """The most read subjects of one studio category."""
    good: dict[str, dict[str, Any]] = {}
    for seed in dict.fromkeys([*SEEDS[slug], *more]):
        rows = [d for d in look(f'incategory:"{seed}"') if fit(d, slug)]
        if len(rows) < ENOUGH: rows += [d for d in look(f'deepcat:"{seed}"') if fit(d, slug)]      # its subcategories too
        before = len(good)
        for d in rows: good.setdefault(d["title"], {"title": d["title"], "about": d["about"][:90], "kind": seed, "readers": d["readers"], "languages": d["languages"]})
        say(f"[topics] {slug} / {seed}: {len(good) - before} new subjects", flush=True)
    return sorted(good.values(), key=lambda d: -d["readers"])[:KEEP]


def collect_new(slug: str, now: datetime, look: Callable[[str], list[dict[str, Any]]] = found) -> list[dict[str, Any]]:
    """Subjects of this year and the last one. `since` is the day we first saw them; this year's events have to settle first."""
    good: dict[str, dict[str, Any]] = {}
    for year in (now.year, now.year - 1):
        for seed in YEARLY[slug]:
            for d in look(f'deepcat:"{seed.format(y=year)}"'):
                if fit(d, slug, True): good.setdefault(d["title"], {"title": d["title"], "about": d["about"][:90], "kind": seed.replace("{y}", "").strip(), "readers": d["readers"], "languages": d["languages"], "new": True, "since": now.strftime("%Y-%m-%d") if year == now.year or now.month <= 2 else ""})
    print(f"[topics] {slug}: {len(good)} subjects of {now.year - 1} and {now.year}", flush=True); return list(good.values())


def neighbours(rows: list[dict[str, Any]], known: Iterable[str], look: Callable[..., Iterable[list[dict[str, Any]]]] = ask) -> list[str]:
    """Other Wikipedia categories that hold at least two of our most read subjects: where to look when a list runs dry."""
    seen: dict[str, set[str]] = {}; known = set(known)
    for page in look(prop="categories", clshow="!hidden", cllimit=500, titles="|".join(t["title"] for t in sorted(rows, key=lambda t: -t["readers"])[:50])):
        for p in page:
            for c in p.get("categories", []): seen.setdefault(c["title"].split(":", 1)[1], set()).add(p["title"])
    ok = [c for c, who in seen.items() if len(who) > 1 and c not in known and not re.search(r"\d{3}|\b(articles|people|births|deaths|establishments|tourist attractions)\b", c, re.I) and not CRUEL.search(c) and not FAITH.search(c)]
    return sorted(ok, key=lambda c: -len(seen[c]))[:12]


def load(data: Path) -> dict[str, Any]:
    p = data / BANK; return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"updated": "", "topics": {}}


def used_names(data: Path) -> list[str]:
    """Everything filmed or already written; the repeat rule itself (180 days) is checked again before a script is accepted."""
    return [str(h.get("subject") or h.get("topic", "")) for h in load_topic_history(data / "topics.json") if h.get("status") not in ("failed_qc", "superseded")] + [p["subject"] for kind in ("packs", "set_aside") for p in packs.load_all(data / kind)]          # a story that was read and set aside is not written again


def liked(data: Path) -> dict[str, float]:
    """How each kind of subject did with our own viewers, against our average: 0.6 (weak) to 1.7 (strong)."""
    p = data / "performance.json"; rows = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []; by: dict[str, list[float]] = {}
    kind = {t["title"]: t["kind"] for ts in load(data)["topics"].values() for t in ts}; film = {h.get("production_id"): kind.get(str(h.get("subject"))) for h in load_topic_history(data / "topics.json")}
    seen = [{**r, "kind": k} for r in rows if r.get("mode", "main") == "main" and r.get("views") is not None and (k := film.get(r["production_id"]))]
    if len(seen) < 6: return {}
    mean = sum(r["views"] for r in seen) / len(seen) or 1
    for r in seen: by.setdefault(r["kind"], []).append(r["views"])
    return {k: max(.6, min(1.7, (sum(v) + 2 * mean) / (len(v) + 2) / mean)) for k, v in by.items()}      # two average films are mixed in, so one lucky video does not decide


BROAD = re.compile(r"\b(u\.s\. state|state (of|in)|countr(y|ies)|sovereign|microstate|empires?|continent|region|province|capital|city|cities|town|(civil|world) wars?|global conflict|conflict|social media|platform|territor(y|ies)|former state|ad state|civili[sz]ation|dynasty|sociopolitical|peninsula|archipelago|sitcom|tv series|television|film|song|album|novel|theme park)\b", re.I)
A_STORY = re.compile(r"sinking|sank|sunk|disaster|disappear|missing|lost|crash|accident|incident|explosion|expedition|rescue|escape|heist|robbery|fraud|scandal|hoax|mystery|unidentified|unexplained|discover|eruption|collapse|fire\b|flood|shipwreck|survivor|abandoned|ghost|bubble|panic|bankrupt|mission|treasure|curse|deepest|coldest|hottest|cave|crater|sinkhole", re.I)


def tells_a_story(t: dict[str, Any]) -> float:
    """A film needs one thing that happened. Whole countries, empires and wars gave scripts that only listed facts."""
    both = f"{t['title']} {t.get('about', '')}"; return 0.0 if (BROAD.search(str(t.get("about", ""))) or re.search(r"\b(Empire|Wars|U\.S\. state|Paradise)\b|-Hungary", t["title"])) and not A_STORY.search(both) else 1.35 if A_STORY.search(both) else 1.0


def story_factor(t: dict[str, Any], stories: dict[str, float]) -> float:
    """What the kind of story is worth to people who watch channels like ours; 1 for a subject of no known kind."""
    said = f"{t['title']} {t.get('about', '')} {t['kind']}"; return max((f for k, f in stories.items() if rivals.STORIES[k].search(said)), default=1.0)


def next_subjects(data: Path, slug: str, n: int = 14, avoided: Callable[[str], bool] = lambda _: False) -> list[dict[str, Any]]:
    """Unused subjects, best first, never more than two of one kind in a row of suggestions."""
    used = used_names(data); like = liked(data); home = rivals.home_pull(data); stories = rivals.story_pull(data); out: list[dict[str, Any]] = []; kinds: dict[str, int] = {}
    today = datetime.now(timezone.utc); past = lambda day, n: (today - datetime.fromisoformat(day).replace(tzinfo=timezone.utc)).days >= n
    pool = [t for t in load(data)["topics"].get(slug, []) if tells_a_story(t) and (not t.get("refused") or t.get("new") and past(t["refused"], 180)) and (not t.get("since") or past(t["since"], SETTLE)) and not geography.needs_owner(t["title"] + " " + str(t.get("about", ""))) and not avoided(t["title"]) and not any(packs.same_subject(t["title"], u) for u in used)]
    for t in sorted(pool, key=lambda t: -(math.log10(t["readers"] + 10) + .012 * min(t["languages"], 100)) * like.get(t["kind"], 1) * tells_a_story(t) * (1.15 if t.get("new") else 1) * (home if rivals.HOME.search(f"{t['title']} {t.get('about', '')} {t['kind']}") else 1) * story_factor(t, stories)):
        if kinds.get(t["kind"], 0) < 2: out.append(t); kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
        if len(out) == n: break
    return out


def left(data: Path) -> dict[str, int]:
    used = used_names(data); return {s: sum(bool(tells_a_story(t)) and not t.get("refused") and not any(packs.same_subject(t["title"], u) for u in used) for t in load(data)["topics"].get(s, [])) for s in SEEDS}


def refuse(data: Path, title: str) -> None:
    """The article could not carry a film (no second source, too few facts): do not try it every night."""
    b = load(data)
    for rows in b["topics"].values():
        for t in rows:
            if t["title"] == title: t["refused"] = utc_now_iso()[:10]
    atomic_write_json(data / BANK, b)


def stale(data: Path, now: datetime | None = None) -> list[str]:
    """Categories to collect again: running low, or older than half a year (what people read changes)."""
    seen = load(data).get("collected", {}); n = left(data); today = now or datetime.now(timezone.utc); age = lambda s: today - datetime.fromisoformat(seen[s]) if s in seen else timedelta(days=9999)
    return [s for s in SEEDS if age(s) > timedelta(days=180) or (n[s] < LOW and age(s) > timedelta(days=30))]


def refill(data: Path, slugs: list[str]) -> Callable[[], None]:
    """Collect now; the returned function saves on top of the newest state and never loses a known subject."""
    grown = load(data).get("grown", {}); fresh = {s: collect(s, more=grown.get(s, [])) for s in slugs}
    def save() -> None:
        b = load(data)
        for s, rows in fresh.items():
            if len(rows) < 20: print(f"[topics] {s}: only {len(rows)} found, the old list stays"); continue
            b.setdefault("collected", {})[s] = utc_now_iso(); old = {t["title"]: t for t in b["topics"].get(s, [])}; new = {t["title"] for t in rows}
            b["topics"][s] = ([{**t, **({"refused": old[t["title"]]["refused"]} if old.get(t["title"], {}).get("refused") else {})} for t in rows] + [t for k, t in old.items() if k not in new])[:2 * KEEP]
        taken: set[str] = set()
        for s in SEEDS: b["topics"][s] = [t for t in b["topics"].get(s, []) if not (t["title"] in taken or taken.add(t["title"]))]      # one category per subject
        b["updated"] = utc_now_iso(); atomic_write_json(data / BANK, b)
    return save


def add_new(data: Path, slug: str, rows: list[dict[str, Any]]) -> None:
    """New events go on top of the list; a known one keeps the day it was first seen."""
    b = load(data); have = {t["title"]: t for ts in b["topics"].values() for t in ts}
    for t in rows:
        if t["title"] in have: have[t["title"]]["readers"] = t["readers"]
        else: b["topics"].setdefault(slug, []).insert(0, t); have[t["title"]] = t
    b.setdefault("new_collected", {})[slug] = utc_now_iso(); b["updated"] = utc_now_iso(); atomic_write_json(data / BANK, b)


def add_seeds(data: Path, slug: str, names: list[str]) -> None:
    b = load(data); b.setdefault("grown", {})[slug] = list(dict.fromkeys([*b.get("grown", {}).get(slug, []), *names])); b.get("collected", {}).pop(slug, None); atomic_write_json(data / BANK, b)      # looked through in the next run


def main() -> int:
    from documentary_v2.auto_producer import DATA, with_state
    now = datetime.now(timezone.utc); seen = load(DATA).get("new_collected", {})
    for slug in SEEDS:          # once a month: what has happened since
        if slug not in seen or now - datetime.fromisoformat(seen[slug]) > timedelta(days=30):
            rows = collect_new(slug, now); with_state(lambda: add_new(DATA, slug, rows), f"doc-v2: new events for {slug} from Wikipedia")
    want = stale(DATA)
    for slug in want: with_state(refill(DATA, [slug]), f"doc-v2: subjects for {slug} from Wikipedia")      # saved one by one, so a stopped run loses little
    for slug, n in left(DATA).items():      # the list runs dry although it was just collected: open related categories
        b = load(DATA)
        if n < LOW and slug not in stale(DATA):
            names = neighbours(b["topics"].get(slug, []), [*SEEDS[slug], *b.get("grown", {}).get(slug, [])])
            if names: with_state(lambda: add_seeds(DATA, slug, names), f"doc-v2: more places to look for {slug}: {len(names)}")
    print("[topics] unused subjects:", left(DATA)); return 0


if __name__ == "__main__":
    sys.exit(main())
