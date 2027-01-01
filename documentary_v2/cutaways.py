"""Shots that belong to one sentence (film_scenes.py), put into a dressed film where its words ask for them: the airliner and its flight
deck when a flight is told, a page under a hand when a letter, a diary or a book of accounts is spoken of. The words decide, not a list of films."""
from __future__ import annotations

import re
from typing import Any

from documentary_v2 import casting, packs

JET = r"\bjet(liner)?s?\b|boeing|airbus|airliner|cabin crew|\b7[0-8]7\b|DC-10"
OTHER = r"propeller|turboprop|\bElectra\b|biplane|fighter|bomber|helicopter|glider club|world war"          # our aeroplane is a jet for passengers with two engines
GROUND = r"runway|on the ground|landed|landing|touch(ed|es)? down|took off|takes? off|airport|hangar|wheels?\b|parked|crash|wreck"
DECK = (("book", r"handbook|checklist|\bmanual\b|emergency book|\bpages?\b|looked .{0,20}\bup\b"), ("dark", r"screens?|instruments?|gauges?|\balarm|warning|went (black|dark)|no power|lights went"), ("eyes", r"\beyes\b|stared|could not believe"), ("face", r"captain|pilots?\b|first officer|cockpit|controls|radio|asked|thought|decided|knew"))
AIR = r"\bplane\b|aircraft|\bglider\b|\b7[0-8]7\b|\bfeet\b|in the (sky|air)|altitude"
STOP = r"engines?[^.]{0,40}(stopp?|died|dead|fail|quit|silent|went (quiet|out)|shut)|(no|without|lost)( \w+){0,2} (engines?|power|thrust)|ran out of fuel|out of fuel|silence"
BLACK = r"(screens?|instruments?|lights?)[^.]{0,30}(black|dark|out|died|dead|blank)|went (black|dark)"
PAPER = (("emergency", r"emergency (book|manual)|checklist|handbook"), ("account", r"\bledger\b|account books?|\bcheques?\b|\binvoices?\b|the books (did|showed|were)|\bbalance sheet\b|receipts?\b"), ("letter", r"\b(a|the|his|her|this|that|one|last|first) letters?\b(?! of the alphabet)|letters? (from|to|home)\b|\btelegram\b|\bwrote (to|back|home)\b"), ("book", r"\bdiar(y|ies)\b|\bnotebooks?\b|\blogbook\b|\bjournal\b|\bwrote (it |everything |this )?down\b|\bin (his|the|a) book\b|\breport\b"))


def long_ago(film: str) -> bool:
    """Our paper, pens and sleeves are of the last two hundred years."""
    years = sorted(int(y) for y in re.findall(r"\b(1[0-9]\d\d|20\d\d)\b", film)); return not years or years[len(years) // 2] < 1820 or bool(re.search(r"\bB\.?C\b", film))


def jet_story(film: str) -> bool: return len(re.findall(JET, film, re.I)) >= 2 and not re.search(OTHER, film, re.I)


def flight(text: str, sky: str, turn: int) -> dict[str, Any] | None:
    """Where the camera is during this sentence of a flight: in the cockpit, at an engine, or beside the aeroplane. None: it is not in the air."""
    if re.search(GROUND, text, re.I): return None
    dead = bool(re.search(STOP, text, re.I)); feel = casting.feeling(text); p = {"sky": sky} if sky else {}
    for what, words in DECK:
        if re.search(words, text, re.I):
            if what == "dark" and not re.search(BLACK, text, re.I): return {"scene": "cockpit", "cam": 0, "params": p}
            return {"scene": "cockpit", "cam": {"dark": 0, "book": 2, "eyes": 3, "face": 1}[what], "params": {**p, **({"black": 1, "alarm": 1} if what == "dark" else {}), **({"alarm": 1} if dead or re.search(r"alarm|warning|\bbong\b", text, re.I) else {}), "feel": feel if feel != "calm" else "worry"}}
    return {"scene": "above_clouds", "cam": 2 if dead or re.search(r"\bengines?\b", text, re.I) else turn % 2, "params": {**p, **({"stop": 1} if dead else {})}}


def page(text: str) -> str: return next((kind for kind, words in PAPER if re.search(words, text, re.I)), "")


def cut_in(pack: dict[str, Any], sections: list[dict[str, Any]], said: list[list[str]]) -> int:
    """Changes the shots of a dressed film; `said` has the words of every shot. At most one page in a chapter. Returns how many were changed."""
    film = " ".join(x["en"] for c in [*pack["chapters"], *pack.get("shorts", [])] for x in c["lines"]); jet, ancient, made = jet_story(film), long_ago(film), 0
    ours = casting.of_our_time(pack)
    for sec, words in zip(sections, said):
        read = False; who = casting.follow(pack, words) if ours else [""] * len(words); shots = sec["shots"]
        for j, (shot, text) in enumerate(zip(shots, words)):
            new = None; p = shot.get("params") or {}
            if p.get("strike") or shot["scene"] in packs.DATA_SCENES: continue
            if jet and shot["scene"] == "airplane": new = flight(text, p.get("sky", ""), made)
            elif not ancient and not read and j and (kind := page(text)) and not (kind == "emergency" and not jet): new = {"scene": "reading", "cam": made % 2, "params": {"kind": kind, **({"who": who[j]} if who[j] in casting.ACTORS else {}), **({"old": 1} if re.search(r"\b1[0-8]\d\d\b", film) and not re.search(r"\b(19|20)\d\d\b", film) else {})}}; read = True
            if new and not (j and (shots[j - 1]["scene"], shots[j - 1].get("cam")) == (new["scene"], new["cam"]) and new["scene"] != "above_clouds"): shot.pop("params", None); shot.update(new); made += 1
    return made
