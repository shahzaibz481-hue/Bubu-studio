"""Who is on the screen: the person a sentence is about stands in the scene in which it is told, with the feeling the words give.

A script names its people in `cast`: [{"name": "Sasson", "who": "engineer"}, ...]. A name without `who` (a woman, a crowd, somebody in clothes
we do not have) only ends the story of the person before: "he" after that name is not our actor. Nobody appears in a film whose people lived
before 1900, because the actors wear shirts. Fire comes only where the words say that something blew up. No numpy, no Blender here.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ACTORS = ("engineer", "commander", "villager")
MOST = {"main": 2, "short": 2}          # shots with a person in one chapter or Short of five
STAGE = {"salt_mine", "laboratory", "workshop", "factory", "modern_city", "archive", "excavation", "mountains", "cave", "cave_jungle", "night_village", "ship_deck", "ocean_ship", "ice_camp", "ice_ship", "lighthouse", "mission_control", "train", "airplane", "rocket", "auction_room", "desert_drive", "radio_dishes", "tulip_field", "canal_town", "castle", "jungle_temple", "clay_army", "desert_pyramid", "gears"}          # places in which a person can stand; not under water, in space or on a chart
CLOSE = {("workshop", 3), ("workshop", 5), ("workshop", 7)}          # views of small things: no room for a person
OUTSIDE = {"ocean_ship", "airplane", "rocket", "factory", "train", "castle"}
FEELING = (("relief", r"found (it|that|them|him)[^.]{0,30}at last|\bmedal\b|came home|\bsaved\b|\balive\b|\brescued?\b|survived"),
           ("fear", r"afraid|\bfear|danger|\bstorm\b|trapped|screams?|\bdark(ness)?\b|\bdead\b|\bdied\b|losing|alone"),
           ("shock", r"suddenly|!|explo|\bbang\b|nowhere|\bgone\b|never guess|could not (believe|see)|disappear|vanish"),
           ("worry", r"\blost\b|not allowed|no market|refus|\bnobody\b|stopped|bankrupt|\bhid\b|forgotten|\bbut\b|cost .{0,20}dearly|\bwhy\b|needs work|missing"),
           ("resolve", r"\btook\b|\bbuilt\b|\bset out\b|\bagain\b|search|decid|\bmade\b|presses|holding|answers|went (down|back)|\bbegan\b"))
SEES = re.compile(r"\bsaw\b|\bseen?\b|look|in front of|before (him|the)|came up|appear|\bway to\b|walk|\bwent\b", re.I)
BANG = re.compile(r"explo(d|s)|blew (up|open|apart)|blown (up|apart)|\bbombs?\b|burst into flames", re.I)
KNOCK = re.compile(r"crash(ed|es)|collid|\bstruck\b|\bslammed\b|hit (an|the) (iceberg|rock|reef|ground|mountain)|\bjolt|earthquake", re.I)
HE = re.compile(r"\b(he|his|him|himself)\b", re.I)


def on() -> bool:
    """`actors` in finer_look.json: the owner said yes on 31 December 2026."""
    p = Path(__file__).resolve().parents[1] / "data/doc_v2/finer_look.json"; return p.is_file() and json.loads(p.read_text(encoding="utf-8")).get("actors") is True


def of_our_time(pack: dict[str, Any]) -> bool:
    """Shirts and trousers: the people of the story lived after 1900. The years of the chapters that name them decide."""
    shown = [c for c in pack.get("cast", []) if c.get("who") in ACTORS]; names = [c["name"] for c in shown]; years = []
    if shown and all(c.get("today") for c in shown): return True          # miners and visitors of our own days, in a story that is also about old times
    for sec in pack["chapters"]:
        text = " ".join(x["en"] for x in sec["lines"])
        if any(re.search(rf"\b{re.escape(n)}\b", text) for n in names): years += [int(y) for y in re.findall(r"\b(1[0-9]\d\d|20\d\d)\b", text)]
    return bool(names) and bool(years) and sorted(years)[len(years) // 2] >= 1900


def feeling(text: str) -> str: return next((name for name, words in FEELING if re.search(words, text, re.I)), "calm")


def follow(pack: dict[str, Any], texts: list[str]) -> list[str]:
    """For each stretch of words the actor it is about, or ''. "He" is the last person named; before any name, the lead."""
    cast = pack.get("cast", []); now = cast[0]["who"] if cast else ""; out = []
    for text in texts:
        found = [(m.start(), c["who"]) for c in cast for m in re.finditer(rf"\b{re.escape(c['name'])}\b", text)] + [(m.start(), None) for m in HE.finditer(text)]; about = ""
        for _, who in sorted(found, key=lambda x: x[0]):
            if who is not None: now = who
            about = about or now
        out.append(about if about in ACTORS else "")
    return out


def cast(pack: dict[str, Any], sections: list[dict[str, Any]], said: list[list[str]]) -> int:
    """Puts actors, blows and fire into the shots of a dressed film; `said` has the words of every shot. Returns how many shots have a person."""
    made = 0; ours = of_our_time(pack); ways = ("front", "side", "behind")
    for c, (sec, words) in enumerate(zip(sections, said)):
        main = c < len(pack["chapters"]); who = follow(pack, words) if ours else [""] * len(words); had = 0; before = -9; was = "calm"
        for j, (shot, text) in enumerate(zip(sec["shots"], words)):
            if shot["scene"] in OUTSIDE | {"moon_ship"} and (BANG.search(text) or KNOCK.search(text)):
                if shot["scene"] == "moon_ship": BANG.search(text) and shot.update(scene="blast", cam=0)
                else: shot["params"] = {**shot["params"], "strike": {"at": .7, "fire": bool(BANG.search(text))}}
                continue
            feel = feeling(text)
            if not who[j] or shot["scene"] not in STAGE or (shot["scene"], shot.get("cam", 0)) in CLOSE or had >= MOST["main" if main else "short"] or j - before < 2: was = feel; continue
            how = "behind" if SEES.search(text) and feel not in ("shock", "relief") and j else ways[(made + c) % 2]
            shot["params"] = {**shot["params"], "person": {"who": who[j], "feel": feel, "was": was if was != feel else "calm", "how": how, **({"left": 1} if made % 2 else {})}}; made += 1; had += 1; before = j; was = feel
    return made
