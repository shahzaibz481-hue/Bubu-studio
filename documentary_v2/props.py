"""The store of things: every object is built from simple shapes in its true size (metres), stands on the ground and looks towards -y.
`THINGS` says which words call it, how large it is, and what it can do. story_set.py puts them into a place as the sentence asks.
No AI and nothing downloaded: a new thing is one small function here."""
from __future__ import annotations

import math
from typing import Any, Callable

TAU = 2 * math.pi
THINGS: dict[str, dict[str, Any]] = {}


def thing(words: str, size: tuple[float, float, float], many: int = 1, moves: str = "", where: str = "", since: int = 0, until: int = 9999, indoors: bool = False) -> Callable[[Any], Any]:
    """`size`: width, length, height. `many`: how many stand together. `moves`: run, drive, sail, fly or nothing. `where`: the only kind of land it is put on. `since`/`until`: the years of stories it belongs to."""
    def keep(f: Any) -> Any: THINGS[f.__name__] = {"make": f, "words": words, "size": size, "many": many, "moves": moves, "where": where, "since": since, "until": until, "indoors": indoors}; return f
    return keep


DYES = ((.30, .36, .48), (.62, .52, .38), (.52, .20, .18), (.30, .40, .32), (.78, .76, .70), (.24, .24, .28), (.66, .58, .30), (.42, .30, .24))


def who(s: Any, parent: Any, i: int, at: tuple, turn: float = 0, pose: str = "", phase: float = 0, dye: tuple | None = None, pace: float = 0, men: bool = False) -> Any:
    """A person with a face, hands and clothes (actors.py); `i` decides who it is. In old stories the clothes are darker."""
    from documentary_v2 import actors
    cast = tuple(x for x in actors.MEN if x != "gentleman") if men else actors.MEN if s.p.get("year", 2000) < 1850 else ("engineer", "woman", "villager", "gentleman", "lady", "worker", "sailor", "commander"); k = .7 if s.p.get("year", 2000) < 1940 else 1
    if s.p.get("year", 2000) < 1950: cast = tuple(x for x in cast if x not in ("sailor", "woman", "villager"))          # they wear T-shirts
    f = actors.Figure(s, cast[i % len(cast)], at, turn, pace, phase, dye or tuple(c * k for c in DYES[(i * 5 + int(phase * 31)) % len(DYES)]), 1, pose)
    if parent is not None: f.root.parent = parent
    return f


class Kit:
    """Short names for building one object under its own root."""
    def __init__(self, s: Any, root: Any, phase: float = 0.0, going: float = 0.0) -> None:
        self.s, self.root, self.phase, self.going, self.rng = s, root, phase, going, s.rng
        m = lambda n, c, r=.7, **k: s.mat("prop_" + n, c, rough=r, **k); self.m = m
        self.wood, self.dark, self.steel, self.black, self.rust = m("wood", (.20, .115, .06), .8, vary=.35, scale=3, bump=.25), m("darkwood", (.085, .045, .024), .7, vary=.3, scale=3), m("steel", (.36, .38, .40), .38, metal=.7, vary=.15), m("black", (.022, .022, .025), .55), m("rust", (.24, .10, .045), .9, vary=.5, scale=2, bump=.3)
        self.white, self.stone, self.brick, self.cloth, self.glass, self.brass = m("white", (.72, .70, .65), .7, vary=.12), m("stone", (.40, .37, .32), .9, vary=.3, scale=1.2, bump=.3), m("brick", (.34, .13, .075), .9, vary=.3), m("canvas", (.46, .41, .29), .95, vary=.2), m("glass", (.02, .03, .04), .08), m("brass", (.55, .36, .11), .32, metal=.8)
        self.red, self.green, self.olive, self.skin, self.paper, self.gold = m("red", (.42, .035, .025), .45), m("green", (.045, .15, .07), .5), m("olive", (.11, .12, .055), .6, vary=.25), m("skin", (.34, .19, .11), .7), m("paper", (.74, .69, .56), .9), m("gold", (.80, .50, .10), .28, metal=.9)

    def box(self, c: tuple, size: tuple, mat: Any, rot: float = 0, tilt: float = 0) -> Any:
        o = self.s.box(c, size, mat, rot, self.root); o.rotation_euler.x = tilt; return o

    def cyl(self, a: tuple, b: tuple, r: float, mat: Any, r2: float | None = None, seg: int = 18) -> Any: return self.s.cyl(a, b, r, mat, r2, seg, self.root)
    def ball(self, c: tuple, r: float, mat: Any, squash: float = 1, seg: int = 20) -> Any: return self.s.ball(c, r, mat, seg, self.root, squash)

    def mesh(self, v: list, f: list, mat: Any, smooth: bool = False) -> Any: o = self.s.mesh("prop", v, f, mat, smooth=smooth); o.parent = self.root; return o

    def roof(self, w: float, l: float, z: float, h: float, mat: Any, over: float = .3) -> Any:
        a, b = w / 2 + over, l / 2 + over; return self.mesh([(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z), (0, -b, z + h), (0, b, z + h)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (0, 3, 2, 1)], mat)

    def wheel(self, x: float, y: float, r: float, w: float = .22, old: bool = False) -> Any:
        e = self.s.empty((x, y, r)); e.parent = self.root; c = self.s.cyl((-w / 2, 0, 0), (w / 2, 0, 0), r, self.dark if old else self.black, None, 26, e); self.s.cyl((-w / 2 - .012, 0, 0), (w / 2 + .012, 0, 0), r * (.84 if old else .52), self.wood if old else self.steel, None, 20, e)
        if self.going: self.s.on(lambda t, u, e=e, r=r: setattr(e.rotation_euler, "x", self.going * t / r))
        return c

    def limb(self, at: tuple, parts: list[tuple], swing: float, speed: float, shift: float) -> Any:
        """A leg that swings from its joint. `parts`: (from, to, thickness, material)."""
        j = self.s.empty(at); j.parent = self.root
        for a, b, r, r2, mat in parts: self.s.cyl(a, b, r, mat, r2, 10, j)
        if swing: self.s.on(lambda t, u: setattr(j.rotation_euler, "x", swing * math.sin(t * speed + shift)))
        return j


# ---------------------------------------------------------------- animals
@thing(r"\bemus?\b|ostrich\w*|\bbirds?\b(?=[^.]*\b(ran|run|walk\w*|fell|feathers|wheat)\b)", (.6, 1.4, 1.8), 14, "run", "land")
def emu(k: Kit) -> None:
    f, d = k.m("feather", (.11, .075, .045), 1, vary=.5, scale=9, bump=.6), k.m("leg", (.10, .09, .08), .8); run = k.going > 0; v = 13 if run else 0
    k.ball((0, .1, 1.12), .46, f, .78).scale = (.82, 1.25, 1); k.ball((0, .55, 1.04), .30, f, .9)
    for i in range(26): a = i * 2.4; x, y = .36 * math.cos(a), .15 + .5 * math.sin(a); k.cyl((x * .7, y, 1.25), (x * 1.15, y + .18, .80), .05, f, .01, 6)
    n = k.s.empty((0, -.38, 1.25)); n.parent = k.root; s = k.s
    for a, b, r, q in (((0, 0, 0), (0, -.16, .28), .11, .07), ((0, -.16, .28), (0, -.14, .58), .07, .05)): s.cyl(a, b, r, f if r > .1 else k.m("neck", (.07, .085, .10), .9), q, 12, n)
    s.ball((0, -.17, .62), .078, k.m("neck", (.07, .085, .10), .9), 14, n, .9); s.cyl((0, -.22, .61), (0, -.35, .585), .03, k.black, .006, 10, n); [s.ball((e * .062, -.20, .645), .016, k.m("eye", (.25, .08, .01), .1), 8, n) for e in (-1, 1)]
    k.s.on(lambda t, u: setattr(n, "rotation_euler", (.10 * math.sin(t * (v or 1.3) + k.phase) - (.25 if run else 0), 0, .35 * math.sin(t * .9 + k.phase * 2) * (not run))))
    for e in (-1, 1): k.limb((e * .13, .12, .95), [((0, 0, 0), (0, .10, -.42), .09, .035, f), ((0, .10, -.42), (0, -.03, -.90), .026, .022, d), ((0, -.03, -.90), (0, -.26, -.93), .03, .012, d)], .75 if run else 0, v, k.phase + (math.pi if e > 0 else 0))


def _beast(k: Kit, coat: Any, size: float, neck: float, legs: float, body: tuple, head: float, horns: bool = False, tail: float = .5) -> None:
    run = k.going > 0; v = 9 / size ** .5; z = legs; w, l, h = body; k.ball((0, 0, z + h * .7), h, coat, 1).scale = (w / h, l / h, 1); k.ball((0, -l * .55, z + h * .85), h * .86, coat, 1).scale = (w / h * .95, .9, 1); k.ball((0, l * .6, z + h * .8), h * .88, coat, 1).scale = (w / h * .95, .9, 1)
    a, b = (0, -l * .9, z + h * 1.05), (0, -l * .9 - neck * .75, z + h * 1.1 + neck * .6); k.cyl(a, b, h * .52, coat, h * .34); hd = (0, b[1] - head * .5, b[2] + head * .05); k.ball(hd, head * .42, coat, .9).scale = (.8, 1.45, .9); k.ball((0, hd[1] - head * .5, hd[2] - head * .1), head * .25, k.black if coat is not k.white else coat, .9)
    for e in (-1, 1):
        k.ball((e * head * .30, hd[1] - head * .12, hd[2] + head * .14), head * .06, k.black); k.ball((e * head * .34, hd[1] + head * .4, hd[2] + head * .30), head * .14, coat, 1.3)
        if horns: k.cyl((e * head * .2, hd[1] + head * .3, hd[2] + head * .35), (e * head * .7, hd[1] + head * .1, hd[2] + head * .8), head * .08, k.paper, .01)
        for y, p in ((-l * .62, 0), (l * .62, math.pi * .8)): k.limb((e * w * .62, y, z + h * .35), [((0, 0, 0), (0, 0, -z * .55 - h * .3), h * .30, h * .16, coat), ((0, 0, -z * .5 - h * .3), (0, 0, -z - h * .30), h * .15, h * .13, coat)], .55 if run else .03, v if run else 1, p + (math.pi if e > 0 else 0) + k.phase)
    k.cyl((0, l * 1.15, z + h * 1.1), (0, l * 1.3, z + h * 1.1 - tail), h * .12, coat, h * .05)


@thing(r"\bcows?\b|cattle|\boxen\b|\bbulls?\b|buffalo\w*", (.8, 2.4, 1.5), 7, "walk", "land")
def cow(k: Kit) -> None: _beast(k, (k.m("cowbrown", (.20, .085, .04), .8, vary=.3), k.m("cowblack", (.03, .028, .028), .8), k.white)[int(k.phase * 7) % 3], 1.4, .55, .72, (.36, .85, .42), .5, True)


@thing(r"\bdogs?\b|\bwol(f|ves)\b|huskies", (.4, 1.1, .7), 5, "run", "land")
def dog(k: Kit) -> None: _beast(k, k.m("dog", (.17, .13, .10), .9, vary=.5), .6, .22, .36, (.13, .34, .16), .26, False, -.15)


@thing(r"rabbits?\b|\bhares?\b", (.25, .5, .4), 16, "run", "land")
def rabbit(k: Kit) -> None:
    f = k.m("rabbit", (.26, .19, .13), 1, vary=.3); k.ball((0, .05, .17), .15, f, .9).scale = (.8, 1.3, 1); k.ball((0, -.17, .27), .085, f); [k.cyl((e * .035, -.15, .33), (e * .06, -.08, .50), .026, f, .014) for e in (-1, 1)]; k.ball((0, .25, .18), .05, k.white)
    if k.going: k.s.on(lambda t, u: setattr(k.root, "rotation_euler", (.3 * math.sin(t * 15 + k.phase), 0, k.root.rotation_euler.z)))


@thing(r"elephants?\b|mammoths?", (1.8, 4, 3), 3, "walk", "land")
def elephant(k: Kit) -> None:
    g = k.m("elephant", (.20, .185, .175), .95, vary=.3, scale=3, bump=.5); _beast(k, g, 3, .3, 1.1, (.78, 1.35, .95), 1.3, False, .9); [k.ball((e * .85, -1.9, 2.55), .55, g, 1).__setattr__("scale", (.18, .9, 1)) for e in (-1, 1)]
    for i in range(7): k.cyl((0, -2.55 - .05 * i, 2.2 - .27 * i), (0, -2.6 - .05 * i, 1.9 - .27 * i), .20 - .018 * i, g, .182 - .018 * i)
    [k.cyl((e * .25, -2.5, 2.0), (e * .32, -3.2, 1.75), .07, k.paper, .02) for e in (-1, 1)]


@thing(r"\bsharks?\b|\bwhales?\b|\bdolphins?\b", (1.2, 6, 1.6), 1, "swim", "sea")
def whale(k: Kit) -> None:
    g = k.m("whale", (.06, .075, .09), .35, vary=.2); v, f, n, q = [], [], 22, 18
    for i in range(n):
        u = i / (n - 1); r = 1.05 * math.sin(math.pi * min(.985, .04 + .95 * u ** .72)) ** .8 * (1 - .72 * u); v += [(r * math.cos(TAU * j / q), -4.5 + 9 * u, .2 + r * .9 * math.sin(TAU * j / q)) for j in range(q)]
        if i: f += [((i - 1) * q + j, (i - 1) * q + (j + 1) % q, i * q + (j + 1) % q, i * q + j) for j in range(q)]
    k.mesh(v, f, g, True); k.mesh([(0, 3.9, .2), (-1.6, 5.3, .25), (0, 4.7, .28), (1.6, 5.3, .25)], [(0, 3, 2, 1)], g); k.mesh([(-.12, .6, 1.0), (.12, .6, 1.0), (0, 1.5, 1.75), (0, 1.7, .9)], [(0, 1, 2), (1, 3, 2), (3, 0, 2)], g)


# ---------------------------------------------------------------- people in groups
@thing(r"\bsoldiers?\b|\barm(y|ies)\b|\btroops?\b|\bregiment|\bguards?\b", (.6, .5, 1.8), 12, "march", "land", since=1905)
def soldier(k: Kit) -> Any: return ("person", (.17, .16, .085), "gun")


@thing(r"\bminers?\b|\brescuers?\b|\bdrillers?\b|construction workers?", (.6, .5, 1.8), 5, "stand", "", since=1920)
def miner(k: Kit) -> Any: return ("person", (.62, .24, .04), "helmet")


@thing(r"\bcrowds?\b|\bfamil(y|ies)\b|\binvestors?\b|\bqueues?\b|\bcustomers?\b|\bpeople (came|ran|waited|stood|watched)|thousands of people|\bvillagers?\b|\bprotest\w*|passengers?|\bfarmers?\b|\bmillions\b[^.]*watch", (.6, .5, 1.75), 18, "stand", "", since=1850)
def crowd(k: Kit) -> Any: return ("person", ((.10, .12, .16), (.28, .20, .12), (.16, .05, .05), (.07, .11, .09), (.30, .29, .26))[int(k.phase * 97) % 5], "")


# ---------------------------------------------------------------- vehicles
@thing(r"\btrucks?\b|\blorr(y|ies)\b|\bconvoy", (2.1, 5.6, 2.4), 1, "drive", "land", since=1905)
def truck(k: Kit) -> None:
    old = k.s.p.get("year", 2000) < 1960; c = k.olive if old else k.m("truckred", (.38, .05, .03), .35, coat=True); w = 1.9
    k.box((0, .1, .78), (.9, 5.2, .18), k.black); k.box((0, 1.25, 1.02), (w, 3.0, .10), k.wood); [k.box((e * w / 2, 1.25, 1.3), (.06, 3.0, .5), k.wood if old else c) for e in (-1, 1)]; k.box((0, 2.75, 1.3), (w, .06, .5), k.wood if old else c); k.box((0, -.95, 1.28), (w * .92, 1.15, .75), c); k.box((0, -.95, 2.14), (w * .96, 1.3, .09), c)
    for e in (-1, 1): [k.box((e * w * .44, y, 1.88), (.07, .07, .5), c) for y in (-1.48, -.42)]; k.ball((e * .62, -2.62, 1.12), .15, k.s.glow("headlamp", (1, .88, .62), 6)); k.box((e * .80, -2.0, .98), (.42, 1.1, .07), c if not old else k.black); [k.wheel(e * .82, y, .46, .24) for y in (-1.95, 1.65)]
    k.box((0, -1.5, 1.90), (w * .84, .04, .42), k.glass, 0, -.1); k.box((0, -2.05, 1.16), (1.0, 1.15, .55), c); k.box((0, -2.64, 1.10), (.85, .05, .52), k.steel)


@thing(r"\bcars?\b|\btaxis?\b|limousine|automobiles?", (1.8, 4.4, 1.5), 1, "drive", "land", since=1900)
def car(k: Kit) -> None:
    old = k.s.p.get("year", 2000) < 1950; c = k.m("carblack", (.02, .022, .03), .18, coat=True) if old else k.m("carblue", (.05, .10, .20), .2, coat=True)
    if old: k.box((0, -1.2, .92), (.95, 1.5, .55), c); k.box((0, .55, .85), (1.5, 2.2, .45), c); k.box((0, .55, 1.42), (1.42, 1.8, .62), k.glass); k.box((0, .55, 1.78), (1.5, 2.0, .09), c); k.box((0, -1.97, .92), (.8, .06, .6), k.brass); [(k.ball((e * .55, -1.95, 1.05), .14, k.s.glow("headlamp", (1, .88, .62), 6)), k.box((e * .78, -.9, .68), (.3, 2.3, .06), k.black)) for e in (-1, 1)]
    else:
        prof = [(-2.15, .42), (-2.2, .75), (-1.1, .95), (-.45, 1.42), (1.0, 1.44), (1.75, 1.02), (2.15, .95), (2.15, .42)]; v = [(e * .84 * (1 if z < 1 else .82), y, z) for e in (-1, 1) for y, z in prof]; n = len(prof); k.mesh(v, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], c, False)
        [(k.mesh([(e * .80, -.95, 1.0), (e * .71, -.42, 1.36), (e * .71, .98, 1.37), (e * .80, 1.55, 1.0)], [(0, 1, 2, 3)], k.glass), k.ball((e * .6, -2.14, .72), .11, k.s.glow("headlamp", (1, .92, .8), 6))) for e in (-1, 1)]; k.mesh([(-.72, -1.06, .99), (.72, -1.06, .99), (.66, -.50, 1.37), (-.66, -.50, 1.37)], [(0, 1, 2, 3)], k.glass)
    for e in (-1, 1): [k.wheel(e * .78, y, .36 if not old else .42, .16 if old else .2) for y in (-1.4, 1.35)]


@thing(r"\bhelicopters?\b", (2.2, 9, 3.2), 1, "fly", "air", since=1945)
def helicopter(k: Kit) -> None:
    c = k.m("heli", (.55, .10, .04), .3, coat=True); k.ball((0, -.6, 1.5), 1.1, c, 1).scale = (.85, 1.55, .95); k.ball((0, -1.35, 1.6), .85, k.glass, 1).scale = (.9, 1.1, .9); k.cyl((0, .7, 1.75), (0, 5.4, 2.1), .32, c, .13); k.mesh([(0, 5.0, 2.0), (0, 5.8, 2.0), (0, 6.1, 3.1), (0, 5.7, 3.1)], [(0, 1, 2, 3)], c); k.cyl((0, -.5, 2.4), (0, -.5, 2.95), .10, k.black)
    for e in (-1, 1): k.cyl((e * .85, -2.0, .12), (e * .85, 1.0, .12), .05, k.black); [k.cyl((e * .85, y, .12), (e * .5, y, .8), .035, k.black) for y in (-1.3, .3)]
    r = k.s.empty((0, -.5, 2.95)); r.parent = k.root; [k.s.box((math.cos(a) * 2.5, math.sin(a) * 2.5, 0), (5, .24, .03), k.black, a, r) for a in (0, TAU / 3, 2 * TAU / 3)]; k.s.on(lambda t, u: setattr(r.rotation_euler, "z", 31 * t))


@thing(r"\btanks?\b(?! of)(?=[^.]*(war|army|gun|battle|soldier))|armou?red", (3, 6, 2.5), 2, "drive", "land", since=1916)
def tank(k: Kit) -> None:
    c = k.olive; k.box((0, 0, 1.15), (2.2, 5.2, .7), c); k.mesh([(-1.1, -2.6, .8), (1.1, -2.6, .8), (1.1, -3.1, 1.0), (-1.1, -3.1, 1.0), (-1.1, -2.2, 1.5), (1.1, -2.2, 1.5)], [(3, 2, 5, 4), (0, 1, 2, 3)], c); k.cyl((0, .1, 1.5), (0, .1, 2.15), 1.0, c, .85); k.cyl((0, -.8, 1.85), (0, -4.1, 1.95), .10, c, .08)
    for e in (-1, 1): k.box((e * 1.35, 0, .62), (.5, 5.6, .9), k.black); [k.wheel(e * 1.45, y, .40, .4) for y in (-2.3, -1.4, -.5, .4, 1.3, 2.2)]


@thing(r"\b(rowing|small|wooden|little|fishing) boats?\b|\brafts?\b|canoes?|\blifeboats?\b|\bboats?\b", (1.9, 6.5, 1.2), 1, "sail", "sea")
def boat(k: Kit) -> None:
    v, f, n = [], [], 15
    for i in range(n):
        u = i / (n - 1); w = .95 * math.sin(math.pi * (.012 + .90 * u)) ** .62; z = .75 + .5 * (2 * u - 1) ** 2; y = -3.2 + 6.4 * u; v += [(-w, y, z), (-w * .8, y, .1), (0, y, -.25), (w * .8, y, .1), (w, y, z)]
        if i: f += [((i - 1) * 5 + j, (i - 1) * 5 + j + 1, i * 5 + j + 1, i * 5 + j) for j in range(4)]
    k.mesh(v, f + [(0, 1, 2, 3, 4), tuple((n - 1) * 5 + j for j in range(5))], k.wood, True); [k.box((0, y, .5), (1.6, .3, .06), k.dark) for y in (-1.5, 0, 1.5)]
    for e in (-1, 1): o = k.cyl((e * .9, .2, .85), (e * 2.7, .7, -.05), .035, k.wood)
    for i, y in enumerate((-1.5, 0, 1.5)): who(k.s, k.root, i, (0, y, -.38), 0, "sit", .2 + .3 * i)


@thing(r"submarines?\b", (5, 40, 7), 1, "sail", "sea", since=1890)
def submarine(k: Kit) -> None:
    c = k.m("sub", (.045, .05, .055), .5, vary=.25); v, f, n, q = [], [], 30, 24
    for i in range(n):
        u = i / (n - 1); r = 2.4 * min(1, math.sin(math.pi * min(.99, .03 + .96 * u)) ** .45); v += [(r * math.cos(TAU * j / q), -18 + 36 * u, -.5 + r * math.sin(TAU * j / q)) for j in range(q)]
        if i: f += [((i - 1) * q + j, (i - 1) * q + (j + 1) % q, i * q + (j + 1) % q, i * q + j) for j in range(q)]
    k.mesh(v, f, c, True); k.box((0, -2, 3.0), (1.5, 5, 3.0), c); k.cyl((0, -2.5, 4.4), (0, -2.5, 7), .12, k.steel); k.cyl((0, -1.4, 4.4), (0, -1.4, 6.2), .08, k.steel); k.box((0, 0, 1.92), (1.1, 30, .12), k.black)


@thing(r"\bcarriages?\b|\bwagons?\b|\bcarts?\b|stagecoach", (1.8, 3.2, 2.2), 1, "drive", "land", until=1925)
def cart(k: Kit) -> None: k.box((0, 0, 1.0), (1.4, 2.6, .12), k.wood); [(k.box((e * .7, 0, 1.3), (.06, 2.6, .5), k.wood), k.wheel(e * .85, 0, .72, .10, True), k.cyl((e * .45, -1.3, 1.0), (e * .4, -3.2, .95), .045, k.wood)) for e in (-1, 1)]; [k.ball((.35 * math.cos(i * 2.4), .8 * math.sin(i * 1.7), 1.3 + .1 * (i % 3)), .34, k.cloth, .8) for i in range(7)]


# ---------------------------------------------------------------- machines, weapons, tools
@thing(r"machine[- ]guns?\b|\bguns?\b|\brifles?\b|\bbullets?\b", (1, 1.9, 1.3), 1, "", "land", since=1860)
def machine_gun(k: Kit) -> None:
    [k.cyl((0, .1, .78), p, .030, k.steel) for p in ((-.55, .75, 0), (.55, .75, 0), (0, -.75, 0))]; k.cyl((0, -.15, .92), (0, -.95, .92), .085, k.m("gunmetal", (.05, .055, .05), .4, metal=.6)); k.cyl((0, -.95, .92), (0, -1.15, .92), .028, k.black); k.box((0, .25, .92), (.14, .75, .20), k.m("gunmetal", (.05, .055, .05), .4, metal=.6)); k.cyl((0, .15, 1.04), (0, .15, 1.16), .17, k.black); k.box((0, .68, .95), (.24, .05, .14), k.wood); k.box((.38, .15, .14), (.30, .5, .28), k.olive)
    [k.cyl((.38 + .05 * i, -.05, .30), (.38 + .05 * i, .04, .30), .016, k.brass) for i in range(4)]
    if k.s.p.get("act") == "shoot":
        f = k.ball((0, -1.30, .92), .16, k.s.glow("muzzle", (1, .62, .20), 40), .7); k.s.on(lambda t, u: setattr(f, "scale", (1, 1.8, 1) if int(t * 24) % 3 == 0 else (.001,) * 3))


@thing(r"\bcannons?\b|artillery", (1.6, 3.4, 1.5), 3, "", "land", since=1400)
def cannon(k: Kit) -> None: k.cyl((0, 1.0, 1.0), (0, -1.6, 1.25), .24, k.brass, .15); k.ball((0, 1.05, 1.0), .24, k.brass); k.box((0, .5, .72), (.5, 2.6, .22), k.wood, 0, -.12); [k.wheel(e * .62, 0, .72, .1, True) for e in (-1, 1)]


@thing(r"\bdrill(s|ed|ing)?\b|\bborehole|\bplan [abc]\b|oil (well|rig)|derrick", (6, 6, 24), 1, "", "land", since=1860)
def drill_rig(k: Kit) -> None:
    for e in (-1, 1):
        for q in (-1, 1): k.cyl((e * 2.6, q * 2.6, 1.6), (e * .7, q * .7, 23), .13, k.red if k.s.p.get("year", 2000) > 1950 else k.wood); k.box((e * 2.6, q * 2.6, .8), (.5, .5, 1.6), k.steel)
    for i in range(9):
        z, w = 2.6 + i * 2.35, 2.6 - 1.9 * (1 + i * 2.35) / 21.4; z2, w2 = z + 2.35, 2.6 - 1.9 * (1 + (i + 1) * 2.35) / 21.4
        for a, b, c, d in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)): k.cyl((a * w, b * w, z), (c * w, d * w, z), .055, k.steel, None, 8); i < 8 and k.cyl((a * w, b * w, z), (c * w2, d * w2, z2), .045, k.steel, None, 8)
    k.box((0, 0, 1.55), (7, 7, .22), k.steel); k.box((0, 0, 23.2), (1.9, 1.9, .5), k.steel); k.box((4.9, 1, 1.5), (2.6, 4.5, 2.6), k.m("cabin", (.60, .44, .08), .5)); k.box((4.9, -1.27, 1.9), (1.5, .05, .8), k.glass)
    r = k.s.empty((0, 0, 0)); r.parent = k.root; k.s.cyl((0, 0, -1), (0, 0, 18), .16, k.steel, None, 8, r); k.s.box((0, 0, 9), (1.0, 1.0, 1.5), k.m("topdrive", (.60, .44, .08), .5), 0, r); [k.s.box((.18, 0, 1.9 + i * 1.2), (.06, .1, .5), k.black, 0, r) for i in range(6)]; k.s.on(lambda t, u: (setattr(r.rotation_euler, "z", 5 * t), setattr(r, "location", (0, 0, 1.5 - 3.2 * u))))
    k.ball((0, 0, 23.9), .16, k.s.glow("top", (1, .1, .05), 30))


@thing(r"\bcranes?\b|\bwinch|\bcapsules?\b|\bcables?\b", (5, 5, 11), 1, "", "land", since=1860)
def winch_tower(k: Kit) -> None:
    """A frame with a pulley over a shaft; a narrow steel capsule hangs on its cable and moves."""
    y = k.m("frame", (.62, .42, .06), .5); [k.cyl((e * 2.3, q * 1.2, 0), (e * .35, 0, 9.5), .14, y) for e in (-1, 1) for q in (-1, 1)]; k.cyl((-.5, 0, 9.5), (.5, 0, 9.5), .10, k.steel); k.cyl((-.12, 0, 9.5), (.12, 0, 9.5), .75, k.black, None, 28); k.cyl((-1, 0, .04), (-1, 0, .05), .01, k.steel); k.cyl((0, 0, 0), (0, 0, .35), .62, k.steel, None, 28); k.cyl((0, 0, .30), (0, 0, .36), .50, k.black, None, 28)
    c = k.s.empty((0, 0, 0)); c.parent = k.root; white = k.m("capsule", (.72, .73, .72), .4); k.s.cyl((0, 0, 0), (0, 0, 2.5), .30, white, None, 24, c); k.s.cyl((0, 0, 2.5), (0, 0, 3.0), .30, k.red, .10, 24, c); k.s.cyl((0, 0, -.3), (0, 0, 0), .14, k.red, .30, 24, c); [k.s.box((.285 * math.cos(a), .285 * math.sin(a), 1.35), (.07, .07, 1.7), k.black, a, c) for a in (i * TAU / 10 for i in range(10))]
    k.s.cyl((0, 0, 3), (0, 0, 14), .022, k.black, None, 8, c); k.cyl((.1, 0, 9.9), (5.5, 2.5, 1.0), .022, k.black); k.box((5.6, 2.6, .8), (1.5, 1.9, 1.5), y); up = k.s.p.get("act") != "sink"; k.s.on(lambda t, u: setattr(c, "location", (0, 0, -2.6 + 4.6 * (u if up else 1 - u)))); [setattr(o, "visible_shadow", True) for o in ()]


@thing(r"\bhole\b|\bshaft\b|iron lid|\blid\b|\bmanhole", (1.2, 1.2, .3), 1, "", "land")
def lid(k: Kit) -> None:
    k.cyl((0, 0, 0), (0, 0, .16), .62, k.rust, None, 36); k.cyl((0, 0, .16), (0, 0, .24), .50, k.rust, .47, 36); [k.ball((.55 * math.cos(i * TAU / 12), .55 * math.sin(i * TAU / 12), .18), .045, k.steel, .7) for i in range(12)]; [k.cyl((e * .14, 0, .22), (e * .14, 0, .33), .018, k.steel) for e in (-1, 1)]; k.cyl((-.14, 0, .33), (.14, 0, .33), .018, k.steel)


@thing(r"\b(?:an?|the|his|her|their|iron|steel|bank|locked) safes?\b(?! place| way| distance| side| return| landing| haven| hands| and)|\bvaults?\b", (1.1, 1, 1.5), 1, "", "room", since=1800, indoors=True)
def safe(k: Kit) -> None:
    c = k.m("safe", (.055, .075, .07), .4, metal=.4); k.box((0, .1, .75), (1.1, .9, 1.5), c); k.box((0, -.38, .75), (.95, .08, 1.35), c); k.cyl((-.1, -.42, .85), (-.1, -.50, .85), .12, k.brass, None, 28); [k.cyl((.2, -.44, .85), (.2 + .16 * math.cos(a), -.50, .85 + .16 * math.sin(a)), .016, k.brass) for a in (i * TAU / 5 for i in range(5))]; [k.ball((e * .36, -.43, z), .03, k.brass) for e in (-1, 1) for z in (.2, 1.3)]


@thing(r"\bmoney\b|\bdollars?\b|\bcash\b|\bbanknotes?\b|\bfortune\b|\bprofits?\b|\bpounds?\b(?! of)|\bloans?\b", (1, .8, .3), 1, "", "table", since=1700, indoors=True)
def banknotes(k: Kit) -> None:
    g, b = k.m("note", (.20, .29, .17), .9, vary=.2), k.m("band", (.70, .62, .42), .9)
    for i in range(22):
        x, y, n = -.42 + (i % 6) * .17 + k.rng.uniform(-.015, .015), -.16 + (i // 6) * .11, k.rng.randint(1, 5)
        for j in range(n): r = k.rng.uniform(-.08, .08); k.box((x, y, .011 + .022 * j), (.155, .066, .020), g, r); k.box((x, y, .011 + .022 * j), (.022, .068, .0215), b, r)


@thing(r"\bgold\b(?!en)|\btreasures?\b|\bingots?\b", (.9, .7, .35), 1, "", "table", indoors=True)
def gold_bars(k: Kit) -> None:
    for j in range(4):
        for i in range(6 - j): k.mesh([(x + (i - (5 - j) / 2) * .11, y, z + j * .047) for x, y, z in ((-.05, -.13, 0), (.05, -.13, 0), (.05, .13, 0), (-.05, .13, 0), (-.037, -.115, .045), (.037, -.115, .045), (.037, .115, .045), (-.037, .115, .045))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], k.gold)


@thing(r"\bstamps?\b|\bcoupons?\b|\benvelopes?\b|\bpostal\b", (.8, .6, .1), 1, "", "table", since=1840, indoors=True)
def envelopes(k: Kit) -> None:
    for i in range(11):
        x, y, r = k.rng.uniform(-.30, .30), k.rng.uniform(-.2, .2), k.rng.uniform(-.6, .6); z = .004 + .006 * i; k.box((x, y, z), (.23, .115, .004), k.paper if i % 3 else k.m("kraft", (.45, .33, .19), .9), r); c, d = math.cos(r), math.sin(r); q = lambda a, b: (x + a * c - b * d, y + a * d + b * c, z + .0026); k.box(q(.085, .032), (.032, .038, .002), (k.red, k.green)[i % 2], r)
        k.mesh([q(-.115, .0575), q(.115, .0575), q(0, -.005)], [(0, 1, 2)], k.m("flap", (.64, .58, .46), .9)) if i % 2 else [k.box(q(-.02, -.012 - .016 * j), (.10, .003, .001), k.black, r) for j in range(3)]


@thing(r"\bnewspapers?\b|\bheadlines?\b|\bjournalists?\b|\breporters?\b|\bthe press\b", (.9, .7, .25), 1, "", "table", since=1800, indoors=True)
def newspapers(k: Kit) -> None:
    ink = k.m("ink", (.07, .07, .07), .9)
    for i in range(9): k.box((.01 * math.sin(i * 2), 0, .012 + .022 * i), (.40, .56, .020), k.paper, .05 * math.sin(i * 1.7))
    z = .212; k.box((0, .215, z), (.33, .055, .002), ink, .05); k.box((-.09, .06, z), (.16, .19, .002), k.m("photo", (.22, .21, .19), .9, vary=.8, scale=14), .05); [k.box((.095, .14 - .018 * j, z), (.14, .006, .002), ink, .05) for j in range(9)]; [k.box((x, -.07 - .018 * j, z), (.10, .006, .002), ink, .05) for j in range(10) for x in (-.12, 0, .12)]


@thing(r"\btelephones?\b|\bphone(d|s)?\b|\bcall(ed)? (him|her|them|home|the police)\b", (.4, .4, .25), 1, "", "table", since=1885, indoors=True)
def telephone(k: Kit) -> None:
    b = k.m("bakelite", (.015, .015, .017), .15, coat=True); k.mesh([(x, y, z) for x, y, z in ((-.11, -.11, 0), (.11, -.11, 0), (.11, .09, 0), (-.11, .09, 0), (-.07, -.02, .10), (.07, -.02, .10), (.07, .07, .11), (-.07, .07, .11))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], b); d = k.cyl((0, -.068, .050), (0, -.080, .062), .058, k.white, None, 28); [k.ball((.040 * math.cos(a), -.082 - .028 * math.sin(a) * .7, .064 + .030 * math.sin(a)), .0085, b) for a in (i * TAU / 11 for i in range(10))]
    h = k.s.empty((0, .03, .135)); h.parent = k.root; k.s.cyl((-.10, 0, .018), (.10, 0, .018), .016, b, None, 14, h); [k.s.cyl((e * .10, 0, .025), (e * .10, -.012, -.022), .032, b, .036, 20, h) for e in (-1, 1)]; k.s.on(lambda t, u: setattr(h, "rotation_euler", (0, .05 * math.sin(t * 60) * ((t * .7) % 1 < .5), 0)))


@thing(r"\bradios?\b|\bbroadcast|\bmorse\b|\bmessages? (came|by)|\bsent: |\bSOS\b", (.7, .5, .5), 1, "", "table", since=1900, indoors=True)
def radio_set(k: Kit) -> None:
    k.box((0, .08, .22), (.62, .26, .44), k.dark); k.box((0, -.055, .22), (.56, .01, .38), k.m("panel", (.06, .055, .05), .5)); [k.cyl((x, -.06, .14), (x, -.095, .14), .035, k.brass, None, 24) for x in (-.18, 0, .18)]; [k.cyl((x, -.06, .31), (x, -.07, .31), .055, k.white, None, 28) for x in (-.13, .13)]; [k.box((x, -.073, .315), (.004, .002, .07), k.black, 0) for x in (-.13, .13)]; k.ball((0, -.07, .32), .014, k.s.glow("valve", (1, .42, .10), 20))
    k.box((.44, -.14, .015), (.10, .18, .03), k.dark); a = k.s.empty((.44, -.10, .045)); a.parent = k.root; k.s.box((0, -.03, 0), (.014, .15, .010), k.brass, 0, a); k.s.cyl((0, -.10, .004), (0, -.10, .022), .022, k.black, None, 20, a); k.s.on(lambda t, u: setattr(a.rotation_euler, "x", .07 * (math.sin(t * 9) + math.sin(t * 23) > .5)))
    k.cyl((-.42, -.05, .01), (-.42, -.05, .03), .10, k.black, None, 24); k.ball((-.42, -.05, .06), .055, k.black, .6)


@thing(r"\bclocks?\b|\bwatch\b(?=[^.]*(stopp|hand|time))|\bmidnight\b|\bo'clock\b|\bhours? (later|passed|left)|\bminutes? (later|passed|left)|\bdeadline|\bhurry|\bin time\b", (.5, .3, .6), 1, "", "table", since=1600, indoors=True)
def clock(k: Kit) -> None:
    k.cyl((0, .05, .30), (0, -.06, .30), .24, k.dark, None, 48); k.cyl((0, -.061, .30), (0, -.064, .30), .205, k.paper, None, 48); k.s.torus(.215, .014, k.brass, (0, 0, 0)).__setattr__("parent", None) if False else None
    for i in range(12): a = i * TAU / 12; k.box((.175 * math.sin(a), -.066, .30 + .175 * math.cos(a)), (.010, .003, .034 if i % 3 == 0 else .018), k.black).rotation_euler.y = a
    k.box((0, .02, .03), (.42, .16, .06), k.dark); h, mn = k.phase * 12, k.phase * 7
    for n, l, w, rate in (("h", .10, .012, TAU / 43200 * 300), ("m", .155, .008, TAU / 3600 * 300)):
        e = k.s.empty((0, -.070, .30)); e.parent = k.root; k.s.box((0, 0, l / 2 - .01), (w, .003, l), k.black, 0, e); k.s.on(lambda t, u, e=e, r=rate, b=(h if n == "h" else mn): setattr(e.rotation_euler, "y", b + r * t))


@thing(r"\bcameras?\b(?=[^.]*(film|photo|pictur|TV|televis))|\bcamera ?man\b|\bfilmed\b|\btelevision\b|\bTV\b|photograph(er|ed)\b", (.8, .9, 1.6), 1, "", "", since=1890)
def film_camera(k: Kit) -> None: [k.cyl((0, 0, 1.15), p, .025, k.wood) for p in ((-.45, .4, 0), (.45, .4, 0), (0, -.5, 0))]; k.box((0, .05, 1.35), (.22, .42, .32), k.dark); k.cyl((0, -.16, 1.36), (0, -.32, 1.36), .055, k.brass, .07, 24); k.cyl((0, -.321, 1.36), (0, -.324, 1.36), .058, k.glass, None, 24); [k.cyl((-.05, y, 1.66), (.05, y, 1.66), .15, k.black, None, 28) for y in (-.08, .22)]


@thing(r"\bbombs?\b|\bdynamite\b|\bexplosives?\b|\bmissiles?\b", (.6, 1.8, .8), 1, "", "", since=1850)
def bomb(k: Kit) -> None: k.cyl((0, .7, .5), (0, -.5, .5), .26, k.olive, .28, 32); k.ball((0, -.5, .5), .28, k.olive, 1); k.cyl((0, .7, .5), (0, 1.1, .5), .26, k.olive, .12, 32); [k.box((math.cos(a) * .17, 1.05, .5 + math.sin(a) * .17), (.34, .34, .02), k.olive).__setattr__("rotation_euler", (0, -a, 0)) for a in (TAU / 8, 3 * TAU / 8, 5 * TAU / 8, 7 * TAU / 8)]; k.cyl((0, -.2, .5), (0, -.15, .5), .285, k.red, None, 32); [k.box((0, y, .12), (.7, .12, .24), k.wood) for y in (-.3, .5)]


# ---------------------------------------------------------------- buildings and what stands outside
def _people_door(k: Kit, y: float, w: float = 1.0) -> None: k.box((0, y, 1.1), (w, .08, 2.2), k.dark); k.box((0, y - .02, 2.28), (w + .3, .12, .16), k.stone)


@thing(r"\bbanks?\b(?! of)|\bparliament\b|\bcourt\b|\bjudges?\b|\bgovernment\b|\bministers?\b|\bpresidents?\b|\btrial\b|\bsentenced\b|city hall", (20, 12, 13), 1, "", "street", since=1600)
def columns_building(k: Kit) -> None:
    w = k.m("marble", (.58, .54, .46), .8, vary=.15, scale=.5); k.box((0, 3, 4.6), (19, 10, 9.2), w); [k.box((0, -3.2 - .4 * i, .75 - .25 * i), (16 + i, 1.2 + .4 * i, .25), w) for i in range(4)]; k.box((0, -2, .45), (17, 3, .9), w)
    for i in range(6): x = -6.75 + 2.7 * i; k.cyl((x, -2.6, .9), (x, -2.6, 7.6), .50, w, .42, 24); k.box((x, -2.6, 1.0), (1.3, 1.3, .25), w); k.box((x, -2.6, 7.7), (1.25, 1.25, .3), w)
    k.box((0, -2.2, 8.3), (17, 3.2, 1.0), w); k.mesh([(-8.8, -3.9, 8.8), (8.8, -3.9, 8.8), (0, -3.9, 11.6), (-8.8, 8, 8.8), (8.8, 8, 8.8), (0, 8, 11.6)], [(0, 1, 2), (1, 4, 5, 2), (4, 3, 5), (3, 0, 2, 5)], w); k.box((0, -2.03, 2.9), (2.2, .1, 4.0), k.dark); [k.box((x, -2.03, 4), (1.1, .08, 2.6), k.glass) for x in (-5.4, -2.9, 2.9, 5.4)]


@thing(r"\bhouses?\b|\bhomes\b|\bfarms?\b|\bhuts?\b|\bcottages?\b|\bvillage\b", (7, 8, 6), 3, "", "land", since=1600)
def house(k: Kit) -> None:
    c = (k.white, k.stone, k.wood)[int(k.phase * 31) % 3]; k.box((0, 0, 1.5), (6, 7.5, 3), c); k.roof(6, 7.5, 3.0, 2.2, k.m("rooftile", (.22, .085, .05), .9, vary=.3), .45); k.box((1.5, 2, 5), (.7, .7, 1.8), k.brick); k.box((-.9, -3.77, 1.05), (.95, .08, 2.1), k.dark)
    lit = k.s.p.get("sky") in ("night", "dusk"); g = k.s.glow("window", (1, .66, .28), 5) if lit else k.glass
    for x, y, a in ((1.3, -3.77, 0), (3.02, -1.5, 1), (3.02, 1.5, 1), (-3.02, -1.5, 1), (-3.02, 1.5, 1)): k.box((x, y, 1.65), (.08, 1.0, 1.05) if a else (1.0, .08, 1.05), g); k.box((x * (1.004 if a else 1), y - (0 if a else .02), 1.65), (.09, .06, 1.1) if a else (.06, .09, 1.1), k.white)


@thing(r"\bvats?\b|\bmolasses\b", (14, 14, 16), 1, "", "street", since=1850)
def vat(k: Kit) -> None:
    """A riveted steel vat as high as five floors, painted brown, with dark streaks where it leaks."""
    c, d = k.m("vatbrown", (.13, .060, .030), .55, metal=.35, vary=.3, scale=1.5, bump=.25), k.m("leak", (.035, .012, .005), .12, coat=True); k.cyl((0, 0, 0), (0, 0, 14.6), 6.8, c, None, 72); k.cyl((0, 0, 14.6), (0, 0, 15.5), 7.0, c, .4, 72)
    for q in range(8): z = .15 + 2.05 * q; k.cyl((0, 0, z), (0, 0, z + .16), 6.88, k.rust, None, 72); [k.ball((6.9 * math.cos(a), 6.9 * math.sin(a), z + .08), .055, k.steel, 1, 6) for a in (TAU * i / 44 for i in range(22, 44))]
    for i in range(9): a = math.pi * (1.08 + .105 * i); z = 2.05 * (1 + (i * 3) % 6); k.cyl((6.86 * math.cos(a), 6.86 * math.sin(a), z), (6.9 * math.cos(a), 6.9 * math.sin(a), max(0, z - 1.2 - (i * 7 % 5) * .6)), .10, d, .03, 8)
    for i in range(36): k.box((-2.2, -6.95, .4 + .42 * i), (.55, .05, .05), k.steel)
    [k.cyl((-2.2 + e * .28, -6.95, 0), (-2.2 + e * .28, -6.95, 15.4), .035, k.steel) for e in (-1, 1)]; k.cyl((3, -6.6, 1.1), (3, -11, 1.1), .32, k.rust); k.cyl((3, -7.0, 1.1), (3, -7.15, 1.1), .62, k.steel)


@thing(r"\bwave of (?:syrup|molasses|something brown)\b|\bthick syrup\b|\b(?:in|into|through) the syrup\b|\bon top of the wave\b", (16, 22, 6), 1, "", "street", since=1850)
def syrup(k: Kit) -> None:
    """A brown, shining wave as high as a house that rolls forward and carries planks and barrels."""
    c = k.m("syrup", (.055, .017, .005), .10, coat=True, vary=.2); n, q = 70, 84; top = lambda a, b: (5.6 * max(0, 1 - math.exp(-(b + 10 + .9 * math.sin(a * .55) + .5 * math.sin(a * 1.4 + 1)) * .9))) * (.55 + .45 * math.exp(-max(0, b + 8) * .12)) * (1 - .10 * math.cos(a * .8)) * (1 - (abs(a) / 13) ** 8)
    v = [(a := -13 + 26 * i / (n - 1), b := -11.5 + 46 * j / (q - 1), max(.02, top(a, b) + .10 * math.sin(a * 1.9 + b * 1.3)) if 0 < i < n - 1 and 0 < j < q - 1 else -.3) for j in range(q) for i in range(n)]; f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(q - 1) for i in range(n - 1)]; o = k.mesh(v, f, c, True); moving = [(o, 0, 0, 0, 0)]
    for i in range(22):
        a, b = -9 + (i * 4.7) % 18, -7.5 + (i * 3.1) % 15; x = k.box((a, b, top(a, b) + .12), (.28, 2.2 + i % 3 * .7, .09), k.wood, i * 1.7, .25) if i % 4 else k.cyl((a, b, top(a, b) - .1), (a + .6, b + .3, top(a, b) + .55), .36, k.dark); moving.append((x, *x.location, i))
    for i in range(5): a = -6 + 3 * i; x = k.ball((a, -10.5 - (i % 2), .25), .55, c, .5); moving.append((x, *x.location, i))
    def go(t: float, u: float) -> None:
        for x, a, b, z, i in moving: x.location = (a, b - 2.4 * t, z + .10 * math.sin(t * 2.1 + i))
    k.s.on(go)


@thing(r"\bcoal\b|\bembers\b|on fire underneath|\b(?:the|that) fire\b", (7, 5, 2.2), 1, "", "mine", since=1700)
def coal_fire(k: Kit) -> None:
    """A heap of coal that burns from the inside: black lumps with light between them, small flames and rising sparks."""
    c, hot, fl = k.m("coal", (.014, .013, .014), .42, vary=.4, bump=.5), k.s.glow("coalhot", (1, .085, .006), 3.2), k.s.glow("coalflame", (1, .26, .035), 5); flames = []
    for i in range(300):
        a = i * 2.4; r = 3.3 * math.sqrt(i / 300); red = i % 3 == 0; z = 1.5 * (1 - r / 3.5) + .10 * math.sin(i * 5.1) - (.07 if red else 0); o = k.ball((r * math.cos(a), .75 * r * math.sin(a), max(.05, z)), .15 + .13 * ((i * 7) % 5) / 4, hot if red else c, .72, 6); o.rotation_euler = (i, i * 2, i * 3); [setattr(x, "use_smooth", False) for x in o.data.polygons]
    for i in range(44): a = i * 2.4 + 1; r = 2.8 * math.sqrt(i / 44); x, y, z = r * math.cos(a), .72 * r * math.sin(a), 1.45 * (1 - r / 3.5); h = .22 + .30 * ((i * 3) % 7) / 6; flames.append((k.cyl((x, y, z), (x + .05 * math.sin(i), y, z + h), .10, fl, .006, 9), i))
    def go(t: float, u: float) -> None:
        for o, i in flames: q = .65 + .35 * math.sin(t * 9 + i * 1.9) * math.sin(t * 5.3 + i); o.scale.z = max(.2, q); o.rotation_euler.y += .012 * math.sin(t * 7 + i * 2.3)
    k.s.on(go)


@thing(r"\bsleds?\b|\bsledges?\b|dog teams?\b", (2.6, 9, 1.9), 1, "run", "snow", since=1700)
def dog_team(k: Kit) -> None:
    """Eight huskies two by two before a loaded wooden sled; the driver stands on its runners."""
    coats = [k.m("huskygrey", (.16, .16, .17), .95, vary=.35), k.m("huskydark", (.045, .045, .05), .95, vary=.3), k.m("huskypale", (.55, .52, .47), .95, vary=.2)]; rows = []
    for i in range(8):
        e = k.s.empty(((-1 if i % 2 else 1) * .42, -4.6 + 1.25 * (i // 2) + .18 * (i % 2), 0)); e.parent = k.root; d = Kit(k.s, e, k.phase + i * 1.7, k.going); _beast(d, coats[(i * 2 + i // 3) % 3], .6, .20, .38, (.15, .36, .19), .27, False, -.24); d.ball((0, -.735, .695), .074, coats[2], .85); d.ball((0, -.80, .71), .024, k.black); [d.cyl((q * .058, -.575, .79), (q * .070, -.565, .905), .036, coats[1], .004, 8) for q in (-1, 1)]; d.cyl((0, .40, .62), (0, .50, .80), .055, coats[2], .06); d.cyl((0, .50, .80), (0, .34, .88), .06, coats[2], .02); rows.append((e, i))
    k.cyl((0, -4.5, .55), (0, 1.1, .42), .018, k.red); [k.cyl((x, -4.3 + 1.25 * j, .58), (0, -3.7 + 1.25 * j, .53), .010, k.red) for j in range(4) for x in (-.42, .42)]
    for e in (-1, 1): k.cyl((e * .32, .9, .06), (e * .32, 3.7, .06), .035, k.wood); k.cyl((e * .32, .9, .06), (e * .26, .55, .40), .03, k.wood); k.cyl((e * .30, 2.9, .30), (e * .28, 3.35, 1.15), .03, k.wood); [k.cyl((e * .32, y, .06), (e * .30, y, .34), .022, k.wood) for y in (1.2, 2.0, 2.8)]
    k.cyl((-.28, 3.35, 1.15), (.28, 3.35, 1.15), .03, k.wood); k.box((0, 1.9, .36), (.66, 2.0, .05), k.wood); k.box((0, 1.75, .58), (.56, 1.5, .36), k.cloth); k.cyl((-.22, 1.5, .88), (.22, 1.5, .88), .15, k.steel); [k.cyl((-.30, y, .80), (.30, y, .80), .016, k.dark) for y in (1.25, 1.75, 2.2)]
    fur, hood = k.m("parka", (.20, .125, .065), 1, vary=.3, bump=.5), k.m("furtrim", (.42, .35, .26), 1, vary=.3, bump=.6)
    for e in (-1, 1): k.cyl((e * .15, 3.55, .10), (e * .13, 3.52, .85), .085, k.dark, .11); k.cyl((e * .27, 3.50, 1.42), (e * .24, 3.34, 1.16), .075, fur, .06); k.ball((e * .24, 3.33, 1.15), .075, k.dark)
    k.cyl((0, 3.55, .72), (0, 3.50, 1.50), .27, fur, .21); k.ball((0, 3.48, 1.68), .165, fur, 1.08); k.ball((0, 3.39, 1.68), .135, hood, 1.05); k.ball((0, 3.33, 1.68), .095, k.skin, 1.1)
    def go(t: float, u: float) -> None:
        for o, i in rows: o.location.z = (.07 * abs(math.sin(t * 8 + i * 1.3)) if k.going else .006 * math.sin(t * 2 + i))
    k.s.on(go)


def _strands(k: Kit, z: float, r: float, size: float) -> None:
    c = k.m("noodle", (.78, .52, .16), .45, vary=.12)
    for i in range(46):
        a = i * 2.4; q = r * .78 * math.sqrt(i / 46); k.s.path([(q * math.cos(a) + size * 5 * math.cos(a + j * .8), q * math.sin(a) + size * 5 * math.sin(a * 1.7 + j * .8), z + size * (1.2 * math.sin(j * 1.3 + i) + i % 3 * .8)) for j in range(9)], size, c).parent = k.root


@thing(r"\bnoodles?\b|\bramen\b", (.5, .5, .24), 1, "", "table", indoors=True)
def noodles(k: Kit) -> None:
    """A bowl of hot noodles with an egg, spring onions and chopsticks."""
    dish, egg, yolk, onion, soup = k.m("bowlred", (.36, .025, .018), .18, coat=True), k.m("eggwhite", (.82, .80, .74), .4), k.m("yolk", (.90, .36, .03), .35), k.m("onion", (.10, .32, .05), .5), k.m("soup", (.36, .15, .035), .08, coat=True)
    o = k.s.lathe([(.085, 0), (.09, .025), (.16, .06), (.215, .13), (.235, .185), (.228, .187), (.205, .135), (.15, .075), (.0, .06)], dish, (0, 0, 0), 64); o.parent = k.root; k.cyl((0, 0, .145), (0, 0, .150), .207, soup, None, 48); _strands(k, .155, .19, .0062)
    k.ball((.08, -.07, .172), .048, egg, .45).scale = (1, 1.25, .45); k.ball((.08, -.072, .187), .024, yolk, .5); [k.cyl((.13 * math.cos(i * 2.1) - .03, .10 * math.sin(i * 2.9), .176), (.13 * math.cos(i * 2.1) - .03, .10 * math.sin(i * 2.9), .182), .011, onion) for i in range(14)]
    for e in (0, 1): k.cyl((-.20, .07 + .022 * e, .215), (.33, -.05 + .05 * e, .195), .0055, k.dark, .004)


@thing(r"cup noodles?|\b(?:in|into) a cup\b|\bthe cup\b|\bcups\b(?= were sold)", (.34, .34, .36), 1, "", "table", since=1950, indoors=True)
def noodle_cup(k: Kit) -> None:
    """A white cup of noodles, narrow below and wide above, its lid half open, with a fork."""
    w, r = k.m("foamcup", (.84, .83, .79), .6), k.m("cupred", (.55, .02, .015), .4); o = k.s.lathe([(0, 0), (.098, 0), (.140, .30), (.147, .305), (.147, .315), (.133, .315), (.128, .27), (0, .268)], w, (0, 0, 0), 64); o.parent = k.root
    for z, h in ((.035, .018), (.215, .05)): a = .098 + .14 * z + .0015; k.cyl((0, 0, z), (0, 0, z + h), a, r, a + .14 * h, 64)
    _strands(k, .283, .118, .0048); [k.ball((.07 * math.cos(i * 2.3), .07 * math.sin(i * 2.3), .296), .011, k.m("pea", (.10, .36, .05), .5) if i % 2 else k.m("carrot", (.72, .20, .02), .5), .7, 8) for i in range(9)]
    k.mesh([(.142 * math.cos(a), .135 + .05 * math.sin(a), .315 + .15 * math.sin(a)) for a in (math.pi * i / 14 for i in range(15))], [tuple(range(15))], k.m("foil", (.70, .68, .62), .3, metal=.6)); k.cyl((.05, -.03, .29), (.20, -.13, .46), .006, k.steel)


@thing(r"\bpetrol\b|\bgasoline\b", (2.4, 1.2, 2.3), 1, "", "street", since=1920)
def petrol_pump(k: Kit) -> None:
    for e in (-1, 1): x = e * .62; k.box((x, 0, .12), (1.0, .8, .24), k.stone); k.box((x, 0, 1.0), (.72, .5, 1.55), k.red); k.box((x, -.26, 1.38), (.58, .03, .42), k.white); k.box((x, -.27, .80), (.58, .03, .5), k.steel); k.box((x, 0, 1.86), (.78, .56, .18), k.white); k.ball((x, 0, 2.14), .20, k.s.glow("pumpglobe", (1, .88, .66), 3)); [k.box((x - .2 + .1 * i, -.28, 1.42), (.07, .02, .12), k.black) for i in range(5)]; k.s.path([(x + .38, -.05, 1.25), (x + .52, -.15, .7), (x + .50, -.2, .45), (x + .42, -.18, .9), (x + .39, -.1, 1.05)], .022, k.black).parent = k.root; k.box((x + .40, -.08, 1.14), (.06, .12, .22), k.steel)


@thing(r"\btents?\b|\bcamps?\b(?!aign)|\bexpedition\b", (3, 3.4, 2.2), 5, "", "land")
def tent(k: Kit) -> None: k.roof(2.8, 3.4, 0, 2.1, k.cloth if k.s.p.get("year", 1900) < 1970 else (k.m("tentred", (.60, .14, .03), .7), k.m("tentblue", (.05, .18, .42), .7))[int(k.phase * 9) % 2], 0); k.mesh([(-.5, -1.73, 0), (.5, -1.73, 0), (0, -1.73, 1.6)], [(0, 1, 2)], k.black); [k.cyl((e * 1.4, y, .7), (e * 2.4, y * 1.3, 0), .010, k.paper) for e in (-1, 1) for y in (-1.5, 1.5)]


@thing(r"\bfences?\b|barbed wire|\bborders?\b", (16, .3, 1.5), 1, "", "land")
def fence(k: Kit) -> None: [k.cyl((-10 + 2.2 * i, 0, 0), (-10 + 2.2 * i, .05 * math.sin(i * 3), 1.45), .065, k.wood) for i in range(10)]; [k.s.path([(-10 + i * .55, .02, z - .05 * abs(math.sin(i * math.pi / 4))) for i in range(37)], .010, k.steel).__setattr__("parent", k.root) for z in (.45, .85, 1.25)]


@thing(r"\bprisons?\b|\bjail\w*|\bcells?\b(?! of)|\bbehind bars\b|\barrest\w*|\bhandcuff", (4, 4, 3), 1, "", "room", indoors=True)
def prison_bars(k: Kit) -> None: [k.cyl((-2 + .17 * i, -1.2, 0), (-2 + .17 * i, -1.2, 2.8), .022, k.steel) for i in range(24)]; [k.box((0, -1.2, z), (4.2, .06, .09), k.steel) for z in (.08, 1.1, 2.75)]; k.box((.6, -1.25, 1.2), (.18, .10, .26), k.rust); k.box((-1.1, .9, .42), (.9, 2, .12), k.cloth); [k.cyl((-1.1 + e * .4, .9 + q * .9, 0), (-1.1 + e * .4, .9 + q * .9, .4), .03, k.steel) for e in (-1, 1) for q in (-1, 1)]


@thing(r"\bwheat\b|\bcrops?\b|\bharvest|\bcorn\b|\bgrain\b|\bfields?\b", (8, 6, 1), 1, "", "land")
def wheat(k: Kit) -> None:
    V, F = [], []
    for _ in range(7500):
        x, y, h, a = k.rng.uniform(-16, 16), k.rng.uniform(-5, 20), k.rng.uniform(.72, 1.05), k.rng.uniform(0, math.pi); c, d, q = math.cos(a) * .012, math.sin(a) * .012, k.rng.uniform(-.14, .14); o = len(V)
        V += [(x - c, y - d, 0), (x + c, y + d, 0), (x + q + c, y + d, h), (x + q - c, y - d, h), (x + q - c * 3, y - d * 3, h * .86), (x + q + c * 3, y + d * 3, h * .86), (x + q * 1.3, y, h * 1.14)]; F += [(o, o + 1, o + 2, o + 3), (o + 4, o + 5, o + 6)]
    w = k.mesh(V, F, k.m("wheat", (.56, .37, .11), .9, vary=.2)); k.s.on(lambda t, u: setattr(w, "rotation_euler", (.03 * math.sin(t * 1.6), .02 * math.sin(t * 1.1), 0)))


@thing(r"\bdams?\b|\breservoir", (40, 6, 12), 1, "", "land", since=1700)
def dam(k: Kit) -> None: k.mesh([(-26, 4, 0), (26, 4, 0), (26, 7, 9), (-26, 7, 9), (26, 9, 9), (-26, 9, 9), (26, 9, 0), (-26, 9, 0)], [(0, 1, 2, 3), (3, 2, 4, 5), (5, 4, 6, 7), (1, 6, 4, 2), (0, 3, 5, 7)], k.stone); [k.box((x, 4.9, 3), (2.2, 1.6, 6), k.black) for x in (-7, 0, 7)]; w = k.s.water(60, 14, (0, -3, .12)); w.parent = k.root


@thing(r"\bbridges?\b", (6, 46, 9), 1, "", "land")
def bridge(k: Kit) -> None:
    k.box((0, 6, 5.0), (5, 52, .5), k.stone); [(k.box((0, y, 2.2), (4.2, 2.0, 5), k.stone)) for y in (-14, 0, 14, 28)]; [k.box((e * 2.4, 6, 5.7), (.25, 52, .9), k.stone) for e in (-1, 1)]; [(k.cyl((e * 2.4, y, 6), (e * 2.4, y, 9), .06, k.black), k.ball((e * 2.4, y, 9.1), .22, k.s.glow("lampglobe", (1, .78, .45), 8))) for e in (-1, 1) for y in (-12, 2, 16)]


@thing(r"\btowers?\b(?! of london)|\bantenna", (6, 6, 30), 1, "", "land", since=1880)
def mast(k: Kit) -> None:
    for e, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k.cyl((e * 2.4, q * 2.4, 0), (e * .3, q * .3, 28), .10, k.steel)
    for i in range(12):
        z, w = i * 2.3, 2.4 - 2.1 * i * 2.3 / 28; z2, w2 = z + 2.3, 2.4 - 2.1 * (i + 1) * 2.3 / 28
        for a, b, c, d in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)): k.cyl((a * w, b * w, z), (c * w2, d * w2, z2), .04, k.steel, None, 6); k.cyl((a * w2, b * w2, z2), (c * w2, d * w2, z2), .04, k.steel, None, 6)
    k.cyl((0, 0, 28), (0, 0, 31), .05, k.steel); k.ball((0, 0, 31), .22, k.s.glow("top", (1, .1, .05), 30))


@thing(r"\bcross(es)?\b(?=[^.]*(grave|buried|church))|\bgraves?\b|\bcemetery|\bfunerals?\b|\bburied\b(?=[^.]*\b(he|she|they|him|her|them|body|bodies)\b)|\bcoffins?\b", (1, 2, 1.3), 12, "", "land", since=1500)
def grave(k: Kit) -> None: k.box((0, 0, .55), (.75, .14, 1.1), k.stone, .05 * math.sin(k.phase * 40)); k.cyl((0, -.07, 1.1), (0, .07, 1.1), .375, k.stone, None, 28); k.box((0, -1.0, .06), (.85, 1.8, .14), k.m("earth", (.13, .08, .05), 1, vary=.3))


@thing(r"\bicebergs?\b|\bice ?field", (30, 30, 20), 2, "", "sea")
def iceberg(k: Kit) -> None:
    i = k.m("berg", (.60, .74, .82), .45, vary=.15, scale=.2, bump=.3); v, f, n, q = [], [], 9, 20; pk = [k.rng.uniform(.55, 1.25) for _ in range(q)]
    for a in range(n):
        u = a / (n - 1); r = 15 * (1 - u ** 1.7) + .3; v += [((r * pk[j] + 2.5 * math.sin(a * 2 + j * 1.3)) * math.cos(TAU * j / q) + 3 * u, r * pk[(j + a) % q] * math.sin(TAU * j / q), -3 + 23 * u * (.7 + .3 * pk[j])) for j in range(q)]
        if a: f += [((a - 1) * q + j, (a - 1) * q + (j + 1) % q, a * q + (j + 1) % q, a * q + j) for j in range(q)]
    k.mesh(v, f + [tuple((n - 1) * q + j for j in range(q))], i)


@thing(r"\bbarrels?\b|\bcrates?\b|\bcargo\b|\bsuppl(y|ies)\b|\bfood\b|\bmedicines?\b|\bprovisions\b|\brations?\b", (2.4, 1.6, 1.4), 1, "", "", indoors=True)
def crates(k: Kit) -> None:
    for x, y, z, w in ((-.7, .2, .4, .8), (.15, .3, .35, .7), (-.4, .25, 1.1, .6)): k.box((x, y, z), (w, w, w * .95), k.wood, .1 * x); [k.box((x + e * w * .42, y - w * .505, z), (.07, .02, w * .95), k.dark, .1 * x) for e in (-1, 1)]; k.box((x, y - w * .51, z), (w, .02, .07), k.dark, .1 * x)
    for x, y in ((.95, .1), (1.25, .75)): k.s.lathe([(.24, 0), (.31, .25), (.33, .45), (.31, .65), (.24, .9)], k.wood, (x, y, 0), 24, k.root); [k.cyl((x, y, z), (x, y, z + .05), .325, k.steel, None, 28) for z in (.22, .62)]


@thing(r"(?<!lake )(?<!sea )(?<!river )(?<!flower )(?<!salt )\bbeds?\b|\bhospitals?\b|\bdoctors?\b|\bsick\b|\bill(ness)?\b|\bpatients?\b|\bdisease\b", (1, 2.1, 1.1), 3, "", "room", indoors=True)
def bed(k: Kit) -> None: k.box((0, 0, .48), (.92, 2.0, .18), k.white); k.box((0, .25, .59), (.96, 1.45, .06), k.m("blanket", (.16, .24, .32), 1, vary=.2)); k.box((0, -.75, .62), (.6, .36, .12), k.white); [(k.cyl((e * .45, y, 0), (e * .45, y, 1.05 if y < 0 else .85), .022, k.steel)) for e in (-1, 1) for y in (-1.02, 1.02)]; [k.cyl((-.45, y, z), (.45, y, z), .018, k.steel) for y, z in ((-1.02, 1.05), (1.02, .85), (-1.02, .8))]


@thing(r"\bmaps?\b|\bplans?\b(?= (showed|were|was|of the))|\broute\b|\bblueprints?\b", (1.1, .8, .05), 1, "", "table", indoors=True)
def chart(k: Kit) -> None:
    k.box((0, 0, .004), (.95, .66, .006), k.m("mapsheet", (.60, .50, .33), .95, vary=.25, scale=5)); l = k.m("mapline", (.16, .11, .07), .9); rng = k.rng
    for j in range(7): k.s.path([(-.45 + .9 * i / 14, -.28 + .09 * j + .035 * math.sin(i * .9 + j * 1.9) + .02 * math.sin(i * 2.1 + j), .0085) for i in range(15)], .0012, l).parent = k.root
    p = [(-.33, -.20), (-.16, -.05), (.03, -.10), (.17, .08), (.34, .18)]; dots = [k.ball((a[0] + (b[0] - a[0]) * i / 7, a[1] + (b[1] - a[1]) * i / 7, .010), .0055, k.red) for a, b in zip(p, p[1:]) for i in range(7)]; n = len(dots); k.s.on(lambda t, u: [setattr(d, "scale", (1, 1, 1) if i <= u * 1.5 * n else (.001,) * 3) for i, d in enumerate(dots)])
    k.cyl((.40, -.24, .01), (.40, -.24, .035), .045, k.brass, None, 28); k.cyl((.40, -.24, .035), (.40, -.24, .037), .038, k.paper, None, 28); k.box((.40, -.24, .039), (.006, .06, .002), k.red, .5)


@thing(r"\btables?\b|\bmeeting|\bvot(e|es|ed|ing)\b|\bagreed\b|\bdiscuss|\bargu(ed|ment)|\bcontract\b|\bdecided\b|\bboard\b(?! (the|a) )", (3, 1.6, 1.3), 1, "", "room", since=1860, indoors=True)
def meeting(k: Kit) -> None:
    k.box((0, 0, .74), (2.6, 1.1, .06), k.dark); [k.box((e * 1.1, q * .4, .36), (.09, .09, .72), k.dark) for e in (-1, 1) for q in (-1, 1)]; [k.box((x, y, .775), (.21, .29, .004), k.paper, r) for x, y, r in ((-.8, -.2, .2), (-.1, .22, -.3), (.7, -.15, .1))]
    for i, (x, y, turn) in enumerate(((-.85, .95, 0), (.1, 1.0, 0), (.95, .95, 0), (-1.75, 0, 90), (1.75, .1, -90))):
        a = math.radians(turn); who(k.s, k.root, i * 3 + int(k.phase * 9), (x, y, -.46), turn, "sit", .17 * i + .1); k.box((x - .05 * math.sin(a), y + .05 * math.cos(a), .42), (.46, .46, .05), k.wood, a); k.box((x - .27 * math.sin(a), y + .27 * math.cos(a), .78), (.46, .04, .70), k.wood, a); [k.box((x + e * .19, y + q * .19, .2), (.04, .04, .4), k.wood) for e in (-1, 1) for q in (-1, 1)]
