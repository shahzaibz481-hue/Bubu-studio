"""The tool builds its own scenes: a place, the things a sentence names, what they do, the hour and the camera, put together from the words
of the script (props.py has the things). So a story nobody prepared places for is still shown as it is told. Plain word rules, no AI."""
from __future__ import annotations

import functools
import math
import re
from typing import Any

LANDS = (          # the first whose words are found in this moment, then in the chapter, then in the film
    ("sea", r"\bat sea\b|\bocean\b|\bsailed\b|\bsailing\b|\bvoyage\b|\blifeboats?\b|\bthe waves\b|\bon the (sea|water)\b|\bboats?\b|\bicebergs?\b"),
    ("snow", r"\bsnow\w*|\bice\b|arctic|antarctic|polar|siberia|glacier|\bfrozen\b"),
    ("mine", r"\bmines?\b|\bminers\b|\bunderground\b|\btunnels?\b|\bcaves?\b|metres down"),
    ("street", r"\bstreets?\b|\bcity\b|\boffices?\b|\bbanks?\b|new york|boston|london|paris|\btown\b|downtown|\bcrowds?\b"),
    ("forest", r"\bforests?\b|\bjungle\b|\bwoods\b|\brain ?forest|\bamazon\b|\btrees\b"),
    ("desert", r"\bdeserts?\b|\bsand\b|\bdunes?\b|sahara|outback|atacama|nevada|arizona|\butah\b|dry lake"),
    ("hills", r"\bmountains?\b|\bhills?\b|\bvalley\b|\bcliffs?\b|\bvolcano"),
    ("field", r"\bfields?\b|\bfarm\w*|\bwheat\b|\bgrass\b|\bvillage\b|\bland\b|\briver\b|countryside"),
)
ACTS = (("burn", r"\bon fire\b|(?<!lights were )(?<!lamps were )(?<!light )\bburn(ed|t|ing|s)?\b|\bflames?\b|\bcaught fire\b|\bfire (broke|spread)"), ("explode", r"\bexplo(ded|des|sion)\b|\bblew up\b|\bblast\b|\bbomb (fell|went)"), ("shoot", r"\bfired\b|\bfiring\b|\bshots?\b|\bshooting\b|\bbullets?\b"), ("sink", r"\bsank\b|\bsinking\b|\bsinks?\b|went down|going down"), ("run", r"\bran\b|\brun(s|ning)?\b|\bescaped?\b|\bfled\b|\bchas(e|ed|ing)\b|\bcoming\b|\bcame\b|\brushed\b|\bspeed"))
GENERAL = {"clock", "meeting", "telephone", "crates", "columns_building", "newspapers", "chart", "house", "crowd", "banknotes"}          # fit many stories: each at most seven views in a film
OUTSIDE = {"sea": "ocean_ship", "snow": "mountains", "hills": "mountains", "desert": "mountains", "mine": "salt_mine"}          # which sound of a place belongs to this land
OURS = {"emu", "rabbit", "soldier", "miner", "crowd", "meeting", "boat", "machine_gun", "drill_rig", "winch_tower", "lid", "banknotes", "gold_bars", "envelopes", "newspapers", "wheat", "dam", "prison_bars", "chart", "vat", "syrup", "coal_fire", "dog_team", "noodles", "noodle_cup", "petrol_pump"}          # made for what they do (they run, fire, row, sit together); for everything else the real model of library.py is shown
ALONE = {"table", "room", "museum", "deep", "space"}          # places of their own: nothing from elsewhere is put there
ALIVE = {"run", "walk", "march", "swim"}


@functools.lru_cache(maxsize=1)
def store() -> dict[str, dict[str, Any]]:
    from documentary_v2 import library, props
    return {**props.THINGS, **library.things()}


@functools.lru_cache(maxsize=256)
def year_of(film: str) -> int:
    """About when the story happens: the middle one of the years it names; without any, our time."""
    ys = sorted(int(y) for y in re.findall(r"\b(1[0-9]\d\d|20\d\d)\b(?! (metres|feet|people|dollars|miles|kilomet|tons|men|bullets|birds))", film) for y in ([y[0]] if isinstance(y, tuple) else [y])); return ys[len(ys) // 2] if ys else 100 if re.search(r"\bB\.?C\b|pharaoh|ancient", film) else 2000


@functools.lru_cache(maxsize=2048)
def land_of(words: str) -> str:
    """The land of a sentence is the first that it names; of a whole film, the one it names most: one word about ice puts no desert under snow."""
    if len(words) > 900:
        n = {k: len(re.findall(rule, words, re.I)) for k, rule in LANDS}; best = max(n, key=lambda k: n[k]); return best if n[best] >= 2 else ""
    return next((n for n, rule in LANDS if re.search(rule, words, re.I)), "")


@functools.lru_cache(maxsize=4096)
def named(words: str, year: int) -> tuple[str, ...]:
    """The things that these words name and that belong to these years, in the order they are spoken."""
    from documentary_v2 import library
    found, real = [], [(a, n) for a, n in library.named(words) if store()[n]["since"] <= year + 5]; own = [(n, x) for n, x in store().items() if not n.startswith("lib:")]
    for n, x in own:
        m = next((m for m in re.finditer(x["words"], words, re.I) if not library.a_name(words, m.start(), m.end())), None)
        if not m or not (x["since"] <= year + 5 and year - 5 <= x["until"]): continue
        twin = [f for f in real if m.start() <= f[0] < m.end() or words[f[0]:].lower().startswith(m[0].lower())]
        if twin and n not in OURS: continue
        real = [f for f in real if f not in twin]; found.append((m.start(), n))
    found = [(a, n) for a, n in found + real if not re.search(r"\b(no|not a|without|never a)( \w+)? $", words[:a], re.I)]
    return tuple(n for _, n in sorted(found))


def steam(film: str) -> bool:
    """The ships of this story have funnels, not sails."""
    return year_of(film) >= 1895 and not re.search(r"sailing|\bsails\b|schooner|antarctic|sponge", film, re.I)


LETTERS = {"newspapers", "chart", "lib:newspaper", "lib:map", "radio_set"}


def view(name: str, seen: list[tuple[int, bool]], last: int | None = None) -> dict[str, Any]:
    """The camera that showed this thing least, first from one side and then from the other."""
    n = min(((c, m) for m in (False, True) for c in range(5) if c != last), key=lambda v: (seen.count(v), v[1], v[0])); return {"cam": n[0], "mirror": n[1]}


BELOW = ((r"\btrain\b|\btrucks?\b|\bwagons?\b|\btons\b", "lib:minecart"), (r"working inside|\bdug\b|\bways were\b|narrow", "miner"), (r"people (?:go|went|come|came) (?:in|inside|down|into)|\bvisitors\b|tourists?", "crowd"))          # what stands for these words in a story that plays inside a mountain
NOT_BELOW = {"lib:train", "lib:steam train", "lib:mosque", "lib:bridge", "lib:wooden bridge", "lib:suspension bridge", "car", "truck", "house"}          # too large for a tunnel: the mine's own views show them


def told(words: str, chapter: str, film: str) -> dict[str, Any] | None:
    """What to build for these words, or None when they name nothing that the store has."""
    year = year_of(film); things = named(words, year)
    if "lid" in things and len(re.findall(r"\bcaves?\b", film, re.I)) >= 4: things = tuple(n for n in things if n != "lid")          # the hole of a cave has no iron lid
    if len(re.findall(r"\bmines?\b|\bminers\b", film, re.I)) >= 4:          # the story plays inside a mine
        if under := next((n for rule, n in BELOW if re.search(rule, words, re.I)), ""): return {"land": "mine", "things": [under], **({"act": "run"} if under == "lib:minecart" and re.search(r"\btrain\b", words, re.I) else {}), **({"rock": "salt"} if len(re.findall(r"\bsalt\b", film, re.I)) >= 4 else {}), "year": year}
        things = tuple(n for n in things if n not in NOT_BELOW)
    if "bed" in things and re.search(r"\b(?:horses?|camels?|dogs?|cows?|sheep|animals?|elephants?|birds?)\b", words + " " + chapter, re.I): things = tuple(n for n in things if n != "bed")          # a sick horse lies in no hospital bed
    if steam(film) and re.search(r"\bships?\b|on board|\baboard\b", words, re.I) and not any(store()[n]["where"] == "sea" for n in things): things = (*things, "lib:titanic" if year < 1950 else "lib:cargo ship")
    if not things: return None
    x = store(); main = next((n for n in things if x[n]["moves"] in ALIVE), things[0]); rest = [n for n in things if n != main]; kind = x[main]["where"]
    land = land_of(words) or land_of(chapter) or land_of(film) or "field"
    if kind in ALONE: land = kind; rest = [n for n in rest if x[n]["where"] == kind]
    elif kind == "sea": land = "sea"; rest = [n for n in rest if x[n]["where"] == "sea"]
    elif kind in ("mine", "snow"): land = kind; rest = []          # coal burns below the ground, a dog sled runs on snow
    else:
        land = "street" if kind == "street" else land if land != "sea" or kind == "air" else "field"; land = "hills" if land == "mine" and main not in ("miner", "crates", "bomb", "film_camera", "crowd") else land
        rest = [n for n in rest if x[n]["where"] not in {*ALONE, "sea", "street", "air"}]
    if main == "lib:camel" and land != "snow": land = "desert"
    if land == "street" and not kind and main.startswith("lib:") and not land_of(words): land = "field"          # an animal or a flower is not put into a town that only the film speaks of
    act = next((a for a, rule in ACTS if re.search(rule, words, re.I)), ""); act = "" if act == "sink" and (land != "sea" or main == "boat" and not re.search(r"\bsank|sunk|overturn|capsiz", words, re.I)) or act == "shoot" and main not in ("machine_gun", "soldier", "emu") and "machine_gun" not in rest else act
    return {"land": land, "things": [main, *rest][:3], **({"act": act} if act else {}), "year": year}


def need_land(s: Any, land: str) -> Any:
    """Ground, sky and what stands far away. Returns its height."""
    import numpy as np
    from documentary_v2 import airliner as air
    p = s.p; rng = s.rng; old = p.get("year", 2000) < 1940; seed = int(s.shot.get("seed", 0)) % 9
    look = {"desert": (.42, .27, .15), "field": (.19, .20, .075), "snow": (.80, .84, .90), "hills": (.24, .19, .14), "forest": (.085, .095, .045), "street": (.15, .145, .14), "mine": (.52, .30, .25) if s.p.get("rock") == "salt" else (.13, .11, .095)}[land]
    rise = {"desert": 26, "field": 9, "snow": 55, "hills": 150, "forest": 18, "street": 0, "mine": 0}[land]
    if land == "street":
        s.box((0, 0, -.1), (400, 400, .2), s.mat("road", look, rough=.7, vary=.3, scale=.5, bump=.2)); [s.box((e * 13, 20, .07), (6, 260, .14), s.mat("pave", (.30, .28, .26), rough=.9, vary=.2)) for e in (-1, 1)]
        for e in (-1, 1):
            for i in range(13):
                y = -34 + i * 13.5; h = rng.uniform(9, 20) if old else rng.uniform(14, 46); w = 12.6; m = s.mat(f"house{rng.randrange(4)}", ((.30, .13, .08), (.42, .37, .29), (.24, .22, .21), (.36, .25, .17))[rng.randrange(4)], rough=.9, vary=.2); x = e * (22 + rng.uniform(0, 1.5)); s.box((x, y, h / 2), (12, w, h), m); s.box((x - e * .2, y, h + .25), (12.6, w + .4, .5), s.mat("cornice", (.40, .37, .32), rough=.9))
                lit = s.glow("lit", (1, .70, .36), 2.6); glass = s.mat("pane", (.05, .065, .08), rough=.12)
                for f in range(int(h // 3.3)):
                    for c in range(4): s.box((x - e * 6.02, y - 4.5 + 3 * c, 2.1 + 3.3 * f), (.08, 1.15, 1.7), lit if rng.random() < (.55 if p.get("sky") in ("night", "dusk") else .04) else glass)
        for e in (-1, 1): [(s.cyl((e * 10.6, y, 0), (e * 10.6, y, 4.3), .07, s.mat("lampiron", (.03, .03, .03), rough=.5)), s.ball((e * 10.6, y, 4.45), .2, s.glow("streetlamp", (1, .76, .42), 14 if p.get("sky") in ("night", "dusk") else 1.5), 12)) for y in range(-20, 120, 20)]
        return lambda x, y: 0.0
    if land == "mine":
        rock = s.mat("minerock", look, rough=.95, vary=.5, scale=.8, bump=.8); n, q = 46, 30; V, F = [], []
        for i in range(n):
            for j in range(q):
                a = math.pi * (j / (q - 1) * 1.3 - .15); r = 4.3 + .9 * air.fbm(np.array([i * .35]), np.array([j * .45 + seed]), 7, 3)[0]; V.append((r * 1.35 * math.cos(a), -14 + i * 1.6, max(-.2, 1.2 + r * .92 * math.sin(a))))
                if i and j: F.append(((i - 1) * q + j - 1, (i - 1) * q + j, i * q + j, i * q + j - 1))
        s.mesh("tunnel", V, F, rock, smooth=True); s.box((0, 20, -.1), (16, 80, .2), rock); wood = s.mat("minewood", (.16, .09, .05), rough=.9, vary=.3); from documentary_v2.scenes_story import lamp
        for y in (-4, 3, 10, 18, 27): [s.cyl((e * 4.3, y, 0), (e * 4.0, y, 4.1), .15, wood) for e in (-1, 1)]; s.cyl((-4.3, y, 4.15), (4.3, y, 4.15), .16, wood); s.ball((1.5, y, 3.85), .09, s.glow("minelamp", (1, .72, .38), 30), 12); lamp(s, (1.5, y, 3.6), 240, (1, .74, .48), .3)
        return lambda x, y: 0.0

    def high(x: Any, y: Any) -> Any:
        d = np.hypot(x, y); far = np.clip((d - 45) / 260, 0, 1) ** 1.4; return rise * far * (.25 + 1.5 * air.fbm(x * .006 + 50 + seed, y * .006 + 50, 21 + seed, 5) ** 1.4) + .35 * np.clip((d - 9) / 20, 0, 1) * (air.fbm(x * .09 + 30, y * .09 + 30, 5, 3) - .5)
    t = np.linspace(-1, 1, 230); t = np.sign(t) * (abs(t) * .12 + abs(t) ** 2.6 * .88) * 620; X, Y = np.meshgrid(t, t); Z = high(X, Y); i = np.arange(230 * 230).reshape(230, 230); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    s.mesh("grid", np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), F.tolist(), s.mat("ground_" + land, look, rough=1 if land != "snow" else .75, vary=.45 if land != "snow" else .08, scale=.5, bump=.35), smooth=True); at = lambda x, y: float(high(np.array([float(x)]), np.array([float(y)]))[0])
    if land in ("field", "forest"):
        from documentary_v2.scenes_story import foliage
        plant, clump = foliage(s); bark = s.mat("bark", (.12, .075, .045), rough=.95, vary=.3)
        for _ in range(46 if land == "forest" else 16):
            a, r = rng.uniform(0, math.tau), rng.uniform(15 if land == "forest" else 38, 80); x, y = r * math.cos(a), r * math.sin(a)
            if y < 4 and abs(x) < 16: continue
            h = rng.uniform(6, 12) * (1.4 if land == "forest" else 1); z = at(x, y); s.cyl((x, y, z - .3), (x, y, z + h * .6), .03 * h, bark, .012 * h); [clump(x + rng.uniform(-.14, .14) * h, y + rng.uniform(-.14, .14) * h, z + h * (.55 + .14 * q), h * (.30 - .04 * q), 190, h * .085) for q in range(3)]
        plant([s.mat(f"leaf{i}", c, rough=.7) for i, c in enumerate(((.07, .15, .04), (.10, .18, .05), (.05, .12, .04), (.13, .17, .05)))])
    if land in ("desert", "hills", "snow"):
        m = s.mat("boulder", tuple(c * .8 for c in look), rough=.95, vary=.4, bump=.5)
        for _ in range(30): a, r = rng.uniform(0, math.tau), rng.uniform(9, 60); x, y = r * math.cos(a), r * math.sin(a); (y > 2 or abs(x) > 14) and setattr(s.ball((x, y, at(x, y)), rng.uniform(.15, .9), m, 10), "scale", (rng.uniform(.8, 1.5), rng.uniform(.7, 1.3), rng.uniform(.5, .9)))
    return at


def _put(s: Any, name: str, x: float, y: float, z: float, turn: float, i: int, pace: float) -> Any:
    """One object on its spot. People come from the scene's own figures."""
    from documentary_v2 import props
    phase = s.rng.random(); root = s.empty((x, y, z)); root.rotation_euler.z = turn; kit = props.Kit(s, root, phase, pace); what = store()[name]["make"](kit)
    if what and what[0] == "person":
        import math as m_
        _, colour, extra = what; f = props.who(s, None, i, (x, y, z), m_.degrees(turn), "", phase, {"gun": (.46, .44, .26), "helmet": (.95, .42, .10)}.get(extra), pace, bool(extra)); root = f.root
        if extra:          # a helmet sits on the head, a rifle hangs on the shoulder
            hat = s.empty(); hat.parent = root; c = kit.olive if extra == "gun" else s.mat("helmet", (.80, .52, .03), rough=.35); s.lathe([(.150, -.01), (.142, .05), (.118, .115), (.07, .155), (.001, .168)], c, seg=22, parent=hat); s.lathe([(.172, -.015), (.150, .012)], c, seg=22, parent=hat)
            if extra == "helmet": s.ball((0, -.145, .07), .032, s.glow("headlight", (1, .95, .82), 30), 10, hat)
            else: gun = s.empty(); gun.parent = root; s.cyl((-.16, .13, .78), (-.19, .17, 1.72), .019, kit.dark, .012, 10, gun); s.cyl((-.155, .125, .72), (-.168, .14, 1.15), .036, kit.wood, .026, 10, gun)
            def on_head(t: float, u: float, f: Any = f, hat: Any = hat) -> None: n = f.body.moves.at["head"]; hat.location = tuple(f.P[n] + f.R[n] @ __import__("numpy").array([0, -.012, .115]))
            s.on(on_head); on_head(0, 0)
    return root


def alone(s: Any, things: list[str], land: str, cam: int, T: float) -> None:
    """A hall with a lit pedestal, the deep sea or open space: the thing itself is looked at, and turns or drifts a little."""
    from mathutils import Vector
    from documentary_v2.film_scenes import shoot
    from documentary_v2.scenes_story import _studio, area
    x = store(); w, l, h = x[things[0]]["size"]; rng = s.rng; big = max(w, l, h); k = 2.4 / big; tall = 1.3 if s.portrait else 1; hold = s.empty(); hold.scale = (k,) * 3; w, l, h = w * k, l * k, h * k          # everything is looked at as if it were as large as a man
    _put(s, things[0], 0, 0, 0, 0, 0, 0).parent = hold; up = 0.0
    if land == "museum":
        _studio(s, (.012, .012, .015)); up = .55; s.box((0, 0, -.05), (40, 40, .1), s.mat("hallfloor", (.060, .050, .045), rough=.28, vary=.25, scale=.6)); s.box((0, 7, 4), (40, .3, 9), s.mat("hallwall", (.10, .075, .065), rough=.9, vary=.2)); s.cyl((0, 0, 0), (0, 0, .5), max(.5, max(w, l) * .56), s.mat("plinth", (.30, .28, .26), rough=.6, vary=.15), None, 48); s.cyl((0, 0, .5), (0, 0, up), max(.54, max(w, l) * .59), s.mat("plinthtop", (.16, .13, .10), rough=.4), None, 48)
        [s.cyl((e * (4.5 + 3 * q), 6, 0), (e * (4.5 + 3 * q), 6, 8), .38, s.mat("pillar", (.34, .30, .26), rough=.8, vary=.2), None, 24) for e in (-1, 1) for q in (0, 1)]; [area(s, (e * (4.5 + 3 * q), 5.2, .3), (e * (4.5 + 3 * q), 6, 6), 60, (1, .70, .42), .4) for e in (-1, 1) for q in (0, 1)]
        area(s, (-2.2, -3.0, 4.6), (0, 0, up + h * .5), 420, (1, .88, .70), .9); area(s, (3.2, -1.0, 2.6), (0, 0, up + h * .5), 120, (.50, .66, 1), 1.4); area(s, (.6, 3.0, 4.0), (0, 0, up + h * .6), 260, (1, .78, .52), 1.0); hold.location.z = up
    elif land == "deep":
        s.sky("night", fog=.05); s.fog = (.004, .040, .066); s.mats.clear(); _studio(s, (.004, .034, .056)); still = x[things[0]]["moves"] != "swim"; sand = s.mat("seabed", (.22, .22, .17), vary=.35, scale=.7, bump=.6); s.grid(90, 90, 110, 110, sand, lambda a, b: -.25 + .35 * math.sin(a * .31 + math.sin(b * .27)) * math.cos(b * .23) + .05 * math.sin(a * 2.1 + b * 1.3)); up = -.1 if still else 1.3
        hold.location.z = up; [setattr(s.ball((rng.uniform(-16, 16), rng.uniform(1.5, 22), -.2), rng.uniform(.2, 1.1), s.mat("reef", (.10, .12, .11), vary=.4, bump=.6), 10), "scale", (1.3, 1, .6)) for _ in range(34)]
        for _ in range(70): a, b, c, ph = rng.uniform(-5, 5), rng.uniform(-4, 5), rng.uniform(0, 4), rng.random() * 6; o = s.ball((a, b, c), rng.uniform(.004, .014), s.glow("snowsea", (.55, .85, .95), 1.1), 5); s.on(lambda t, u, o=o, a=a, b=b, c=c, ph=ph: setattr(o, "location", (a + .12 * math.sin(t * .5 + ph), b, c - .05 * t)))
        area(s, (-1.5, -1.5, 8), (0, 0, 1), 900, (.45, .86, 1), 3.5); area(s, (2.8, -3.5, 2.2), (0, 0, up + h * .5), 240, (.80, .96, 1), .9); area(s, (-3.5, 2.5, 2.5), (0, 0, up + h * .5), 160, (.20, .60, .85), 2)
        if not still: s.on(lambda t, u: (setattr(hold, "location", (.10 * math.sin(t * .7), .0, up + .12 * math.sin(t * .9))), setattr(hold, "rotation_euler", (.03 * math.sin(t * .8), .04 * math.sin(t * .6), .6 + .10 * math.sin(t * .5)))))
    else:
        s.sky("space"); sun = area(s, (-9, -7, 5), (0, 0, 0), 5200, (1, .96, .90), 1.2); area(s, (6, 5, -2), (0, 0, 0), 420, (.30, .48, 1), 5); hold.location.z = -h / 2; up = -h / 2; s.on(lambda t, u: setattr(hold, "rotation_euler", (0, 0, .25 + .07 * t)))
    mid = Vector((0, 0, up + h * .5)); d = max(1.5, w * .95, l * .8, h * 1.05) * (1.28 if land == "space" else 1) * tall; keys = {0: ((-1.0, -2.2, .35), (-.6, -2.0, .28)), 1: ((.55, -1.35, .02), (.28, -1.15, .06)), 2: ((-1.9, -.9, .18), (-1.65, -1.25, .22)), 3: ((.8, -1.6, 1.25), (.4, -1.6, 1.0)), 4: ((1.55, -1.45, .08), (1.15, -1.65, .16))}[cam]; flip = -1 if s.p.get("mirror") else 1; eyes = [mid + Vector((q[0] * flip, q[1], q[2])) * d for q in keys]; low = .18 if land == "museum" else .25 if land == "deep" else -99
    shoot(s, [(a.x, a.y, max(low, a.z)) for a in eyes], [tuple(mid), tuple(mid)], 30, 4 if land != "space" else 0, (lambda: mid) if land != "space" else None, .003, far=900)


def story_set(s: Any) -> None:
    """`land`, `things` (the first is the one the sentence is about), `act` (run, burn, explode, shoot, sink), `year`. `cam` 0: the whole place; 1: close, low; 2: beside it; 3: from above; 4: past the second thing."""
    from mathutils import Vector
    from documentary_v2 import air, drama
    from documentary_v2.film_scenes import camera_ready, shoot
    from documentary_v2.scenes_story import _studio, area
    camera_ready(s); p = s.p; cam = int(s.shot.get("cam", 0)) % 5; T = (s.frames - 1) / s.fps; x = store(); things = [n for n in p.get("things", ["crates"]) if n in x] or ["crates"]; main = x[things[0]]; land = p.get("land", "field"); act = p.get("act", ""); w, l, h = main["size"]; rng = s.rng; tall = 1.35 if s.portrait else 1; flip = -1 if p.get("mirror") else 1; sky = p.get("sky", "gold"); night = sky in ("night",)
    if land in ("museum", "deep", "space"): alone(s, things, land, cam, T); return
    if land in ("table", "room"):
        dusk = p.get("year", 2000) < 1900; tone = (1, .66, .36) if dusk else (1, .80, .58); _studio(s, (.016, .017, .021)); wood = s.mat("table", (.17, .080, .036), rough=.42, vary=.35, scale=2, bump=.1)
        if land == "table":
            s.box((0, .1, -.03), (2.6, 1.5, .06), wood); s.box((0, 2.2, .8), (7, .1, 4), s.mat("wall", (.085, .070, .060), rough=.9, vary=.3)); n = len(things)
            for i, name in enumerate(things): _put(s, name, (0, -.52, .50)[i] if n > 1 else 0, (0, .22, .20)[i], 0, (0, .25, -.3)[i], i, 0)
            b = s.ball((.72, .45, .42), .05, s.glow("bulb", tone, 30), 14); s.cyl((.72, .45, 0), (.72, .45, .34), .012, s.mat("lampfoot", (.35, .22, .07), rough=.35, metal=.7)); s.lathe([(.16, .33), (.07, .50)], s.mat("shade", (.10, .22, .13), rough=.5), (.72, .45, 0), 28)
            area(s, (.68, .05, .78), (0, 0, .05), 9, tone, .3); area(s, (-1.1, -.6, .9), (0, 0, .1), 5, (.48, .65, 1), .9); area(s, (0, 1.4, 1.2), (0, 0, .1), 6, tone, .8); r = max(.30, w * .62, h * 1.1); eye = lambda: Vector((0, 0, h * .45)); far = 60
            keys = {0: ([(-r * 1.3, -r * 2.5, r * 1.7), (-r * .7, -r * 2.2, r * 1.4)], 27), 1: ([(r * .9, -r * 1.7, h * .7 + .07), (r * .5, -r * 1.3, h * .7 + .05)], 30), 2: ([(-r * 2.1, -r * .9, r * .9), (-r * 1.6, -r * 1.5, r * .8)], 30), 3: ([(.05, -r * .9, r * 2.9), (.02, -r * .5, r * 2.3)], 27), 4: ([(r * 1.5, -r * 1.9, r * 1.1), (r * 1.1, -r * 1.5, r * .9)], 32)}[cam]
            shoot(s, [(a * tall * flip, b * tall, c * tall) for a, b, c in keys[0]], [(0, 0, h * .45), (0, 0, h * .45)], keys[1], 3.2, eye, .003, far=far); return
        s.box((0, 0, -.05), (12, 12, .1), s.mat("floor", (.13, .065, .033), rough=.45, vary=.35, scale=2)); wall = s.mat("roomwall", (.19, .175, .15), rough=.95, vary=.2); s.box((0, 4.2, 2), (12, .2, 4.4), wall); [s.box((e * 5, 0, 2), (.2, 12, 4.4), wall) for e in (-1, 1)]; bright = (.62, .76, 1) if night else (1, .87, .70)
        for wx in (-2.4, 2.4): s.box((wx, 4.07, 2.1), (1.3, .05, 1.8), s.glow("day", bright, .5 if night else 3)); s.box((wx, 4.03, 2.1), (.06, .05, 1.8), wood); s.box((wx, 4.03, 2.1), (1.3, .05, .06), wood); area(s, (wx, 3.8, 2.3), (wx * .3, 0, .6), 90 if not night else 25, bright, 1.3)
        area(s, (-2.5, -3, 3.3), (0, 0, .8), 130, tone, 1.2); area(s, (3.5, -2, 2.2), (0, 0, 1), 45, (.5, .66, 1), 2); k = min(4, main["many"])
        for i in range(k): _put(s, things[0], (i - (k - 1) / 2) * (w + .9), .25 * (i % 2), 0, 0, i, 0)
        for i, name in enumerate(things[1:]): _put(s, name, (-1, 1)[i % 2] * (w * k / 2 + 1.3), .9, 0, .2, i, 0)
        r = max(1.5, w * .7, h * .8); keys = {0: ((-r * 1.1, -r * 2.2, 1.7), (-r * .5, -r * 2.0, 1.55)), 1: ((r * .8, -r * 1.5, 1.0), (r * .5, -r * 1.2, 1.05)), 2: ((-r * 1.9, -r * .9, 1.3), (-r * 1.5, -r * 1.3, 1.3)), 3: ((r * .9, -r * 1.7, 2.9), (r * .5, -r * 1.7, 2.6)), 4: ((r * 1.5, -r * 1.4, 1.5), (r * 1.1, -r * 1.5, 1.4))}[cam]
        shoot(s, [(max(-4.6, min(4.6, a * flip)), b * tall, c) for a, b, c in keys], [(0, 0, h * .55), (0, 0, h * .55)], 21 if s.portrait else 19, 4, lambda: Vector((0, 0, h * .6)), .003, far=80); return
    s.sky(sky if sky in ("dawn", "day", "gold", "dusk", "night") else "gold")
    if land == "sea": wide = max(900, 9 * l); s.water(wide, wide, (0, 200 if l < 60 else 0, 0), amp=.22, n=150 if l < 60 else 260, wl=1.3 if l < 60 else 4); at = lambda a, b: .0
    elif land == "mine": _studio(s, (.0015, .0012, .0012)); at = need_land(s, "mine")
    else: at = need_land(s, land)
    gait = main["moves"]; fast = act == "run" or gait in ("fly", "swim"); pace = {"run": 7.0, "walk": 1.1, "march": 1.35, "drive": 9.0, "sail": 1.6, "fly": 9.0, "swim": 2.6}.get(gait, 0) * (1 if gait != "run" or fast or things[0] == "emu" else 0)
    if main.get("pace") and gait == "walk": pace = main["pace"] * (3.4 if fast and main["pace"] >= .6 else 1)          # an animal of the store walks at its own speed
    if land == "mine": pace = min(pace, 1.2)
    if act in ("burn", "explode") and gait == "drive": pace = 0
    many = main["many"] if land != "mine" else min(main["many"], 7); mov = pace * T; turn = (.5, .25, math.pi / 2 - .25, .6, .35)[cam]; way = Vector((math.sin(turn), -math.cos(turn), 0)); roots = []
    spots = [(0.0, 0.0)]
    for i in range(1, many): a = i * 2.4; r = (w + l) * .62 * math.sqrt(i) * (1.15 if gait in ALIVE else 1.5); spots.append((r * math.cos(a) * (1.3 if land != "mine" else .6), abs(r * math.sin(a)) * (1 if gait != "march" else .7)))
    if gait == "march": spots = [((i % 3 - 1) * 1.3, (i // 3) * 1.5) for i in range(many)]
    start = -way * mov * .5
    for i, (a, b) in enumerate(spots):
        q = Vector((a, b, 0)) + start; jitter = 0 if many == 1 or gait == "march" else rng.uniform(-.25, .25); o = _put(s, things[0], q.x, q.y, at(q.x, q.y) + (11 if main["where"] == "air" else 0), turn + (jitter if pace else rng.uniform(-.5, .5) if many > 1 else 0), i, pace); roots.append(o)
        if pace and things[0] not in ("soldier", "miner", "crowd"):
            bob = 0 if main.get("pace") else {"run": .07, "drive": .012, "sail": .10, "fly": .25, "swim": .5, "walk": .02}.get(gait, 0); ph = rng.random() * 6; base = o.location.copy(); ahead = Vector((math.sin(o.rotation_euler.z), -math.cos(o.rotation_euler.z), 0))
            def go(t: float, u: float, o: Any = o, base: Any = base, ahead: Any = ahead, bob: float = bob, ph: float = ph) -> None:
                v = base + ahead * pace * t; lift = bob * (abs(math.sin(t * 6.5 + ph)) if gait == "run" else math.sin(t * (1.2 if gait in ("sail", "fly", "swim") else 9) + ph)); down = .35 * t ** 1.5 if act == "sink" and gait == "sail" else 0; o.location = (v.x, v.y, (at(v.x, v.y) if land != "sea" and gait != "fly" else base.z) + lift - down)
                if gait == "sail": o.rotation_euler.x = .035 * math.sin(t * 1.1 + ph) - (.05 * t if act == "sink" else 0); o.rotation_euler.y = .05 * math.sin(t * .9 + ph)
            s.on(go)
    fine = isinstance(p.get("fine"), dict) and p["fine"].get("cinema")
    if fine and gait in ("walk", "run", "march", "drive") and not p["fine"].get("wet") and (land == "desert" or fast and land in ("field", "hills", "snow")): air.kicked(s, roots, land, pace, (w, l), rng)
    size = max(w, l * .8, h * 1.25) * (1 if many == 1 else min(3.2, 1 + .32 * math.sqrt(many)))
    for i, name in enumerate(things[1:]):
        o = x[name]; big = max(o["size"][:2]); side = (-1, 1)[i % 2]; n = min(5, o["many"]); reach = size * .55 + big * .6 + 1.0; behind = reach * (.9 if o["size"][2] > h else -.15)
        for j in range(n): a, b = side * reach + (j % 3 - 1) * (o["size"][0] + .7), behind + (j // 3) * (o["size"][1] + .8); a = max(-3, min(3, a)) if land == "mine" else a; _put(s, name, a, b, at(a, b), side * .35 if o["size"][2] < 6 else 0, j, 0)
    g = at(0, 0); mid = Vector((0, 0, g + h * .5 + (11 if main["where"] == "air" else 0)))
    if act in ("burn", "explode") and land != "mine":
        spot = Vector((w * .1, -l * .1, g + h * (.85 if h < 8 else .2))); drama.fireball(s, spot, T * .22 if act == "explode" else -.5, min(7, max(1.0, size * (.55 if act == "explode" else .42)))); fine and air.embers(s, spot, min(5, size * .5), rng); act == "explode" and drama.sparks(s, spot, T * .22, 46, 12, way=(0, -.3, 1))
    if land == "mine": area(s, (-2.5, -6, 3.2), (0, 0, 1), 260, (1, .78, .55), 1.2)
    elif night: area(s, (-size * 2, -size * 2, size * 2), tuple(mid), 120 * size ** 2, (.50, .66, 1), size); area(s, (size * 1.5, -size, size), tuple(mid), 50 * size ** 2, (1, .74, .46), size * .4)
    else: area(s, (size * 1.2, -size * 2.2, size * 1.4), tuple(mid), 26 * size ** 2, (1, .88, .74), size)
    follow = .5 if pace and cam in (1, 2) else .18 if pace else 0; drift = way * mov * follow; d = max(size, 2.3) * (1.35 if gait == "sail" else 1) * tall; lo, up = mid.z, g
    d *= .44 if land == "sea" and l > 60 else .68 if h > 9 else 1; keys = {0: ((-d * 1.0, -d * 1.9, up + max(1.5, h * .75)), (-d * .6, -d * 1.65, up + max(1.35, h * .6)), 24), 1: ((d * .75, -d * 1.15, up + max(.55, h * (.9 if gait == "sail" else .22))), (d * .45, -d * .95, up + max(.65, h * (.9 if gait == "sail" else .30))), 24), 2: ((-d * 1.5, -d * .7, up + max(.8, h * .55)), (-d * 1.35, -d * .95, up + max(.9, h * .5)), 28), 3: ((d * .9, -d * 1.6, up + d * 1.25 + h * .4), (d * .55, -d * 1.5, up + d * 1.0 + h * .4), 24), 4: ((d * 1.55, -d * 1.3, up + max(1.3, h * .5)), (d * 1.1, -d * 1.35, up + max(1.2, h * .5)), 30)}[cam]
    a, b = Vector(keys[0]), Vector(keys[1]); a.x, b.x = a.x * flip, b.x * flip; aim = Vector((0, 0, lo if h < 9 or not s.portrait else lo))
    if land == "mine": a, b = (Vector((max(-3.4, min(3.4, v.x)), max(-11, v.y), min(3.3, v.z))) for v in (a, b))
    if land == "street": a, b = (Vector((max(-9.5, min(9.5, v.x)) if h < 9 else max(-12, min(12, v.x)), v.y, v.z)) for v in (a, b))
    if main["where"] == "air": a.z, b.z = a.z + 3, b.z + 6
    if h > 9: a.z = b.z = up + 1.7; lens = 17
    else: lens = keys[2]
    if land not in ("sea", "mine", "street"): a.z, b.z = max(a.z, at(a.x, a.y) + .3), max(b.z, at(b.x, b.y) + .3)
    hits = [(T * .22 + .05, .5)] if act == "explode" else None; shoot(s, [tuple(a - drift), tuple(b + drift)], [tuple(aim - drift), tuple(aim + drift)], lens, 0, None, .004 if not fast else .008, hits, far=6000)


SCENES: dict[str, Any] = {"story_set": story_set}
