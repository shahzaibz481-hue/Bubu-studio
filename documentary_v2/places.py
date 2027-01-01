"""Which modelled 3D place shows what is being told. Plain word rules, no AI; the places are built in scenes.py and scenes_story.py.

A film consists mostly of modelled, moving 3D shots (`SHARE`); photographs of the subject are the evidence between them.
"""
from __future__ import annotations

import functools
import re
from typing import Any

SHARE = .6            # of the shots of every video are modelled 3D, not a picture shown in 3D space
RECENT = 3            # a place of the last three films comes back only when it fits far better than any other, and never from the same side
MIRROR = {"story_set", "diamond", "spy_plane", "secret_base", "black_hole", "infall", "star_orbits", "spacetime", "merger", "radio_dishes", "coins", "laboratory", "hourglass", "mountains", "ocean_ship", "deep_sea", "diving_ball", "moon_ship", "mission_control", "tulip_field", "canal_town", "castle", "jungle_temple", "clay_army", "gears", "old_well", "river_city", "signs", "salt_mine", "lahore_fort", "bone_lake", "cave_jungle", "lighthouse", "ice_ship", "ice_camp", "lifeboat", "airplane", "spacecraft", "excavation", "desert_pyramid", "planet"}      # may also be seen from the other side
SKIES = ("day", "gold", "dusk", "dawn", "night")
OLD = r"\bindus\b|mohenjo|harapp|mesopotam|sumer|babylon|pharaoh|bronze age|b\.?c\.?e?\b"

SECRET = r"area 51|\bU-2\b"          # a story of the aircraft nobody was to know of
FLOWN = r"\bplanes?\b|aircraft|\bpilots?\b|\bflew\b|\bfly(ing)?\b|\bflights?\b|in the sky|\bsky\b"

# name: (words that call it, cameras, may change its sky, the film must also speak of, the film must not speak of)
PLACES: dict[str, tuple[str, int, bool, str, str]] = {
    "ice_ship": (r"pack ice|\b(sea|ships?) froze\b|(stuck|trapped|frozen|held|caught)[^.]{0,30}\bice\b|\bice\b[^.]{0,30}(ship|hull|crush)|crushed|squeez\w+|gripp?(ed|ing)|abandon ship|stayed aboard", 3, True, r"\bships?\b|vessel", ""),
    "ice_camp": (r"\bcamps?\b|snow ?mobile|out of the ice|\btents?\b|sledges?|ice floe|\bsled|explorers?|blizzard|\bcold\b|minus|freez|on (that|the) ice|floating ice|\bslept\b|marched", 3, True, r"antarc|arctic|polar", ""),
    "lifeboat": (r"lifeboats?|rowed|rowing|open boat|small boats?|\boars?\b|survivors?", 3, True, r"\bsea\b|ocean|\bships?\b", r"in space|apollo"),
    "ship_deck": (r"\bdeck\b|\bcrew\b|captain|\bcabin\b|on board|abandoned|nobody on|sailors?|below decks?", 3, True, r"\bships?\b|sailing", r"spacecraft|submarine|in space|apollo"),
    "under_ice": (r"\bdrill|under (the|this|that) ice|beneath (the|this|that) ice|ice core|borehole|kilomet\w+ of ice|metres of ice", 3, False, r"\bdrill|ice core|borehole", ""),
    "deep_sea": (r"submarine|sea ?bed|sea floor|ocean floor|\bwreck|deep sea|underwater|\bsank\b|divers?\b|sunk|\bdepths?\b", 3, False, r"\bsea\b|ocean|\bship", r"antarctic lake"),
    "lighthouse": (r"light ?house|\bkeepers?\b", 3, True, r"light ?house", ""),
    "cave": (r"\bcaves?\b|cavern|underground|\btunnels?\b|\bmines?\b", 3, False, r"\bcaves?\b|cavern|\btunnels?\b|\bmines?\b", r"\bsalt mine"),
    "cave_jungle": (r"jungle|\btrees?\b|forest|clouds?\b|sunlight|\bsun\b|\broof\b", 3, False, r"\bcaves?\b.{0,3000}(jungle|forest|trees)|(jungle|forest|trees).{0,3000}\bcaves?\b", r"\bspace|temple"),
    "tulip_field": (r"tulips?|\bbulbs?\b|flowers?|windmills?|\bfields?\b", 3, True, r"tulip|dutch|holland|netherlands|windmill", ""),
    "canal_town": (r"amsterdam|dutch|holland|haarlem|merchants?|\bcanals?\b|\bhouses?\b|\btown\b|\bstreets?\b|\bcity\b", 3, True, r"amsterdam|dutch|holland|haarlem|netherlands|venice|bruges", OLD),
    "auction_room": (r"auctions?|traders?|taverns?|\bbuyers?\b|bidd|\bsold\b|\bsell(s|er|ers)?\b|raises? a hand|\blowers\b|price is cut|bargain|\bdeals?\b|contracts?", 3, False, r"1[5-8]\d\d", r"\b(19[3-9]\d|20\d\d)\b|" + OLD),
    "coins": (r"guilders?|profits?|\bprices?\b|fortune|dollars|gold coins|bankrupt|\bdebts?\b|\bmoney\b|\brich\b|wealth|\bpaid\b|\bworth\b|shares?\b", 3, False, "", r"black hole|galax|" + OLD),
    "diving_ball": (r"steel ball|bathyscaphe|submersible|\bdiv(ed?|es|ing)\b|kilomet\w+ (down|under)|\bdeeper\b|the bottom\b|pressure|\bdescen", 3, False, r"\bsea\b.{0,200}(deep|bottom)|deep sea|ocean floor|deepest", r"antarctic lake|\bspace"),
    "moon_ship": (r"\bmoon\b|main ship|small ship|astronauts?|oxygen|in space|\bcrew\b|landing", 3, False, r"\bmoon\b.{0,4000}(apollo|astronaut|landing)|(apollo|astronaut|landing).{0,4000}\bmoon\b", ""),
    "mission_control": (r"mission control|houston|engineers?|\bradio\b|\bnasa\b|\bcommands?\b|\bsignals?\b|on earth", 3, False, r"\bspace|nasa|apollo|voyager", ""),
    "rocket": (r"rockets?|\blaunch(ed|es)?\b|lift-?off|blasted off", 3, True, r"nasa|\bspace|missile", ""),
    "spacecraft": (r"spacecraft|space probe|\bprobes?\b|voyager|satellites?|orbiter|space telescope", 3, False, r"\bspace|nasa|planet|satellite", ""),
    "train": (r"\btrains?\b|railways?|railroad|locomotives?|\bstation\b", 3, True, r"railway|railroad|locomotive|\btrains?\b", r"\bsalt mine"),
    "secret_base": (r"\bsign\b|guards?\b|\bbases?\b|\bdesert\b|\bsand\b|\blake\b|\brunway|hangar|nevada|groom|area 51|\bsecrets?\b|\bhidden\b|\bhide\b|workers?|engineers?|cameras?\b|\bbuil[dt]\b|lockheed|\bCIA\b|\bland(ed|ing)\b|on the ground|\btruck\b|aliens?|this place", 5, True, SECRET, ""),
    "spy_plane:u2": (r"\bU-2\b|powers\b|levier|seventy thousand|thin to breathe|wings?\b|missiles?|oxygen|parachute|" + FLOWN, 5, True, SECRET, ""),
    "spy_plane:a12": (r"\bA-12s?\b|SR-71|titanium|speed|\bfast(er)?\b|burning hot|collins|drone|D-21|" + FLOWN, 5, True, r"\bA-12\b|SR-71", ""),
    "spy_plane:f117": (r"F-117|triangle|\bradar\b|invisible|diamond|tacit|bird of prey|flat pieces|stealth|" + FLOWN, 5, True, r"\bF-117\b", ""),
    "spy_plane:mig": (r"\bMiG\b|MiG-\d+|iraqi|soviet fighters?|enemy's|rehearsal|" + FLOWN, 5, True, r"\bMiG\b", ""),
    "airplane": (r"air(craft|liners?|planes?)|\bplanes?\b|\bpilots?\b|\bflights?\b|\bflew\b|cockpit|runways?|\blanded\b", 3, True, r"air(craft|liner|plane)|\bflight\b|\bpilot", r"spacecraft|" + SECRET),
    "workshop": (r"\bcameras?\b|cassette|\bbox\b|his bosses|the bosses|\bbuil[dt]\b|batter(y|ies)|presses the button|\bTV\b|\blens\b|used parts|saved?\b|saving|\bface\b|\bpicture\b|\bidea\b", 9, False, r"first digital camera", ""),
    "salt_mine": (r"\bsalt\b|\bmines?\b|tunnels?|storeys?|\bbridge\b|mosque|\btrain\b|miners?|\broom\b|inside", 7, False, r"\bsalt mine", ""),
    "salt_horses": (r"\bhorses?\b|lick(ed|ing)|\bstones?\b|alexander|soldiers?|\barmy\b", 4, True, r"horses?[^.]{0,60}(lick|salt)|lick[^.]{0,40}(stone|salt|rock)", ""),
    "pink_salt": (r"packet|\bpink\b|lamps?|\bfood\b|tableware|\bdish(es)?\b|kitchen|markets?|\btast(e|ing)\b|your home", 4, False, r"\b(pink|rock|table) salt\b", ""),
    "drying_sea": (r"(was once|ancient|old|dried|that) (a )?sea\b|dried (up|the)|salt was left|million years|evaporat|\bsalt flats?\b|older than", 3, True, r"(sea|ocean|lake)[^.]{0,60}(dried|drying|evaporat)|dried[^.]{0,40}(water|sea|lake)|salt (flats?|desert)|dead sea", ""),
    "lahore_fort": (r"camels?|lahore|\bkings?\b|mughals?|throne|kingdom|punjab|\barmy\b|emperor|palace|\bsikhs?\b|delhi", 3, True, r"lahore", ""),
    "diamond": (r"diamonds?|koh-i-noor|\bstone\b|jewel\w*|sparkl\w*|carats?|\bgems?\b|\bcut\b", 3, False, r"diamond", SECRET),
    "bone_lake": (r"\blake\b|\bbones?\b|skeletons?|skulls?|\bice melt|\bhail\w*|balls of ice", 3, True, r"\blake\b.{0,3000}(human bones|skeletons)|(human bones|skeletons).{0,3000}\blake\b", ""),
    "laboratory": (r"laborator|\blabs?\b|scientists?|bacteria|\bdna\b|\bsamples?\b|microb|virus|chemi(st|cal)|\btest(s|ed)\b|experiment|researchers?", 3, False, "", ""),
    "jungle_temple": (r"jungle|rain ?forest|\bmayan?\b|aztec|temples?|pyramid|angkor|\btowers\b|\bmoat\b|\broots\b", 3, True, r"\bmayan?\b|aztec|temples?\b|pyramid", r"egypt"),
    "clay_army": (r"soldiers?|\barmy\b|\bclay\b|\bfaces?\b|chariots?|horses?|\bpaint(ed)?\b|weapons?|guard", 3, True, r"terra-?cotta|clay soldiers?", ""),
    "gears": (r"\bgears?\b|\bwheels?\b|clockwork|\bclocks?\b|\bmachines?\b|mechanism|\bteeth\b", 3, False, r"\bgears?\b|clockwork|mechanism|\bclocks?\b.{0,3000}\bwheels?\b|\bwheels?\b.{0,3000}\bclocks?\b", r"\bcars?\b|railway|locomotive"),
    "castle": (r"castles?|fortress|\bkings?\b|knights?|siege|\btowers?\b|\bqueen\b|\barmy\b", 3, True, r"castle|fortress|medieval|knight", OLD + r"|terra-?cotta"),
    "night_village": (r"\bvillages?\b|villagers?|\bnights?\b|\btown\b|\bhomes?\b|disappear", 3, False, r"\bvillage|villagers", OLD + r"|jungle|desert|" + SECRET),
    "hourglass": (r"years later|centur(y|ies)|decades|\btime\b|waited|forgotten|years ago|for years", 3, False, "", ""),
    "ocean_ship": (r"\bships?\b|sailed|sailing|voyages?|harbour|\bfleet\b|\bstorms?\b|atlantic|\bat sea\b", 3, True, r"\bships?\b|sailing|sailed", r"spacecraft|pack ice|in space|apollo"),
    "mountains:polar": (r"antarctica?|arctic|\bice\b|glaciers?|\bsnow\b|south pole|mountains?|\bicy\b", 3, True, r"antarc|arctic|polar|glacier", ""),
    "mountains:volcano": (r"volcano\w*|erupt\w*|lava|\bash\b|crater", 3, True, r"volcan|erupt", ""),
    "mountains": (r"mountains?|himalaya\w*|\bpeaks?\b|summit|climb\w*|\bvalley\b|\bforests?\b", 3, True, r"mountain|himalaya|\bsummit|\bforests?\b", r"volcan|antarc|arctic|himalayan? border|diamond|\bsalt mine|" + SECRET),
    "modern_city": (r"\boffices?\b|\bcompany\b|skyscrapers?|new york|headquarters|wall street|investors?|\btoday\b|founders?|\bbanks\b|\bbankers?\b", 3, True, r"(19|20)\d\d", r"tulip|terra-?cotta|angkor|" + SECRET + "|" + OLD),
    "factory": (r"factor(y|ies)|machinery|assembly line|production|industr\w+|\bengines?\b|workers?", 2, False, r"factor(y|ies)|machinery|industr", r"tulip|terra-?cotta|angkor|" + OLD),
    "archive": (r"letters?|\blog\b|last entry|documents?|\breports?\b|newspapers?|investigat\w+|\bcourt\b|\bwrote\b|diar(y|ies)|\bbooks?\b|\brecords?\b|\bwritten\b|scholars?|historians?|\bread\b", 2, False, "", ""),
    "excavation": (r"archaeolog\w+|excavat\w+|\bdug\b|\bburied\b|\bruins?\b|unearth\w*|diggers?|\bdiscover\w+|\bsite\b|heritage", 3, True, r"archaeolog|excavat|unearth", ""),
    "desert_pyramid": (r"pyramids?|egypt\w*|pharaohs?|\bnile\b|\btombs?\b", 3, True, r"egypt|pharaoh", ""),
    "ancient_city": (r"\bcity\b|\bstreets?\b|\bbricks?\b|\bhouses?\b|\bpeople\b|\bmarkets?\b|\bplanned\b|\bwalls?\b", 5, True, OLD, r"egypt|\bsalt mine"),
    "old_well": (r"\bwells?\b|\bpots?\b|(carry|carried|fetch)[^.]{0,30}water", 3, True, OLD, r"\btulip|\bsalt mine"),
    "river_city": (r"\brivers?\b|\bbanks?\b|\bboats?\b|\btrade\b|farming|\bcrops?\b|\bpeople left\b", 3, True, r"\bindus\b|mohenjo|harapp|mesopotam|sumer|babylon", ""),
    "signs": (r"\bsigns?\b|\bseals?\b|\bscript\b|\bwriting\b|written|\bto read\b|undeciphered", 3, False, r"\bindus\b|mohenjo|harapp", ""),
    "drain": (r"\bdrains?\b|\bslabs?\b|covered|\bslope\b|waste water|\bbeneath\b", 3, True, r"\bindus\b|mohenjo|harapp", ""),
    "great_bath": (r"\bbath(s|e|ed|ing)?\b|\bpool\b|\bstairs\b|\bsteps\b|\btanks?\b|bitumen", 3, True, r"great bath", ""),
    "desert_drive": (r"\bjeeps?\b|four-wheel|off-road|\btrucks?\b|\bconvoys?\b|\bpatrols?\b|\bvehicles?\b|\bdr(?:ove|ive|iving) (?:across|through|into|over)\b", 4, False, r"\bdesert\b|sahara|sand dunes", ""),
    "radio_dishes": (r"\bradar\b|radio telescope|antennas?|telescopes?|\bsignals?\b|\bradio\b", 3, True, r"\bradar\b|telescope|radio (waves?|signals?) from", ""),
}
COMMON = {"ocean_ship", "mountains:polar", "mountains", "modern_city", "ancient_city"}      # shown often: a more exact place goes first
OLD_LOOK = {"black_hole", "infall", "star_orbits", "spacetime", "merger", "radio_dishes", "globe", "planet", "ocean_ship", "mountains", "modern_city", "factory", "archive", "excavation", "desert_pyramid", "ancient_city", "drain", "great_bath"}      # places the owner had already seen: only these until data/doc_v2/new_look.json says "approved"
OF_TODAY = {"modern_city", "mission_control", "rocket", "radio_dishes", "spacecraft", "desert_drive"}      # never in a chapter of a story that happened long before them
FILLER = {"hourglass", "archive", "coins", "modern_city", "laboratory"}      # fit many stories, so they only fill up


def split(name: str) -> tuple[str, dict[str, Any]]: scene, _, style = name.partition(":"); return scene, {"style": style} if style else {}


def name_of(shot: dict[str, Any]) -> str: style = (shot.get("params") or {}).get("style"); return f"{shot['scene']}:{style}" if style and f"{shot['scene']}:{style}" in PLACES else shot["scene"]


def cameras(name: str) -> int: return PLACES[name][1] if name in PLACES else 5 if name == "ancient_city" else 3 if name in {"drain", "great_bath", "black_hole"} else 2


def has_sky(name: str) -> bool: return PLACES[name][2] if name in PLACES else name in {"drain", "great_bath"}


@functools.lru_cache(maxsize=4096)
def count(words: str, text: str) -> int: return len(re.findall(words, text, re.I))      # remembered: a long film asks the same of the same text a hundred times


NOWADAYS = r"\b(19[3-9]\d|20\d\d)\b|scientists?|telescopes?"


def long_ago(film: str) -> bool:
    """The story itself lies before about 1930, though its end may tell of our time."""
    return bool(count(r"million years ago", film)) or count(r"\b(1[0-8]\d\d|19[0-2]\d)\b", film) > count(r"\b(19[3-9]\d|20\d\d)\b", film)


def fitting(section: str, film: str, asked: tuple[str, ...] = ()) -> list[tuple[float, str]]:
    """Places for one part of a film, best first: what this part says, then what the script asked for, then what the whole film is about."""
    out = []
    for name in dict.fromkeys([*PLACES, *asked]):
        calls, _, _, need, never = PLACES.get(name, ("$^", 0, False, "", "")); here, all_ = count(calls, section), count(calls, film); wish = name in asked
        barred = need and not count(need, film) or never and count(never, film)
        if barred and (not wish or name in {"modern_city", "factory"}): continue
        if name == "modern_city" and re.search(r"\b1[0-8]\d\d\b", film) and not re.search(r"\b(19|20)\d\d\b", section): continue      # no skyscrapers in the London of 1850, even when the film ends in our time
        if name in OF_TODAY and long_ago(film) and not count(NOWADAYS, section): continue      # no control room on the Titanic, no office towers among the dinosaurs
        if not wish and not here and all_ < 3: continue
        if name == "ocean_ship" and not wish and not here and all_ < 6: continue      # one voyage in a story does not put a ship among camels
        if name == "train" and not here and count(r"\btrains?\b|railway|railroad", film) < 4: continue      # a ship with an old locomotive's engine is no story about trains
        points = 2.0 * min(here, 3) + .25 * min(all_, 8) + (3.5 if wish else 0) - (2.5 if name in FILLER and not wish else 0) + (2.0 if here and name not in COMMON | FILLER else 0)
        if points > 0: out.append((round(points, 2), name))
    if not re.search(PLACES["laboratory"][0] + r"|\bscien|\binvent|\bengineer|chemi|physic|electr", section, re.I): out = rest if len(rest := [x for x in out if x[1] != "laboratory"]) > 1 else out      # only while science is spoken of (owner's wish, 29 December), unless nothing else fits
    return sorted(out, key=lambda x: (-x[0], x[1]))


VIEWS = {"secret_base": ((r"\bsign\b|come any further|may be shot|trespass", 0), (r"hangar|engineers?|lockheed|kelly|\bbuil[dt]\b|workers?|arrived|locked", 2), (r"cameras?\b|guards?\b|hidden|\bhide\b|watch", 3), (r"lake bed|race|along the ground|\bland(ed|ing)\b|rose into|feet sank|float", 4), (r"runway|\bbase\b|groom|map|nevada", 1)), "spy_plane": ((r"from below|looked like fire|far above|so high|overhead|passing", 3), (r"powers|pilot|levier|collins|oxygen|astronaut", 4)), "salt_mine": ((r"mosque", 3), (r"\btrain\b", 4), (r"\bbridge\b|\bpond\b|salt water", 5), (r"\bwall\b|thick|holding|holds|\bhall\b|\broof\b", 6)), "pink_salt": ((r"packet|whose name|himalaya", 0), (r"lamps?|vases?", 2), (r"food|dish|tableware|tast|kitchen", 1)), "salt_horses": ((r"lick", 0), (r"\barmy\b|camp|tired", 2))}          # the camera that shows the very thing that is named


CRAFT = (("f117", r"F-117|triangle|tacit|bird of prey|flat pieces|invisible"), ("mig", r"\bMiG\b|soviet fighter"), ("a12", r"\bA-12s?\b|SR-71|titanium|collins|D-21"), ("u2", r"\bU-2\b|powers\b|levier"))


def craft(words: str, now: str = "u2") -> str:
    """Which secret aircraft is meant: the one named here, else the one the story was with."""
    return next((c for c, rule in CRAFT if re.search(rule, words, re.I)), now)


def view_of(name: str, words: str) -> int | None: return next((cam for rule, cam in VIEWS.get(name, ()) if re.search(rule, words, re.I)), None)


def extras(name: str, section: str, film: str = "") -> dict[str, Any]:
    """Details of a place that follow from the words: money that falls, a jet instead of propellers."""
    if name == "desert_drive": return {"fort": False}          # the fort stands in Cholistan, not in every desert
    if name == "coins": return {"crash": True} if re.search(r"crash|collaps|ruin|worthless|bankrupt|\bfell\b|\blost\b|debt", section, re.I) else {}
    if name == "airplane": return {"style": "jet"} if re.search(r"(19[6-9]|20)\d\d|\bjet\b", section, re.I) or min(re.findall(r"\b(?:1[5-9]|20)\d\d\b", film), default="0") >= "1960" else {}      # a story of 1971 has no propellers in any chapter
    if name == "diamond": return {"cut": "new"} if re.search(r"105|now it sparkled|smaller now|tower of london|still in london", section, re.I) else {}          # before 1852 it had another shape
    if name == "bone_lake": return {"hail": True} if re.search(r"\bhail|balls of ice|stones falling|from above", section, re.I) else {}
    if name == "moon_ship": return {"leak": True} if re.search(r"oxygen|explo|\bbang\b|streaming|blew|\btank\b", section, re.I) else {}
    if name == "jungle_temple": return {"style": "khmer"} if re.search(r"angkor|khmer|cambodia", film or section, re.I) else {}      # never a Maya pyramid in Cambodia
    if name == "auction_room": return {"prize": "bulb" if re.search(r"tulip|bulb", section, re.I) else "book"}
    return {}


def modelled(shot: dict[str, Any]) -> bool: return not shot["scene"].startswith("pic_")


def share(shots: list[dict[str, Any]]) -> float:
    """How much of a video's running time is modelled 3D."""
    length = lambda s: float(s.get("frames") or s.get("weight") or 1); whole = sum(map(length, shots)); return sum(length(s) for s in shots if modelled(s)) / whole if whole else 0.0


# ---------------------------------------------------------------- the picture follows the sentence
LAND = r"\brivers?\b|valley|mountains?|\bhills?\b|mound|\bstood\b|\bnear\b|coast|island|desert|\bbanks?\b|\bsouth|\bnorth|landscape|\bground\b"


def hits(name: str, text: str) -> int: return len(re.findall(PLACES[name][0], text, re.I)) if name in PLACES else len(set(re.findall(r"[a-z]{4,}", name.lower())) & set(re.findall(r"[a-z]{4,}", text.lower())))


def beats(lines: list[dict[str, Any]], n: int) -> list[tuple[float, str]]:
    """The section cut into `n` parts of nearly equal length, each starting with a sentence, or with a new clause of a long one: (line and share of it, its words)."""
    units = [(float(k), x["en"].split()) for k, x in enumerate(lines)]

    def split(i: int, forced: bool) -> bool:
        at, w = units[i]; whole = len(lines[int(at)]["en"].split()); mid = len(w) / 2; stops = [q for q in range(3, len(w) - 2) if w[q - 1][-1] in ",.;:?!"]
        q = min(stops, key=lambda q: abs(q - mid)) if stops else (len(w) + 1) // 2 if forced else 0
        if not q or len(w) < 4: return False
        units[i:i + 1] = [(at, w[:q]), (at + q / whole, w[q:])]; return True
    i = 0
    while i < len(units): i += not (len(units[i][1]) > 12 and split(i, False))
    while len(units) < n and split(max(range(len(units)), key=lambda q: len(units[q][1])), True): pass
    n = min(n, len(units)); size = [len(w) for _, w in units]; best: dict[tuple[int, int], tuple[float, int]] = {(0, 0): (0.0, 0)}; mean = sum(size) / n
    for j in range(1, n + 1):
        for e in range(j, len(units) + 1): best[j, e] = min((best[j - 1, b][0] + (sum(size[b:e]) - mean) ** 2 + (8 if e < len(units) and units[e][0] % 1 else 0), b) for b in range(j - 1, e) if (j - 1, b) in best)
    cuts, e = [], len(units)
    for j in range(n, 0, -1): b = best[j, e][1]; cuts.append((units[b][0], " ".join(" ".join(w) for _, w in units[b:e]))); e = b
    return cuts[::-1]


def shows(shot: dict[str, Any], text: str) -> float:
    """How well a chart, map or landscape belongs to these words."""
    p = shot.get("params") or {}; low = text.lower()
    if shot["scene"] == "terrain": return len(re.findall(LAND, text, re.I))
    names = [p.get("title", ""), *p.get("labels", []), *(e.get("label", "") + " " + e.get("when", "") for e in p.get("events", [])), *(m.get("label", "") for m in p.get("markers", [])), *p.get("highlight", [])]
    score = float(sum(w in low for w in set(re.findall(r"[a-z]{4,}|\d{3,4}", " ".join(names).lower()))))
    return score + (1.5 * len(re.findall(LAND, text, re.I)) if shot["scene"] == "map3d" else 1.5 * len(re.findall(r"\b1?\d{3}\b|\b20\d\d\b|centur|years", text)) if shot["scene"] == "timeline" else 1.0 * len(re.findall(r"\d|metres?|kilomet|thousand|hundred|million|percent|dollars", low)) if shot["scene"] == "bars" else 0)
