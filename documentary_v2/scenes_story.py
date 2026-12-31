"""Modelled 3D places for stories: every object is built and moves, nothing here is a photograph.

`looks.py` chooses them by what is being told (`MODELLED` in looks.py), so a film about a trapped ship really shows a ship in the ice.
Each scene has three cameras, and its seed, sky and colours change from film to film.
"""
from __future__ import annotations

import math
from typing import Any

import bpy
import numpy as np
from mathutils import Vector

TAU = math.tau
COATS = ((.10, .13, .20), (.24, .13, .07), (.42, .10, .07), (.13, .20, .14), (.50, .36, .16), (.16, .15, .15))


def smooth(x: float) -> float: x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lamp(s, loc, energy, color=(1, .66, .34), size=.25, parent=None, flicker: float = 0.0):
    L = bpy.data.lights.new("lamp", "POINT"); L.energy, L.color, L.shadow_soft_size = energy, color, size; o = s.link(bpy.data.objects.new("lamp", L)); o.location = loc
    if parent: o.parent = parent
    if flicker: ph = s.rng.random() * 9; s.on(lambda t, u: setattr(L, "energy", energy * (1 + flicker * (math.sin(t * 11 + ph) * math.sin(t * 7.3) - .2))))
    return o


def area(s, loc, to, energy, color=(1, 1, 1), size=4.0):
    L = bpy.data.lights.new("area", "AREA"); L.energy, L.color, L.size = energy, color, size; o = s.link(bpy.data.objects.new("area", L)); o.location = loc; o.rotation_euler = (Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler(); return o


def falling(s, n, box, mat, fall=1.6, wind=1.2, r=.03, long=1.0) -> None:
    """Snow, rain, dust or petals through a box (x0, x1, y0, y1, z0, z1), drifting with the wind."""
    x0, x1, y0, y1, z0, z1 = box
    for _ in range(n):
        x, y, z, k = s.rng.uniform(x0, x1), s.rng.uniform(y0, y1), s.rng.uniform(z0, z1), s.rng.uniform(.6, 1.4); o = s.ball((0, 0, 0), r * k, mat, 6, squash=long)
        if long > 2: o.rotation_euler.y = -math.atan2(wind, fall)
        s.on(lambda t, u, o=o, x=x, y=y, z=z, k=k: setattr(o, "location", (x0 + (x - x0 + wind * k * t) % (x1 - x0), y + .2 * math.sin(t * 1.3 + x), z0 + (z - z0 - fall * k * t) % (z1 - z0))))


def ship(s, sails=True, scale=1.0):
    """A three-masted sailing ship, nine units each way from its middle; returns its rig."""
    root = s.empty(); root.scale = (scale,) * 3; wood, deck, sail, rope = s.mat("hull", (.15, .075, .045), vary=.3, bump=.25), s.mat("deck", (.38, .25, .14), vary=.2), s.mat("sail", (.80, .74, .62), rough=.95, vary=.08), s.mat("rope", (.06, .045, .035)); v, f, n = [], [], 19
    for i in range(n):
        k = i / (n - 1); x = -9 + 18.5 * k; w = 2.4 * math.sin(math.pi * min(.97, .14 + .84 * k)) ** .55; z = 1.9 + 1.5 * (2 * k - 1) ** 2; v += [(x, -w, z), (x, -w * .98, z - 1.0), (x, -w * .7, -.5), (x, 0, -1.4), (x, w * .7, -.5), (x, w * .98, z - 1.0), (x, w, z)]
        if i: f += [((i - 1) * 7 + j, (i - 1) * 7 + j + 1, i * 7 + j + 1, i * 7 + j) for j in range(6)]
    s.mesh("hull", v, f + [tuple(range(7)), tuple(reversed([(n - 1) * 7 + j for j in range(7)]))], wood).parent = root; s.mesh("deck", [p for i in range(n) for p in ((v[i * 7][0], v[i * 7][1], v[i * 7][2] - .4), (v[i * 7 + 6][0], v[i * 7 + 6][1], v[i * 7 + 6][2] - .4))], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)], deck).parent = root
    for y in (-1, 1): s.path([(v[i * 7][0], y * abs(v[i * 7][1]), v[i * 7][2] + .28) for i in range(n)], .05, deck).parent = root
    s.box((-6.9, 0, 3.6), (3.0, 3.2, 1.3), deck, parent=root); s.box((1.4, 0, 2.2), (1.8, 1.5, .9), deck, parent=root); s.cyl((9.0, 0, 3.2), (13.2, 0, 4.7), .13, deck, .06, parent=root)
    for x, h, w in ((-4.6, 9.5, 4.6), (1, 12.5, 6.4), (6, 10.5, 5.2)):
        s.cyl((x, 0, 1), (x, 0, h + 2), .17, deck, .07, parent=root)
        for z0, k in ((.34, 1), (.60, .82), (.84, .6)):
            z = 2 + h * z0; s.cyl((x, -w * k * .55, z + h * .2), (x, w * k * .55, z + h * .2), .07, deck, parent=root)
            if sails: s.mesh("sail", [(x + .15 + 1.0 * math.sin(math.pi * j / 6), (i / 8 - .5) * w * k, z - h * .02 + j / 6 * h * .21) for j in range(7) for i in range(9)], [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(6) for i in range(8)], sail, smooth=True).parent = root
            else: s.path([(x + .1, (i / 10 - .5) * w * k * 1.05, z + h * .2 - .16 - .06 * abs(math.sin(i * 1.9))) for i in range(11)], .13, sail).parent = root
        for y in (-1, 1):
            for d in (-.9, 0, .9): s.path([(x + d, y * 2.2, 2.2), (x, 0, h + .8)], .02, rope).parent = root
    s.path([(13.2, 0, 4.7), (6, 0, 12.2), (1, 0, 14.2), (-4.6, 0, 11.2), (-9, 0, 4)], .02, rope).parent = root; return root


def floes(s, n, spread, mat, clear=4.0) -> None:
    """Broken, tilted plates of pack ice."""
    for _ in range(n):
        x, y = s.rng.uniform(-spread, spread), s.rng.uniform(-spread * .8, spread); r = s.rng.uniform(.5, 2.4)
        if abs(y) < clear and abs(x) < 13: r *= .5
        k = s.rng.randint(5, 7); a0 = s.rng.random() * 6; p = [(r * s.rng.uniform(.75, 1.1) * math.cos(a0 + TAU * i / k), r * s.rng.uniform(.75, 1.1) * math.sin(a0 + TAU * i / k)) for i in range(k)]; h = s.rng.uniform(.18, .5)
        o = s.mesh("floe", [(a, b, 0) for a, b in p] + [(a * .94, b * .94, h) for a, b in p], [tuple(reversed(range(k))), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], mat, (x, y, .05)); o.rotation_euler = (s.rng.uniform(-.5, .5), s.rng.uniform(-.5, .5), 0)


# ================================================================ sea and ice
def ice_ship(s):
    """A sailing ship held fast by pack ice, men beside it, snow in the wind."""
    s.sky(s.p.get("sky", "dusk"), fog=.006); ice, blue = s.mat("snowice", (.78, .85, .93), rough=.55, vary=.08, scale=.6, bump=.35), s.mat("floe", (.52, .74, .88), rough=.25, vary=.15, scale=1.2, bump=.2); s.grid(320, 320, 150, 150, ice, lambda x, y: .28 * math.sin(x * .7 + math.sin(y * .5)) * math.cos(y * .6) + (.9 * abs(math.sin(x * .13 + y * .09)) ** 6) + (.02 * max(0, y - 60)) * (1 + math.sin(x * .05)) - .1)
    floes(s, 150, 34, blue); sh = ship(s, sails=False); sh.rotation_euler = (.16, -.05, 0); sh.location = (0, 0, .1); s.on(lambda t, u: setattr(sh, "rotation_euler", (.16 + .012 * math.sin(t * .8), -.05 + .02 * u, 0)))
    for i in range(6): s.person([(-16 + i * 1.7, -8 - (i % 2), .35), (24 + i * 1.7, -10 - (i % 2), .35)], COATS[i % 6], 0, .45, 1.0, still=False)
    lamp(s, (-6.5, -2.2, 4.0), 260, flicker=.2); lamp(s, (1.4, -1.8, 3.2), 160, flicker=.2); falling(s, 130, (-22, 22, -26, 6, 0, 13), s.glow("flake", (.95, .97, 1), .9), 1.4, 3.2, .035)
    s.pick([([(18, -25, 3.0), (9, -21, 3.6)], [(-1, 0, 4.4), (0, 0, 5)], 28), ([(-23, -15, 9), (-14, -22, 6)], [(1, 0, 4), (1, 0, 4.4)], 30), ([(15.5, -9, 1.5), (12.5, -12, 1.9)], [(4, 0, 4.6), (2, 0, 5.4)], 24)])


def ice_camp(s):
    """Tents, a sledge and men on the ice in blowing snow."""
    s.sky(s.p.get("sky", "dawn"), fog=.007); snow, cloth, wood = s.mat("snow", (.82, .87, .94), rough=.7, vary=.06, scale=.5, bump=.3), s.mat("canvas", (.62, .44, .22), rough=.95, vary=.15), s.mat("wood", (.24, .14, .08), vary=.2)
    s.grid(300, 300, 130, 130, snow, lambda x, y: .22 * math.sin(x * .5 + math.sin(y * .33)) * math.cos(y * .42) + (0 if y < 40 else .22 * (y - 40) ** 1.15 * (.5 + .5 * abs(math.sin(x * .045 + 1) * math.cos(x * .021)))))
    for i, (x, y, r) in enumerate(((-5, 2, .2), (1.2, 5, -.1), (7, 2.5, -.35), (-11, 8, .1), (13, 9, .2))):
        o = s.mesh("tent", [(-1.6, -2, 0), (1.6, -2, 0), (0, -2, 2.4), (-1.6, 2, 0), (1.6, 2, 0), (0, 2, 2.4), (-.1, -2.02, 2.1), (-.5, -2.05, 0), (.45, -2.05, 0)], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)], cloth, (x, y, .05)); o.rotation_euler.z = r; d = s.mesh("door", [(-.45, -2.03, .02), (.45, -2.03, .02), (0, -2.03, 1.75)], [(0, 1, 2)], s.glow("inside", (1, .56, .20), 1.6), (x, y, .05)); d.rotation_euler.z = r; lamp(s, (x, y - 2.8, .9), 60, flicker=.25)
    for y in (-3.2, -2.5): s.path([(-1.6, y, .22), (1.6, y, .22), (2.1, y, .55)], .05, wood)
    for k in range(5): s.box((-1.3 + k * .65, -2.85, .38), (.12, .95, .06), wood)
    for x, z, c in ((-.8, .65, (.30, .20, .10)), (.1, .62, (.16, .20, .13)), (.75, .60, (.34, .12, .07))): s.box((x, -2.85, z), (.75, .7, .45), s.mat(f"load{x}", c, vary=.2))
    s.cyl((4.6, -1, 0), (4.6, -1, 4.6), .05, wood); flag = s.grid(1.9, 1.1, 16, 6, s.mat("flag", s.p.get("flag", (.62, .07, .06)), rough=.9), loc=(5.6, -1, 3.9)); flag.rotation_euler.x = math.pi / 2; s.wave(flag, lambda x, y, t, u: .16 * np.sin(x * 4 - t * 7) * (x + .95) / 1.9)
    for i in range(3): s.person([(-3.4 + i * 2.4, -6.2, .2), (20 + i * 2.4, -7.6, .2)], COATS[i], 0, .5)
    s.person([(3.2, -1.6, .1), (2, -2, .1)], COATS[4], .3, still=True); s.person([(2.4, -3.4, .1), (3, -2, .1)], COATS[2], .8, still=True); falling(s, 140, (-16, 16, -16, 8, 0, 8), s.glow("flake", (.95, .97, 1), .9), .8, 5.5, .026)
    s.pick([([(-9, -15, 1.7), (-3, -13.5, 2.0)], [(1, 0, 1.5), (2, 0, 1.6)], 27), ([(15, -14, 7), (8, -15, 4)], [(0, 1, .8), (0, 1, 1)], 30), ([(7.5, -7, 1.2), (3.4, -9, 1.5)], [(0, 0, 1.2), (0, 0, 1.4)], 24)])


def lifeboat(s):
    """Men rowing a small open boat through a heavy sea."""
    s.sky(s.p.get("sky", "dusk"), fog=.010); amp = float(s.p.get("storm", 1.25)); sea = s.grid(200, 200, 230, 230, s.mat("sea", (.014, .085, .105), rough=.12, bump=.3, scale=.7)); H = lambda x, y, t: amp * (np.sin(x * .24 + t * .9) + .7 * np.sin(y * .28 - t * .8 + x * .07) + .30 * np.sin((x + y) * .6 + t * 1.7) + .12 * np.sin(x * 1.3 - t * 2.6)); s.wave(sea, lambda x, y, t, u: H(x, y, t))
    root = s.empty(); wood = s.mat("boat", (.34, .17, .08), vary=.25, bump=.2); inn = s.mat("inside", (.46, .30, .16), vary=.2); v, n = [], 13
    for i in range(n): k = i / (n - 1); x = -3.4 + 6.8 * k; w = 1.15 * math.sin(math.pi * min(.96, .10 + .84 * k)) ** .6; z = .55 + .5 * (2 * k - 1) ** 2; v += [(x, -w, z), (x, -w * .8, 0), (x, 0, -.35), (x, w * .8, 0), (x, w, z)]
    f = [((i - 1) * 5 + j, (i - 1) * 5 + j + 1, i * 5 + j + 1, i * 5 + j) for i in range(1, n) for j in range(4)]; s.mesh("boat", v, f + [(0, 1, 2, 3, 4), tuple((n - 1) * 5 + j for j in range(5))], wood).parent = root
    for y in (0, 4): s.path([v[i * 5 + y] for i in range(n)], .06, inn).parent = root
    for x in (-1.8, -.6, .6, 1.8): s.box((x, 0, .38), (.28, 2.0, .06), inn, parent=root)
    for i, x in enumerate((-1.8, -.6, .6, 1.8)):
        p = s.person([(0, 0, 0), (1, 0, 0)], COATS[i], i * .02, still=True); p.parent = root; body = p; s.on(lambda t, u, b=body, x=x, i=i: (setattr(b, "location", (x + .1, .35 * (-1) ** i, -.36)), setattr(b, "rotation_euler", (0, .30 * math.sin(t * 1.9), 0))))
        for y in (-1, 1): oar = s.empty((x + .3, y * 1.05, .75)); oar.parent = root; s.cyl((0, -y * .8, .15), (0, y * 2.3, -.75), .035, inn, parent=oar); s.box((0, y * 2.4, -.8), (.06, .7, .22), inn, parent=oar); s.on(lambda t, u, o=oar, y=y: setattr(o, "rotation_euler", (.22 * y * math.cos(t * 1.9), 0, .5 * y * math.sin(t * 1.9))))
    s.cyl((2.9, 0, .6), (2.9, 0, 1.7), .03, inn, parent=root); s.ball((2.9, 0, 1.75), .10, s.glow("lantern", (1, .62, .22), 14), 12, root); lamp(s, (2.7, 0, 1.95), 260, parent=root, flicker=.2)
    s.on(lambda t, u: (setattr(root, "location", (t * .5 - 2, 0, float(H(np.float32(t * .5 - 2), np.float32(0), t)) + .25)), setattr(root, "rotation_euler", (.16 * math.sin(t * .8), -.24 * amp * .8 * math.cos((t * .5 - 2) * .24 + t * .9), 0))))
    falling(s, 120, (-9, 9, -12, 5, -1, 8), s.glow("spray", (.66, .78, .88), .55), 9, 5, .010, 14); s.pick([([(8, -10, 2.8), (4, -9, 2.6)], [(-1, 0, .9), (0, 0, 1)], 28), ([(-9, -7, 4.2), (-5, -8.5, 3.2)], [(0, 0, .8), (.5, 0, 1)], 28), ([(9.5, -2.5, 2.4), (8, -4.5, 2.4)], [(0, 0, 1), (.5, 0, 1)], 32)])


def ship_deck(s):
    """The empty deck of a sailing ship at night: the wheel turns by itself, the lantern swings."""
    s.sky(s.p.get("sky", "night"), fog=.004, stars=True); world = s.empty(); deck, dark, brass = s.mat("planks", (.30, .185, .10), rough=.45, vary=.3, scale=.9, bump=.15), s.mat("trim", (.12, .06, .035), rough=.5, vary=.2), s.mat("brass", (.68, .44, .14), rough=.25, metal=.9)
    s.water(260, 260, (0, 0, -3.2), color=(.02, .07, .11), amp=.4, n=110, wl=5)
    for i in range(23): s.box((0, -3.3 + i * .30, 0), (22, .285, .16), deck, parent=world)
    for y in (-3.5, 3.5):
        s.box((0, y, 1.05), (22, .22, .12), dark, parent=world); s.box((0, y, .3), (22, .14, .5), dark, parent=world); [s.lathe([(.06, .5), (.035, .62), (.07, .78), (.035, .92), (.06, 1.02)], dark, (-10.5 + k * .75, y, 0), 8, world) for k in range(29)]
    s.box((-9.6, 0, 1.2), (2.6, 5.4, 2.4), dark, parent=world); s.box((-8.28, 0, 1.0), (.06, .95, 1.9), s.mat("doorway", (.02, .012, .008)), parent=world); [s.box((-8.28, y, 1.45), (.05, .7, .6), s.glow("pane", (1, .58, .20), 1.5), parent=world) for y in (-1.7, 1.7)]
    s.cyl((5.2, 0, 0), (5.2, 0, 16), .26, dark, .2, parent=world); s.cyl((5.2, -5, 6.4), (5.2, 5, 6.4), .12, dark, parent=world); [s.path([(5.2 + d, y * 3.4, 1), (5.2, 0, 12)], .025, dark) for d in (-1, 0, 1) for y in (-1, 1)]
    wheel = s.empty((-5.6, 0, 1.45)); wheel.parent = world; s.box((-5.95, 0, .65), (.5, .45, 1.3), dark, parent=world); r = s.torus(.78, .055, dark, seg=48, ring=8, parent=wheel); r.rotation_euler.y = math.pi / 2; r = s.torus(.5, .03, brass, seg=40, ring=8, parent=wheel); r.rotation_euler.y = math.pi / 2; s.ball((0, 0, 0), .14, brass, 14, wheel)
    for k in range(8): a = TAU * k / 8; s.cyl((0, .1 * math.cos(a), .1 * math.sin(a)), (0, 1.08 * math.cos(a), 1.08 * math.sin(a)), .035, dark, .045, 8, wheel)
    s.on(lambda t, u: setattr(wheel.rotation_euler, "x", 1.1 * math.sin(t * .45) + .25 * math.sin(t * 1.3)))
    arm = s.empty((-4.2, -1.9, 3.3)); arm.parent = world; s.cyl((-4.2, -1.9, 0), (-4.2, -1.9, 3.4), .06, dark, parent=world); s.cyl((0, 0, 0), (0, 0, -.55), .012, brass, parent=arm); s.lathe([(.16, -1.0), (.18, -.95), (.18, -.62), (.05, -.52)], s.glow("lantern", (1, .60, .20), 7), seg=12, parent=arm); lamp(s, (0, 0, -.8), 330, size=.12, parent=arm, flicker=.15); s.on(lambda t, u: setattr(arm, "rotation_euler", (.32 * math.sin(t * 1.4), .18 * math.sin(t * 1.1), 0)))
    for i, (x, y) in enumerate(((2.2, 2.4), (3.0, 2.6), (2.5, -2.7))): s.lathe([(.32, 0), (.42, .5), (.32, 1.0)], s.mat("cask", (.32, .18, .09), vary=.3), (x, y, .08), 18, world); s.torus(.40, .025, brass, (x, y, .75), 30, 6, world)
    s.torus(.42, .07, s.mat("rope", (.52, .40, .24), vary=.2), (.4, 2.5, .14), 40, 8, world); s.torus(.30, .07, s.mat("rope", (.52, .40, .24), vary=.2), (.4, 2.5, .27), 40, 8, world); area(s, (10, -14, 16), (-3, 0, 0), 2600, (.46, .62, 1), 6)
    s.on(lambda t, u: setattr(world, "rotation_euler", (.035 * math.sin(t * .7), .02 * math.sin(t * .55 + 1), 0))); s.pick([([(1.8, -2.6, 1.9), (-2.4, -1.2, 1.75)], [(-6, 0, 1.4), (-6, 0, 1.4)], 24), ([(9.6, 2.6, 4.6), (4.6, 2.5, 3.2)], [(-4, -.5, 1), (-5, 0, 1.2)], 26), ([(-7.6, 2.2, 1.7), (-7.3, -.9, 1.9)], [(-3, -1.4, 1.6), (0, -.6, 1.2)], 22)])


def under_ice(s):
    """A cut through kilometres of ice: the drill goes down to the hidden water."""
    _studio(s, (.004, .012, .030)); ice = s.mat("ice", (.36, .66, .88), rough=.18, vary=.35, scale=.35, bump=.35, fog=False); top, rock, steel = s.mat("firn", (.88, .93, .98), rough=.8, vary=.05, bump=.2, fog=False), s.mat("bed", (.19, .13, .10), vary=.4, scale=.5, bump=.8, fog=False), s.mat("steel", (.55, .60, .66), rough=.3, metal=.8, fog=False)
    for i in range(12): z = 7.2 - i * .95; k = i / 11; s.box((0, 2.2 + .10 * math.sin(i * 2.1), z), (26, 4, .93), s.mat(f"ice{i}", (.62 - .46 * k, .82 - .40 * k, .95 - .26 * k), rough=.22, vary=.14, scale=.7, bump=.4, fog=False))
    s.box((0, 2.0, 8.0), (26, 4.6, .7), top); s.box((0, 2.4, -8.8), (26, 4.4, 2.6), rock); s.box((-10.6, 2.3, -5.6), (5, 4.2, 4.2), rock); s.box((10.8, 2.3, -5.6), (5, 4.2, 4.2), rock); w = s.water(17, 5, (0, 2, -4.3), color=(.02, .34, .48), amp=.05, n=70, wl=.8); w.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (.02, .45, .65, 1); w.active_material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = .5; s.box((0, 3.2, -5.9), (17, 2.6, 3.2), s.glow("deep", (.012, .16, .26), 1.0))
    for x in (-1.1, 1.1): s.cyl((x, .3, 8.3), (0, .3, 11.2), .07, steel)
    s.box((3.2, .6, 8.9), (2.2, 1.6, 1.2), s.mat("hut", (.70, .14, .08), fog=False)); s.person([(1.8, -.2, 8.35), (3, -.2, 8.35)], COATS[1], .2, still=True); s.person([(-2, -.2, 8.35), (-1, -.2, 8.35)], COATS[2], .6, still=True); s.box((0, .16, 1.6), (.5, .12, 13.2), s.mat("bore", (.012, .05, .09), fog=False)); pipe = s.box((0, .02, 0), (.13, .13, 1), steel); bit = s.lathe([(.02, -.6), (.24, -.1), (.2, .3)], s.glow("bit", (1, .55, .14), 2.6), seg=12); hot = lamp(s, (0, -.6, 0), 90)
    def go(t, u):
        z = 8.0 - (12.0 if float(s.p.get("deep", 1)) >= 1 else 9.5) * smooth(u * 1.08); pipe.location.z = (z + 11.2) / 2; pipe.scale.z = 11.2 - z; bit.location = (0, 0, z); bit.rotation_euler.z = t * 9; hot.location = (0, -.7, z)
    s.on(go)
    for _ in range(46): x, z, r, ph = s.rng.uniform(-8, 8), s.rng.uniform(-7, -4.6), s.rng.uniform(.02, .07), s.rng.random(); o = s.ball((x, -.1, z), r, s.glow("bubble", (.4, .9, 1), 1.6), 6); s.on(lambda t, u, o=o, x=x, ph=ph: setattr(o, "location", (x + .1 * math.sin(t + ph * 9), -.15, -7 + 2.5 * ((t * .14 + ph) % 1))))
    area(s, (-7, -12, 12), (0, 0, 0), 2600, (.80, .90, 1), 7); area(s, (6, -9, -6), (0, 1, -4), 900, (.25, .75, 1), 4); z = 1.75 if s.portrait else 1.0
    s.pick([([(5, -16 * z, 9.5), (1.6, -13 * z, -1.5)], [(0, 0, 8), (0, 0, -3)], 30), ([(-7, -11 * z, 10.5), (-2.5, -10 * z, 6)], [(0, 0, 8.6), (0, 0, 4.5)], 30), ([(0, -24 * z, 2), (0, -19 * z, .5)], [(0, 0, 1), (0, 0, .5)], 34)])


def _studio(s, back=(.006, .012, .028)) -> None:
    w = bpy.data.worlds.new("Room"); s.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*back, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1


def deep_sea(s):
    """A submersible searches the sea floor; its lamps find a wreck."""
    s.sky("night", fog=.045); s.fog = (.004, .035, .060); s.mats.clear(); _studio(s, (.003, .028, .050)); sand, hull, glass = s.mat("sand", (.30, .27, .20), vary=.3, scale=.6, bump=.6), s.mat("sub", (.88, .58, .06), rough=.35, vary=.05), s.mat("port", (.05, .18, .24), rough=.05)
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    s.grid(160, 160, 130, 130, sand, lambda x, y: .5 * math.sin(x * .22 + math.sin(y * .2)) * math.cos(y * .17) + .10 * math.sin(x * 1.1 + y * .6)); wr = ship(s, sails=False, scale=1.05); wr.location, wr.rotation_euler = (3, 11, .7), (.42, .09, .35); rust = s.mat("weed", (.05, .13, .07), vary=.5, bump=.6)
    for _ in range(60): x, y = s.rng.uniform(-16, 20), s.rng.uniform(-3, 22); h = s.rng.uniform(.4, 1.9); o = s.mesh("weed", [(0, 0, 0), (.13, 0, 0), (.09, 0, h * .6), (.02, 0, h)], [(0, 1, 2, 3)], rust, (x, y, .1)); ph = s.rng.random() * 6; s.on(lambda t, u, o=o, ph=ph: setattr(o, "rotation_euler", (0, .28 * math.sin(t * .9 + ph), ph)))
    for _ in range(26): r = s.rng.uniform(.2, .9); s.ball((s.rng.uniform(-16, 20), s.rng.uniform(-5, 20), .1), r, s.mat("stone", (.12, .13, .13), vary=.3, bump=.5), 9, squash=.6)
    sub = s.empty(); s.lathe([(.02, -2.0), (.55, -1.7), (.9, -.8), (.95, .4), (.7, 1.3), (.05, 1.75)], hull, seg=26, parent=sub).rotation_euler.y = math.pi / 2; s.ball((1.35, 0, .12), .62, glass, 20, sub); s.box((-.2, 0, 1.05), (1.1, .6, .5), hull, parent=sub); [s.cyl((-1.1, y, -1.15), (1.2, y, -1.15), .09, s.mat("skid", (.08, .08, .09)), parent=sub) for y in (-.6, .6)]
    prop = s.empty((-2.2, 0, 0)); prop.parent = sub; [setattr(s.box((0, 0, 0), (.05, .16, 1.2), hull, parent=prop), "rotation_euler", (k * math.pi / 3, 0, 0)) for k in range(3)]; s.on(lambda t, u: setattr(prop.rotation_euler, "x", t * 11))
    for y in (-.5, .5):
        s.ball((1.6, y, -.55), .13, s.glow("beam", (.85, .97, 1), 22), 10, sub); L = bpy.data.lights.new("spot", "SPOT"); L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = 5200, (.75, .93, 1), .85, .5, .1; o = s.link(bpy.data.objects.new("spot", L)); o.parent = sub; o.location = (1.8, y, -.55); o.rotation_euler = Vector((1, y * .25, -.20)).to_track_quat("-Z", "Y").to_euler()
    s.on(lambda t, u: (setattr(sub, "location", (-11 + 8 * smooth(u), 1.0 + 1.5 * u, 3.4 + .12 * math.sin(t))), setattr(sub, "rotation_euler", (.03 * math.sin(t * .8), .05, .48 + .1 * u))))
    for _ in range(12): a, r, z, sp = s.rng.random() * TAU, s.rng.uniform(4, 9), s.rng.uniform(2, 6), s.rng.uniform(.1, .22); f = s.lathe([(.01, -.3), (.09, -.05), (.07, .16), (.01, .3)], s.mat("fish", (.35, .45, .50), rough=.3, metal=.4), seg=8); s.on(lambda t, u, f=f, a=a, r=r, z=z, sp=sp: (setattr(f, "location", (r * math.cos(a + t * sp), 6 + r * .6 * math.sin(a + t * sp), z)), setattr(f, "rotation_euler", (math.pi / 2, 0, a + t * sp))))
    falling(s, 120, (-13, 13, -9, 10, 0, 9), s.glow("speck", (.55, .80, .85), .5), .10, .16, .014); area(s, (0, 4, 26), (0, 4, 0), 1700, (.12, .55, .80), 18)
    s.pick([([(-10, -9.5, 3.2), (-6, -10, 3.4)], [(-6, 4, 2.6), (0, 8, 3)], 28), ([(-17, -5, 6), (-13, -6, 5)], [(-5, 3, 2.6), (1, 9, 3)], 30), ([(10, -4, 1.5), (7, -5, 2.2)], [(-6, 3, 3), (-1, 7, 3.4)], 26)])


def lighthouse(s):
    """A lighthouse on its rock in the storm, the beam sweeping round."""
    s.sky(s.p.get("sky", "night"), fog=.007, stars=False); rock, white, red = s.mat("rock", (.13, .115, .11), vary=.35, scale=.6, bump=.8), s.mat("tower", (.80, .78, .72), rough=.7, vary=.07, bump=.05), s.mat("band", (.62, .06, .04), rough=.6); sea = s.grid(240, 240, 200, 200, s.mat("sea", (.014, .06, .08), rough=.1, bump=.3, scale=.6)); s.wave(sea, lambda x, y, t, u: 1.0 * (np.sin(x * .17 + t * 1.0) + .7 * np.sin(y * .22 - t * .9 + x * .05) + .35 * np.sin((x + y) * .5 + t * 1.8)))
    s.grid(34, 34, 60, 60, rock, lambda x, y: 6.2 * max(0, 1 - (math.hypot(x, y * 1.15) / 14) ** 2) - 1.6 + .5 * math.sin(x * 1.3 + math.sin(y)) * math.cos(y * 1.1)); s.lathe([(2.1, 3.6), (1.65, 9), (1.35, 15)], white, seg=36); [s.lathe([(a, z), (b, z + 1.7)], red, seg=36) for a, b, z in ((1.93, 1.80, 6), (1.62, 1.51, 10.4))]; s.lathe([(1.9, 15), (1.9, 15.25), (1.0, 15.25)], s.mat("iron", (.05, .05, .055)), seg=30); s.lathe([(.95, 15.2), (.95, 16.9)], s.glow("lens", (1, .85, .55), 9), seg=18); s.lathe([(1.35, 16.9), (.9, 17.6), (.05, 18.2)], red, seg=24); s.box((4.6, -1.0, 4.9), (4, 3, 2.4), white); s.mesh("roof", [(2.4, -2.7, 6.1), (6.8, -2.7, 6.1), (6.8, .7, 6.1), (2.4, .7, 6.1), (2.4, -1, 7.5), (6.8, -1, 7.5)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], red); s.box((4.2, -2.52, 5.0), (.8, .06, .8), s.glow("win", (1, .62, .22), 2.4))
    rig = s.empty((0, 0, 16.1)); ray = bpy.data.materials.new("ray"); ray.use_nodes = True; n, l = ray.node_tree.nodes, ray.node_tree.links; n.clear(); o, e, tr, mx = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"); e.inputs[0].default_value, e.inputs[1].default_value, mx.inputs[0].default_value = (1, .86, .58, 1), 1.3, .06; l.new(tr.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    for d in (1, -1): b = s.lathe([(.5, 0), (5.5, 60)], ray, seg=20, parent=rig); b.rotation_euler.y = d * math.pi / 2; L = bpy.data.lights.new("beam", "SPOT"); L.energy, L.color, L.spot_size = 90000, (1, .86, .6), .22; q = s.link(bpy.data.objects.new("beam", L)); q.parent = rig; q.location = (d * 1.2, 0, 0); q.rotation_euler = Vector((d, 0, -.10)).to_track_quat("-Z", "Y").to_euler()
    a0 = s.rng.uniform(0, 3); s.on(lambda t, u: setattr(rig.rotation_euler, "z", a0 + t * .75)); falling(s, 150, (-14, 14, -26, 4, 0, 20), s.glow("rain", (.62, .74, .86), .5), 13, 6, .012, 16); s.birds((0, 0, 13), 5, 9); area(s, (-24, -26, 24), (0, 0, 6), 9000, (.45, .60, 1), 9)
    s.pick([([(20, -30, 5), (12, -27, 6)], [(0, 0, 9), (0, 0, 10)], 28), ([(-22, -22, 16), (-15, -26, 13)], [(0, 0, 9), (0, 0, 10)], 30), ([(8, -17, 3), (5, -19, 3.4)], [(0, 0, 10), (0, 0, 12)], 22)])


# ================================================================ under the ground, town and country
def cave(s):
    """Explorers with lanterns in a cave of dripstones, a pool that mirrors the light."""
    _studio(s, (.0015, .002, .004)); rock, wet = s.mat("cave", (.30, .20, .14), rough=.7, vary=.4, scale=.7, bump=.9), s.mat("drip", (.52, .38, .26), rough=.35, vary=.3, scale=1.5, bump=.4); n, m = 90, 40; v = []
    for j in range(m + 1):
        for i in range(n + 1): a = TAU * i / n; y = -12 + 40 * j / m; r = 6.2 + 1.4 * math.sin(a * 3 + y * .4) + .7 * math.sin(a * 7 - y * .9) + .35 * math.sin(a * 13 + y * 2.1); v.append((1.35 * r * math.cos(a) + 1.6 * math.sin(y * .16), y, max(-1.2 + .22 * math.sin(y * 1.1 + a * 9), .85 * r * math.sin(a) + 2.6)))
    s.mesh("walls", v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], rock, smooth=True); s.box((0, 29, 3), (24, 1, 18), rock)
    for _ in range(80):
        x, y = s.rng.uniform(-7, 7), s.rng.uniform(-6, 26); h, r = s.rng.uniform(.5, 3.0), s.rng.uniform(.08, .34)
        if abs(x) > 1.6: s.lathe([(r * 1.5, 0), (r, h * .25), (r * .5, h * .7), (.02, h)], wet, (x, y, -1.2), 10)
        s.lathe([(.02, 0), (r * .5, h * .4), (r * 1.3, h + 2.4)], wet, (x + .3, y + .3, 7.0 - h - .12 * x * x), 10)
    s.water(9, 14, (-1.0, 9, -.92), color=(.01, .07, .08), amp=.012, n=60, wl=.5)
    for i, (x, y) in enumerate(((2.2, 1.5), (3.0, -.2), (1.9, -2.0))): s.person([(x, y, -1.15), (x - 1.2, y + 10, -1.15)], COATS[(i * 2 + 1) % 6], .02 * i, .42)
    for x, y, e in ((1.2, 3.2, 520), (2.6, -1.4, 420), (-3.4, 13, 380), (3.5, 20, 520)): lamp(s, (x, y, .7), e, (1, .60, .26), .12, flicker=.18); s.ball((x, y, .5), .10, s.glow("flame", (1, .66, .28), 12), 10)
    area(s, (-3, 24, 7), (0, 8, 0), 500, (.25, .60, 1), 3); falling(s, 40, (-5, 5, -8, 8, -1, 5), s.glow("mote", (1, .80, .5), .8), .05, .1, .010)
    s.pick([([(-1.6, -9.5, .9), (-.6, -6.6, 1.0)], [(1, 6, 1), (.6, 10, 1.4)], 22), ([(4.4, -6, 3.6), (2.6, -4, 2.4)], [(0, 8, .4), (-.4, 10, .6)], 22), ([(-2.4, 2, -.4), (-1.4, 5, -.1)], [(1, 14, 2), (0, 18, 2.2)], 20)])


def foliage(s):
    """Real leaves instead of round crowns: `clump` adds them, `plant` puts them all into the scene as one mesh per green."""
    parts = [([], []) for _ in range(4)]

    def clump(x, y, z, r, count, size=1.0):
        V, F = parts[s.rng.randrange(4)]
        for _ in range(count):      # thickest at the outside of a flat crown
            d = Vector((s.rng.gauss(0, 1), s.rng.gauss(0, 1), s.rng.gauss(0, 1))).normalized(); c = Vector((x, y, z)) + Vector((d.x, d.y, d.z * .55)) * r * s.rng.uniform(.55, 1.08); a = Vector((s.rng.gauss(0, 1), s.rng.gauss(0, 1), s.rng.gauss(0, .5))).normalized(); b = a.cross(d + Vector((0, 0, .6))).normalized(); k = size * s.rng.uniform(.28, .5); o = len(V)
            V += [tuple(c - a * k), tuple(c + b * k * .5), tuple(c + a * k), tuple(c - b * k * .5)]; F.append((o, o + 1, o + 2, o + 3))

    def plant(greens): [s.mesh("leaves", V, F, leaf) for (V, F), leaf in zip(parts, greens) if F]
    return plant, clump


def cave_jungle(s):
    """A forest grows inside a giant cave where the roof has fallen in; daylight and mist come down on it."""
    _studio(s, (.006, .010, .014)); hole_y, top = 40.0, 40.0
    rock, soil, moss = s.mat("cavewall", (.27, .22, .17), rough=.85, vary=.5, scale=.3, bump=1.0), s.mat("soil", (.16, .125, .085), rough=.95, vary=.45, scale=.5, bump=.8), s.mat("moss", (.07, .14, .035), rough=.95, vary=.5, scale=.6, bump=.8)
    trunk = s.mat("trunk", (.14, .09, .055), vary=.3, bump=.4); leaves = [s.mat(f"canopy{i}", c, vary=.4, scale=1.2, bump=.8) for i, c in enumerate(((.05, .20, .035), (.09, .27, .04), (.15, .30, .05), (.035, .14, .05)))]
    n, m = 200, 150; ground = lambda x, y: 7.5 * math.exp(-((x / 17) ** 2 + ((y - hole_y) / 17) ** 2)) + .5 * math.sin(x * .5) * math.cos(y * .4)
    v = []
    for j in range(m + 1):
        y = -34 + 134 * j / m
        for i in range(n + 1):
            a = TAU * i / n; r = 1 + .10 * math.sin(a * 5 + y * .11) + .06 * math.sin(a * 11 - y * .23) + .03 * math.sin(a * 23 + y * .6)
            v.append((31 * r * math.cos(a) + 5 * math.sin(y * .045), y, (top + 4) * r * math.sin(a) - 4))
    open_ = lambda x, y: (x / 13) ** 2 + ((y - hole_y) / 15) ** 2 < 1 + .10 * math.sin(5 * math.atan2(y - hole_y, x)) + .05 * math.sin(13 * math.atan2(y - hole_y, x))
    faces = []
    for j in range(m):
        for i in range(n):
            q = (j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i); x, y, z = (sum(v[k][c] for k in q) / 4 for c in range(3))
            if not (z > top * .3 and open_(x, y)): faces.append(q)
    s.mesh("walls", v, faces, rock, smooth=True); s.grid(76, 140, 90, 150, soil, lambda x, y: ground(x, y), loc=(0, 30, 0)); s.grid(44, 44, 60, 60, moss, lambda x, y: ground(x, y) + .12 - .012 * max(0, math.hypot(x, y - hole_y) - 13) ** 1.6, loc=(0, hole_y, 0)); s.box((0, 101, 14), (90, 1, 90), rock)
    s.lathe([(.01, 0), (170, 0)], s.glow("daylight", (.62, .82, 1), 2.6), (0, hole_y, top + 22), 30)

    plant, clump = foliage(s)

    def tree(x, y, h):
        z = ground(x, y); s.cyl((x, y, z - .5), (x + .05 * h, y, z + h), .035 * h, trunk, .016 * h, 7)
        for _ in range(6): clump(x + s.rng.gauss(.02, .12) * h, y + s.rng.gauss(0, .12) * h, z + h * s.rng.uniform(.78, 1.06), h * s.rng.uniform(.12, .19), 110)
    for _ in range(58):
        a, r = s.rng.random() * TAU, 19 * math.sqrt(s.rng.random()); tree(r * math.cos(a), hole_y + r * math.sin(a), s.rng.uniform(7, 15) * (1.15 - r / 40))
    for _ in range(9): a, r = s.rng.random() * TAU, s.rng.uniform(12, 20); x, y = r * math.cos(a), hole_y - abs(r * math.sin(a)); s.palm((x, y, ground(x, y)), s.rng.uniform(4, 7))
    for _ in range(120): a, r = s.rng.random() * TAU, s.rng.uniform(4, 25); x, y = r * math.cos(a), hole_y + r * math.sin(a); clump(x, y, ground(x, y) + .3, s.rng.uniform(.6, 1.6), 40)
    plant(leaves)
    for _ in range(46):
        x, y = s.rng.uniform(-24, 24), s.rng.uniform(-24, 16); r = s.rng.uniform(.3, 1.5)
        if abs(x) > 5: s.ball((x, y, ground(x, y)), r, rock, 9, squash=.7)
    ray = bpy.data.materials.new("shaft"); ray.use_nodes = True; nd, ln = ray.node_tree.nodes, ray.node_tree.links; nd.clear(); out, em, clear, mix = nd.new("ShaderNodeOutputMaterial"), nd.new("ShaderNodeEmission"), nd.new("ShaderNodeBsdfTransparent"), nd.new("ShaderNodeMixShader")
    em.inputs[0].default_value, em.inputs[1].default_value = (.80, .92, 1, 1), 1.0; edge, soft, thin = nd.new("ShaderNodeLayerWeight"), nd.new("ShaderNodeMath"), nd.new("ShaderNodeMath"); soft.operation, thin.operation = "POWER", "MULTIPLY"; edge.inputs[0].default_value = .5; inv = nd.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value, soft.inputs[1].default_value, thin.inputs[1].default_value = 1, 2.2, .13; ln.new(edge.outputs[1], inv.inputs[1]); ln.new(inv.outputs[0], soft.inputs[0]); ln.new(soft.outputs[0], thin.inputs[0]); ln.new(thin.outputs[0], mix.inputs[0])      # thin at the rim, so mist and light have no hard edge
    ln.new(clear.outputs[0], mix.inputs[1]); ln.new(em.outputs[0], mix.inputs[2]); ln.new(mix.outputs[0], out.inputs[0])
    for k in range(4): s.lathe([(5 + 2.6 * k, 4), (3.5 + 2.4 * k, top + 6)], ray, (1.2 * k - 2, hole_y, 0), 26)
    for k in range(22):
        cloud = s.ball((0, 0, 0), s.rng.uniform(3, 7), ray, 24, squash=.42); x, y, z = s.rng.uniform(-18, 14), hole_y + s.rng.uniform(-14, 10), s.rng.uniform(17, 28); s.on(lambda t, u, o=cloud, x=x, y=y, z=z, k=k: setattr(o, "location", (x + .55 * t, y, z + .3 * math.sin(t * .5 + k))))
    area(s, (0, hole_y, top + 20), (0, hole_y, 0), 95000, (.86, .94, 1), 22); area(s, (-6, 8, 30), (2, 34, 4), 5200, (.55, .75, 1), 12); area(s, (0, -26, 15), (0, 10, 4), 5200, (1, .66, .38), 9)
    s.water(9, 60, (-13, 2, .35), color=(.02, .11, .12), amp=.03, n=30, wl=.8)
    for i, (x, y) in enumerate(((3.0, -7), (4.6, -9.5), (2.2, -12))): s.person([(x, y, .3), (x * .5, y + 15, .3)], COATS[(i * 2 + 2) % 6], .02 * i, .55)
    for x, y in ((3.8, -6), (5.4, -11)): lamp(s, (x, y, 1.6), 260, (1, .62, .28), .15, flicker=.15)
    s.birds((0, hole_y - 4, 24), 9, 10); falling(s, 60, (-14, 14, 24, 52, 4, 36), s.glow("mote", (.9, .97, 1), 1.0), .35, .3, .04)
    s.pick([([(-3, -29, 4.5), (0, -22, 5.5)], [(0, 34, 15), (0, 38, 17)], 24), ([(19, 4, 17), (13, 8, 19)], [(-2, 40, 11), (-1, 41, 12)], 24), ([(6.5, 10, 2.2), (4, 14, 2.8)], [(0, 40, 19), (0, 41, 25)], 20)])


def tulip_field(s):
    """Rows of tulips to the horizon and windmills turning."""
    s.sky(s.p.get("sky", "gold"), fog=.0035); s.grid(400, 400, 60, 60, s.mat("grass", (.10, .22, .05), vary=.35, scale=.5, bump=.4)); stem = s.mat("stem", (.07, .24, .05), rough=.7); cols = [s.mat(f"tulip{i}", c, rough=.5) for i, c in enumerate(((.82, .04, .05), (.95, .55, .03), (.86, .16, .38), (.42, .05, .42), (.92, .84, .78)))]
    for row in range(-9, 10):
        V, F, SV, SF = [], [], [], []
        for k in range(120):
            y = -9 + k * .30 + s.rng.uniform(-.08, .08); x = row * 1.25 + s.rng.uniform(-.28, .28); z = s.rng.uniform(.42, .62); q = len(SV); SV += [(x - .012, y, 0), (x + .012, y, 0), (x + .012, y, z), (x - .012, y, z), (x, y, .05), (x + .16, y + .02, .32), (x + .03, y, .12), (x, y, .05), (x - .15, y, .30), (x - .03, y, .12)]; SF += [(q, q + 1, q + 2, q + 3), (q + 4, q + 5, q + 6), (q + 7, q + 8, q + 9)]
            for a0, r0, r1, h0, h1 in ((0, .03, .078, 0, .07), (.5, .078, .070, .07, .15), (0, .070, .045, .15, .21)):
                o = len(V); V += [(x + r0 * math.cos(TAU * i / 6), y + r0 * math.sin(TAU * i / 6), z + h0) for i in range(6)] + [(x + r1 * math.cos(TAU * i / 6), y + r1 * math.sin(TAU * i / 6), z + h1 + (.03 if h1 > .2 and i % 2 else 0)) for i in range(6)]; F += [(o + i, o + (i + 1) % 6, o + 6 + (i + 1) % 6, o + 6 + i) for i in range(6)]
        s.mesh("stems", SV, SF, stem); s.mesh("tulips", V, F, cols[(row // 2) % 5])
    for k in range(-9, 10): s.box((k * 7, 29, .02), (5, .12, .1), stem)
    for x, y, k in ((-9, 26, 1), (8, 38, 1.05), (25, 55, 1.1), (-30, 60, 1.1)): windmill(s, x, y, k)
    s.person([(-.62, -4, 0), (-.62, 20, 0)], COATS[1], .3, .5); s.person([(3.1, 12, 0), (3.1, -6, 0)], (.20, .30, .52), .3, .4); s.birds((0, 24, 16), 8, 12)
    s.pick([([(-2.2, -11, 1.3), (-.8, -8, 1.5)], [(-3, 20, 3), (-2, 24, 4)], 26), ([(9, -9, 6), (4, -10, 4)], [(-3, 14, 1), (-2, 18, 2)], 28), ([(.6, -9.6, .62), (.62, -7.6, .72)], [(-1, 6, 1.0), (-2, 14, 2.4)], 24)])


def windmill(s, x, y, k=1.0) -> None:
    root = s.empty((x, y, 0)); root.scale = (k,) * 3; brick, cap, wood, cloth = s.mat("millbrick", (.40, .17, .10), vary=.2, brick=True), s.mat("thatch", (.20, .13, .07), vary=.3, bump=.4), s.mat("millwood", (.22, .12, .06)), s.mat("millsail", (.80, .72, .56), rough=.95); s.lathe([(3.1, 0), (2.7, 3.2)], brick, seg=8, parent=root, smooth=False); s.lathe([(2.65, 3.2), (1.65, 9.2)], cap, seg=8, parent=root, smooth=False); s.lathe([(3.9, 3.2), (3.9, 3.35)], wood, seg=16, parent=root); s.lathe([(1.8, 9.2), (1.75, 10.1), (.9, 11.1), (.05, 11.4)], wood, seg=16, parent=root); s.box((0, -2.9, 1.0), (1.1, .2, 2.0), wood, parent=root); s.box((0, -2.28, 5.4), (.6, .2, .8), s.glow("millwin", (1, .72, .34), 1.2), parent=root)
    hub = s.empty((0, -2.1, 9.8)); hub.parent = root; s.cyl((0, 1.4, 0), (0, -.3, 0), .2, wood, parent=hub)
    for i in range(4):
        arm = s.empty(); arm.parent = hub; arm.rotation_euler.y = TAU * i / 4; s.box((0, -.2, 3.7), (.16, .12, 7.4), wood, parent=arm); s.box((.55, -.2, 4.2), (.95, .03, 5.8), cloth, parent=arm); [s.box((.55, -.24, 1.5 + q * .9), (1.0, .05, .06), wood, parent=arm) for q in range(7)]
    ph = s.rng.random() * 6; s.on(lambda t, u: setattr(hub.rotation_euler, "y", ph + t * .85))


def canal_town(s):
    """Narrow merchants' houses along a canal, boats, people and lit windows."""
    s.sky(s.p.get("sky", "gold"), fog=.006); s.water(26, 200, (0, 40, -1.6), color=(.03, .08, .08), amp=.03, n=60, wl=1.2); stone, wood, white, pane, door = s.mat("quay", (.30, .26, .22), vary=.2, brick=True), s.mat("boatwood", (.17, .09, .05), vary=.3), s.mat("sash", (.82, .78, .70)), s.glow("pane", (1, .66, .30), 1.3), s.mat("door", (.05, .12, .09)); dull = s.mat("glass", (.05, .08, .11), rough=.06); walls = [s.mat(f"front{i}", c, vary=.14, brick=True) for i, c in enumerate(((.36, .11, .07), (.16, .075, .05), (.50, .28, .14), (.62, .52, .38), (.24, .10, .09), (.13, .13, .15)))]; roof = s.mat("tiles", (.30, .09, .05), vary=.25, bump=.3)
    for side in (-1, 1):
        s.box((side * 12.5, 40, -.9), (11, 200, 1.8), stone); y = -14.0; i = 0
        while y < 74:
            w, h = s.rng.uniform(4.2, 5.6), s.rng.uniform(9, 12.5); x = side * 17.5; f = x - side * 4; s.box((x, y + w / 2, h / 2), (8, w * .985, h), walls[(i * 5 + (side > 0) * 2 + s.shot.get("seed", 0)) % 6]); m = walls[(i * 5 + (side > 0) * 2 + s.shot.get("seed", 0)) % 6]; step = 5 if i % 2 else 0
            if step: [s.box((f + side * .25, y + w / 2, h + .35 + q * .62), (.5, w * (.98 - q * .19), .64), m) for q in range(step)]
            s.mesh("roof", [(f + side * .3, y, h), (f + side * .3, y + w, h), (x + side * 4, y + w, h), (x + side * 4, y, h), (f + side * .3, y + w / 2, h + 3.0), (x + side * 4, y + w / 2, h + 3.0)], [(0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5)], roof)
            for fl in range(4):
                z = 1.7 + fl * 2.55
                if z + 1 > h: break
                for q in (-1, 0, 1):
                    if fl == 0 and q == 0: s.box((f - side * .02, y + w / 2, 1.1), (.1, 1.0, 2.2), door); continue
                    s.box((f - side * .02, y + w / 2 + q * w * .3, z), (.08, .92, 1.5), white); s.box((f - side * .07, y + w / 2 + q * w * .3, z), (.06, .74, 1.3), pane if s.rng.random() < .45 else dull)
            y += w; i += 1
        for k in range(9): y = -8 + k * 9; s.cyl((side * 8.2, y, 0), (side * 8.2, y, 3.1), .07, dull); s.ball((side * 8.2, y, 3.3), .2, s.glow("street", (1, .72, .36), 5), 10)
        for k in range(8): y = -4 + k * 9.4; s.cyl((side * 9.0, y, 0), (side * 9.0, y, 3.0), .14, wood); [s.ball((side * 9.0 + s.rng.uniform(-.7, .7), y + s.rng.uniform(-.7, .7), 3.6 + s.rng.uniform(0, 1.3)), s.rng.uniform(.7, 1.1), s.mat("lime", (.12, .24, .05), vary=.4, scale=3, bump=.7), 10) for _ in range(5)]
    for x, y, v, L in ((-2.6, 2, .7, 6), (2.8, 26, -.6, 7), (-3, 44, .5, 6)):
        b = s.empty(); s.mesh("barge", [(-1.0, -L / 2, .75), (1.0, -L / 2, .75), (1.2, L / 4, .7), (0, L / 2 + .8, 1.15), (-1.2, L / 4, .7), (-.7, -L / 2, -.2), (.7, -L / 2, -.2), (.8, L / 4, -.2), (0, L / 2, -.1), (-.8, L / 4, -.2)], [(0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0), (0, 1, 2, 4), (2, 3, 4)], wood).parent = b; [s.box((s.rng.uniform(-.5, .5), -L * .3 + q * .9, .98), (.7, .7, .55), s.mat(f"bale{q % 3}", ((.50, .34, .16), (.36, .10, .06), (.16, .22, .26))[q % 3], vary=.2), parent=b) for q in range(4)]; p = s.person([(0, 0, 0), (0, 1, 0)], COATS[int(abs(x) * 7) % 6], .2, still=True); s.on(lambda t, u, b=b, p=p, x=x, y=y, v=v, L=L: (setattr(b, "location", (x, y + v * t, -1.55 + .03 * math.sin(t * 1.2 + y))), setattr(p, "location", (x, y + v * t - L * .42, -.8))))
        if v < 0: b.rotation_euler.z = 0
    for y in (34,): s.mesh("bridge", [(-9 + 18 * k / 16, yy, .1 + 2.5 * math.sin(math.pi * k / 16) - d) for k in range(17) for yy, d in ((y - 1.8, 0), (y + 1.8, 0), (y - 1.8, .5 + 1.0 * abs(k / 8 - 1) ** 3), (y + 1.8, .5 + 1.0 * abs(k / 8 - 1) ** 3))], [f for k in range(16) for f in ((4 * k, 4 * k + 4, 4 * k + 5, 4 * k + 1), (4 * k + 2, 4 * k + 6, 4 * k + 4, 4 * k), (4 * k + 3, 4 * k + 1, 4 * k + 5, 4 * k + 7), (4 * k + 2, 4 * k + 3, 4 * k + 7, 4 * k + 6))], stone)
    s.crowd([[(-10.6, -6, 0), (-10.6, 50, 0)], [(10.6, -8, 0), (10.6, 50, 0)]], 12, COATS); s.birds((0, 20, 15), 6, 9)
    s.pick([([(-1.2, -13, 1.4), (.4, -7, 1.9)], [(.6, 20, 4), (0, 26, 4.4)], 24), ([(7.4, -9, 2.0), (6.8, -3, 2.1)], [(-10, 14, 4), (-9, 20, 4.4)], 24), ([(0, -16, 11), (0, -8, 9)], [(0, 22, 1.5), (0, 28, 2)], 26)])


def auction_room(s):
    """A crowded candle-lit tavern where men bid for something small on the table."""
    _studio(s, (.004, .003, .003)); wood, wall, dark = s.mat("table", (.26, .13, .065), rough=.4, vary=.3, scale=1.1, bump=.12), s.mat("plaster", (.40, .26, .15), rough=.95, vary=.2, bump=.2), s.mat("beam", (.09, .05, .03), vary=.3); s.box((0, 0, -.05), (16, 14, .1), s.mat("boards", (.20, .12, .07), vary=.35, scale=.7, bump=.1)); s.box((0, 5.6, 2.4), (16, .2, 5), wall); s.box((-7, 0, 2.4), (.2, 14, 5), wall); s.box((7, 0, 2.4), (.2, 14, 5), wall); [s.box((x, 0, 4.4), (.35, 12, .35), dark) for x in (-5, -2.5, 0, 2.5, 5)]; [s.box((x, 5.45, 2.2), (.22, .2, 4.6), dark) for x in (-6.8, -3, 3, 6.8)]; s.box((0, 5.45, 2.6), (2.2, .12, 1.8), s.glow("window", (.16, .30, .62), 1.1)); [s.box((x, 5.36, 2.6), (.07, .1, 1.8), dark) for x in (-1.1, -.37, .37, 1.1)]; [s.box((0, 5.36, z), (2.2, .1, .07), dark) for z in (1.7, 2.3, 2.9, 3.5)]
    s.box((0, 0, .92), (4.6, 1.7, .11), wood); [s.box((x, y, .44), (.16, .16, .88), wood) for x in (-2.0, 2.0) for y in (-.6, .6)]
    who = [(-2.0, 1.35, -1.6), (-1.0, 1.5, -1.6), (.1, 1.45, -1.57), (1.2, 1.5, -1.5), (2.2, 1.3, -1.7), (-2.95, .3, -.1), (2.95, .2, 3.2), (-1.7, 2.7, -1.5), (-.4, 2.8, -1.6), (.9, 2.7, -1.6), (2.0, 2.6, -1.7), (-3.4, 1.7, -.8), (3.4, 1.6, 3.8)]
    for i, (x, y, a) in enumerate(who):
        p = s.person([(x, y, 0), (x + math.cos(a), y + math.sin(a), 0)], COATS[(i * 5 + 1) % 6], s.rng.random(), still=True); ph = s.rng.random() * 6; s.lathe([(.27, 1.76), (.26, 1.79), (.15, 1.80), (.14, 1.98), (.02, 2.0)], s.mat("hat", (.035, .028, .025), rough=.8), seg=16, parent=p)
        if i in (1, 4, 8): arm = s.empty((0, -.27, 1.36)); arm.parent = p; s.lathe([(.055, 0), (.04, .62)], s.mat(f"sleeve{i}", COATS[(i * 5 + 1) % 6]), seg=8, parent=arm); s.ball((0, 0, .66), .06, s.mat("skin", (.34, .19, .11), rough=.7), 8, arm); s.on(lambda t, u, a=arm, ph=ph: setattr(a.rotation_euler, "y", .35 + 1.6 * (1 - smooth((math.sin(t * .9 + ph) + .7) / .9))))
    for x, y in ((-1.5, .2), (1.5, .3)): s.lathe([(.16, .98), (.05, 1.01), (.04, 1.14)], s.mat("pewter", (.50, .42, .26), metal=.8, rough=.3), (x, y, 0), 14); s.cyl((x, y, 1.12), (x, y, 1.42), .035, s.mat("wax", (.85, .78, .60))); f = s.ball((x, y, 1.49), .035, s.glow("flame", (1, .62, .20), 26), 8, squash=2); s.on(lambda t, u, f=f, x=x: setattr(f, "scale", (1, 1, 1 + .22 * math.sin(t * 12 + x)))); lamp(s, (x, y, 1.75), 60, (1, .58, .24), .06, flicker=.12)
    if s.p.get("prize", "bulb") == "bulb": s.lathe([(.02, 0), (.13, .05), (.15, .13), (.07, .26), (.02, .36)], s.mat("bulb", (.44, .20, .07), rough=.4, vary=.25), (0, -.1, .98), 18); [s.cyl((0, -.1, 1.3), (d * .05, -.1, 1.42), .012, s.mat("shoot", (.20, .45, .08)), .004) for d in (-1, 1)]
    else: s.box((0, -.1, 1.05), (.5, .35, .14), s.mat("book", (.36, .06, .04)))
    gold = s.mat("coin", (.90, .56, .10), rough=.25, metal=.95)
    for k in range(9): x = -.95 + (k % 5) * .19; s.lathe([(.075, 0), (.075, .03 + .035 * s.rng.randint(1, 5))], gold, (x if k < 5 else x + 1.35, -.35 + .2 * (k % 2), .98), 16)
    s.box((.55, -.35, .985), (.5, .36, .01), s.mat("paper", (.78, .68, .48))); lamp(s, (0, -3.5, 3.6), 70, (1, .70, .42), .8); area(s, (0, 5.0, 3), (0, 0, 1), 60, (.35, .55, 1), 2)
    s.pick([([(-1.2, -3.8, 1.9), (.4, -2.9, 1.65)], [(0, .6, 1.25), (0, .6, 1.2)], 26), ([(3.1, -2.3, 2.5), (1.4, -2.0, 1.7)], [(-.4, .6, 1.2), (-.1, .3, 1.15)], 26), ([(0, -5.6, 2.3), (0, -4.4, 2.1)], [(0, 1.0, 1.4), (0, 1.0, 1.4)], 24)])


def coins(s):
    """Piles of gold that grow, or fall down when the story is about ruin."""
    _studio(s, (.010, .008, .010)); s.box((0, 0, -.1), (40, 40, .2), s.mat("top", (.05, .028, .02), rough=.16, vary=.2)); gold = s.mat("gold", (.95, .58, .10), rough=.24, metal=1.0); silver = s.mat("silver", (.78, .78, .76), rough=.25, metal=1.0); crash = bool(s.p.get("crash")); piles = [(-3.6 + i * 1.2, .5 * math.sin(i * 1.9), 4 + int(3.4 * i ** 1.25)) for i in range(7)]
    for i, (x, y, n) in enumerate(piles):
        for k in range(n):
            o = s.lathe([(.46, 0), (.50, .02), (.50, .10), (.46, .12), (.40, .105), (.02, .105)], gold if (i + k) % 9 else silver, (0, 0, 0), 26); at = .04 + .62 * (i * .5 + k / n * 3.4) / 7; dx, dy, tw = s.rng.uniform(-.035, .035), s.rng.uniform(-.035, .035), s.rng.uniform(-2.5, 2.5); far = s.rng.uniform(1, 4.5); a = s.rng.random() * TAU
            if crash: s.on(lambda t, u, o=o, x=x, y=y, k=k, at=1 - at, dx=dx, dy=dy, tw=tw, far=far, a=a: (lambda q: (setattr(o, "location", (x + dx + far * q * math.cos(a), y + dy + far * q * math.sin(a) - q, max(.02, k * .122 * (1 - q * q) + .5 * math.sin(math.pi * q)))), setattr(o, "rotation_euler", (tw * q * 3 * (1 - q) * 4, tw * q * (1 - q) * 6, 0))))(max(0, min(1, (u - at * .8) / .22))))
            else: s.on(lambda t, u, o=o, x=x, y=y, k=k, at=at, dx=dx, dy=dy, tw=tw: (lambda q: (setattr(o, "location", (x + dx, y + dy, k * .122 + 7 * (1 - q) ** 2 + (30 if q <= 0 else 0))), setattr(o, "rotation_euler", (tw * (1 - q) * 2, tw * (1 - q), 0))))(max(0, min(1, (u - at) / .10))))
    for _ in range(70): x, y = s.rng.uniform(-7, 7), s.rng.uniform(-3.4, 4.4); s.lathe([(.46, 0), (.50, .02), (.50, .10), (.46, .12)], gold, (x, y + (1.6 if y > 0 else -1.2), .01 + .02 * s.rng.random()), 22)
    area(s, (-6, -7, 8), (0, 0, 1), 1500, (1, .80, .54), 3); area(s, (8, 5, 5), (0, 0, 1), 900, (.35, .55, 1), 3); falling(s, 50, (-6, 6, -5, 4, 0, 6), s.glow("mote", (1, .8, .45), 1.4), -.12, .1, .012); z = 1.3 if s.portrait else 1.0
    s.pick([([(-4.8, -8 * z, 1.5), (-1.6, -7.2 * z, 2.0)], [(-1, 0, .9), (.6, 0, 1.5)], 28), ([(5.6, -6.4 * z, 4.8), (3.6, -7.4 * z, 3.6)], [(0, 0, .8), (.4, 0, 1.2)], 28), ([(-6.4, -2.6, .5), (-5.6, -3.4, .7)], [(0, 0, 1.0), (1, 0, 1.4)], 24)])


# ================================================================ machines, science, far places
def rocket(s):
    """A launch: fire, rolling smoke, the tower falls behind."""
    s.sky(s.p.get("sky", "dawn"), fog=.003); s.grid(500, 500, 60, 60, s.mat("flat", (.24, .22, .14), vary=.3, scale=.15, bump=.4)); con, steel, white, black = s.mat("pad", (.42, .40, .37), vary=.15, bump=.2), s.mat("tower", (.55, .13, .06), rough=.6), s.mat("body", (.86, .87, .88), rough=.35, vary=.03), s.mat("stripe", (.03, .03, .035), rough=.4); s.box((0, 0, .6), (20, 16, 1.2), con); s.box((0, 0, 1.4), (9, 9, .7), con)
    for x in (-6.5, -4.0):
        for y in (-1.25, 1.25): s.cyl((x, y, 1), (x, y, 33), .14, steel)
    for k in range(16):
        z = 1.5 + k * 2; [s.cyl((a, b, z), (c, d, z + e), .07, steel, seg=6) for a, b, c, d, e in ((-6.5, -1.25, -4, -1.25, 0), (-6.5, 1.25, -4, 1.25, 0), (-6.5, -1.25, -4, -1.25, 2), (-4, -1.25, -4, 1.25, 2), (-6.5, 1.25, -4, 1.25, 2))]
        if k % 5 == 2: s.box((-3.0, 0, z), (2.2, .6, .35), steel)
    r = s.empty(); s.lathe([(1.35, 0), (1.35, 17), (1.0, 18.6), (1.0, 24), (.75, 25.2), (.3, 27.4), (.02, 28)], white, seg=30, parent=r); [s.lathe([(q, a), (q, b)], black, seg=30, parent=r) for q, a, b in ((1.362, 3, 4.2), (1.362, 11.6, 12.4), (1.362, 16, 16.9), (1.012, 21, 21.8))]
    for k in range(4): a = TAU * k / 4 + .785; s.lathe([(.55, .3), (.55, 8.6), (.3, 9.8), (.02, 10.2)], white, (1.75 * math.cos(a), 1.75 * math.sin(a), 0), 18, r); s.lathe([(.42, -.7), (.2, .3)], black, (1.75 * math.cos(a), 1.75 * math.sin(a), 0), 14, r)
    s.lathe([(.8, -1.0), (.35, .1)], black, seg=20, parent=r); fire, core = s.glow("fire", (1, .36, .06), 7), s.glow("core", (1, .86, .55), 16); jets = [s.lathe([(.02, -9), (.8, -5), (.95, -2), (.5, -.6)], fire, seg=16, parent=r), s.lathe([(.02, -5.4), (.45, -3), (.4, -.7)], core, seg=14, parent=r)] + [s.lathe([(.02, -6), (.5, -3), (.34, -.6)], fire, (1.75 * math.cos(TAU * k / 4 + .785), 1.75 * math.sin(TAU * k / 4 + .785), 0), 12, r) for k in range(4)]; li = lamp(s, (0, 0, -3), 60000, (1, .55, .22), 1.5, r)
    up = lambda t, u: 0 if u < .12 else 34 * (u - .12) ** 2 * 1.5
    s.on(lambda t, u: (setattr(r, "location", (0, 0, 2.6 + up(t, u))), [setattr(j, "scale", (1, 1, .85 + .22 * math.sin(t * 40 + i)) if u > .05 else (.01, .01, .01)) for i, j in enumerate(jets)], setattr(li.data, "energy", (60000 + 15000 * math.sin(t * 31)) if u > .05 else 0))); puff = s.mat("puff", (.70, .64, .60), rough=1)
    for i in range(80):
        a, sp, ph, big = s.rng.random() * TAU, s.rng.uniform(5, 17), s.rng.uniform(.03, .7), s.rng.uniform(1.0, 2.9); o = s.ball((0, 0, 0), 1, puff, 12); s.on(lambda t, u, o=o, a=a, sp=sp, ph=ph, big=big: (lambda q: (setattr(o, "location", (sp * q ** .6 * math.cos(a), sp * q ** .6 * math.sin(a) * .8, 1.2 + big * .5 + 1.8 * q)), setattr(o, "scale", (max(.001, big * min(1, q * 3) * (1 + q)),) * 3)))(max(0, u - ph) * 2.2 if u > ph else 0))
    s.pick([([(20, -38, 3), (16, -36, 5)], [(0, 0, 14), (0, 0, 21)], 28), ([(-22, -30, 24), (-17, -33, 26)], [(0, 0, 13), (0, 0, 22)], 30), ([(15, -27, 6.5), (17, -29, 7.5)], [(0, 0, 9), (0, 0, 24)], 22)])


def spacecraft(s):
    """A probe with its dish and long arms passes a planet far from the Sun."""
    s.sky("space"); hue = s.p.get("hue") or s.rng.choice(((.72, .46, .26), (.20, .42, .70), (.62, .30, .20), (.66, .60, .44))); pl = s.ball((14, 34, -4), 15, s.mat("world", hue, rough=.9, vary=.55, scale=.16), 64); pl.data.materials[0].node_tree.nodes["Noise Texture"].inputs["Detail"].default_value = 9
    if s.p.get("ring", s.rng.random() < .5): o = s.mesh("ring", [(q * math.cos(TAU * i / 120), q * math.sin(TAU * i / 120), 0) for q in (19, 28) for i in range(120)], [(i, (i + 1) % 120, 120 + (i + 1) % 120, 120 + i) for i in range(120)], s.mat("rings", (.55, .47, .36), vary=.4, scale=.4), (14, 34, -4)); o.rotation_euler = (.42, .22, 0)
    r = s.empty(); gold, white, steel, dark = s.mat("foil", (.85, .50, .12), rough=.32, metal=.9, vary=.25, scale=7, bump=.7), s.mat("dish", (.86, .87, .88), rough=.4), s.mat("truss", (.60, .62, .66), rough=.3, metal=.8), s.mat("cells", (.02, .05, .20), rough=.18, metal=.4); s.lathe([(1.0, -.4), (1.0, .4)], gold, seg=10, parent=r, smooth=False); s.lathe([(max(.02, q * .24), .55 + .11 * (q * .24) ** 2) for q in range(11)] + [(2.35, 1.1), (.02, .48)], white, seg=44, parent=r); s.ball((0, 0, 1.75), .16, steel, 12, r); [s.cyl((1.7 * math.cos(TAU * k / 3), 1.7 * math.sin(TAU * k / 3), .9), (0, 0, 1.75), .025, steel, seg=6, parent=r) for k in range(3)]
    for d in (-1, 1):
        if s.p.get("panels", True): s.box((d * 3.6, 0, 0), (4.4, 1.7, .05), dark, parent=r); [s.box((d * (1.6 + q * .73), 0, .035), (.03, 1.7, .02), steel, parent=r) for q in range(7)]; s.cyl((d * .9, 0, 0), (d * 1.5, 0, 0), .06, steel, parent=r)
    s.cyl((0, 1, 0), (0, 6.4, -.4), .035, steel, seg=6, parent=r); s.box((0, 6.5, -.4), (.35, .3, .3), gold, parent=r); s.cyl((0, -.9, -.1), (0, -2.3, -.5), .07, steel, parent=r); s.box((0, -2.5, -.55), (.55, .5, .6), gold, parent=r); s.ball((0, -2.78, -.55), .14, s.mat("eye", (.02, .03, .05), rough=.05), 12, r); red = s.ball((.7, -.7, .3), .05, s.glow("beacon", (1, .10, .05), 14), 8, r)
    s.on(lambda t, u: (setattr(r, "location", (-3.4 + 6.5 * u, 2 * u, .15 * math.sin(t * .5))), setattr(r, "rotation_euler", (.95 + .10 * math.sin(t * .3), .25 + .10 * u, -.4 + .55 * u)), setattr(red, "scale", (1 if t % 1.4 < .5 else .02,) * 3), setattr(pl.rotation_euler, "z", t * .02))); area(s, (-12, -14, 10), (0, 0, 0), 900, (1, .95, .88), 3)
    s.pick([([(-5, -13, 2.6), (1.5, -11.5, 1.6)], [(0, 0, 0), (1, 1, 0)], 30), ([(5, -9, -2.6), (3.4, -10, -1.2)], [(-1, 0, .3), (1, 1, 0)], 27), ([(-9, -9, 5), (-5, -12, 4)], [(2, 6, -.6), (3, 6, -.6)], 26)])


def train(s):
    """A steam train crosses the country with smoke rolling back over its cars."""
    s.sky(s.p.get("sky", "gold"), fog=.0042); s.grid(500, 500, 130, 130, s.mat("meadow", (.17, .23, .07), vary=.4, scale=.25, bump=.5), lambda x, y: 0 if abs(y) < 5 else min(1, (abs(y) - 5) / 14) * (1.3 + 1.6 * math.sin(x * .05 + y * .03) + (.09 * max(0, y - 40)) * (1.2 + math.sin(x * .03 + 1)))); s.box((0, 0, .1), (400, 4.4, .5), s.mat("gravel", (.26, .24, .22), vary=.4, scale=3, bump=.8)); iron = s.mat("rail", (.42, .40, .40), rough=.3, metal=.9); [s.box((0, y, .52), (400, .09, .16), iron) for y in (-.75, .75)]; tie = s.mat("tie", (.12, .07, .045)); [s.box((-70 + k * .8, 0, .38), (.26, 2.5, .14), tie) for k in range(175)]
    tr = s.empty(); black, red, brass = s.mat("engine", (.025, .03, .035), rough=.3, metal=.5), s.mat("frame", (.48, .04, .03), rough=.4), s.mat("brass", (.80, .50, .14), rough=.22, metal=.95); wheels = []
    b = s.lathe([(.80, 0), (.80, 5.2)], black, (.6, 0, 2.15), 28, tr); b.rotation_euler.y = math.pi / 2; [setattr(s.torus(.81, .035, brass, (x, 0, 2.15), 36, 6, tr).rotation_euler, "y", math.pi / 2) for x in (1.6, 3.0, 4.6)]; s.lathe([(.86, 0), (.7, .12), (.05, .16)], black, (5.8, 0, 2.15), 28, tr).rotation_euler.y = math.pi / 2; s.lathe([(.20, 2.8), (.22, 3.7), (.42, 4.25), (.38, 4.3)], black, (5.1, 0, 0), 20, tr); s.lathe([(.32, 2.8), (.32, 3.2), (.05, 3.5)], brass, (2.6, 0, 0), 18, tr); s.box((-.6, 0, 2.7), (2.2, 2.2, 2.6), black, parent=tr); s.box((-.6, 0, 4.1), (2.7, 2.5, .16), red, parent=tr); [s.box((-.6, y, 3.2), (1.1, .05, .8), s.glow("cab", (1, .56, .20), 2.0), parent=tr) for y in (-1.12, 1.12)]; s.box((2.6, 0, 1.15), (7.6, 1.7, .4), red, parent=tr); s.ball((6.15, 0, 2.9), .22, s.glow("head", (1, .90, .66), 18), 12, tr); s.mesh("plough", [(6.2, -1.1, .55), (6.2, 1.1, .55), (7.3, 0, .55), (6.2, -1.0, 1.35), (6.2, 1.0, 1.35)], [(0, 2, 3), (1, 4, 2), (2, 4, 3), (0, 1, 2)], red).parent = tr
    for x, r in ((.2, .72), (1.9, .72), (3.6, .72), (5.2, .42)):
        for y in (-.85, .85):
            w = s.empty((x, y, .6 + r)); w.parent = tr; q = s.torus(r - .06, .06, black, seg=36, ring=8, parent=w); q.rotation_euler.x = math.pi / 2; [s.cyl((0, 0, 0), ((r - .06) * math.cos(TAU * k / 8), 0, (r - .06) * math.sin(TAU * k / 8)), .03, red, seg=6, parent=w) for k in range(8)]; wheels.append((w, r))
    rod = s.box((1.9, -1.0, 1.3), (3.5, .06, .12), iron, parent=tr); s.box((-3.7, 0, 1.95), (3.2, 2.0, 1.6), black, parent=tr); s.box((-3.7, 0, 2.85), (2.9, 1.7, .4), s.mat("coal", (.012, .012, .014), rough=.6, vary=.5, scale=6, bump=1), parent=tr); body = [s.mat(f"car{i}", c, rough=.4, vary=.05) for i, c in enumerate(((.24, .05, .04), (.05, .14, .09), (.24, .05, .04)))]; pane = s.glow("carwin", (1, .70, .36), 1.6)
    for k in range(5):
        x = -10.4 - k * 9.4; s.box((x, 0, 2.5), (8.8, 2.3, 2.3), body[k % 3], parent=tr); s.lathe([(1.22, -4.5), (1.22, 4.5)], s.mat("carroof", (.10, .10, .11), rough=.6), (x, 0, 3.3), 24, tr).rotation_euler.y = math.pi / 2; s.box((x, 0, 1.2), (8.4, 1.6, .3), black, parent=tr); [s.box((x - 3.6 + q * 1.2, y, 2.85), (.8, .04, .85), pane, parent=tr) for q in range(7) for y in (-1.17, 1.17)]
        for dx in (-3, -2, 2, 3): w = s.lathe([(.42, -.95), (.42, .95)], black, (x + dx, 0, 1.0), 16, tr); w.rotation_euler.x = math.pi / 2
    v = 8.5; s.on(lambda t, u: (setattr(tr, "location", (-8 + v * t, 0, .02 * math.sin(t * 17))), [setattr(w.rotation_euler, "y", v * t / r) for w, r in wheels], setattr(rod, "location", (1.9 + .30 * math.cos(v * t / .72), -1.0, 1.32 - .30 * math.sin(v * t / .72))))); puff = s.mat("steam", (.62, .58, .56), rough=1)
    for i in range(46):
        ph = i / 46; o = s.ball((0, 0, 0), 1, puff, 12); s.on(lambda t, u, o=o, ph=ph, i=i: (lambda q: (setattr(o, "location", (-8 + 5.1 + v * t - 26 * q, 1.2 * q * math.sin(i * 2.3) + 2.5 * q, 4.5 + 3.8 * q ** .6 + .4 * math.sin(i * 1.7))), setattr(o, "scale", (.24 + 1.9 * q ** .7 * (1 - q * .5) if q < .97 else .001,) * 3)))((t * .42 + ph) % 1))
    for _ in range(60): x, y = s.rng.uniform(-70, 90), s.rng.choice((-1, 1)) * s.rng.uniform(13, 46); h = s.rng.uniform(4, 8); z = 1.0; s.cyl((x, y, 0), (x, y, z + h * .4), .16, tie); [s.lathe([(h * .27 * (1 - q * .27), z + h * (.22 + q * .22)), (.05, z + h * (.55 + q * .22))], s.mat("pine", (.045, .13, .05), vary=.35, bump=.5), (x, y, 0), 9) for q in range(3)]
    for k in range(9): x = -60 + k * 17; s.cyl((x, 5.6, 0), (x, 5.6, 7), .10, tie); s.box((x, 5.6, 6.4), (.1, 1.8, .1), tie)
    s.on(lambda t, u: None); L = lambda t: -8 + v * t; T = s.frames / s.fps; a, z = L(0), L(T); s.pick([([(a + 20, -10, 2.0), (z + 13, -9, 2.4)], [(a + 2, 0, 2.6), (z + 1, 0, 2.6)], 27), ([(a - 14, -20, 9), (z - 8, -19, 8)], [(a - 4, 0, 2), (z - 3, 0, 2.4)], 28), ([((a + z) / 2 + 12, -4.4, 1.0), ((a + z) / 2 + 12, -4.6, 1.2)], [(a + 3, 0, 2.6), (z + 1, 0, 2.6)], 22)])


def airplane(s):
    """A propeller airliner, or a jet, above a sea of clouds."""
    s.sky(s.p.get("sky", "dusk"), fog=.0022); cloud = s.mat("cloud", (.86, .84, .86), rough=1, vary=.05); s.grid(900, 900, 170, 170, cloud, lambda x, y: -16 + 3.6 * math.sin(x * .05 + 1.7 * math.sin(y * .021)) * math.cos(y * .046) + 1.7 * math.sin(x * .13 + y * .09) + .8 * math.sin(x * .29 - y * .33)); puffs = []
    for _ in range(26): x, y, z = s.rng.uniform(-60, 90), s.rng.uniform(-16, 80), s.rng.uniform(-13, -7); g = s.empty((x, y, z)); [s.ball((s.rng.uniform(-4, 4), s.rng.uniform(-2, 2), s.rng.uniform(-.6, 1.4)), s.rng.uniform(1.2, 2.7), cloud, 12, g, .7) for _ in range(6)]; puffs.append((g, x))
    p = s.empty(); jet = s.p.get("style") == "jet"; skin, red, dark = s.mat("alu", (.86, .88, .90), rough=.30, metal=.25), s.mat("tail", s.p.get("tail", (.10, .22, .52)), rough=.35), s.mat("nacelle", (.12, .13, .15), rough=.4); b = s.lathe([(.03, -6.8), (.35, -5.6), (.78, -3.4), (.90, -1), (.90, 2.8), (.72, 4.3), (.38, 5.2), (.04, 5.6)], skin, seg=32, parent=p); b.rotation_euler.y = math.pi / 2; [s.box((-3 + q * .62, y, .22), (.24, .03, .26), s.glow("cabin", (1, .78, .44), 1.6), parent=p) for q in range(10) for y in (-.90, .90)]; s.box((4.35, 0, .42), (.5, .9, .24), s.mat("cockpit", (.02, .03, .05), rough=.05), parent=p)
    for y in (-1, 1):
        bk = 2.6 if jet else .5; s.mesh("wing", [(1.4, y * .6, -.35), (-1.0, y * .6, -.35), (-.35 - bk, y * 8.6, .25), (.55 - bk, y * 8.6, .25), (1.4, y * .6, -.12), (-1.0, y * .6, -.25), (-.35 - bk, y * 8.6, .29), (.55 - bk, y * 8.6, .32)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (2, 6, 7, 3)], skin).parent = p; s.mesh("stab", [(-5.0, y * .1, .35), (-6.4, y * .1, .35), (-6.6, y * 2.9, .5), (-5.9, y * 2.9, .5), (-5.0, y * .1, .45), (-6.4, y * .1, .42), (-6.6, y * 2.9, .53), (-5.9, y * 2.9, .55)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4)], red).parent = p
        for e, d in ((2.7, .25), (5.0, .1)):
            x = .9 - d - (e * .28 if jet else 0); z = -.95 if jet else -.05; s.lathe([(.18, -1.5), (.40, -.6), (.44, .4), (.32, .9)], dark if jet else skin, (x, y * e, z), 18, p).rotation_euler.y = math.pi / 2
            if not jet: hub = s.empty((x + 1.0, y * e, z)); hub.parent = p; s.ball((0, 0, 0), .15, red, 10, hub); [setattr(s.box((0, 0, 0), (.04, .14, 2.3), dark, parent=hub).rotation_euler, "x", k * math.pi / 3) for k in range(3)]; s.on(lambda t, u, h=hub: setattr(h.rotation_euler, "x", t * 37))
        s.ball((-.2 - bk, y * 8.7, .28), .08, s.glow("navr" if y > 0 else "navg", (1, .06, .04) if y > 0 else (.05, 1, .25), 18), 8, p)
    s.mesh("fin", [(-4.7, -.05, .7), (-6.5, -.05, .5), (-6.9, 0, 3.1), (-6.1, 0, 3.1), (-4.7, .05, .7), (-6.5, .05, .5)], [(0, 1, 2, 3), (4, 3, 2, 5), (0, 3, 4)], red).parent = p; s.on(lambda t, u: (setattr(p, "location", (.8 * math.sin(t * .35), 0, .5 * math.sin(t * .6))), setattr(p, "rotation_euler", (.10 * math.sin(t * .5) - .06, -.03, 0)), [setattr(g.location, "x", (x + 60 - 13 * t) % 150 - 60) for g, x in puffs]))
    s.pick([([(13, -15, 7.5), (6, -18, 5.5)], [(0, 0, 0), (0, 0, 0)], 28), ([(-15, -11, 4.6), (-9, -14, 4)], [(1, 0, 0), (0, 0, 0)], 27), ([(13, -5.5, -1.4), (12, -8, -.6)], [(0, 0, .2), (0, 0, .2)], 26)])


def laboratory(s):
    """Glass, a microscope and a strand of DNA that turns in the light."""
    _studio(s, (.006, .012, .022)); s.box((0, 0, -.1), (14, 5, .2), s.mat("bench", (.10, .12, .15), rough=.18)); s.box((0, 4.2, 3), (24, .2, 9), s.mat("wall", (.035, .06, .09))); steel, white, black = s.mat("steel", (.62, .66, .70), rough=.25, metal=.85), s.mat("enamel", (.80, .82, .84), rough=.25), s.mat("black", (.02, .022, .026), rough=.3); [s.box((0, 3.95, z), (13, .7, .07), steel) for z in (2.9, 4.4)]
    glass = bpy.data.materials.new("glass"); glass.use_nodes = True; n, l = glass.node_tree.nodes, glass.node_tree.links; bs = n["Principled BSDF"]; bs.inputs["Base Color"].default_value, bs.inputs["Roughness"].default_value = (.75, .92, 1, 1), .03; tr, mx, fr = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeLayerWeight"); fr.inputs[0].default_value = .35; l.new(fr.outputs["Facing"], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(bs.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs[0]); liq = [s.mat(f"liq{i}", c, rough=.1, emit=.9) for i, c in enumerate(((.02, .55, .75), (.80, .20, .05), (.10, .65, .20), (.55, .08, .60)))]
    for i, (x, y, k) in enumerate(((-2.9, .7, 1.0), (-1.9, 1.3, .8), (3.9, 1.1, 1.1))):
        s.lathe([(.55 * k, .02), (.58 * k, .1), (.16 * k, 1.0 * k), (.15 * k, 1.35 * k), (.2 * k, 1.38 * k)], glass, (x, y, 0), 28); s.lathe([(.52 * k, .04), (.36 * k, .5 * k), (.02, .5 * k)], liq[i], (x, y, 0), 28)
        for q in range(9): o = s.ball((0, 0, 0), .025, s.glow("bub", (.75, .95, 1), 2), 6); ph, a = s.rng.random(), s.rng.random() * 6; s.on(lambda t, u, o=o, x=x, y=y, k=k, ph=ph, a=a: setattr(o, "location", (x + .3 * k * (1 - ((t * .3 + ph) % 1) * .4) * math.cos(a), y - .1 + .2 * k * math.sin(a), .06 + .44 * k * ((t * .3 + ph) % 1))))
    s.box((.9, 1.3, .55), (1.5, .3, .06), steel); s.box((.9, 1.3, .2), (1.5, .3, .06), steel)
    for i in range(6): s.lathe([(.02, .06), (.07, .12), (.075, 1.05)], glass, (.3 + i * .24, 1.3, 0), 12); s.lathe([(.02, .08), (.062, .13), (.062, .3 + .07 * (i * 5 % 4)), (.01, .3 + .07 * (i * 5 % 4))], liq[i % 4], (.3 + i * .24, 1.3, 0), 12)
    for i in range(22): x = -5.8 + i * .55; h = s.rng.uniform(.4, .9); s.lathe([(.16, 0), (.16, h * .8), (.08, h * .9), (.08, h)], s.mat(f"jar{i % 4}", ((.32, .14, .05), (.05, .20, .24), (.70, .72, .72), (.09, .24, .10))[i % 4], rough=.12), (x, 3.9, 2.94 if i % 2 else 4.44), 14)
    m = s.empty((-.2, -.2, 0)); s.box((0, 0, .1), (1.0, 1.3, .2), black, parent=m); s.box((0, .5, 1.0), (.28, .24, 1.8), white, parent=m); s.box((0, .1, .78), (.8, .8, .07), black, parent=m); s.box((0, .1, 1.95), (.42, 1.0, .3), white, parent=m); s.cyl((0, -.15, .95), (0, -.15, 1.85), .10, steel, .15, parent=m); s.cyl((0, -.3, 2.0), (0, -.85, 2.65), .11, black, parent=m); s.lathe([(.16, 0), (.16, .06)], s.glow("stage", (.80, .95, 1), 5), (0, -.15, .82), 18, m); [s.cyl((d * .16, .5, .6), (d * .30, .5, .6), .16, black, parent=m) for d in (-1, 1)]; m.rotation_euler.z = -.5
    dna = s.empty((2.3, -.2, 1.85)); a, b, rung = s.glow("strand1", (.10, .75, 1), 2.4), s.glow("strand2", (1, .30, .50), 2.4), s.mat("rung", (.70, .80, .86), rough=.3)
    for k in range(34): z, an = -1.5 + k * .09, k * .36; p, q = (.42 * math.cos(an), .42 * math.sin(an), z), (-.42 * math.cos(an), -.42 * math.sin(an), z); s.ball(p, .055, a, 8, dna); s.ball(q, .055, b, 8, dna); s.cyl(p, q, .014, rung, seg=6, parent=dna)
    s.on(lambda t, u: (setattr(dna.rotation_euler, "z", t * .7), setattr(dna.location, "z", 1.85 + .06 * math.sin(t * .8)))); area(s, (-5, -5, 6), (0, 0, 1), 420, (.75, .90, 1), 3); area(s, (6, -2, 3), (1, 0, 1), 200, (1, .62, .36), 2); area(s, (0, 3.4, 6), (0, 3.8, 2), 160, (.3, .7, 1), 3)
    s.pick([([(-4.2, -4.2, 2.2), (-.8, -4.0, 1.9)], [(0, .2, 1.1), (.8, .2, 1.3)], 27), ([(4.6, -3.4, 2.4), (3.3, -3.2, 2.1)], [(1.4, .2, 1.4), (1.6, .2, 1.6)], 27), ([(-1.8, -2.7, 1.2), (-1.0, -2.5, 1.5)], [(-.2, 0, 1.0), (-.1, 0, 1.3)], 25)])


def jungle_temple(s):
    """A stepped temple rises out of the forest, birds and morning mist around it."""
    s.sky(s.p.get("sky", "dawn"), fog=.010); stone = s.mat("stone", (.42, .38, .28), rough=.9, vary=.35, scale=.8, bump=.5, brick=True); s.grid(300, 300, 100, 100, s.mat("floor", (.07, .13, .035), vary=.4, scale=.6, bump=.6), lambda x, y: .6 * math.sin(x * .2) * math.cos(y * .17) if math.hypot(x, y) > 18 else 0)
    if s.p.get("style") == "khmer":      # Angkor: terraces with five towers like lotus buds, a gallery and a causeway
        def bud(x, y, z, r, h):
            s.lathe([(r * 1.05, 0), (r * 1.05, h * .30), *[(r * q * k, h * (.30 + .60 * i / 8 + d)) for i, q in enumerate((1.14, 1.12, 1.05, .95, .82, .66, .47, .28)) for k, d in ((1.0, 0), (1.0, .045), (.88, .05))], (.02, h)], stone, (x, y, z), 16, smooth=False); [s.box((x + r * 1.05 * math.cos(q), y + r * 1.05 * math.sin(q), z + h * .15), (r * .8, r * .8, h * .30), stone, rot=q) for q in (0, math.pi / 2, math.pi, -math.pi / 2)]; s.box((x, y - r * 1.47, z + h * .12), (r * .42, .1, h * .2), dark)
        dark = s.mat("door", (.012, .01, .008))
        for k, (w, z, h) in enumerate(((34, 0, 2.2), (25, 2.2, 2.6), (17, 4.8, 3.4))): s.box((0, 0, z + h / 2), (w, w * .8, h), stone); s.box((0, 0, z + h), (w + .5, w * .8 + .5, .3), stone); s.box((0, -w * .4 - .7, z + h * .45), (3.0, 2.2, h * .9), stone)
        for side in (-1, 1):
            s.box((side * 9.5, -10.6, 4.2), (13, 1.6, .35), stone); s.box((side * 9.5, -10.6, 4.7), (13, 1.0, .7), stone); [s.box((side * (3.4 + k * 1.25), -11.2, 3.2), (.32, .32, 1.9), stone) for k in range(11)]; s.box((side * 9.5, -9.9, 3.2), (13, .2, 1.9), dark)
        for x, y in ((-7, -5.2), (7, -5.2), (-7, 5.2), (7, 5.2)): bud(x, y, 8.2, 1.9, 8.5)
        bud(0, 0, 8.2, 2.9, 14.5); s.box((0, -28, .25), (4.2, 30, .5), stone); [s.box((d * 2.2, -28, .7), (.3, 30, .4), stone) for d in (-1, 1)]
    else:
        for k in range(9): w = 19 - k * 1.85; s.box((0, 0, 1.0 + k * 1.75), (w, w, 1.8), stone); s.box((0, 0, 1.85 + k * 1.75), (w + .3, w + .3, .14), stone)
        for k in range(46): s.box((0, -9.7 + k * .172 - .2, .18 + k * .36), (3.2, .7, .38), stone)
        for d in (-1, 1): s.box((0, 0, 0), (.001,) * 3, stone); q = s.box((d * 1.9, -5.9, 8.5), (.5, .7, 18.3), stone); q.rotation_euler.x = -math.atan(.172 / .36)
        s.box((0, 0, 18.1), (4.4, 3.6, 2.8), stone); s.box((0, -1.82, 17.9), (1.0, .1, 2.0), s.mat("door", (.012, .01, .008))); s.box((0, 0, 19.8), (5.0, 4.1, .6), stone); s.box((0, .4, 21.2), (3.6, .7, 2.4), stone)
    trunk = s.mat("trunk", (.13, .085, .05), vary=.3, bump=.4); leaves = [s.mat(f"leaf{i}", c, vary=.4, scale=1.6, bump=.8) for i, c in enumerate(((.035, .15, .03), (.06, .20, .035), (.10, .20, .03), (.03, .11, .05)))]
    plant, clump = foliage(s)
    for _ in range(150):
        a, r = s.rng.random() * TAU, s.rng.uniform(23 if s.p.get("style") == "khmer" else 16, 80); x, y = r * math.cos(a), r * math.sin(a)
        if y < -13 and abs(x) < 7: continue
        h = s.rng.uniform(5, 11) * (.7 if y < 0 else 1); s.cyl((x, y, -1), (x, y, h), .22, trunk, .12, 7); [clump(x + s.rng.uniform(-1.6, 1.6), y + s.rng.uniform(-1.6, 1.6), h + s.rng.uniform(-.9, 1.4), s.rng.uniform(1.3, 2.4), 90) for _ in range(4)]
    for x, y in ((-6, -17), (7, -19), (-9, -14), (10, -14)): s.palm((x, y, 0), s.rng.uniform(5, 7))
    [clump(s.rng.uniform(-9, 9), s.rng.uniform(-14, -10), .2, s.rng.uniform(.4, .9), 40, .5) for _ in range(26)]; plant(leaves); [s.person([(-1 + k, -34, 0), (-.6 + k * .6, -11, 0)], COATS[(k * 2 + 1) % 6], .1 * k, .5) for k in range(3)]; s.birds((0, -4, 21), 11, 14); area(s, (30, -40, 14), (0, 0, 8), 14000, (1, .62, .36), 9)
    s.pick([([(-7, -44, 3.2), (-3, -36, 3.8)], [(0, 0, 9), (0, 0, 10)], 28), ([(38, -34, 27), (29, -38, 23)], [(0, 0, 8), (0, 0, 9)], 30), ([(2.4, -20, 1.5), (1.2, -17, 1.7)], [(0, 0, 10), (0, 0, 12.5)], 21)])


def clay_army(s):
    """Row upon row of life-size clay soldiers in a pit, horses in front, dust in the light."""
    s.sky(s.p.get("sky", "gold"), fog=.007); earth, clay = s.mat("pitwall", (.27, .165, .095), rough=.95, vary=.4, scale=.7, bump=.8), [s.mat(f"clay{i}", c, rough=.9, vary=.35, scale=6, bump=.25) for i, c in enumerate(((.27, .195, .14), (.22, .165, .125), (.30, .235, .175)))]
    s.grid(60, 120, 60, 120, s.mat("pitfloor", (.27, .18, .11), rough=.95, vary=.35, scale=.8, bump=.4), lambda x, y: .03 * math.sin(x * 2.3) * math.cos(y * 1.9), loc=(0, 30, 0))
    for k in range(-3, 4): s.box((k * 5.2 + 2.6, 34, .75), (1.3, 76, 1.5), earth)
    for side in (-1, 1): s.box((side * 21, 30, 2.4), (6, 110, 4.8), earth)
    s.box((0, 76, 2.4), (60, 6, 4.8), earth)

    def parts(mat, kind):      # one soldier; the others share his mesh, so two hundred cost no more than one
        made = [s.lathe([(.16, 0), (.17, .10), (.11, .16), (.10, .62)], mat, (x, 0, 0), 10) for x in (-.13, .13)]
        made += [s.lathe([(.29, .50), (.30, .56), (.215, .96), (.235, 1.20), (.21, 1.34), (.12, 1.42), (.075, 1.47), (.065, 1.58)], mat, seg=20), s.lathe([(.125, 1.42), (.135, 1.46), (.10, 1.50)], mat, seg=16), s.lathe([(.225, .95), (.235, .99), (.225, 1.03)], mat, seg=20), s.ball((0, 0, 1.69), .105, mat, 22, squash=1.32), s.ball((0, -.03, 1.62), .075, mat, 16, squash=1.0), s.ball((0, .018, 1.735), .108, mat, 18, squash=1.05), s.cyl((0, -.098, 1.735), (0, -.122, 1.668), .010, mat, .020, 8), *[s.ball((d * .108, .01, 1.685), .024, mat, 8, squash=1.5) for d in (-1, 1)], *[s.ball((d * .042, -.092, 1.712), .017, mat, 10, squash=.55) for d in (-1, 1)], s.ball((.045 if kind else -.03, .045, 1.845), .042, mat, 12, squash=1.2), s.path([(-.030, -.094, 1.634), (0, -.106, 1.638), (.030, -.094, 1.634)], .007, mat), s.path([(-.026, -.096, 1.620), (0, -.105, 1.614), (.026, -.096, 1.620)], .008, mat), *[s.path([(d * .070, -.082, 1.738), (d * .045, -.101, 1.748), (d * .018, -.104, 1.738)], .006, mat) for d in (-1, 1)], *([s.path([(-.05, -.09, 1.640), (0, -.112, 1.650), (.05, -.09, 1.640)], .007, mat)] if kind >= 0 else [])]
        for d in (-1, 1): made += [s.ball((d * .215, 0, 1.30), .088, mat, 14), s.cyl((d * .22, 0, 1.30), (d * .285, .01, 1.04), .070, mat, .056, 12), s.ball((d * .285, .01, 1.04), .057, mat, 12), s.cyl((d * .285, .01, 1.04), (d * .25, -.22 if kind == d else -.03, .80 if kind != d else 1.02), .057, mat, .046, 12), s.ball((d * .25, -.24 if kind == d else -.03, .77 if kind != d else 1.03), .042, mat, 10)]
        wide = lambda z: .222 if z > .97 else .222 + (.97 - z) * .19
        return made + [s.box((wide(z) * math.sin(a), -wide(z) * math.cos(a), z), (.082, .022, .082), mat, rot=a) for z in (.74, .835, .93, 1.07, 1.16) for a in (-.95, -.57, -.19, .19, .57, .95)]      # plates of the armour

    def whole(made, mat):
        """All parts of a figure as one mesh, so that a full pit stays quick to build."""
        V, F = [], []; graph = bpy.context.evaluated_depsgraph_get(); graph.update()
        for o in made: k = len(V); m = o.evaluated_get(graph).to_mesh(); V += [tuple(o.matrix_world @ q.co) for q in m.vertices]; F += [tuple(k + i for i in f.vertices) for f in m.polygons]
        for o in made: bpy.data.objects.remove(o)
        one = s.mesh("figure", V, F, mat, smooth=True); return one

    def copy(one, x, y, size, turn): q = s.link(one.copy()); q.location = (x, y, 0); q.rotation_euler.z = turn; q.scale = (size, size, size * s.rng.uniform(.96, 1.05))
    figures = [whole(parts(clay[i], (0, 1, -1)[i]), clay[i]) for i in range(3)]
    for lane in range(-3, 4):
        for row in range(30):
            for col in range(3):
                if lane in (-1, 1) and row < 3: continue      # the horses stand here
                if s.rng.random() < .05: continue
                copy(figures[s.rng.randrange(3)], lane * 5.2 + (col - 1) * 1.05 + s.rng.uniform(-.05, .05), row * 1.5 + s.rng.uniform(-.06, .06), s.rng.uniform(.96, 1.08), s.rng.uniform(-.10, .10))
    for lane in (-1, 1):
        for col in (-1.35, -.45, .45, 1.35):
            x, y, m = lane * 5.2 + col, 1.0, clay[0]; s.path([(x, y + .95, 1.12), (x, y + .5, 1.10), (x, y - .1, 1.08), (x, y - .6, 1.14)], .27, m); s.path([(x, y - .62, 1.18), (x, y - .92, 1.52), (x, y - 1.05, 1.76)], .13, m); s.path([(x, y - 1.04, 1.78), (x, y - 1.24, 1.68), (x, y - 1.44, 1.56)], .085, m); [s.box((x + d * .05, y - 1.0, 1.92), (.03, .04, .11), m) for d in (-1, 1)]; [s.cyl((x + d * .15, y + q, 0), (x + d * .15, y + q, .95), .055, m, .09, 8) for d in (-1, 1) for q in (-.55, .85)]; s.path([(x, y + 1.18, 1.25), (x, y + 1.32, .95), (x, y + 1.30, .60)], .05, m)
    for one in figures: one.location.z -= 40      # the patterns themselves are out of sight
    for i, (x, y) in enumerate(((-17.2, 8), (17.4, 20))): s.person([(x, y, 4.8), (x, y + 6, 4.8)], ((.20, .34, .52), (.72, .66, .50))[i], .2 * i, .35)
    falling(s, 90, (-9, 9, 3, 28, 0, 6), s.glow("dust", (1, .80, .52), .7), .06, .22, .012); area(s, (-16, -14, 12), (0, 8, 1), 2600, (1, .74, .44), 5); area(s, (14, -8, 7), (0, 4, 1), 700, (.55, .70, 1), 5)
    s.pick([([(-1.6, -7.5, 2.0), (1.0, -6.0, 2.1)], [(0, 8, 1.2), (.4, 10, 1.2)], 27), ([(-15, -9, 9.5), (-10, -11, 8.5)], [(0, 14, .5), (1, 16, .5)], 27), ([(.7, -1.7, 1.55), (-.1, -1.45, 1.66)], [(0, .6, 1.62), (.05, .8, 1.64)], 30)])


def gears(s):
    """Bronze wheels with fine teeth turn one another behind a dial, in lamp light."""
    _studio(s, (.010, .012, .020)); bronze = [s.mat(f"bronze{i}", c, rough=.32, metal=.9, vary=.35, scale=5, bump=.12) for i, c in enumerate(((.62, .36, .12), (.50, .30, .13), (.70, .46, .20)))]; green, dark = s.mat("patina", (.10, .30, .24), rough=.8, metal=.3, vary=.5, scale=4, bump=.4), s.mat("axle", (.16, .10, .05), rough=.4, metal=.8)
    pitch = .105      # one tooth and its gap, the same on every wheel, or they could not turn one another

    def wheel(x, y, z, teeth, turn, mat, spokes=5, thick=.16):
        """A wheel facing the viewer (-y); `turn` is its speed and direction."""
        r = teeth * pitch / TAU; root = s.empty((x, y, z)); V, F = [], []; n = teeth * 4; inner = r * (.80 if teeth > 30 else .45)
        for d in (-thick / 2, thick / 2):
            for i in range(n): a = TAU * (i + .5) / n; q = r + (.042 if i % 4 in (0, 1) else -.042); V.append((q * math.cos(a), d, q * math.sin(a)))
            for i in range(n): a = TAU * (i + .5) / n; V.append((inner * math.cos(a), d, inner * math.sin(a)))
        for i in range(n): j = (i + 1) % n; F += [(i, j, n + j, n + i), (2 * n + j, 2 * n + i, 3 * n + i, 3 * n + j), (j, i, 2 * n + i, 2 * n + j), (n + i, n + j, 3 * n + j, 3 * n + i)]
        s.mesh("teeth", V, F, mat, smooth=False).parent = root
        for k in range(spokes): a = TAU * k / spokes; q = s.box((inner * .52 * math.cos(a), 0, inner * .52 * math.sin(a)), (inner * 1.06, thick * .7, .10 + .03 * r), mat, parent=root); q.rotation_euler.y = -a
        s.cyl((0, -thick * .9, 0), (0, thick * .9, 0), .10 + .05 * r, mat, parent=root); s.cyl((0, -thick * 1.4, 0), (0, thick * 2.2, 0), .055, dark, parent=root)
        s.on(lambda t, u: setattr(root.rotation_euler, "y", turn * t)); return r

    drive = .22; big = 127; r0 = big * pitch / TAU; wheel(0, 0, 0, big, drive, bronze[0], 4, .20)
    for teeth, a, y, mat in ((38, .55, 0, 1), (32, 2.2, 0, 2), (53, 3.9, 0, 1), (24, 5.35, 0, 2)):      # these touch the big wheel, so their speed follows from the number of teeth
        r = teeth * pitch / TAU; d = r0 + r; x, z = d * math.cos(a), d * math.sin(a); wheel(x, y, z, teeth, -drive * big / teeth, bronze[mat])
        for more, b in (((60, a + .7),) if teeth == 38 else ((45, a - .6),) if teeth == 53 else ()):
            q = more * pitch / TAU; wheel(x, y - .28, z, 20, -drive * big / teeth, bronze[2], 0); e = q + 20 * pitch / TAU; wheel(x + e * math.cos(b), y - .28, z + e * math.sin(b), more, drive * big / teeth * 20 / more, bronze[0], 5)
    wheel(0, -.42, 0, 48, -drive * 1.7, bronze[2], 5, .12); wheel(1.55, .55, -.4, 64, drive * .8, green, 5); wheel(-1.7, .6, .6, 72, -drive * .7, green, 5)
    s.box((0, 1.25, 0), (15, .12, 11), s.mat("plate", (.075, .15, .125), rough=.75, metal=.4, vary=.6, scale=1.4, bump=.5))
    for k in range(4): s.path([((3.9 + .22 * k) * math.cos(TAU * i / 72), 1.14, (3.9 + .22 * k) * math.sin(TAU * i / 72)) for i in range(73)], .018, bronze[1])
    for k in range(76): a = TAU * k / 76; s.box((4.23 * math.cos(a), 1.13, 4.23 * math.sin(a)), (.60, .03, .022), bronze[1]).rotation_euler.y = -a
    lamp(s, (-4.5, -4.2, 3.2), 900, (1, .66, .34), .5, flicker=.10); area(s, (5, -5, 5), (0, 0, 0), 800, (1, .84, .62), 2.5); area(s, (4, -3, -5), (0, 0, 0), 160, (.25, .55, 1), 3); area(s, (-6, -1.5, -3), (0, 0, 0), 130, (.15, .8, .7), 2)
    falling(s, 60, (-4, 4, -4, 0, -3, 3), s.glow("mote", (1, .80, .5), 1.0), .05, .08, .008)
    s.pick([([(-3.4, -7.4, 1.2), (-1.6, -6.8, .8)], [(0, 0, .1), (.2, 0, 0)], 32), ([(3.9, -2.3, 2.6), (3.0, -2.0, 1.4)], [(1.4, 0, .7), (1.2, 0, .3)], 30), ([(-3.0, -3.0, -1.9), (-1.9, -3.4, -1.0)], [(-.7, 0, -.6), (-.2, 0, -.2)], 28)])


DYED = ((.85, .72, .42), (.80, .12, .06), (.03, .34, .52), (.92, .50, .05), (.10, .42, .20), (.62, .08, .32))


def old_well(s):
    """A brick well in a lane of an ancient city: a pot goes down on its rope and comes up full, people carry water home."""
    s.sky(s.p.get("sky", "gold"), fog=.004); b1, b2 = s.mat("wbrick", (.52, .27, .15), vary=.22, brick=True, scale=1.5), s.mat("wbrick2", (.68, .46, .27), vary=.2, brick=True, scale=1.5); ground = s.mat("lane", (.47, .33, .21), vary=.25, scale=1.0, bump=.4); wood = s.mat("wellwood", (.24, .13, .06), vary=.3, bump=.3); wet = s.mat("wetbrick", (.24, .13, .08), rough=.25, vary=.3, brick=True, scale=1.5)
    ring = [(math.cos(TAU * i / 48), math.sin(TAU * i / 48)) for i in range(48)]; V = [(1.0 * x, 1.0 * y, 0) for x, y in ring] + [(60 * x, 60 * y, 0) for x, y in ring]; s.mesh("ground", V, [(i, (i + 1) % 48, 48 + (i + 1) % 48, 48 + i) for i in range(48)], ground)      # an open shaft in the ground
    s.lathe([(.98, -9), (.98, .82), (1.34, .82), (1.34, 0)], b1, seg=40, smooth=False); s.lathe([(2.3, .0), (2.3, .10), (1.3, .10)], wet, seg=40, smooth=False); s.lathe([(1.40, .80), (1.40, .92), (.95, .92), (.95, .80)], b2, seg=40, smooth=False)
    pool = s.grid(1.96, 1.96, 30, 30, s.mat("wellwater", (.02, .12, .15), rough=.04, bump=.05), loc=(0, 0, -3.2)); s.wave(pool, lambda x, y, t, u: .02 * np.sin(9 * np.hypot(x, y) - t * 6))
    for x in (-1.15, 1.15): s.cyl((x, 0, 0), (x, 0, 2.7), .075, wood, .06)
    s.cyl((-1.35, 0, 2.6), (1.35, 0, 2.6), .07, wood); roll = s.cyl((-.28, 0, 2.6), (.28, 0, 2.6), .15, wood); pot = s.empty((0, 0, 0)); s.pot((0, 0, -.1), .30, pot); drip = [s.ball((0, 0, 0), .022, s.mat("drop", (.55, .75, .82), rough=.05, emit=.15), 6) for _ in range(9)]; rope = s.cyl((0, 0, 0), (0, 0, 1), .017, s.mat("wellrope", (.55, .42, .24)))
    base_scale = rope.scale.copy(); base = rope.location.copy()
    def haul(t, u):
        k = .5 - .5 * math.cos(t * .95 + .6); z = -2.9 + 4.4 * k; pot.location = (0, .02 * math.sin(t * 3), z); pot.rotation_euler.z = t * .5; rope.scale = (base_scale.x, base_scale.y, base_scale.z * (2.55 - z - .2)); rope.location = (0, 0, z + .2 + (2.55 - z - .2) * .5 if abs(base.z - .5) < .01 else z + .2); roll.rotation_euler.x = -z * 2.4
        for i, d in enumerate(drip): f = (t * 1.6 + i / 9) % 1; d.location = (.10 * math.sin(i * 2.4), .10 * math.cos(i * 2.4), z - .1 - 1.6 * f * f)
    s.on(haul); s.person([(.0, 1.72, 0), (.02, 1.70, 0)], DYED[1], .2, still=True); s.person([(-1.75, -.55, 0), (-1.73, -.5, 0)], DYED[2], .5, still=True)
    for x, y, w, d, h, m in ((-7.4, -3, 5.4, 7, 3.6, b1), (-7.8, 6, 6, 8, 5.0, b2), (7.6, -2, 5.4, 8, 3.4, b2), (7.8, 8, 6, 8.4, 4.8, b1), (-4.6, 17, 6, 7, 4.0, b1), (5.2, 19, 7, 7, 3.6, b2), (-13, 24, 9, 10, 6, b2), (13, 26, 9, 9, 5.4, b1), (0, 34, 10, 8, 6.4, b1)): s.house(x, y, w, d, h, m)
    s.palm((-3.7, 9.5, 0), 6.4); s.palm((3.9, 12.5, 0), 5.4); [s.pot((x, y, .25), z) for x, y, z in ((1.9, -1.1, .42), (2.35, -.75, .34), (-1.9, 1.2, .40), (2.1, .9, .32), (1.6, -1.6, .30))]
    s.person([(3.2, -6, 0), (2.7, 14, 0)], DYED[3], .05, 1.0, carry=True); s.person([(-2.9, 15, 0), (-3.1, -6, 0)], DYED[5], .30, .95, carry=True); s.person([(2.4, 16, 0), (3.6, -5, 0)], DYED[4], .55, .9, .97, carry=True); s.person([(-3.6, 4, 0), (-2.6, 20, 0)], DYED[0], .2, .9); s.birds((0, 24, 15), 7, 10)
    s.pick([([(-3.6, -6.6, 2.1), (-1.9, -5.8, 1.9)], [(0, 0, 1.1), (.1, 1, 1.2)], 26), ([(1.9, -2.3, 4.2), (1.0, -2.2, 4.4)], [(0, 0, -.2), (0, .1, -.6)], 26), ([(4.3, -4.6, 1.0), (3.2, -5.0, 1.3)], [(-.4, 1.5, 1.4), (-.2, 2.5, 1.5)], 24)])


def river_city(s):
    """A brick city on its mound beside a broad river; boats with patched sails pass, fields and palms along the bank."""
    s.sky(s.p.get("sky", "dawn"), fog=.0032); bank = s.mat("bank", (.44, .33, .20), vary=.3, scale=.25, bump=.4); green = s.mat("field", (.16, .30, .06), vary=.4, scale=.7, bump=.4); b1, b2 = s.mat("rbrick", (.54, .29, .16), vary=.2, brick=True, scale=1.4), s.mat("rbrick2", (.70, .49, .29), vary=.2, brick=True, scale=1.4)
    s.water(420, 74, (0, -9, 0), color=(.03, .15, .19), amp=.055, n=150, wl=1.7); mound = lambda x, y: 7.0 * smooth((22 - abs(x + 14)) / 9) * smooth((26 - abs(y - 66)) / 9); s.grid(460, 260, 170, 110, bank, lambda x, y: min(1.6, (y - 26 + 2.2 * math.sin(x * .07)) * .16) + mound(x, y) + .10 * math.sin(x * .4) * math.cos(y * .3), loc=(0, 146, 0)); s.grid(460, 60, 60, 10, bank, lambda x, y: min(1.3, (-42 - y + 1.5 * math.sin(x * .1)) * .16), loc=(0, -72, 0))
    for k in range(9): s.box((30 + (k % 3) * 13, 42 + (k // 3) * 10, 1.62), (11.5, 8.4, .16), green)
    for gx in range(-9, 6):
        for gy in range(5):
            x, y = -14 + gx * 6.4 + (3 if gy % 2 else 0) + s.rng.uniform(-.4, .4), 40 + gy * 8.6; base = 1.5 + mound(x, y)
            if gx > 2 and y < 74: continue
            s.house(x, y, s.rng.uniform(4.6, 5.8), s.rng.uniform(5.2, 6.6), s.rng.uniform(2.8, 5.4), b1 if (gx + gy) % 2 else b2, base=base - .3, detail=gy < 3)
    s.box((-14, 66, 11), (13, 13, 5.6), b1); s.box((-14, 66, 14), (14, 14, .5), b2); s.box((-14, 62, 15.6), (8, 5, 3.2), b2)
    for k in range(16): x = -58 + k * 7.6 + s.rng.uniform(-2, 2); s.palm((x, 34.5 + s.rng.uniform(-.8, 1.5), 1.2), s.rng.uniform(5, 8))
    hull, sail = s.mat("reed", (.42, .27, .11), vary=.35, bump=.5), [s.mat(f"rsail{i}", c, rough=.95, vary=.2, scale=1.2) for i, c in enumerate(((.84, .74, .54), (.72, .20, .08), (.16, .40, .48)))]
    for i, (x, y, v, k) in enumerate(((-9, 3, .8, 1.0), (10, 13, -.65, 1.0), (30, 21, -.5, .9), (-34, 18, .6, .9))):
        root = s.empty((x, y, 0)); d = 1 if v > 0 else -1; P, F = [], []
        for a in range(15):
            q = a / 14 * 2 - 1; w = 1.05 * (1 - q * q) ** .6 + .03; z = .55 + 1.25 * abs(q) ** 3; P += [(q * 4.6, -w, z), (q * 4.6, -w * .7, z - .75), (q * 4.6, 0, z - 1.0), (q * 4.6, w * .7, z - .75), (q * 4.6, w, z)]
            if a: F += [((a - 1) * 5 + j, (a - 1) * 5 + j + 1, a * 5 + j + 1, a * 5 + j) for j in range(4)]
        s.mesh("boat", P, F, hull, smooth=True).parent = root; s.mesh("boatdeck", [(p[0], p[1] * .94, p[2] - .15) for j, p in enumerate(P) if j % 5 in (0, 4)], [(2 * a, 2 * a + 1, 2 * a + 3, 2 * a + 2) for a in range(14)], hull).parent = root; s.cyl((0, 0, .1), (0, 0, 5.8), .08, hull, .05, parent=root); s.cyl((-.1, -1.9, 5.4), (-.1, 1.9, 5.4), .05, hull, parent=root)
        s.mesh("cloth", [(.75 * math.sin(math.pi * j / 6) * d + .08, (a / 8 - .5) * 3.6, 1.7 + j / 6 * 3.7) for j in range(7) for a in range(9)], [(j * 9 + a, j * 9 + a + 1, (j + 1) * 9 + a + 1, (j + 1) * 9 + a) for j in range(6) for a in range(8)], sail[i % 3], smooth=True).parent = root
        [s.pot((q, .1, .55), .42, root) for q in (1.4, 2.0, -1.9)]; root.scale = (k,) * 3; ph = s.rng.random() * 6; root.rotation_euler.z = s.rng.uniform(-.12, .12)
        s.on(lambda t, u, o=root, x=x, v=v, ph=ph: (setattr(o, "location", (x + v * t, o.location.y, .10 + .05 * math.sin(t * 1.4 + ph))), setattr(o.rotation_euler, "x", .035 * math.sin(t * 1.1 + ph))))
    for i in range(6): x = -26 + i * 8; s.person([(x, 32.4, 1.0), (x + 9, 32.6, 1.0)], DYED[i], .1 * i, .8, carry=i % 2 == 0)
    s.birds((4, 30, 15), 11, 13); s.pick([([(-22, -17, 3.4), (-14, -16, 4.2)], [(-6, 40, 5.2), (-8, 44, 6)], 30), ([(34, -12, 21), (22, -14, 18)], [(-8, 50, 3), (-10, 52, 4)], 30), ([(3, -8, 1.7), (-3, -8, 1.9)], [(-7, 9, 3.0), (-9, 20, 3.4)], 26)])


def signs(s):
    """Small carved stone seals with writing nobody can read, a lamp passes over them."""
    _studio(s, (.012, .010, .010)); stone, cut = [s.mat(f"seal{i}", c, rough=.5, vary=.22, scale=2.5, bump=.12) for i, c in enumerate(((.60, .50, .36), (.46, .33, .22), (.66, .58, .46)))], s.mat("cut", (.16, .10, .06), rough=.9, vary=.3); relief = s.mat("relief", (.33, .22, .13), rough=.55, vary=.35, scale=3, bump=.2); table = s.mat("cloth", (.20, .055, .035), rough=.95, vary=.35, scale=3, bump=.5); s.grid(30, 30, 60, 60, table, lambda x, y: .05 * math.sin(x * 1.3) * math.cos(y * 1.7), loc=(0, 0, -.32))
    strokes = [      # simplified drawings after the kinds of signs on real seals: strokes, a jar, a fish, a comb, a wheel, an arrow, a man with a pole
        [[(-.10, .3), (-.10, -.3)], [(.10, .3), (.10, -.3)]], [[(-.22, .30), (-.15, .10), (-.20, -.20), (0, -.32), (.20, -.20), (.15, .10), (.22, .30)], [(-.24, .30), (-.10, .30)], [(.10, .30), (.24, .30)]],
        [[(0, .34), (-.19, .05), (0, -.18), (.19, .05), (0, .34)], [(0, -.18), (-.15, -.34)], [(0, -.18), (.15, -.34)]], [[(-.22, .28), (.22, .28)], *[[(q, .28), (q, -.30)] for q in (-.22, -.07, .08, .22)]],
        [[(.27 * math.cos(TAU * i / 16), .27 * math.sin(TAU * i / 16)) for i in range(17)], [(-.27, 0), (.27, 0)], [(0, -.27), (0, .27)]], [[(0, -.34), (0, .34)], [(-.17, .12), (0, .34), (.17, .12)]], [[(0, .10), (-.12, -.34)], [(0, .10), (.12, -.34)], [(0, .10), (0, .32)], [(-.24, .18), (.24, .18)], [(.24, .34), (.24, -.30)]]]
    corners = [(-1.16, .06), (-1.08, .26), (-.86, .36), (-.72, .52), (-.56, .74), (-.42, .56), (-.26, .42), (.30, .36), (.78, .40), (1.0, .26), (1.05, -.04), (.98, -.34), (1.0, -.70), (.86, -.72), (.80, -.36), (.70, -.20), (.60, -.34), (.58, -.72), (.45, -.72), (.42, -.18), (.0, -.24), (-.26, -.20), (-.30, -.40), (-.28, -.72), (-.42, -.72), (-.46, -.36), (-.54, -.26), (-.60, -.42), (-.58, -.72), (-.72, -.72), (-.74, -.30), (-.80, -.02), (-.94, -.06), (-1.10, -.02)]; bull, n = [], len(corners)
    for i in range(n):      # a soft outline through the corners
        a, b, c, d = (Vector(corners[(i + k) % n]) for k in (-1, 0, 1, 2)); bull += [tuple(.5 * (2 * b + (c - a) * q + (2 * a - 5 * b + 4 * c - d) * q * q + (3 * b - a - 3 * c + d) * q ** 3)) for q in (0, .25, .5, .75)]
    def seal(x, y, size, turn, mat, order, animal):
        root = s.empty((x, y, 0)); root.rotation_euler.z = turn; root.scale = (size,) * 3; b = s.box((0, 0, 0), (3.0, 3.0, .5), mat, parent=root); m = b.modifiers.new("soft", "BEVEL"); m.width, m.segments = .10, 3
        line = lambda pts, w: setattr(s.path([(px, py, .262) for px, py in pts], w, cut), "parent", root)
        for k, i in enumerate(order): [line([(-1.12 + k * .56 + px * .82, (.98 if animal else .45) + py * .86) for px, py in part], .030) for part in strokes[i]]
        if animal:
            flat = s.mesh("bull", [(px, py - .30, .24) for px, py in bull], [tuple(range(len(bull)))], relief); flat.parent = root; thick = flat.modifiers.new("thick", "SOLIDIFY"); thick.thickness, thick.offset = .09, 1 if flat.data.polygons[0].normal.z > 0 else -1; edge = flat.modifiers.new("edge", "BEVEL"); edge.width, edge.segments, edge.limit_method = .035, 3, "ANGLE"; line([(-.92, .10), (-1.05, .30), (-.86, .52)], .035); line([(-.98, .10), (-1.22, .24), (-1.16, .50)], .035); line([(1.02, -.05), (1.16, -.30), (1.12, -.72)], .025); line([(-1.25, -1.12), (1.2, -1.12)], .02)
        else: [line([(-1.12 + k * .56 + px * .82, -.55 + py * .86) for px, py in part], .030) for k, i in enumerate(order[::-1]) for part in strokes[i]]
        return root
    main = seal(0, 0, 1, .10, stone[0], (2, 1, 4, 0, 5), True); seal(-3.5, 1.6, .85, -.35, stone[1], (6, 3, 0, 1, 2), False); seal(3.4, 1.9, .9, .45, stone[2], (4, 5, 6, 2, 0), True); seal(-2.7, -2.6, .7, .7, stone[2], (1, 0, 3, 5, 4), False); seal(2.9, -2.3, .75, -.5, stone[1], (3, 2, 1, 6, 0), True); seal(.3, 4.1, .8, -.15, stone[1], (0, 4, 2, 3, 1), False)
    s.on(lambda t, u: setattr(main.rotation_euler, "z", .10 + .10 * math.sin(t * .35))); L = lamp(s, (0, 0, 1.7), 95, (1, .66, .34), .10, flicker=.08); s.on(lambda t, u: setattr(L, "location", (-3.0 + 6.0 * smooth(u), -1.6 + .5 * math.sin(t * .8), 1.35))); area(s, (5, 6, 5), (0, 0, 0), 170, (.40, .58, 1), 3); area(s, (-6, -4, 4), (0, 0, 0), 110, (1, .80, .55), 3); falling(s, 50, (-4, 4, -4, 4, .3, 3), s.glow("mote", (1, .80, .5), .9), .05, .08, .008)
    s.pick([([(-2.4, -5.6, 4.4), (-.6, -4.6, 3.8)], [(0, 0, 0), (0, .2, 0)], 32), ([(2.0, -2.6, 1.5), (-.6, -2.7, 1.6)], [(.2, .5, .2), (-.3, .6, .2)], 30), ([(.4, -.9, 6.8), (0, -.5, 5.2)], [(0, .1, 0), (0, .15, 0)], 32)])


def castle(s):
    """A walled castle on its hill, banners, torches and riders' road."""
    s.sky(s.p.get("sky", "dusk"), fog=.0045); s.grid(420, 420, 130, 130, s.mat("land", (.13, .18, .06), vary=.4, scale=.2, bump=.5), lambda x, y: 11 * math.exp(-((x / 24) ** 2 + (y / 22) ** 2) ** 2) + (.10 * max(0, y - 60)) * (1.3 + math.sin(x * .04)) + .4 * math.sin(x * .2 + y * .1) * (math.hypot(x, y) > 26)); stone, roof, fire = s.mat("wall", (.40, .36, .31), rough=.95, vary=.25, brick=True), s.mat("slate", (.10, .13, .20), vary=.25, bump=.3), s.glow("torch", (1, .46, .12), 14); ring = [(-13, -11), (13, -11), (15, 4), (8, 13), (-8, 13), (-15, 4)]
    def tower(x, y, r, h, cone=True):
        s.lathe([(r * 1.12, 0), (r, 1.2), (r, h), (r * 1.18, h + .5), (r * 1.18, h + 1.3)], stone, (x, y, 10), 22); [s.box((x + r * 1.1 * math.cos(TAU * k / 10), y + r * 1.1 * math.sin(TAU * k / 10), 10 + h + 1.65), (.5, .5, .7), stone, rot=TAU * k / 10) for k in range(10)]
        if cone: s.lathe([(r * 1.15, h + 1.3), (.04, h + 1.3 + r * 2.3)], roof, (x, y, 10), 22); f = s.grid(1.7, .8, 10, 4, s.mat("banner", s.p.get("banner", (.62, .05, .05)), rough=.9), loc=(x + .9, y, 10 + h + 2.2 + r * 2.3)); f.rotation_euler.x = math.pi / 2; s.cyl((x, y, 10 + h), (x, y, 10 + h + 2.7 + r * 2.3), .05, roof); s.wave(f, lambda X, Y, t, u: .15 * np.sin(X * 4 - t * 6) * (X + .85) / 1.7)
        for k in range(3): s.box((x, y - r * 1.0, 10 + h * (.3 + .22 * k)), (.28, .3, .8), s.glow("slit", (1, .60, .24), 1.8))
    for i, (x, y) in enumerate(ring):
        tower(x, y, 2.0, 8.5); q = ring[(i + 1) % 6]; a, b = Vector((x, y, 0)), Vector((*q, 0)); d = b - a; c = (a + b) / 2; an = math.atan2(d.y, d.x); s.box((c.x, c.y, 13), (d.length, 1.3, 7.5), stone, rot=an); [s.box((*(a + d * ((k + .5) / 14)).to_tuple()[:2], 17.1), (d.length / 28, 1.3, .8), stone, rot=an) for k in range(14)]
    s.box((0, 4, 17), (9, 8, 15), stone); s.mesh("keep", [(-4.7, -.2, 24.5), (4.7, -.2, 24.5), (4.7, 8.2, 24.5), (-4.7, 8.2, 24.5), (-4.7, 4, 29), (4.7, 4, 29)], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], roof); tower(-4.6, .4, 1.6, 15); tower(4.6, .4, 1.6, 17); [s.box((x, -.06, z), (.7, .1, 1.3), s.glow("hall", (1, .62, .26), 1.8)) for x in (-2.4, 0, 2.4) for z in (15, 19, 22.5)]
    s.box((0, -11.8, 12.6), (5.6, 2.0, 7.2), stone); s.box((0, -12.85, 11.6), (2.6, .1, 3.8), s.mat("gate", (.07, .04, .025), vary=.3)); [(s.ball((x, -13.2, 13.2), .22, fire, 10), lamp(s, (x, -13.9, 13.4), 420, (1, .5, .2), .2, flicker=.25)) for x in (-2.2, 2.2)]; path = s.mat("road", (.36, .28, .18), vary=.2)
    way = [Vector(q) for q in ((0, -13, 0), (2, -19, 0), (0, -25, 0), (-6, -34, 0), (-10, -60, 0))]; pts = [way[i].lerp(way[i + 1], j / 12) for i in range(4) for j in range(12)]; up = lambda x, y: 11 * math.exp(-((x / 24) ** 2 + (y / 22) ** 2) ** 2) + .4 * math.sin(x * .2 + y * .1) * (math.hypot(x, y) > 26) + .22; s.mesh("road", [(q.x + d, q.y, up(q.x + d, q.y)) for q in pts for d in (-1.1, 0, 1.1)], [f for i in range(len(pts) - 1) for f in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))], path, smooth=True); [s.person([(-10 + k, -52, .6), (-6 + k * .5, -33, 1.8), (0, -24.5, 5.0)], COATS[k % 6], .12 * k, .6) for k in range(5)]
    for _ in range(90): a, r = s.rng.random() * TAU, s.rng.uniform(31, 90); x, y = r * math.cos(a), r * math.sin(a); h = s.rng.uniform(4, 8); (abs(x + 6) > 9 or y > 0) and [s.lathe([(h * .27 * (1 - q * .27), h * (.05 + q * .24)), (.05, h * (.45 + q * .24))], s.mat("pine", (.04, .11, .05), vary=.35, bump=.5), (x, y, 0), 8) for q in range(3)]
    s.birds((0, 0, 32), 9, 15); s.pick([([(-26, -52, 9), (-17, -46, 12)], [(0, 0, 15), (0, 0, 17)], 29), ([(44, -34, 34), (34, -40, 30)], [(0, 0, 13), (0, 0, 15)], 30), ([(5, -31, 6.5), (3, -27, 8.5)], [(0, 0, 17), (0, 0, 19)], 22)])


def night_village(s):
    """A small old village at night: one lit window after another goes dark, fog in the lane."""
    s.sky(s.p.get("sky", "night"), fog=.020, stars=True); s.grid(200, 200, 90, 90, s.mat("ground", (.13, .12, .09), vary=.35, scale=.8, bump=.6), lambda x, y: .15 * math.sin(x * .7) * math.cos(y * .5) + (0 if y < 45 else .3 * (y - 45))); wall, beam, roof, dark = s.mat("daub", (.50, .42, .31), vary=.2, bump=.3), s.mat("beam", (.08, .045, .03)), s.mat("thatch", (.20, .14, .08), vary=.35, scale=3, bump=.8), s.mat("nolight", (.03, .035, .05), rough=.1); homes = [(-6, -2, .1), (6.4, 1, -.15), (-7, 9, .05), (6.6, 11, -.05), (-6.2, 20, .1), (7, 22, 0), (-14, 14, .3), (15, 14, -.3), (0, 34, 0)]
    for i, (x, y, a) in enumerate(homes):
        h = s.empty((x, y, 0)); h.rotation_euler.z = a; w, d, z = s.rng.uniform(5, 6.2), s.rng.uniform(5.5, 7), s.rng.uniform(2.7, 3.4); s.box((0, 0, z / 2), (w, d, z), wall, parent=h); s.mesh("roof", [(-w / 2 - .5, -d / 2 - .5, z - .2), (w / 2 + .5, -d / 2 - .5, z - .2), (w / 2 + .5, d / 2 + .5, z - .2), (-w / 2 - .5, d / 2 + .5, z - .2), (0, -d / 2 - .5, z + 3.0), (0, d / 2 + .5, z + 3.0)], [(0, 4, 5, 3), (1, 2, 5, 4)], roof).parent = h; s.mesh("gable", [(-w / 2, -d / 2, z), (w / 2, -d / 2, z), (0, -d / 2, z + 2.8), (-w / 2, d / 2, z), (w / 2, d / 2, z), (0, d / 2, z + 2.8)], [(0, 1, 2), (4, 3, 5)], wall).parent = h; s.box((w * .28, d * .2, z + 2.6), (.7, .7, 2.0), s.mat("chimney", (.24, .20, .18), brick=True), parent=h); [s.box((q * w / 2 * .96, -d / 2 - .02, z / 2), (.2, .1, z), beam, parent=h) for q in (-1, 0, 1)]; s.box((0, -d / 2 - .02, z), (w, .12, .2), beam, parent=h); side = 1 if x < 0 else -1; off = .12 + .09 * i
        for c, e in (((side * (w / 2 + .02), -d * .2, 1.5), (.06, .9, .9)), ((side * (w / 2 + .02), d * .22, 1.5), (.06, .9, .9)), ((-w * .25, -d / 2 - .04, 1.5), (.8, .06, .8))): s.box(c, e, dark, parent=h); g = s.box(tuple(v * 1.006 for v in c[:2]) + (1.5,), tuple(v * .8 if v > .1 else v for v in e), s.glow("home", (1, .56, .20), 3.2), parent=h); s.on(lambda t, u, g=g, off=off: setattr(g, "scale", (1, 1, 1) if u < off or not s.p.get("dark", True) else (.001,) * 3))
        s.box((side * (w / 2 + .03), .1, 1.0), (.08, .95, 2.0), beam, parent=h); s.smoke((x + w * .28, y + d * .2, z + 3.6), 6, .32, .8, (.24, .25, .29))
    for x, y in ((-2.6, -5), (2.8, 6), (-2.7, 16)): s.cyl((x, y, 0), (x, y, 2.6), .06, beam); s.ball((x, y, 2.7), .15, s.glow("lantern", (1, .60, .22), 9), 10); lamp(s, (x + (.4 if x < 0 else -.4), y - .3, 2.6), 170, flicker=.2)
    p = s.person([(.3, -7, .05), (-.3, 30, .05)], COATS[0], .12, .55); s.ball((.1, -.45, .85), .09, s.glow("hand", (1, .62, .24), 14), 8, p); lamp(s, (.4, -.5, .9), 120, parent=p, flicker=.2); area(s, (26, -20, 30), (0, 8, 0), 5200, (.45, .62, 1), 6)
    for _ in range(26): a, r = s.rng.random() * TAU, s.rng.uniform(26, 60); x, y = r * math.cos(a), 12 + r * abs(math.sin(a)); s.cyl((x, y, 0), (x, y, 5), .18, beam, .08); [s.cyl((x, y, 2.5 + k * .5), (x + s.rng.uniform(-1.7, 1.7), y + s.rng.uniform(-1, 1), 4.6 + k * .5), .06, beam, .02, 6) for k in range(5)]
    s.pick([([(-1.0, -14, 1.7), (.2, -10.5, 1.8)], [(.2, 6, 2.0), (0, 12, 2.2)], 25), ([(12, -13, 9), (7, -13, 7)], [(-1, 8, 1), (-1, 10, 1.2)], 27), ([(1.2, -3, 1.0), (.4, 1, 1.2)], [(-2, 12, 2.4), (-1, 18, 2.4)], 22)])


def hourglass(s):
    """Time runs out: sand falls through the glass on an old desk."""
    _studio(s, (.004, .004, .008)); s.box((0, 0, -.1), (14, 9, .2), s.mat("desk", (.12, .06, .035), rough=.25, vary=.3, scale=1, bump=.1)); s.box((0, 5, 3), (24, .2, 10), s.mat("wall", (.05, .035, .05))); wood, brass, sand = s.mat("frame", (.24, .10, .045), rough=.3, vary=.2), s.mat("brass", (.82, .52, .16), rough=.22, metal=.95), s.mat("sand", (.90, .58, .22), rough=.95, emit=.12); glass = s.mat("bulb", (.80, .90, .95), rough=.03); glass = glass.copy(); n, l = glass.node_tree.nodes, glass.node_tree.links; tr, mx, fr = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeLayerWeight"); fr.inputs[0].default_value = .30; l.new(fr.outputs["Facing"], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(n["Principled BSDF"].outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs[0])
    prof = [(.02, .30), (.55, .34), (.86, .75), (.84, 1.15), (.45, 1.62), (.09, 1.90), (.09, 1.98), (.45, 2.26), (.84, 2.73), (.86, 3.13), (.55, 3.54), (.02, 3.58)]; s.lathe(prof, glass, seg=40); [s.lathe([(1.15, z), (1.2, z + .08), (1.05, z + .22), (.7, z + .24)], wood, seg=40) for z in (0, 3.62)]; [s.lathe([(.07, .2), (.05, .8), (.09, 1.9), (.05, 3.0), (.07, 3.64)], brass, (.98 * math.cos(TAU * k / 4 + .6), .98 * math.sin(TAU * k / 4 + .6), 0), 12) for k in range(4)]
    top, heap = s.lathe([(.02, 0), (.32, .22), (.62, .55), (.66, .60), (.02, .52)], sand, (0, 0, 2.0), 30), s.lathe([(.60, 0), (.72, .22), (.35, .50), (.02, .74)], sand, (0, 0, .37), 30); s.cyl((0, 0, .9), (0, 0, 2.02), .022, sand); s.on(lambda t, u: (setattr(top, "scale", (1.06 - .62 * u, 1.06 - .62 * u, 1.3 - 1.0 * u)), setattr(heap, "scale", (.72 + .34 * u, .72 + .34 * u, .25 + .95 * u))))
    for _ in range(40): ph, a = s.rng.random(), s.rng.random() * TAU; o = s.ball((0, 0, 0), .016, sand, 5); s.on(lambda t, u, o=o, ph=ph, a=a: (lambda q: setattr(o, "location", (.03 * math.cos(a) + .25 * max(0, q - .8) * math.cos(a), .03 * math.sin(a) + .25 * max(0, q - .8) * math.sin(a), 2.0 - 1.1 * q)))((t * 1.7 + ph) % 1))
    for i, (x, y, r, c) in enumerate(((-3.0, .8, .1, (.28, .05, .04)), (-3.05, .85, -.15, (.05, .12, .19)), (-2.95, .8, .2, (.10, .17, .08)))): s.box((x, y, .2 + i * .36), (2.0, 1.45, .32), s.mat(f"book{i}", c, rough=.5), rot=r); s.box((x + .03, y - .02, .2 + i * .36), (1.96, 1.47, .24), s.mat("pages", (.72, .62, .44)), rot=r)
    s.box((2.6, -.6, .02), (1.7, 2.2, .02), s.mat("page", (.76, .66, .46), vary=.1), rot=-.25); s.lathe([(.22, 0), (.26, .1), (.14, .4), (.16, .46)], s.mat("ink", (.02, .03, .06), rough=.05), (3.1, 1.2, 0), 20); s.path([(3.1, 1.2, .3), (3.4, 1.4, 1.2), (3.9, 1.6, 2.1)], .035, s.mat("quill", (.80, .76, .68)))
    for x, y in ((2.2, 2.2), (-1.7, 2.6)): s.cyl((x, y, 0), (x, y, 1.0), .11, s.mat("wax", (.86, .78, .60))); f = s.ball((x, y, 1.13), .05, s.glow("flame", (1, .60, .20), 24), 8, squash=2); lamp(s, (x, y - .2, 1.5), 130, (1, .58, .24), .1, flicker=.12)
    area(s, (-4, -5, 6), (0, 0, 1.6), 380, (1, .82, .60), 2.5); area(s, (5, 3, 5), (0, 0, 2), 420, (.35, .52, 1), 2); falling(s, 40, (-4, 4, -3, 3, 0, 4), s.glow("mote", (1, .8, .5), 1), .04, .06, .008); z = 1.3 if s.portrait else 1.0
    s.pick([([(-3.0, -5.6 * z, 2.3), (-.8, -5.0 * z, 2.1)], [(0, 0, 1.8), (0, 0, 1.8)], 30), ([(2.8, -4.2 * z, .8), (1.7, -4.4 * z, 1.3)], [(0, 0, 1.6), (0, 0, 1.7)], 28), ([(0, -3.4 * z, 1.9), (.4, -2.8 * z, 1.8)], [(0, 0, 1.8), (0, 0, 1.5)], 30)])


def moon_ship(s):
    """Two joined ships fly past the Moon, the Earth small behind them; `leak` lets gas stream out of a torn side."""
    s.sky("space"); moon = s.ball((9, 30, -13), 17, s.mat("moon", (.34, .33, .31), rough=1, vary=.35, scale=.35, bump=.9), 80); s.on(lambda t, u: setattr(moon.rotation_euler, "z", t * .012)); crater = s.mat("crater", (.20, .195, .19), rough=1, vary=.3, bump=.6)
    for _ in range(46):
        a, b = s.rng.uniform(-2.9, -.2), s.rng.uniform(-.1, 1.3); n = Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))); r = s.rng.uniform(.25, 1.5); o = s.torus(r, r * .16, crater, tuple(n * 16.98), 30, 6, moon); o.rotation_euler = n.to_track_quat("Z", "Y").to_euler()
    earth = s.ball((-17, 60, 15), 3.4, s.mat("earth", (.05, .20, .55), rough=.5, vary=.9, scale=.8), 40); s.torus(3.42, .05, s.glow("air", (.35, .65, 1), 1.6), (-17, 60, 15), 60, 6).rotation_euler.x = math.pi / 2; s.on(lambda t, u: setattr(earth.rotation_euler, "z", t * .03))
    r = s.empty(); white, steel, dark, gold = s.mat("hull", (.80, .81, .83), rough=.35, metal=.4, vary=.06), s.mat("steel", (.55, .57, .62), rough=.22, metal=.9), s.mat("bell", (.07, .07, .08), rough=.4, metal=.6), s.mat("foil", (.86, .52, .12), rough=.3, metal=.9, vary=.25, scale=6, bump=.7)
    s.lathe([(.02, -3.0), (1.05, -3.0), (1.05, .9), (1.0, .95), (.30, 2.2), (.28, 2.45)], white, seg=40, parent=r).rotation_euler.y = math.pi / 2; s.lathe([(.22, -3.0), (.34, -3.4), (.62, -4.3), (.66, -4.4)], dark, seg=30, parent=r).rotation_euler.y = math.pi / 2; [setattr(s.torus(1.06, .02, steel, (x, 0, 0), 40, 6, r).rotation_euler, "y", math.pi / 2) for x in (-2.9, -1.2, .8)]
    for k in range(4):
        a = TAU * k / 4 + .4; s.box((-.6, 1.12 * math.cos(a), 1.12 * math.sin(a)), (.5, .16, .16), steel, parent=r)
    for k in range(8): a = TAU * k / 8; s.box((-1.9, 1.05 * math.cos(a), 1.05 * math.sin(a)), (1.6, .03, .03), dark, parent=r)
    [s.lathe([(.02, .10), (.20, .07), (.30, 0), (.31, .01)], white, (-2.8 + .5 * (k % 2), -1.7 - .5 * (k // 2), .4), 14, r) for k in range(4)]; s.cyl((-2.6, -1.0, .2), (-2.6, -2.0, .4), .03, steel, seg=6, parent=r)
    s.box((3.3, 0, 0), (1.3, 1.5, 1.6), steel, parent=r); s.box((3.2, 0, .9), (.8, 1.0, .5), white, parent=r); s.lathe([(1.25, -.5), (1.25, .5)], gold, (4.6, 0, 0), 8, r).rotation_euler.y = math.pi / 2; s.lathe([(.15, 0), (.42, .55)], dark, (5.1, 0, 0), 20, r).rotation_euler.y = math.pi / 2; [s.box((3.96 - .75, y, .25), (.35, .03, .35), s.glow("pane", (1, .80, .45), 2.2), parent=r) for y in (-.765, .765)]
    for k in range(4):
        a = TAU * k / 4 + math.pi / 4; c, d = math.cos(a), math.sin(a); s.cyl((4.4, 1.1 * c, 1.1 * d), (5.9, 2.2 * c, 2.2 * d), .05, gold, seg=8, parent=r); s.cyl((5.0, 1.1 * c, 1.1 * d), (5.5, 1.9 * c, 1.9 * d), .03, gold, seg=6, parent=r); s.lathe([(.02, 0), (.32, .02), (.34, .07)], gold, (5.9, 2.2 * c, 2.2 * d), 16, r).rotation_euler.y = math.pi / 2
    if s.p.get("leak"):
        s.box((-1.6, -.98, .35), (1.7, .12, .75), s.mat("torn", (.012, .010, .010), rough=.9), parent=r); gas = s.mat("gas", (.75, .85, .95), rough=1)
        for i in range(70):
            o = s.ball((0, 0, 0), 1, gas, 8, r); ph, y, z = i / 70, s.rng.uniform(-.5, .5), s.rng.uniform(-.4, .5); s.on(lambda t, u, o=o, ph=ph, y=y, z=z: (lambda q: (setattr(o, "location", (-1.6 - 1.6 * q + y * q, -1.0 - 5.5 * q, .35 + z * (.3 + 3 * q))), setattr(o, "scale", (.02 + .13 * q * (1 - q),) * 3)))((t * .28 + ph) % 1))
    s.on(lambda t, u: (setattr(r, "location", (-3.2 + 3.4 * u, 1.5 * u, .12 * math.sin(t * .5))), setattr(r, "rotation_euler", (.25 * t * .35 + .2, .10 + .06 * math.sin(t * .4), .28 + .10 * u)))); area(s, (-14, -16, 12), (0, 0, 0), 1500, (1, .95, .86), 3); area(s, (12, -6, -6), (0, 0, 0), 260, (.45, .60, 1), 6)
    s.pick([([(-3, -15, 3.6), (1.5, -13.5, 2.8)], [(.5, 0, 0), (1, 1, 0)], 28), ([(11, -8, 2.2), (9, -9, 1.6)], [(1.5, 1, 0), (1.5, 2, 0)], 27), ([(-9, -8, 3.4), (-7, -9, 2.2)], [(0, 1, -.4), (1, 2, -.4)], 26)])


def mission_control(s):
    """Rows of people at glowing desks before a wall of screens with the path of a flight."""
    _studio(s, (.004, .008, .016)); s.grid(60, 60, 2, 2, s.mat("floor", (.045, .05, .06), rough=.35)); wall, desk, dark = s.mat("wall", (.03, .045, .07)), s.mat("desk", (.16, .20, .21), rough=.45), s.mat("frame", (.02, .022, .026), rough=.4); s.box((0, 13, 4), (32, .3, 9), wall)
    blue, amber, green, white = s.glow("blue", (.10, .42, 1), 2.2), s.glow("amber", (1, .52, .10), 2.6), s.glow("green", (.15, 1, .45), 2.2), s.glow("white", (.8, .92, 1), 2.6); s.box((0, 12.8, 4.7), (13.4, .1, 6.0), dark); s.box((0, 12.74, 4.7), (13, .05, 5.7), s.glow("map", (.008, .035, .10), 1.0))
    for d in (-1, 1): s.box((d * 10.6, 12.8, 5.2), (5.4, .1, 3.6), dark); s.box((d * 10.6, 12.74, 5.2), (5.1, .05, 3.3), s.glow("side", (.01, .05, .07), 1)); [s.box((d * 10.6 - 2.0 + 1.0 * (k % 3) * .9 + .2, 12.68, 6.4 - .42 * k), (1.2 + .5 * (k * 7 % 4), .03, .10), (green, amber, white)[k % 3]) for k in range(7)]
    path = lambda q: (-4.8 + 9.6 * q, 12.66, 4.7 + 1.5 * math.sin(TAU * q) * (1 - .25 * q)); s.path([path(k / 60) for k in range(61)], .035, white); s.torus(.85, .05, blue, (-4.8, 12.66, 4.7), 40, 6).rotation_euler.x = math.pi / 2; s.torus(.5, .05, amber, (4.8, 12.66, 4.7), 40, 6).rotation_euler.x = math.pi / 2; dot = s.ball((0, 0, 0), .15, s.glow("dot", (1, .22, .10), 9), 14); s.on(lambda t, u: setattr(dot, "location", path(.42 + .22 * u)))
    [s.box((-6 + 2 * k, 12.67, 4.7), (.015, .02, 5.5), s.glow("line", (.05, .20, .42), 1)) for k in range(7)]; [s.box((0, 12.67, 2.3 + 1.2 * k), (12.8, .02, .015), s.glow("line", (.05, .20, .42), 1)) for k in range(5)]; shirts = [s.mat(f"shirt{i}", c, rough=.85) for i, c in enumerate(((.78, .78, .74), (.42, .55, .70), (.70, .62, .42), (.30, .34, .40)))]; skin, hair = s.mat("skin", (.55, .34, .22), rough=.6), s.mat("hair", (.05, .03, .02), rough=.8); tick = []
    for row in range(3):
        y, z = 7.4 - row * 4.6, .45 * row; s.box((0, y - .6, z / 2 - .02), (24, 4.4, max(.04, z)), s.mat("step", (.06, .07, .085)))
        for k in range(7):
            x = -9.0 + 3 * k; s.box((x, y, z + .5), (2.7, .9, 1.0), desk); s.box((x, y + .15, z + 1.25), (2.6, .5, .62), desk)
            for q in range(3): m = (blue, green, amber)[(k + q + row) % 3]; b = s.box((x - .85 + .85 * q, y - .12, z + 1.27), (.66, .03, .44), s.glow(f"scr{(k + q + row) % 3}", ((.03, .16, .34), (.03, .26, .14), (.34, .17, .03))[(k + q + row) % 3], 1.4)); [s.box((x - .93 + .85 * q + .06 * (j % 2), y - .15, z + 1.13 + .09 * j), (.22 + .08 * ((j * 5 + k) % 3), .01, .025), m) for j in range(4)]
            tick += [s.ball((x - 1.0 + .25 * q, y - .47, z + .92), .035, (amber, green, white)[(q + k) % 3], 6) for q in range(8)]
            if (k * 5 + row * 3) % 7 == 0: continue
            g = s.empty((x + s.rng.uniform(-.3, .3), y - 1.35, z)); s.box((0, -.32, .75), (.6, .10, 1.0), dark, parent=g); s.lathe([(.05, .5), (.27, .6), (.30, 1.05), (.12, 1.32), (.09, 1.4)], shirts[s.rng.randrange(4)], (0, 0, 0), 14, g); h = s.ball((0, .03, 1.58), .19, skin, 14, g); s.ball((0, -.03, 1.63), .20, hair, 14, g); s.torus(.215, .022, dark, (0, .02, 1.6), 24, 6, g).rotation_euler.x = math.pi / 2; [s.cyl((d * .26, 0, 1.12), (d * .30, .62, .95), .065, shirts[0], .05, parent=g) for d in (-1, 1)]; ph = s.rng.random() * 6; s.on(lambda t, u, g=g, ph=ph: setattr(g, "rotation_euler", (.02 * math.sin(t * .9 + ph), 0, .16 * math.sin(t * .5 + ph))))
    s.on(lambda t, u: [setattr(o, "scale", (1 if math.sin(t * 5 + i * 1.7) > -.3 else .1,) * 3) for i, o in enumerate(tick)]); s.person([(8.5, -4.6, .9), (4.2, -4.6, .9)], COATS[0], .1, .5); area(s, (0, 12, 5), (0, 0, 1), 900, (.35, .62, 1), 11); area(s, (-8, -7, 8), (0, 4, 1), 900, (1, .74, .48), 5); area(s, (9, 2, 8), (0, 6, 1), 260, (.6, .8, 1), 5)
    s.pick([([(-3.5, -9.5, 5.0), (-.5, -8.2, 4.6)], [(0, 8, 2.4), (.4, 9, 2.6)], 26), ([(10.5, -5.5, 4.6), (8.2, -4.4, 4.0)], [(-.5, 6, 1.9), (0, 8, 2.5)], 26), ([(2.6, -5.4, 2.5), (1.3, -4.7, 2.6)], [(-.6, 8, 3.0), (0, 10, 3.3)], 24)])


def diving_ball(s):
    """A steel ball with two lamps sinks through dark water; far above, the last daylight."""
    s.sky("night", fog=.028); s.fog = (.002, .022, .045); s.mats.clear(); _studio(s, (.0015, .014, .032))
    for o in [o for o in bpy.data.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    r = s.empty(); steel, red, pale, dark = s.mat("ball", (.52, .55, .58), rough=.35, metal=.7, vary=.15), s.mat("float", (.62, .13, .05), rough=.45, vary=.12, bump=.08), s.mat("stripe", (.85, .84, .80), rough=.5), s.mat("dark", (.04, .05, .06), rough=.5)
    s.lathe([(.02, -4.6), (.7, -4.4), (1.15, -3.6), (1.25, 0), (1.15, 3.5), (.6, 4.4), (.02, 4.6)], red, (0, 0, 2.6), 32, r).rotation_euler.y = math.pi / 2; [setattr(s.torus(1.255, .045, pale, (x, 0, 2.6), 44, 6, r).rotation_euler, "y", math.pi / 2) for x in (-2.4, -.8, .8, 2.4)]; s.box((.2, 0, 4.1), (1.2, .7, .7), red, parent=r); s.cyl((.2, 0, 4.4), (.2, 0, 5.6), .04, steel, parent=r); s.box((-4.2, 0, 3.3), (1.0, .08, 1.5), red, parent=r)
    s.ball((0, 0, 0), 1.08, steel, 48, r); s.torus(1.09, .05, dark, (0, 0, 0), 50, 8, r); s.torus(1.09, .035, dark, (0, 0, 0), 50, 8, r).rotation_euler.x = math.pi / 2; s.cyl((0, 0, .9), (0, 0, 1.6), .45, steel, parent=r); [s.cyl((x, y, .5), (x * 1.5, y, 1.7), .05, dark, parent=r) for x in (-.8, .8) for y in (-.5, .5)]; s.ball((.15, -1.02, .05), .24, s.glow("port", (1, .78, .38), 5), 20, r); o = s.torus(.27, .05, dark, (.15, -1.05, .05), 30, 8, r); o.rotation_euler.x = math.pi / 2
    for x in (-3.0, 2.6): s.lathe([(.34, 0), (.28, -1.1), (.10, -1.4)], dark, (x, 0, 1.5), 16, r)
    for x in (-1.5, 1.5):
        s.ball((x, -.55, 1.25), .13, s.glow("lamp", (.85, .96, 1), 24), 12, r); L = bpy.data.lights.new("spot", "SPOT"); L.energy, L.color, L.spot_size, L.spot_blend = 3200, (.72, .92, 1), .7, .6; o = s.link(bpy.data.objects.new("spot", L)); o.parent = r; o.location = (x, -.6, 1.2); o.rotation_euler = (-.35, -.22 * x / 1.5, 0)
    glow = s.mat("snow", (.62, .74, .80), rough=1); snow = []
    for _ in range(230): x, y, z = s.rng.uniform(-12, 12), s.rng.uniform(-9, 14), s.rng.uniform(-9, 12); snow.append((s.ball((x, y, z), s.rng.uniform(.012, .04), glow, 6), z))
    s.on(lambda t, u: [setattr(o.location, "z", -9 + (z + 9 + 1.5 * t) % 21) for o, z in snow]); s.on(lambda t, u: (setattr(r, "location", (.15 * math.sin(t * .5), 0, .5 - .6 * u)), setattr(r, "rotation_euler", (.02 * math.sin(t * .7), .025 * math.sin(t * .5), .12 * math.sin(t * .22) + .15))))
    for _ in range(26):
        o = s.ball((0, 0, 0), s.rng.uniform(.03, .09), s.mat("bubble", (.7, .9, 1), rough=.05, metal=.3), 8); ph, x = s.rng.random(), s.rng.uniform(-3, 3); s.on(lambda t, u, o=o, ph=ph, x=x: setattr(o, "location", (x + .15 * math.sin(t * 4 + ph * 9), -.7, 4 + 8 * ((t * .22 + ph) % 1))))
    for _ in range(5):
        a, rr, z = s.rng.random() * TAU, s.rng.uniform(3.6, 6.5), s.rng.uniform(-3, 4); m = s.empty(); c = s.glow("jelly", (.25, .65, 1), 1.1); s.lathe([(.36, -.05), (.34, .12), (.20, .30), (.02, .36)], c, seg=18, parent=m); [s.path([(.24 * math.cos(q), .24 * math.sin(q), 0), (.20 * math.cos(q + .3), .20 * math.sin(q + .3), -.6), (.26 * math.cos(q), .26 * math.sin(q), -1.2)], .012, c).__setattr__("parent", m) for q in (0, 1.3, 2.6, 3.9, 5.2)]; s.on(lambda t, u, m=m, a=a, rr=rr, z=z: (setattr(m, "location", (rr * math.cos(a + .05 * t), 2.5 + rr * abs(math.sin(a)) * .8, z + .5 * t * .6)), setattr(m, "scale", (1 + .12 * math.sin(t * 3 + a),) * 2 + (1 - .12 * math.sin(t * 3 + a),))))
    area(s, (0, 4, 24), (0, 0, 0), 2600, (.10, .45, .80), 14); area(s, (-7, -9, 3), (0, 0, 1.5), 260, (.45, .75, 1), 4)
    s.pick([([(-6.5, -11, 1.0), (-4.5, -11.5, 2.2)], [(0, 0, 1.5), (0, 0, 1.4)], 28), ([(5.5, -8, -3.4), (4.2, -8.6, -2.2)], [(0, 0, 1.3), (0, 0, 1.3)], 27), ([(2.2, -5.2, .7), (1.2, -4.6, .3)], [(0, 0, .6), (0, 0, .3)], 26)])


STORY: dict[str, Any] = {f.__name__: f for f in (moon_ship, mission_control, diving_ball, ice_ship, ice_camp, lifeboat, ship_deck, under_ice, deep_sea, lighthouse, cave, cave_jungle, tulip_field, canal_town, auction_room, coins, rocket, spacecraft, train, airplane, laboratory, jungle_temple, clay_army, gears, old_well, river_city, signs, castle, night_village, hourglass)}
