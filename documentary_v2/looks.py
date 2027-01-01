"""Every film gets a look of its own, made from its own subject.

The script says what is told; this file decides what is seen: real pictures of the subject (`imagery`), the real landscape of
the place (`relief`), and colours, light, weather and camera that the last films did not have. A ready-made 3D scene is used
only when the script asked for it, and never when one of the last films already showed it. `data/doc_v2/looks.json` remembers what every film
showed; `likeness` compares a finished film with all of them, and a film that looks like an earlier one does not pass.
"""
from __future__ import annotations

import copy
import hashlib
import json
import random
import re
import subprocess
import time
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from documentary_v2 import casting, cutaways, filmic, finer, imagery, packs, places, relief

REST = 8                 # films before a ready-made scene may come back
KEEP = 150               # films remembered
SHOTS = {"main": 5, "short": 5}
SAME = 46                # bits of 256 in which two frames may differ and still count as the same picture
ENOUGH = 10              # pictures a film should at least have
LIMIT = .12              # share of a film that may look like an earlier film
PALETTES = [             # name, shadow, middle, light of toned pictures, tint of the whole film, sky of the landscape
    ("ember", "#0e1430", "#c2512b", "#ffe9c4", (1.05, .98, .92), "dusk"), ("lagoon", "#03141c", "#2a8a93", "#f3f6dd", (.94, 1.01, 1.06), "day"), ("violet", "#0a1440", "#8a5bb8", "#ffe6d6", (1.02, .96, 1.07), "dawn"), ("moss", "#08262a", "#6d8f3c", "#fbf3cf", (.98, 1.05, .93), "gold"),
    ("cobalt", "#040a22", "#3e6fc4", "#fff0d8", (.94, .99, 1.09), "dawn"), ("saffron", "#0a2036", "#d8922b", "#fff5da", (1.07, 1.01, .88), "gold"), ("rose", "#121a3c", "#c65a7c", "#ffeadf", (1.06, .96, 1.0), "dusk"), ("silver", "#0b0f14", "#7d93a3", "#fbfaf2", (.98, 1.0, 1.04), "day")]
FITTING = {"embers": ("ember", "saffron", "rose", "violet"), "snow": ("cobalt", "silver", "lagoon", "violet"), "spray": ("lagoon", "cobalt", "silver", "rose"), "stars": ("violet", "cobalt", "rose", "ember"), "dust": ("saffron", "moss", "rose", "ember")}      # colours that suit what is in the air
WAYS = [("pic_table", "pic_tiles"), ("pic_hall", "pic_wall"), ("pic_tiles", "pic_hall"), ("pic_wall", "pic_table"), ("pic_hall", "pic_table"), ("pic_wall", "pic_tiles")]
MOODS = [("embers", r"volcan|erupt|fire\b|burn|lava|explo|bomb|furnace"), ("snow", r"antarc|arctic|polar|\bice\b|snow|glaci|himalay|frozen"), ("stars", r"black hole|galax|planet|\bstars?\b|space|universe|telescope|asteroid|comet"), ("spray", r"\bships?\b|sail|shipwreck|voyage|captain|harbour"), ("dust", r"desert|ancient|ruin|excavat|tomb|pyramid|archaeolog")]


def load(path: Path) -> list[dict[str, Any]]: return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def told(sections: list[dict[str, Any]]) -> list[str]: return [f"{c.get('title_en', '')}. " + " ".join(x["en"] for x in c["lines"]) for c in sections]


def pages_of(pack: dict[str, Any]) -> list[str]:
    """The Wikipedia articles the script was written from, then the subject itself."""
    own = [unquote(m.group(1)).replace("_", " ") for s in pack["sources"] if (m := re.search(r"en\.wikipedia\.org/wiki/([^?#]+)", s.get("url", "")))]; return list(dict.fromkeys([*own, pack.get("subject") or pack["title_en"]]))[:4]


def mood_of(text: str) -> str:
    if re.search(r"\bsalt mine", text, re.I): return "dust"          # "Himalayan" salt brings no snow into a mine
    n = {name: len(re.findall(rx, text, re.I)) for name, rx in MOODS}; best = max(n, key=n.get); return best if n[best] >= 3 else "dust"


def least_used(options: list[Any], names: list[str], recent: list[str], rng: random.Random) -> Any:
    """The option that was used longest ago; among equals, by chance."""
    last = {n: i for i, n in enumerate(recent)}; oldest = min(last.get(n, -1) for n in names); return rng.choice([o for o, n in zip(options, names) if last.get(n, -1) == oldest])


def place_of(pack: dict[str, Any]) -> tuple[float, float, str] | None:
    """Where the story happens: the main pin of its map."""
    for want in (True, False):
        for c in pack["chapters"] + pack["shorts"]:
            for s in c["shots"]:
                for m in (s.get("params") or {}).get("markers", []):
                    if s["scene"] == "map3d" and "lat" in m and (m.get("main") or not want): return m["lat"], m["lon"], m["label"]
    return None


def ground(pack: dict[str, Any], folder: Path, text: str, exact: Any = None) -> list[dict[str, Any]]:
    """The real landscape around the place, near and far. Left out where the ground is flat, because there is nothing to see."""
    import numpy as np
    spot = place_of(pack); out = []
    if not spot: return []
    lat, lon, name = spot; true = exact(pack.get("subject") or name) if exact else None
    if true and abs(true[0] - lat) < .5 and abs(true[1] - lon) < .6: lat, lon = true        # the pins of a wide map are rounded
    fiery = mood_of(text) == "embers" and bool(re.search(r"volcan|erupt", text + str(pack.get("keywords")), re.I))
    for km in (28, 120):
        file = folder / f"ground{km}.npz"
        try: z = np.load(relief.fetch(lat, lon, km, file))["z"]
        except (OSError, ValueError) as exc: print(f"[look] no landscape: {exc}"); continue
        land = z[z > 1]
        if land.size < z.size * .02 or float(np.percentile(land, 99) - np.percentile(land, 1)) < (90 if land.size < z.size * .95 else 150): continue
        wild = "ice" if abs(lat) > 62 else "ash" if km < 60 and fiery and abs(lat) > 15 else "tropic" if abs(lat) < 13 else "desert" if re.search(r"desert|arid|sand dune|indus|egypt|sahara", text, re.I) else "temperate"
        out.append({"file": f"look/{file.name}", "land": wild, "label": name, "credit": relief.CREDIT, "plume": km < 60 and fiery})
    return out


def assign(needs: list[tuple[int, int]], texts: list[str], pics: list[dict[str, Any]], again: int = 2, start: dict[tuple[int, int], tuple[dict[str, Any], bool]] | None = None, whole: bool = False, said: dict[tuple[int, int], str] | None = None) -> dict[tuple[int, int], tuple[dict[str, Any], bool]]:
    """The picture for every shot: the one that belongs to what is said, each new one before any is shown a second time."""
    words = [imagery.stems(t) for t in texts]; rare = {w: 1 / sum(w in p["words"] for p in pics) ** .5 for p in pics for w in p["words"]}; uses = {p["file"]: [] for p in pics}; out: dict[tuple[int, int], tuple[dict[str, Any], bool]] = {}
    for (c, _), (p, _) in (start or {}).items(): uses[p["file"]].append(c)
    now = {k: imagery.stems(t) for k, t in (said or {}).items()}      # what is said at that very moment counts most
    fit = lambda c, j, k: sum(rare[w] * (1 + 2 * (w in now.get((c, j), ()))) for w in pics[k]["words"] if w in words[c]) + .5 / (1 + k)
    for turn in range(again):
        while (free := [n for n in needs if n not in out]) and (left := [k for k, p in enumerate(pics) if len(uses[p["file"]]) == turn and (turn == 0 or whole or p["detail"])]):
            best = max(((fit(c, j, k) - (9 if c in uses[pics[k]["file"]] else 0) - (.8 if any(abs(c - x) == 1 for x in uses[pics[k]["file"]]) else 0), (c, j), k) for c, j in free for k in left), key=lambda x: (x[0], -x[1][0], -x[1][1]))
            _, slot, k = best; out[slot] = (pics[k], turn > 0 and bool(pics[k]["detail"])); uses[pics[k]["file"]].append(slot[0])
    return out


def sky_of(shot: dict[str, Any]) -> str: p = shot.get("params") or {}; return f"{p.get('sky') or ''}{'~' * bool(p.get('mirror'))}"


def words_for(pack: dict[str, Any]) -> tuple[str, ...]: return tuple("=" + x for x in pack.get("pictures_of", [])) + tuple(k for k in pack.get("keywords", []) if not re.search(r"documentary|urdu|hindi|history$", k, re.I))[:5]


def scout(pack: dict[str, Any]) -> dict[str, Any]:
    """How many usable pictures the internet has for a waiting script, without loading them."""
    imagery.BUSY[0] = 0; found = imagery.candidates(pack.get("subject") or pack["title_en"], pages_of(pack), told(pack["chapters"] + pack["shorts"]), words_for(pack))
    return {"pictures": len(found), "seen": [p["title"][:70] for p in found[:12]], **({"busy": imagery.BUSY[0]} if imagery.BUSY[0] else {})}


def thin(pack_id: str, stock: dict[str, Any]) -> bool: return stock.get(pack_id, {}).get("pictures", ENOUGH) < ENOUGH


def dress(pack: dict[str, Any], bundle: Path, remembered: list[dict[str, Any]], pid: str, collect: Any = None, tries: int = 1, new_places: bool = True, palette: str = "", fine: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """The same script with a look of its own. Returns the pack for this film and what has to be remembered about it."""
    out = copy.deepcopy(pack); rng = random.Random(int(hashlib.sha1(pid.encode()).hexdigest()[:8], 16)); past = [r for r in remembered if r["pid"] != pid]; near = past[-REST:]; sections = out["chapters"] + out["shorts"]; [sec.update(shots=[s for s in sec['shots'] if s['scene'] in packs.DATA_SCENES | places.OLD_LOOK]) for sec in sections if not new_places]; texts = told(sections); everything = " ".join(texts); subject = pack.get("subject") or pack["title_en"]; folder = bundle / "look"; folder.mkdir(parents=True, exist_ok=True)
    mood = mood_of(everything); suits = [p for p in PALETTES if p[0] in FITTING[mood]]; pal = next((p for p in PALETTES if p[0] == palette), None) or least_used(suits, [p[0] for p in suits], [r.get("palette", "") for r in past], rng); ways = least_used(WAYS, ["+".join(w) for w in WAYS], [r.get("ways", "") for r in past], rng); mid = tuple(int(pal[2][i:i + 2], 16) / 255 for i in (1, 3, 5)); tones = (pal[1], pal[3], "#" + "".join(f"{round((.62 * c + .38 * w) * 255):02x}" for c, w in zip(mid, (.60, .50, .40))))      # old prints: warm, with a touch of the film's colour
    find = lambda: (collect or imagery.collect)(subject, pages_of(pack), texts, folder, tones, {t for r in past for t in r.get("pictures", [])}, words_for(pack), 34 if len(pack["chapters"]) < 12 else 66)
    pics: list[dict[str, Any]] = []
    for attempt in range(tries):         # a busy Wikimedia is asked again later: a film without its own pictures is the exception
        if attempt: time.sleep(300)
        try: pics = max(pics, find(), key=len)
        except (OSError, ValueError, KeyError) as exc: print(f"[look] no pictures: {exc}")
        if len(pics) >= ENOUGH: break
    lands = ground(pack, folder, everything, None if collect else imagery.coordinates); seen = {s for r in near for s in r.get("scenes", [])}; counted: dict[str, int] = {}; turns = [rng.randrange(4), rng.randrange(4)]; landed = 0
    print(f"[look] {len(pics)} pictures of {subject}, {len(lands)} landscapes, colours {pal[0]}, shown as {' and '.join(ways)}, air {mood}")
    loud = [bool(re.search(r"tsunami|\bwaves?\b|sound|heard|blast|earthquake|shock", t, re.I)) and mood == "embers" for t in texts]
    def earth(i: int) -> dict[str, Any] | None:
        nonlocal landed
        if not lands: return None
        k = landed % (4 * len(lands)); g = lands[(k + 1) % len(lands)]; cam = (turns[0] + k // len(lands)) % 4; landed += 1; return {"scene": "terrain", "cam": cam, "weight": 1.0, "params": {**g, "sky": (pal[5], "gold", "day", "dusk")[landed % 4 if landed > 1 else 0], "rings": loud[i], "accent": [min(1.0, c * 1.25) for c in mid], **({"label": ""} if landed > 3 else {})}}
    needs, plans, said = [], [], {}; film = " ".join(texts); last_shown = {n: k for k, r in enumerate(reversed(near)) for n in reversed(r.get("scenes", []))}; taken: set[tuple[str, int, str]] = {(x["scene"], x.get("cam", 0), sky_of(x)) for r in near for sec in r.get("shots", []) for x in sec if places.modelled(x)}; uses: dict[str, int] = {}; before = ""; mine: set[tuple[str, int, str]] = set(); openers: set[str] = set(); short_openers: set[str] = set(); in_video: set[tuple[str, int, str]] = set(); lately: list[tuple[str, int, str]] = []
    def place(now: str, name: str, seed_params: dict[str, Any], avoid: set[tuple[str, int, str]]) -> dict[str, Any] | None:
        """This place from a side, or under a sky, that is not in `avoid`."""
        base, style = places.split(name); n = places.cameras(name); own_sky = seed_params.get("sky") or ""
        skies = [own_sky, *(k for k in (places.SKIES[(turns[0] + i) % 5] for i in range(5)) if places.has_sky(name) and k != own_sky and not (base == "lighthouse" and k in ("day", "gold")))]
        for mirror in ((False, True) if base in places.MIRROR else (False,)):
            for sky in skies[:3]:
                for i in range(n):
                    cam = ((seed_params.get("cam", turns[1]) if (named := places.view_of(base, now)) is None else named) + i) % n; key = (base, cam, f"{sky}{'~' * mirror}")
                    if key not in avoid: taken.add(key); mine.add(key); in_video.add(key); lately.append(key); uses[name] = uses.get(name, 0) + 1; return {"scene": base, "cam": cam, "weight": 1.0, "params": {**seed_params.get("params", {}), **style, **places.extras(base, now, film), **({"sky": sky} if sky else {}), **({"mirror": True} if mirror else {})}}
        return None
    for c, sec in enumerate(sections):
        main = c < len(out["chapters"]); in_video = in_video if main and c else set(); n = SHOTS["main" if main else "short"]; goal = n if not pics else max(-(-n * 3 // 5), n - 1) if fine and filmic.on() and len(pack["chapters"]) < 12 and filmic.rich(pack) else -(-n * 3 // 5)
        data = [s for s in sec["shots"] if s["scene"] in packs.DATA_SCENES and (k := s["scene"] + json.dumps(s.get("params"), sort_keys=True)[:80]) not in counted and not counted.update({k: 1})] if main else [s for s in sec["shots"] if s["scene"] in packs.DATA_SCENES][:1]
        asked = {places.name_of(s): s for s in reversed(sec["shots"]) if s["scene"] not in packs.DATA_SCENES}; own = list(data); here: dict[str, int] = {}
        parts = places.beats(sec["lines"], n); n = len(parts); row: list[dict[str, Any] | None] = [None] * n; spoken = [t for _, t in parts]; said.update({(c, j): t for j, t in enumerate(spoken)})
        for k, s in enumerate(own[:n - 1]):      # charts and maps stand where they are spoken about, but never open a video
            free = [j for j in range(int(not main or not c), n) if row[j] is None]; j = max(free, key=lambda q: (places.shows(s, spoken[q]), -abs(q - (k + 1) * n / (len(own) + 1)))); row[j] = s
        first = row[0] is None; by_photo = first and not main and len(pics) >= ENOUGH and not any(places.hits(name, sec["lines"][0]["en"]) for _, name in places.fitting(texts[c], film, tuple(asked)))          # a boy digs in the sand while an aeroplane is shown: when no place fits a Short's first sentence, the photograph that fits it best opens
        while (solid := sum(x is not None for x in row)) < n - (len(pics) > 0):
            free = [0] if first and not by_photo else [j for j in range(int(by_photo), n) if row[j] is None]; first = False
            if not free: break
            value = {name: points - 2.2 * min(3, uses.get(name, 0)) - 5 * here.get(name, 0) - 3 * (places.split(name)[0] == before and not here) - (3 if (ago := last_shown.get(places.split(name)[0], 99)) < places.RECENT else 1.5 if ago < REST else 0) for points, name in places.fitting(texts[c], film, tuple(asked)) if new_places or places.split(name)[0] in places.OLD_LOOK}; theme = {name for name in value if name in asked or places.hits(name, film) >= 4}
            beside = lambda j: {row[k]["scene"] for k in (j - 1, j + 1) if 0 <= k < n and row[k]}
            ranked = sorted(((value[name] + 4.5 * min(2, h := places.hits(name, spoken[j])) + 2.5 * (h > 0 and name not in places.COMMON | places.FILLER) - 4 * (not h and name not in theme) - 6 * (places.split(name)[0] in beside(j)) - 14 * (j == 0 and not main and places.split(name)[0] in openers) - 8 * (j == 0 and not main and not places.hits(name, sec["lines"][0]["en"])), -j, name) for name in value for j in free), reverse=True); told_now = any(places.hits(name, spoken[j]) for name in value for j in free)
            if not told_now and main and c and landed < 2 and (near_ := [j for j in free if re.search(places.LAND, spoken[j], re.I)]) and (land := earth(c)): row[near_[0]] = land; continue
            if solid >= goal and not told_now: break      # what no place can show is left to the photographs
            # A view that nobody has seen; when a subject has few places, one from an earlier film; for a Short at worst one from the documentary. A photograph never takes its place.
            x = None
            for avoid, most in ((taken, 2), (mine, 2), (mine, 3), (in_video, 3), (set(lately[-8:]), 3)):
                for _, j, name in ranked:
                    if solid >= goal and not places.hits(name, spoken[-j]): continue
                    if here.get(name, 0) >= most or j == 0 and not main and len(pics) >= ENOUGH and (places.split(name)[0] in short_openers or not places.hits(name, sec["lines"][0]["en"])): continue
                    w = asked.get(name, {}); x = place(spoken[-j], name, {"cam": w.get("cam", turns[1]), "sky": (w.get("params") or {}).get("sky"), "params": {k: v for k, v in (w.get("params") or {}).items() if k != "sky"}} if w else {}, avoid)
                    if x: here[name] = here.get(name, 0) + 1; before = x["scene"]; row[-j] = x; break
                if x: break
            if not x and free == [0] and not by_photo and not main and n > 1: by_photo = True; continue
            if not x: break
        if sum(x is not None for x in row) < goal and not any(x and x["scene"] == "terrain" for x in row) and (land := earth(c)): free = [j for j in range(n) if row[j] is None]; row[max(free, key=lambda q: places.shows(land, spoken[q]))] = land
        openers |= {row[0]["scene"]} if row[0] and (not c or not main) else set()
        short_openers |= {row[0]["scene"]} if row[0] and not main else set()
        plans.append(row); needs += [(c, j) for j, x in enumerate(row) if x is None]
    core = imagery.stems(" ".join([subject, pack["title_en"], *pack.get("keywords", [])])); best = sorted((p for p in pics if p["strike"] and imagery.stems(subject) & set(p["words"])), key=lambda p: -(1.5 * len(core & imagery.stems(p["title"])) + p["strike"] / 60)) or pics; chapters = len(out["chapters"]); opening = {c: ((c, plans[c].index(None)), best[k % len(best)]) for k, c in enumerate([0, *range(chapters, len(sections))]) if best and None in plans[c]}      # the first second decides whether people stay: the strongest picture of the subject, another one for every video
    for c in [c for c in opening if c >= chapters and plans[c][0] is None]:          # a Short that opens on a photograph: the one that belongs to its first sentence
        spoke = imagery.stems(said[c, 0]); gone = {p["file"] for x, (_, p) in opening.items() if x != c}; opening[c] = ((c, 0), max((p for p in pics if p["file"] not in gone), key=lambda p: (2 * len(spoke & set(p["words"])) + p["strike"] / 60), default=opening[c][1]))
    lead = opening.get(0, (None, None))[1]; given = {opening[0][0]: (lead, False)} if lead else {}; kept = {p["file"] for c, (_, p) in opening.items() if c and p is not lead} if len(pics) >= 12 else set(); given |= assign([x for x in needs if x[0] < chapters and x not in given], texts, [p for p in pics if p["file"] not in kept], start=given, said=said); shorts = [x for x in needs if x[0] >= len(out["chapters"])]
    for c in sorted({x[0] for x in shorts}):
        first = {opening[c][0]: (opening[c][1], False)} if c in opening else {}; given |= first | assign([x for x in shorts if x[0] == c and x not in first], texts, pics, 4, given | first, True, said)      # what the documentary has not shown comes first
    for c, row in enumerate(plans):      # a long film can use up its photographs: then one more view of a place that fits what is said
        for j in [j for j, x in enumerate(row) if x is None and (c, j) not in given]:
            near_by = {row[k]["scene"] for k in (j - 1, j + 1) if 0 <= k < len(row) and row[k]}; names = sorted((n for _, n in places.fitting(texts[c], film) if new_places or places.split(n)[0] in places.OLD_LOOK), key=lambda n: (places.split(n)[0] in near_by, -places.hits(n, said[c, j]), uses.get(n, 0)))
            row[j] = next((x for avoid in (taken, mine) for n in names if (x := place(said[c, j], n, {}, avoid))), None)
    words_of: list[list[str]] = []; shown = rooms = 0; last = ""; as_seen: set[tuple[str, str]] = set()
    for c, (sec, row) in enumerate(zip(sections, plans)):
        shots = []; told_with: list[str] = []
        for j, x in enumerate(row):
            if x is None and (c, j) in given:
                p, closer = given[c, j]; way = "pic_depth" if j == 0 or shown % 5 in (0, 3) or closer else ways[rooms % 2]; way = "pic_depth" if way == last and way != "pic_depth" else way; upright = c < len(out["chapters"]) and p.get("ratio", 1.5) < 1.15 and not closer; way = next((w for w in ways if w not in (last, "pic_tiles")), "pic_hall") if upright else way; file = p["detail"] if closer else p["file"];      # a wide shot of an upright picture would cut off heads: it is hung up or laid down whole
                order = [way, *(w for w in ("pic_depth", *ways, "pic_hall", "pic_wall", "pic_table", "pic_tiles") if j or w != "pic_tiles")]; way = next((w for w in order if (w, file) not in as_seen), way); as_seen.add((way, file)); others = [q["file"] for q in sorted(pics, key=lambda q: -len(set(q["words"]) & imagery.stems(texts[c]))) if q is not p and not q.get("thing")][:4]
                x = {"scene": way, "cam": (turns[1] + shown) % 3, "weight": 1.0, "params": {"file": f"look/{file}", "credit": p["credit"], "tone": [round(v, 3) for v in mid], "mood": mood, **({"hook": True} if j == 0 and (c == 0 or c >= len(out["chapters"])) else {}), **({"blast": True} if loud[c] and shown % 3 == 1 else {}), **({"more": [f"look/{o}" for o in others]} if way in ("pic_wall", "pic_table", "pic_hall") else {})}}; shown += 1; rooms += way != "pic_depth"
            if x is not None and fine and places.modelled(x) and x["scene"] not in packs.DATA_SCENES: x = {**x, "params": {**(x.get("params") or {}), "fine": (w := finer.told(x["scene"], said[c, j])), **({"sky": h} if x["scene"] in finer.OPEN and places.has_sky(places.name_of(x)) and (h := "night" if finer.DARK.search(texts[c]) else finer.hour(said[c, j])) else {})}}      # weather only while it is spoken of; night for a whole chapter that plays at night
            if x is not None: shots.append({**x, "at": round(places.beats(sec["lines"], SHOTS["main"])[j][0], 3)}); told_with.append(said[c, j]); last = x["scene"]
        while len(shots) < 3:            # too few pictures: the landscape from another side, then the scenes the script asked for
            extra = earth(c) if landed < 9 else None; asked = [s for s in sec["shots"] if s["scene"] not in packs.DATA_SCENES and not any(y["scene"] == s["scene"] and y.get("cam") == s.get("cam") for y in shots)]; asked.sort(key=lambda s: (s["scene"] in seen, s["scene"] in [y["scene"] for y in shots]))
            if extra and not any(y["scene"] == "terrain" for y in shots): shots.append(extra)
            elif asked: shots.append(asked[0] if asked[0] not in shots else {**asked[0], "cam": (asked[0].get("cam", 0) + 1) % 3})
            else: break
        sec["shots"] = shots or sec["shots"]; words_of.append(told_with)
    bare = [(sec, i) for sec in sections for i, s in enumerate(sec["shots"]) if s["scene"] == "terrain" and not (s.get("params") or {}).get("file")]
    for k, (sec, i) in enumerate(bare): s = sec["shots"][i]; sec["shots"][i] = {**s, "cam": (turns[0] + k) % 4, "params": {**lands[k % len(lands)], "sky": ("gold", "day", "dusk", pal[5])[k % 4], "rings": False, "accent": [min(1.0, q * 1.25) for q in mid], "label": "", **(s.get("params") or {})}} if lands else {**s, "scene": "mountains", "cam": k % 2}          # a landscape that a script only asks for cannot be drawn without its measured heights
    if fine and filmic.on() and (cuts := cutaways.cut_in(pack, sections, words_of)): print(f"[look] {cuts} shots of a flight, a page or an instrument")
    if fine and casting.on() and not (filmic.on() and cutaways.jet_story(film)) and (acted := casting.cast(pack, sections, words_of)): print(f"[look] {acted} shots with a person")
    out["look"] = {"palette": pal[0], "tint": list(pal[4]), "new_places": new_places, **({"fine": True} if fine else {}), **({"asked": [dict(x) for x in {s["scene"]: {k: s[k] for k in ("scene", "cam", "params") if k in s} for c in pack["chapters"] + pack["shorts"] for s in reversed(c["shots"])}.values()]} if filmic.on() else {})}; made = [s for sec in sections for s in sec["shots"]]; from_pics = {s["params"]["file"] for s in made if "file" in (s.get("params") or {})}
    shown_pics = [p for p in pics if {f"look/{p['file']}", f"look/{p['detail']}"} & from_pics]; out["pictures"] = [{k: p[k] for k in ("title", "credit", "page")} for p in shown_pics]
    return out, {"pid": pid, "pack_id": pack["id"], "title": pack["title_en"], "palette": pal[0], "ways": "+".join(ways), "scenes": sorted({s["scene"] for s in made} - packs.DATA_SCENES - packs.OWN_SCENES), "pictures": [p["title"] for p in shown_pics], "shots": [[{k: s[k] for k in ("scene", "cam", "weight", "params", "at") if k in s} for s in sec["shots"]] for sec in sections]}


def remember(path: Path, row: dict[str, Any]) -> None:
    from documentary_v2.checkpoint_manager import atomic_write_json
    rows = load(path); old = next((r for r in rows if r["pid"] == row["pid"]), {}); rows = [r for r in rows if r["pid"] != row["pid"]] + [{**old, **row}]
    for r in rows[:-12]: r.pop("shots", None)        # only needed while a film can still be corrected
    atomic_write_json(path, rows[-KEEP:])


def redress(pack: dict[str, Any], pid: str, path: Path) -> dict[str, Any]:
    """The shots a finished film really has, for corrections made later."""
    row = next((r for r in load(path) if r["pid"] == pid and r.get("shots")), None)
    if not row: return pack
    out = copy.deepcopy(pack)
    for sec, shots in zip(out["chapters"] + out["shorts"], row["shots"]): sec["shots"] = shots
    return out


def frames_of(video: Path, every: float = 3.0) -> list[str]:
    """Fingerprints of a film, one every three seconds, without the strip where the subtitles are."""
    from PIL import Image
    w, h = 136, 96; raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf", f"fps=1/{every},crop=iw:ih*0.76:0:ih*0.07,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
    return [f"{imagery.dhash(Image.frombytes('L', (w, h), raw[i:i + w * h])):064x}" for i in range(0, len(raw) - w * h + 1, w * h)]


def likeness(marks: list[str], remembered: list[dict[str, Any]], pid: str) -> tuple[float, str]:
    """The share of this film that looks like one earlier film, and which film that is."""
    mine = [int(m, 16) for m in marks]; worst = (0.0, "")
    for r in remembered:
        if r["pid"] == pid or not r.get("marks") or not mine: continue
        theirs = [int(m, 16) for m in r["marks"]]; share = sum(any(imagery.alike(a, b) <= SAME for b in theirs if bin(b).count("1") > 12) for a in mine if bin(a).count("1") > 12) / len(mine); worst = max(worst, (share, r["title"])) if share else worst
    return worst
