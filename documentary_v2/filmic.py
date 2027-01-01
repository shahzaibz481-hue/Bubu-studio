"""The film look of 1 January 2027 (the owner approved the Gimli sample for every coming video): natural colours, real camera
cuts instead of zooms, and subtitles that stress the word that counts. Nothing here costs anything or asks a model.

A film that was planned with it carries `filmic` in its plan, so that a film half drawn in the older look is finished in the older look."""
from __future__ import annotations

import collections
import functools
import json
import re
from pathlib import Path
from typing import Any

from documentary_v2 import casting, cutaways, packs, places

SCENE_COLOUR, FACE_COLOUR = 1.14, 1.04          # colour of the drawn scenes against Blender's own; before it was 1.52, which made skin orange
VIEW, LEAST = 3.6, 1.7          # seconds a view lasts, and the least: no view stays long, and no picture is enlarged to look new
OPENING, OPEN_VIEW, OPEN_LEAST = 6.0, 2.0, 1.3          # the same in the first seconds of a Short
DATA_MOST, DATA_LEAST = 7.5, 4.6          # a chart or map stays so long at most, and at least before the story goes on
ONE_VIEW = packs.DATA_SCENES | {"desert_drive", "blast", "cabin", "control_face"}          # charts are read, acted scenes are cut where the action is


def on(root: Path | None = None) -> bool:
    p = (root or Path(__file__).resolve().parents[1] / "data/doc_v2") / "new_look.json"; return p.is_file() and json.loads(p.read_text(encoding="utf-8")).get("filmic") is True


def natural(size: tuple[int, int]) -> str:
    """The sample's finishing, for ffmpeg: light blooms softly, colours stay as they are, the corners fall off a little. Ends with a comma, like the older looks in pace.py."""
    w, h = size
    return (f"format=gbrp,split=2[fa][fb];[fb]scale={w // 4}:{h // 4},curves=all='0/0 0.68/0 0.9/0.55 1/1',gblur=sigma={h / 120:.1f},scale={w}:{h}:flags=bicubic[fc];[fa][fc]blend=all_mode=screen:all_opacity=0.5,"
            "curves=all='0/0 0.22/0.215 0.55/0.60 1/1',colorbalance=rm=-0.015:bm=0.01:bs=0.02,vignette=PI/11,setsar=1,format=yuv420p,")


OTHER_SIDE = {"above_clouds": {0: 2, 1: 0, 2: 0}, "cockpit": {0: 1, 1: 0, 2: 1, 3: 0}, "reading": {0: 1, 1: 0}, "face": {0: 1, 1: 0}}          # where a crew would put its second camera


def second_view(s: dict[str, Any], cam: int, used: dict[tuple[str, int], int]) -> dict[str, Any] | None:
    """The same moment from the next camera: of a place the view that was seen least, of a person the face. None: this shot has only one view."""
    name, p = s["scene"], s.get("params") or {}; who = p.get("person")
    if p.get("strike") or name.startswith("pic_") or name in ONE_VIEW: return None
    if who: return {"scene": "face", "cam": 0, "samples": 6, "params": {**({"wall": WALL[name]} if name in WALL else {}), "who": who["who"], "feel": who["feel"], "was": who["was"], **({"left": 1} if who.get("left") else {}), "behind": "outside" if places.has_sky(places.name_of(s)) else "dark", **({"sky": p["sky"]} if p.get("sky") else {})}}
    if name in OTHER_SIDE: return {**s, "cam": OTHER_SIDE[name][cam]}
    if name == "terrain": return {**s, "cam": (cam + 2) % 4}
    n = places.cameras(places.name_of(s))
    if n < 2: return None
    return {**s, "cam": min((c for c in range(n) if c != cam and (name, c) not in casting.CLOSE), key=lambda c: (used.get((name, c), 0), (c - cam) % n), default=cam)}


def cover(shots: list[dict[str, Any]], lines: list[dict[str, Any]], fps: int, quick: bool = False) -> list[dict[str, Any]]:
    """Coverage, as a film crew shoots it: a moment that stays longer than a few seconds is cut to the next camera where a sentence or a clause begins, and the
    action goes on over the cut (`of`: first frame and length of the whole moment). Not one frame more is drawn. `quick`: a Short changes its view sooner while it opens."""
    out: list[dict[str, Any]] = []; at = 0; used: dict[tuple[str, int], int] = {}; starts = sorted({x["start"] for x in lines} | {x["start"] + m[0] - x["marks"][0][0] for x in lines for n, m in enumerate(x.get("marks") or []) if n and m[0] - x["marks"][n - 1][1] > .09})
    for s in shots: used[s["scene"], s.get("cam", 0)] = used.get((s["scene"], s.get("cam", 0)), 0) + 1
    for shots_at, s in enumerate(shots):
        n = s["frames"]; a = at / fps; at += n; length = n / fps; opening = quick and a < OPENING; aim, least = (OPEN_VIEW, OPEN_LEAST) if opening else (VIEW, LEAST)
        k = max(1, min(4, round(length / aim))) if length >= 2 * least + .3 else 1; now = dict(s); cam = s.get("cam", 0); begun = 0; done = 0; s = {**s, **({"samples": 6 if s["scene"] in packs.FILM_SCENES else 8} if s["scene"] not in packs.DATA_SCENES else {})}; now = s; rows = []
        for i in range(1, k):
            nxt = second_view(now if "person" not in (now.get("params") or {}) else s, now.get("cam", 0), used)
            if nxt is None or (nxt["scene"], nxt["cam"]) == (now["scene"], now.get("cam", 0)): break
            want = length * i / k; lo, hi = done / fps + least, length - least
            if lo > hi: break
            near = [t - a - .08 for t in starts if lo <= t - a - .08 <= hi and abs(t - a - .08 - want) < 1.4]; cut = round((min(near, key=lambda t: abs(t - want)) if near else min(hi, max(lo, want))) * fps)
            rows.append((now, done, cut)); done = cut; now = nxt; used[now["scene"], now["cam"]] = used.get((now["scene"], now["cam"]), 0) + 1
            if now["scene"] == "face" and s["scene"] != "face": begun = cut; break          # the face is the last view of its moment, and its action starts there
        if s["scene"] in packs.DATA_SCENES and length > DATA_MOST:          # a chart is read in a few seconds; then the story goes on
            near = next((x for x in [*shots[shots_at + 1:], *reversed(shots[:shots_at])] if free(x)), None); cut = next((t - a - .08 for t in starts if DATA_LEAST <= t - a - .08 <= length - least), None)
            if near and cut: rows.append((s, 0, round(cut * fps))); now, done = {**near, "samples": 8}, round(cut * fps)
        rows.append((now, done, n))
        for i, (v, b, e) in enumerate(rows):
            own = v["scene"] != s["scene"]; q = {**{x: s[x] for x in ("seed", "fade_in", "fade_out") if x in s}, **{x: v[x] for x in ("scene", "cam", "params") if x in v}, **({"samples": v["samples"]} if v.get("samples") else {}), "id": s["id"] + ("" if len(rows) == 1 else "abcd"[i]), "frames": e - b, **({} if len(rows) == 1 or own else {"of": [b, n]})}
            if i: q.pop("fade_in", None)
            if i < len(rows) - 1: q.pop("fade_out", None)
            out.append(q)
    return out


MOMENT = 9.0          # seconds one action may go on over several cameras


def rich(pack: dict[str, Any]) -> bool:
    """Enough places of its own for a film almost without photographs: a dozen different views that do not fit just any story. Otherwise real pictures of the subject are better than the same view for the fifth time."""
    own = {places.name_of(s) for c in [*pack["chapters"], *pack.get("shorts", [])] for s in c["shots"]}; return sum(places.cameras(n) for n in own if n.split(":")[0] not in packs.DATA_SCENES | places.FILLER | places.COMMON) >= 12 or cutaways.jet_story(" ".join(x["en"] for c in pack["chapters"] for x in c["lines"]))


def free(s: dict[str, Any]) -> bool:
    """A place that may be exchanged for another: not a chart, a photograph, an acted moment or a cutaway that was chosen for its sentence."""
    p = s.get("params") or {}; return s["scene"] not in ONE_VIEW | packs.FILM_SCENES and not s["scene"].startswith("pic_") and not p.get("person") and not p.get("strike")


WALL = {"salt_mine": (.34, .17, .13), "cave": (.15, .12, .09), "cave_jungle": (.10, .13, .09), "laboratory": (.15, .18, .19), "mission_control": (.08, .11, .14), "spacecraft": (.14, .15, .17)}          # what stands behind a face under this roof
NEARER = {*((b, c) for b in ("ocean_ship", "deep_sea", "ship_deck") for c in range(3)), ("lahore_fort", 0), ("lahore_fort", 2)}          # cameras that may also come nearer (looked at one by one); from the third time on
ONE_SIDED = {("salt_mine", 4), ("secret_base", 0)}          # the train stands only on one side; a sign has to be read


def same(s: dict[str, Any]) -> dict[str, Any]: return {k: v for k, v in (s.get("params") or {}).items() if k not in ("mirror", "near")}


def enact(shots: list[dict[str, Any]], words: list[str], pack: dict[str, Any], fps: int) -> None:
    """Whoever a sentence is about is seen: first in the place, then, at the next cut, the face. Not in every sentence: a film is not a row of heads."""
    if not casting.on() or not casting.of_our_time(pack) or any(s["scene"] in ("cockpit", "above_clouds") for s in shots): return          # a crew is seen in its cockpit
    who = casting.follow(pack, words); last = -99.0; at = 0.0; made = sum(bool((s.get("params") or {}).get("person")) for s in shots); was = "calm"
    for i, (s, text) in enumerate(zip(shots, words)):
        t = at; at += s["frames"] / fps; feel = casting.feeling(text) if text else was
        if (s.get("params") or {}).get("person") or s["scene"] in ("face", "cockpit"): last = at
        elif who[i] and free(s) and s["scene"] in casting.STAGE and (s["scene"], s["cam"]) not in casting.CLOSE and s["frames"] >= 1.6 * fps and t - last >= 9:
            p = {k: v for k, v in s["params"].items() if k != "mirror"}; person = {"who": who[i], "feel": feel, "was": was if was != feel else "calm", "how": "behind" if casting.SEES.search(text) and i and made % 2 else ("front", "side")[made % 2], **({"left": 1} if made % 2 else {})}; s["params"] = {**p, "person": person}; made += 1; last = at
            if i + 1 < len(shots) and free(n := shots[i + 1]) and n["scene"] == s["scene"] and not n.get("fade_in") and n["frames"] <= 5 * fps: face = second_view(s, s["cam"], {}); [n.pop(k, None) for k in ("of",)]; n.update(face); last = at + n["frames"] / fps
        was = feel


FLIGHT = [("above_clouds", 0), ("cockpit", 1), ("above_clouds", 1), ("cockpit", 3), ("above_clouds", 2), ("cockpit", 0)]


def own_set(words: str, near: str, film: str, stock: dict[str, Any], used: dict[Any, int], out: list[dict[str, Any]], before: dict[str, Any] | None, pack: dict[str, Any]) -> dict[str, Any] | None:
    """A scene the tool puts together for these words (story_set.py), or None: a place of this film shows them already, or they name nothing."""
    from documentary_v2 import story_set
    exact = [n for n in stock if n in places.PLACES and n not in places.FILLER | places.COMMON and places.hits(n, words)]
    clear = re.sub("|".join(places.PLACES[n][0] for n in exact), lambda m: " " * len(m.group(0)), words, flags=re.I) if exact else words; extra = story_set.named(clear, story_set.year_of(film)) if exact else ()          # forty camels carry the diamond: the camels are the picture, the diamond was seen before
    if extra and out and any(places.split(n)[0] == out[-1]["scene"] or used.get((places.split(n)[0], 0), 0) for n in exact): exact = []; words = clear
    if exact and rich(pack) and any(places.view_of(places.split(n)[0], words) is not None and sum(used.get((places.split(n)[0], c), 0) for c in range(8)) < 3 * places.cameras(n) for n in exact): return None
    if any(sum(used.get((places.split(n)[0], c), 0) for c in range(8)) < 2 * places.cameras(n) for n in exact): return None
    new = story_set.told(words, near, film); stay = before and before["scene"] == "story_set"
    if not new:          # nothing is named: two more looks at what is there, then the story moves on
        run = 0
        for x in reversed(out):
            if x["scene"] != "story_set" or x["params"]["things"] != (before["params"]["things"] if stay else None): break
            run += 1
        if not stay or run >= (2 if before["params"]["things"][0].startswith("lib:") else 3): return None
        new = {k: v for k, v in before["params"].items() if k in ("land", "things", "act", "year", "rock")}
    main = new["things"][0]; seen = looks_at(main, out)
    if len(seen) >= (7 if main in story_set.GENERAL else 20): return None
    return turned(new, story_set.view(main, seen, before["cam"] if stay else None))


def spare(words: str, spoken: list[str], film: str, out: list[dict[str, Any]], view: tuple[str, int], used: dict[Any, int], own: str) -> dict[str, Any] | None:
    """The same view for the third time: rather something this sentence, the last ones or the whole film speak of, from a camera that did not show it yet. None when the story has nothing else.
    `own`: the text of this video alone; nothing is shown from a sentence that is still to come."""
    from documentary_v2 import story_set
    if used.get(view, 0) < (3 if places.view_of(view[0], words) == view[1] else 2) and not (view[0] in places.FILLER and sum(n for v, n in used.items() if v[0] in places.FILLER) >= 2): return None          # an hourglass or an archive twice in a film, no more
    last = out[-1]["params"]["things"][0] if out and out[-1]["scene"] == "story_set" else ""; lines = re.split(r"(?<=[.!?])\s+", own); near = " ".join(spoken[-3:]); here = max([own.find(c) for c in re.split(r"(?<=[.!?])\s+", words) if c] or [0])
    far = {x: here - own.find(x) if own.find(x) <= here else 99999 for x in lines}; often = collections.Counter(n for x in lines for n in story_set.named(x, story_set.year_of(film)))
    for text in (words, near, *sorted(lines, key=far.get)):
        new = story_set.told(text, near, film) if text.strip() else None
        if not new or new["things"][0] in story_set.GENERAL or text in far and text != words and (far[text] > 420 and often[new["things"][0]] < 5): continue          # from further away only what the story keeps coming back to
        main = new["things"][0]; seen = looks_at(main, out); v = story_set.view(main, seen, out[-1]["cam"] if main == last else None)
        if seen.count((v["cam"], v["mirror"])) >= (2 if often[main] >= 5 else 1): continue
        new.pop("act", None) if text != words else None
        return turned(new, v)
    return None


def looks_at(name: str, out: list[dict[str, Any]]) -> list[tuple[int, bool]]: return [(x["cam"], bool(x["params"].get("mirror"))) for x in out if x["scene"] == "story_set" and x["params"]["things"][0] == name]


def turned(params: dict[str, Any], view: dict[str, Any]) -> dict[str, Any]: return {"cam": view["cam"], "params": {**params, **({"mirror": True} if view["mirror"] else {})}}


ONLY_IF = {"river_city": r"\brivers?\b|\bcanals?\b", "under_ice": r"\bice\b|frozen|glacier|antarctic", "factory": r"\bfactor(?:y|ies)\b|\bplant\b|\bassembly", "gears": r"\bgears?\b|clock|mechanism|\bwheels?\b"}          # these places stand for themselves, not for anything that has a house, a hole or an engine


def unfit(film: str, year: int) -> set[str]:
    """Places that do not belong to this story, whatever single word called them: things of today in an old one, a river town without a river."""
    from documentary_v2 import story_set
    return {n for n, need in ONLY_IF.items() if not places.count(need, film)} | (places.OF_TODAY if year < 1950 else set()) | ({"ocean_ship", "ship_deck"} if story_set.steam(film) else set())          # no wooden ship with sails in the age of steamers


def bygone(words: str, spoken: list[str], film: str, out: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Instead of a place that does not belong here: what the sentence, the last ones or the film are about, from the camera seen least."""
    from documentary_v2 import story_set
    lines = [(x, (story_set.told(x, "", film) or {}).get("things", [""])[0]) for x in re.split(r"(?<=[.!?])\s+", film) if x]; often = collections.Counter(n for _, n in lines if n and n not in story_set.GENERAL); main = [next(x for x, m in lines if m == n) for n, k in often.most_common(6) if k >= 3]          # what the whole story is about, the most important first
    last = out[-1]["cam"] if out and out[-1]["scene"] == "story_set" else None; best = None
    for i, w in enumerate((words, " ".join(spoken[-4:]), *main)):
        new = story_set.told(w, words, film) if w.strip() else None
        if not new: continue
        if i: new.pop("act", None)
        seen = looks_at(new["things"][0], out); v = story_set.view(new["things"][0], seen, last); n = seen.count((v["cam"], v["mirror"]))
        if best is None or n < best[0]: best = (n, turned(new, v))
        if not n: break
    return best[1] if best else None


def direct(shots: list[dict[str, Any]], cues: list[dict[str, Any]], fps: int, pack: dict[str, Any], film: str) -> list[dict[str, Any]]:
    """The picture shows what is being said at that very moment: for every view the words spoken while it stands choose the place, among those of this
    film, and the camera that sees the named thing. Words that name nothing stay where the story is. Then neighbouring views become one action again."""
    from documentary_v2 import finer
    weight = functools.lru_cache(None)(lambda w: 1.0 if len(re.findall(rf"\b{re.escape(w)}\b", film, re.I)) <= 3 else .6)          # a word that is in every sentence (salt, in a film about salt) says little about this one
    stock: dict[str, dict[str, Any]] = {}
    for s in [*(s for s in shots if free(s)), *(s for s in (pack.get("look") or {}).get("asked", []) if free({"params": {}, **s}))]:
        if s["scene"] != "terrain" or (s.get("params") or {}).get("file"): stock.setdefault(places.name_of(s), s)          # a landscape only as it was fetched, with its heights
    from documentary_v2 import story_set
    told = " ".join(x["en"] for c in [*pack["chapters"], *pack.get("shorts", [])] for x in c["lines"]); odd = unfit(told, story_set.year_of(told)); stock = {n: s for n, s in stock.items() if places.split(n)[0] not in odd}          # no car of today in a story of 1932
    fine = any((s.get("params") or {}).get("fine") is not None for s in shots); used: dict[tuple[str, int], int] = {}; out: list[dict[str, Any]] = []; at = 0; before: dict[str, Any] | None = None; here = ""; spoken: list[str] = []; whole = " ".join(x["en"] for c in [*pack["chapters"], *pack.get("shorts", [])] for x in c["lines"]); jet = cutaways.jet_story(whole); dark = bool(re.search(r"\bat night\b|midnight|night flight|in the dark", whole, re.I)); hour = "night" if dark else "gold"; plane = "u2"

    def in_flight(words: str, before: dict[str, Any] | None, turn: int) -> dict[str, Any] | None:
        """In the story of a flight the camera stays with the aeroplane while it flies: words about the crew lead into the cockpit, and a sentence that names nothing stays in the air."""
        flies = bool(before) and before["scene"] in packs.FILM_SCENES; names = re.search("|".join([cutaways.STOP, cutaways.BLACK, *([cutaways.AIR] if flies or not before or before["scene"] != "airplane" else []), *(w for _, w in cutaways.DECK)]), words, re.I); other = any(n not in ("airplane",) and places.hits(n, words) for n in stock)
        new = cutaways.flight(words, hour, turn) if names or flies and not other else None
        if new and not names:          # nothing is named: the view of this flight that was seen least
            seen = collections.Counter((x["scene"], x.get("cam")) for x in out); new["scene"], new["cam"] = min((v for v in FLIGHT if v != (before["scene"], before["cam"])), key=lambda v: (seen[v], FLIGHT.index(v)))
            if new["scene"] == "cockpit": new["params"]["feel"] = "worry"
        if new and flies and (before["scene"], before["cam"]) == (new["scene"], new["cam"]): new["cam"] = OTHER_SIDE[new["scene"]][new["cam"]]
        return new

    for s in shots:
        a, b = at / fps, (at + s["frames"]) / fps; at += s["frames"]; words = " ".join(c["text"] for c in cues if min(b, c["end"]) - max(a, c["start"]) >= min(.45 * (b - a), .55 * (c["end"] - c["start"])))
        if jet and (s["scene"] in packs.FILM_SCENES or free(s)) and (new := in_flight(words, before, len(out))):
            s = {**{k: v for k, v in s.items() if k != "of"}, **new, "samples": 6}
        elif (free(s) or s["scene"] in odd) and (new := own_set(words, " ".join([*spoken[-4:], words]), whole, stock, used, out, before, pack) or (s["scene"] in odd and not (s["scene"] in places.OF_TODAY and places.count(places.NOWADAYS + r"|\btoday\b", " ".join([*spoken[-3:], words]))) and bygone(words, spoken, whole, out))):          # the sentence names things that no place of this film shows: the tool builds them
            hour_ = finer.hour(words) or ((before["params"] or {}).get("sky") if before and before["scene"] == "story_set" else "") or (s.get("params") or {}).get("sky") or ("gold", "day")[len(out) // 6 % 2]; land = new["params"]["land"]
            p = {**new["params"], "sky": hour_, **({"fine": finer.told("castle" if land not in ("table", "room", "mine", "sea") else "pink_salt", words)} if fine else {})}; s = {**{k: v for k, v in s.items() if k != "of"}, "scene": "story_set", "cam": new["cam"], "params": p}; here = ""
        elif free(s):
            own = places.name_of(s); score = {n: sum(weight(w) for w in {m.group(0).lower() for m in re.finditer(places.PLACES[n][0], words, re.I)}) + 2 * (places.view_of(places.split(n)[0], words) is not None) + .5 * (n not in places.COMMON | places.FILLER) * (places.hits(n, words) > 0) if n in places.PLACES else min(1, places.hits(n, words)) for n in stock}; score = {n: v - .3 * sum(x["scene"] == places.split(n)[0] for x in out[-5:]) * (n in places.FILLER) for n, v in score.items()}; top = max(score.values(), default=0)
            name = own if not words.strip() else here if top < .6 and here in stock else own if top < .6 else here if score.get(here, 0) == top else own if score.get(own, 0) == top else max(score, key=lambda n: score[n]); t = s if name == own else stock[name]; base = t["scene"]; n = places.cameras(name) if base != "terrain" else 4
            named = places.view_of(base, words); last = before.get("cam") if before and before["scene"] == base else None; good = [c for c in range(n) if c != last and (base, c) not in casting.CLOSE] or [t.get("cam", 0) % n]
            kept = {c for rule, c in places.VIEWS.get(base, ()) if re.search(rule, whole, re.I)}          # the view of the bridge waits for the words about the bridge
            across = named is not None and named == last and base in places.MIRROR and (base, named) not in ONE_SIDED and not (len(out) > 1 and out[-2]["scene"] == base and out[-2]["cam"] == named)          # still the bridge: from its other side
            cam = named if named is not None and (named != last or across) else min(good, key=lambda c: (used.get((base, c), 0) + 2 * (c in kept), (c - s.get("cam", 0)) % n)); p = {k: v for k, v in (t.get("params") or {}).items() if k not in ("fine", "mirror")}
            if fine and base not in packs.DATA_SCENES: p["fine"] = (s.get("params") or {}).get("fine", {}) if name == own else finer.told(base, words)
            if name == own and (s.get("params") or {}).get("sky"): p["sky"] = s["params"]["sky"]
            if base in ("secret_base", "spy_plane"): plane = places.craft(words, p.get("style", plane) if base == "spy_plane" else plane); p["style"] = plane          # the aircraft the story is with stands in its hangar too
            if base == "spy_plane" and re.search(r"was falling|missile[^.]{0,30}\b(hit|struck|burst)|(hit|struck) by a missile", words, re.I): p["hit"] = 1; cam = 1
            if base == "secret_base" and cam == 4 and re.search(r"rose into|took off|takes off|into the air|first flew|flew for the first", words, re.I): p["lifts"] = 1
            if before and before["scene"] == base and free(before): p = {**p, **{k: v for k, v in before["params"].items() if k in ("sky", "fine")}}          # the same place keeps its hour and its weather from one camera to the next
            other = spare(words, spoken, whole, out, (base, cam), used, " ".join(c["text"] for c in cues)) if base not in packs.DATA_SCENES else None
            if other:
                hour_ = finer.hour(words) or p.get("sky") or ("gold", "day")[len(out) // 6 % 2]; land = other["params"]["land"]
                s = {**{k: v for k, v in s.items() if k != "of"}, "scene": "story_set", "cam": other["cam"], "params": {**other["params"], "sky": hour_, **({"fine": finer.told("castle" if land not in ("table", "room", "mine", "sea") else "pink_salt", words)} if fine else {})}}; out.append(s); before = s; spoken.append(words); continue
            s = {**{k: v for k, v in s.items() if k != "of"}, "scene": base, "cam": cam, "params": p}; used[base, cam] = used.get((base, cam), 0) + 1; here = name
            if across and not before["params"].get("mirror") or not across and base in places.MIRROR and used[base, cam] % 2 == 0 and (base, cam) not in ONE_SIDED: p["mirror"] = True
            if (base, cam) in NEARER and (used[base, cam] - 1) // 2 % 2: p["near"] = 1          # the second time from the other side
        elif not s["scene"].startswith("pic_") and s["scene"] != "face": here = ""
        out.append(s); before = s; spoken.append(words)
    enact(out, spoken, pack, fps); i = 0
    while i < len(out):          # one action over several cameras
        j = i + 1; n = out[i]["frames"]
        while j < len(out) and free(out[i]) and free(out[j]) and out[j]["scene"] == out[i]["scene"] and same(out[j]) == same(out[i]) and not out[j].get("fade_in") and n + out[j]["frames"] <= MOMENT * fps: n += out[j]["frames"]; j += 1
        if j - i > 1:
            k = 0
            for s in out[i:j]: s["of"] = [k, n]; s["seed"] = out[i]["seed"]; k += s["frames"]
        i = j
    return out


def faces(shots: list[dict[str, Any]], fps: int, first: int = 0, last: int | None = None) -> list[tuple[float, float]]:
    """When somebody's face is on the screen: no large number is written over it then."""
    out, at = [], 0
    for s in shots:
        a, b = at, at + s["frames"]; at = b
        if (s["scene"] in ("face", "cockpit") or (s.get("params") or {}).get("person")) and b > first and (last is None or a < last): out.append((max(0, a - first) / fps, (min(b, last or b) - first) / fps))
    return out


NUMBER = re.compile(r"\b(?:\d[\d,.]*|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-\w+)?|hundreds?|thousands?|millions?|billions?)\b", re.I)
STRONG = re.compile(r"\b(?:never|nobody|nothing|no one|secrets?|dead|died|dies|death|killed|alive|survived|gone|vanished|disappeared|missing|lost|empty|black|silence|silent|alone|trapped|sank|burst|exploded|explosion|crashed|broke|broken|stopped|failed|wrong|impossible|only|last|first|deepest|biggest|largest|oldest|fastest|richest|hidden|buried|forbidden|stolen|fake|lie|lied|war|fire|blood|poison|danger(?:ous)?|suddenly|refused|opened|found|disaster|bankrupt|fell|falling|screamed|strange|ancient|sea|gold)\b", re.I)
SMALL = {"a", "an", "the", "of", "in", "on", "at", "to", "and", "or", "but", "is", "was", "were", "are", "it", "its", "his", "her", "he", "she", "they", "them", "this", "that", "these", "those", "there", "here", "with", "for", "from", "by", "as", "be", "been", "had", "has", "have", "not", "so", "if", "then", "than", "who", "what", "when", "which", "will", "would", "can", "could", "up", "out", "down", "into", "over", "one", "you", "your", "we", "our", "i", "him", "their", "do", "did", "does", "only", "even", "still", "just", "now", "very", "more", "most", "all", "any", "some", "about", "after", "before", "again", "something", "well", "went", "says", "said", "say", "began", "begin", "goes", "come", "came", "made", "make", "things", "thing", "often", "always", "found", "took", "like", "back", "them", "along", "around", "really", "other", "through", "under", "above", "every", "much", "many", "where", "while", "until", "another"}


def stress(text: str) -> tuple[int, int]:
    """Which words of a caption are written in yellow (from, to): a number with what it counts, else a strong word, else the last word that means something. (0, 0): none."""
    ws = text.split(); clean = [re.sub(r"[^\w'-]", "", w).lower() for w in ws]
    if len(ws) < 3: return 0, 0
    for i, w in enumerate(ws):
        if NUMBER.fullmatch(w.strip(".,;:!?\"'()")) and not (clean[i] == "one" and i + 1 < len(ws) and clean[i + 1] in {"of", "day", "man", "thing", "more", "by"}):
            j = i + 1
            while j < len(ws) and NUMBER.fullmatch(clean[j] or "-") and not re.search(r"[.,;:!?]$", ws[j - 1]): j += 1
            if j < len(ws) and not re.search(r"[.,;:!?]$", ws[j - 1]) and clean[j] not in SMALL: j += 1
            return i, j
    for i, w in enumerate(clean):
        if STRONG.fullmatch(w) and w not in ("first", "last", "only", "found", "opened", "sea"): return i, i + 1
    for i in range(len(ws) - 1, -1, -1):
        if clean[i] and clean[i] not in SMALL and len(clean[i]) > 3: return i, i + 1
    return 0, 0


def creative(v: dict[str, Any], pack: dict[str, Any]) -> list[tuple[str, bool, str]]:
    """What a director would ask of a finished plan, apart from the technical checks: shown beside the video, and never a reason to hold it back by itself."""
    fps, shots = v["fps"], v.get("shots") or []
    if not shots: return []
    out = []; total = v["frames"] / fps; longest = max(shots, key=lambda s: s["frames"]); views = [(s["scene"], s.get("cam", 0), json.dumps({k: x for k, x in (s.get("params") or {}).items() if k not in ("pace", "fine")}, sort_keys=True)) for s in shots]; twice = sum(a == b for a, b in zip(views, views[1:])); again = sum(max(0, n - 2) for n in collections.Counter(views).values())
    first = (v.get("lines") or [{}])[0]; from documentary_v2 import everyday
    told = pack["chapters"] if v["mode"] == "main" else [s for s in pack.get("shorts", []) if s.get("title_en") == v.get("title")]
    out.append(("director_hook", bool(first) and first.get("start", 9) <= 1.2 and len(first.get("en", "").split()) <= 24 and not everyday.ENDING_TOLD.search(first.get("en", "")), f"The story starts after {first.get('start', 0):.1f}s: \"{first.get('en', '')}\""))
    out.append(("director_cutting", total / len(shots) <= 6.5 and longest["frames"] / fps <= 11, f"{len(shots)} shots, {total / len(shots):.1f}s each on average, the longest {longest['frames'] / fps:.1f}s"))
    out.append(("director_no_repeats", not twice and again <= max(1, len(shots) // 10), f"{again} of {len(shots)} shots show a view for the third time or more" if again else "No view is shown more than twice"))
    filler = sum(s["frames"] for s in shots if s["scene"] in places.FILLER) / v["frames"]; out.append(("director_no_filler", filler <= .25, f"{filler:.0%} of the time shows places that fit any story"))
    people = sum(1 for s in shots if s["scene"] in ("face", "cockpit", "reading") or (s.get("params") or {}).get("person")); wants = bool([c for c in pack.get("cast", []) if c.get("who")]); out.append(("director_people", people > 0 or not wants, f"{people} shots with a person who acts" if people or wants else "This story has nobody who can be shown as an actor"))
    asks = sum(x["lines"][-1]["en"].rstrip().endswith("?") or x["lines"][-1]["ur"].rstrip().endswith("؟") for x in told[:-1]) if len(told) > 1 else 1; out.append(("director_chapters_pull", asks >= 1, f"{asks} chapters end on an open question" if len(told) > 1 else "One question from beginning to end"))
    return out
