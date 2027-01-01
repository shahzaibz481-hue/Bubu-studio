"""Scenes for stories of secret aircraft: a spy plane high above the clouds (style u2, a12, f117 or mig, in real proportions and without any
badge), and the secret base on a dry lake where they were tested. Like every other place they are chosen by the words of the script."""
from __future__ import annotations

import math
from typing import Any

import bpy
import numpy as np
from mathutils import Vector

from documentary_v2 import airliner as air, drama, flightdeck as deck
from documentary_v2.film_scenes import HOURS, camera_ready, shoot
from documentary_v2.scenes_story import area

FOIL = None


def _foil(n: int = 16) -> np.ndarray:
    x = (1 - np.cos(np.linspace(0, math.pi, n))) / 2; t = 5 * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); cam = .015 * np.sin(math.pi * x ** .8)
    return np.concatenate([np.stack([x, cam + t], 1), np.stack([x, cam - t * .8], 1)[::-1][1:-1]])


def _mesh(s: Any, root: Any, name: str, v: list, f: list, m: Any, smooth: bool = True) -> Any:
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); me.materials.append(m); me.polygons.foreach_set("use_smooth", np.full(len(f), smooth)); me.update()
    o = s.link(bpy.data.objects.new(name, me)); o.parent = root; return o


def _tube(s: Any, root: Any, rows: list[tuple], m: Any, x: float = 0, smooth: bool = True, seg: int = 48, flat: float = 1) -> Any:
    """A body along y from rows (y, half width, half height, z); `flat` below 1 sharpens the sides (a chine)."""
    v = []
    for y, w, h, z in rows:
        for i in range(seg): a = TAU * i / seg; c, d = math.cos(a), math.sin(a); v.append((x + w * math.copysign(abs(c) ** 1, c), y, z + h * math.copysign(abs(d) ** (2 - flat if flat < 1 else 1), d)))
    n = len(rows); f = [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for k in range(n - 1) for i in range(seg)] + [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))]
    return _mesh(s, root, "body", v, f, m, smooth)


def _wing(s: Any, root: Any, rows: list[tuple], m: Any, fin: bool = False) -> Any:
    """A wing through rows (x, leading edge y, z, chord, thickness); `fin`: it stands upright."""
    P = _foil(); n = len(P); v = []
    for x, y, z, c, t in rows: v += [(x + b * c * t, y + a * c, z) if fin else (x, y + a * c, z + b * c * t) for a, b in P]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rows) - 1) for i in range(n)] + [tuple(range(n)), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    return _mesh(s, root, "wing", v, f, m)


TAU = 2 * math.pi


def plane(s: Any, style: str, wheels: bool = False) -> tuple[Any, float, float]:
    """One aircraft, nose towards -y, centre of the wings near the origin. Returns it, its length and its half span."""
    root = s.empty(); glass = s.mat("spyglass", (.012, .016, .022), rough=.06); dark = s.mat("spydark", (.012, .012, .014), rough=.5); black = s.mat("spyblack", (.022, .023, .027), rough=.40); silver = s.mat("spysilver", (.52, .54, .57), rough=.38, metal=.55); hot = s.glow("burner", (1, .50, .18), 14)
    if style == "a12":
        _tube(s, root, [(-15.5, .03, .03, .15), (-13.5, .42, .30, .12), (-10, 1.05, .62, .10), (-6, 1.75, .78, .06), (-1, 1.95, .80, .02), (5, 1.5, .72, .0), (11, .7, .5, .05), (15.8, .12, .12, .1)], black, flat=.35)
        for e in (-1, 1):
            _wing(s, root, [(e * .6, -2.2, 0, 14.5, .035), (e * 2.4, 1.6, 0, 10.4, .035), (e * 5.4, 5.6, 0, 6.6, .032), (e * 8.1, 9.3, 0, 2.6, .03), (e * 8.5, 10.6, 0, 1.0, .03)], black)
            _tube(s, root, [(-.9, .50, .50, 0), (-.7, .78, .78, 0), (1.5, .98, .98, 0), (7, 1.02, 1.02, 0), (11.2, .88, .88, 0), (12.6, .74, .74, 0)], black, e * 4.55); _tube(s, root, [(-2.9, .01, .01, 0), (-.9, .44, .44, 0), (.4, .50, .50, 0)], dark, e * 4.55); _tube(s, root, [(12.4, .68, .68, 0), (12.66, .66, .66, 0)], hot, e * 4.55)
            o = _wing(s, root, [(e * 4.5, 6.2, .8, 5.6, .05), (e * 3.95, 8.3, 3.2, 3.0, .05)], black, True)
        _tube(s, root, [(-11.9, .05, .04, .62), (-11.2, .30, .26, .68), (-10.2, .36, .34, .76), (-9.2, .22, .18, .78)], glass); size = 15.6, 8.5
    elif style == "f117":
        half = [(0, -9.6, 0), (6.6, 9.4, .05), (4.7, 8.2, .1), (2.6, 9.9, .15), (0, 7.0, .3)]; top = [(0, -5.0, 1.75), (1.35, -2.2, 1.35), (1.9, 3.2, 1.25), (0, 1.0, 1.95), (2.5, -.4, .55)]
        for e in (-1, 1):
            H = [(e * x, y, z) for x, y, z in half]; U = [(e * x, y, z) for x, y, z in top]; v = H + U + [(0, -4.0, -.55), (e * 2.2, 5.0, -.5)]
            f = [(0, 5, 6), (0, 6, 9), (5, 8, 6), (6, 8, 7), (6, 7, 9), (0, 9, 1), (9, 7, 2), (9, 2, 1), (7, 3, 2), (7, 8, 4), (7, 4, 3), (0, 1, 10), (10, 1, 11), (11, 1, 2), (11, 2, 3), (11, 3, 4), (10, 11, 4)]; _mesh(s, root, "facets", v, f, black, False)
            _mesh(s, root, "glass", [(e * .06, -5.6, 1.42), (e * .62, -4.7, 1.22), (e * .95, -3.0, 1.45), (e * .10, -4.75, 1.72)], [(0, 1, 2, 3)], glass, False).location.z += .06
            _mesh(s, root, "intake", [(e * 1.45, -1.8, 1.30), (e * 2.35, -.6, .68), (e * 2.42, .3, .72), (e * 1.62, -.9, 1.36)], [(0, 1, 2, 3)], dark, False).location.z += .05
            for a, b in (((e * .5, 6.9, .4), (e * 2.2, 10.2, 2.6)),): _mesh(s, root, "fin", [a, (a[0] + e * .1, a[1] + 2.9, a[2]), (b[0] + e * .1, b[1] + 1.4, b[2]), b, (a[0] + e * .14, a[1] + 1.4, a[2])], [(0, 1, 2, 3), (0, 3, 2, 4)], black, False)
        size = 10, 6.6
    elif style == "mig":
        _tube(s, root, [(-7.0, .44, .44, 0), (-6.8, .52, .52, 0), (-4, .66, .70, .03), (0, .68, .76, .05), (4, .66, .68, .04), (6.4, .50, .50, 0)], silver); _tube(s, root, [(-7.7, .01, .01, 0), (-7.0, .22, .22, 0), (-6.6, .30, .30, 0)], dark); _tube(s, root, [(6.3, .44, .44, 0), (6.5, .42, .42, 0)], hot)
        _tube(s, root, [(-4.6, .05, .05, .55), (-3.9, .32, .34, .72), (-2.9, .36, .42, .80), (-1.6, .24, .22, .82)], glass); _tube(s, root, [(-2.2, .22, .22, .76), (1, .2, .2, .72), (4.2, .06, .06, .68)], silver); s.cyl((0, -6.9, .46), (0, -9.2, .46), .025, silver, parent=root)
        for e in (-1, 1): _wing(s, root, [(e * .5, -1.9, -.05, 5.3, .05), (e * 3.58, 2.3, -.12, .55, .05)], silver); _wing(s, root, [(e * .4, 3.9, -.05, 2.0, .05), (e * 1.9, 6.0, -.05, .7, .05)], silver)
        _wing(s, root, [(0, 1.9, .5, 4.4, .05), (0, 5.3, 2.7, 1.5, .05)], silver, True); size = 7, 3.6
    else:
        skin = black if s.p.get("black") else silver
        _tube(s, root, [(-7.6, .05, .05, -.05), (-7.0, .30, .30, -.03), (-5.6, .52, .56, 0), (-3, .66, .70, .03), (1, .68, .72, .05), (4.5, .56, .58, .12), (7.2, .36, .36, .25), (7.9, .30, .30, .28)], skin); _tube(s, root, [(7.8, .26, .26, .28), (7.98, .24, .24, .28)], dark)
        _tube(s, root, [(-5.7, .05, .05, .42), (-5.0, .30, .30, .55), (-4.2, .36, .40, .62), (-3.2, .26, .24, .64)], glass)
        for e in (-1, 1):
            _tube(s, root, [(-2.7, .24, .36, .08), (-1.8, .30, .42, .08), (1.5, .26, .40, .06), (3.6, .05, .12, .08)], skin, e * .74); _tube(s, root, [(-2.74, .18, .29, .08), (-2.66, .18, .29, .08)], dark, e * .74)
            _wing(s, root, [(e * .5, -1.5, .0, 3.2, .12), (e * 6, -.75, .05, 2.35, .11), (e * 11.6, .05, .18, 1.5, .10), (e * 12.2, .3, .20, .9, .09)], skin); _wing(s, root, [(e * .1, 5.9, .55, 1.7, .09), (e * 3.1, 6.6, .55, .85, .09)], skin)
        _wing(s, root, [(0, 4.7, .5, 3.1, .09), (0, 6.5, 3.0, 1.5, .09)], skin, True); size = 7.8, 12.2
    if wheels:
        for x, y in ((0, -size[0] * .45), *((e * size[1] * .22, size[0] * .15) for e in (-1, 1))): s.cyl((x, y, 0), (x, y, -1.35), .07, s.mat("leg", (.5, .5, .5), rough=.4), parent=root); s.cyl((x - .13, y, -1.45), (x + .13, y, -1.45), .34, dark, parent=root)
    return root, *size


def spy_plane(s: Any) -> None:
    """High above the clouds. `cam` 0: it comes towards us; 1: beside it; 2: from behind, the curve of the Earth ahead; 3: from below, only a shape against the light; 4: close to the pilot's window.
    `style`: u2, a12, f117 or mig. `sky` as for the airliner. `hit`: a missile bursts near it and it falls."""
    camera_ready(s); p = s.p; cam = int(s.shot.get("cam", 0)) % 5; T = (s.frames - 1) / s.fps; style = p.get("style", "u2"); sky = {"dawn": "gold"}.get(p.get("sky", "gold"), p.get("sky", "gold")); sun, tone, glow, high = HOURS.get(sky, HOURS["gold"]); night = sky == "night"
    az, el = ((-55, 16), (-70, 20), (18, 7), (30, 24), (-60, 22))[cam]; deck.world(s, max(5.5, el * high) if not night else 16, az, glow * (.45 if style != "mig" and not night else 1), (4.0 if sky == 'day' else 5.0) * max(sun, .34 if night else 0), (.62, .74, 1) if night else tone); haze = (.016, .024, .045) if night else (.66, .62, .68)
    low = -7200 if style in ("u2", "a12") else -2600; sea = air.sea(bpy, z=low, n=800, far=170000, cx=5000 * (int(s.shot.get("seed", 0)) % 4), mat=air.material(bpy, haze, 95000), seed=3 + int(s.shot.get("seed", 0)) % 5); o, L, W = plane(s, style); hit = bool(p.get("hit")); at = min(1.2, T * .35)
    if hit:
        steel = s.mat("torn", (.42, .43, .45), rough=.4, metal=.5); back = Vector((W * .06, L * .62, -1.2)); drama.fireball(s, back, at, 5.5); drama.fireball(s, back + Vector((1.5, 5, .8)), at + .25, 7); drama.bits(s, back, at, 22, [steel], 9, way=(0, 1, .1)); drama.sparks(s, back, at, 40, 14, way=(0, 1, 0))
    def fly(t: float, u: float) -> None:
        q = max(0, t - at) if hit else 0; sea.location = (0, t * (420 if style == "a12" else 215), 0); o.rotation_euler = (math.radians(.5 * math.sin(t * .7) + 9 * min(q, 3)), math.radians(1.1 * math.sin(t * .55 + 1) + (3.0 * (t - T / 2) if cam == 1 and style != "u2" else 0) + 13 * q * min(1, q)), math.radians(7 * q)); o.location.z = .16 * math.sin(t * .9) - .45 * q * q
    s.on(fly); k = max(L, W * .95, 10.5); tall = 1.42 if s.portrait else 1
    if cam == 0: shoot(s, [(-k * 1.5 * tall, -k * 2.5 * tall, k * .95), (-k * 1.9 * tall, -k * 1.9 * tall, k * .5)], [(0, -k * .1, 0), (0, 0, 0)], 27, hand=.0012)
    elif cam == 1: area(s, (-k * 1.6, -k * .2, k * .8), (0, 0, 0), 900 * (.25 if night else 1), (1, .9, .78) if not night else (.6, .75, 1), k); shoot(s, [(-k * 2.1 * tall, k * .9, k * .42), (-k * 2.1 * tall, -k * .5, k * .30)], [(0, k * .05, 0), (0, -k * .1, 0)], 29, hand=.0012)
    elif cam == 2: shoot(s, [(k * .5, k * 2.0 * tall, k * .62), (k * .9, k * 3.0 * tall, k * 1.0)], [(0, -k * 1.2, k * .1), (0, -k * 1.6, k * .05)], 24, hand=.001)
    elif cam == 3: area(s, (-k, -k, -k * 2), (0, 0, 0), (2600, 900)[night] * (k / 10) ** 2, (1, .72, .46) if sky != "day" else (1, .95, .88), k * 1.5); shoot(s, [(-k * 1.9, -k * 2.3 * tall, -k * 1.5 * tall), (k * .6, -k * 1.0, -k * 2.5 * tall)], [(0, 0, 0), (0, 0, 0)], 25, hand=.0015)
    else: shoot(s, [(-L * .48, -L * 1.16, L * .28), (-L * .62, -L * .86, L * .20)], [(0, -L * .52, .35), (0, -L * .45, .35)], 30, hand=.0015)


def _sign(s: Any, at: tuple) -> None:
    from documentary_v2 import graphics
    white = s.mat("signwhite", (.78, .76, .70), rough=.55, vary=.25, scale=3); red = s.mat("signred", (.48, .03, .025), rough=.5); ink = s.mat("signink", (.03, .03, .03), rough=.6); wood = s.mat("post", (.20, .13, .08), rough=.85, vary=.3)
    x, y, z = at; [s.box((x + e * .62, y + .05, z + .85), (.09, .09, 1.9), wood) for e in (-1, 1)]; s.box((x, y, z + 1.42), (1.55, .03, 1.05), white); s.box((x, y - .012, z + 1.79), (1.55, .03, .30), red)
    for text, h, size, m in (("WARNING", 1.79, .22, white), ("RESTRICTED AREA", 1.50, .135, ink), ("NO TRESPASSING", 1.30, .125, ink), ("PHOTOGRAPHY FORBIDDEN", 1.12, .088, red)):
        c = bpy.data.curves.new("t", "FONT"); c.body, c.size, c.align_x, c.align_y, c.extrude = text, size, "CENTER", "CENTER", .002; c.font = bpy.data.fonts.load(str(graphics.ENGLISH), check_existing=True); c.materials.append(m); o = s.link(bpy.data.objects.new("t", c)); o.location = (x, y - .032, z + h); o.rotation_euler.x = math.pi / 2


def secret_base(s: Any) -> None:
    """A dry salt lake between bare hills, a long runway, hangars. `cam` 0: the warning sign at the edge, guards watching from a hill; 1: from the air; 2: inside a hangar, engineers round a covered plane; 3: a camera on a mast above the base; 4: a plane rolls over the lake bed."""
    p = s.p; cam = int(s.shot.get("cam", 0)) % 5; T = (s.frames - 1) / s.fps; sky = {"dawn": "gold"}.get(p.get("sky", "gold"), p.get("sky", "gold")); sky = sky if sky in ("day", "gold", "dusk", "night") else "gold"; night = sky in ("night", "dusk"); style = p.get("style", "u2"); rng = s.rng
    camera_ready(s); white = s.mat("lakebed", (.62, .56, .46), rough=.95, vary=.18, scale=.05, bump=.15); sand = s.mat("sand", (.36, .25, .155), rough=1, vary=.35, scale=.06, bump=.25); wall = s.mat("hangar", (.50, .52, .52), rough=.6, vary=.2, scale=.2); roof = s.mat("roof", (.28, .30, .31), rough=.55); tar = s.mat("tar", (.055, .055, .058), rough=.85, vary=.25, scale=.1); dark = s.mat("gap", (.015, .016, .018), rough=.9); lamp = s.glow("lamp", (1, .80, .52), 30 if night else 3)
    if cam == 2:
        from documentary_v2.scenes_story import _studio
        _studio(s, (.010, .012, .016)); s.box((0, 0, -.1), (46, 46, .2), s.mat("floor", (.20, .20, .20), rough=.22, vary=.3, scale=.3)); s.box((0, 17, 6), (46, .3, 14), wall); [s.box((e * 20, 0, 6), (.3, 46, 14), wall) for e in (-1, 1)]
        for i in range(9): s.cyl((-20, -16 + i * 4.2, 10.6), (20, -16 + i * 4.2, 10.6), .13, roof); [s.box((x, 16.7, 4.5), (.25, .3, 10), roof) for x in (-18 + i * 4.5,)]
        o, L, W = plane(s, style, True); k = 1.0; o.location = (0, 1.5, 1.8)
        for x, y in ((-6, -6), (6, -6), (-6, 4), (6, 4)): s.ball((x, y, 10.2), .35, s.glow("hall", (1, .92, .78), 18), 14); area(s, (x, y, 9.8), (x * .5, y * .5, 0), 420, (1, .90, .74), 1.6)
        area(s, (-15, -12, 5), (0, 0, 1.5), 500, (.52, .70, 1), 4)
        for i, (x, y, dx, dy) in enumerate(((-3.6, -5.2, .4, 1), (3.2, -6.4, -.5, 1), (5.2, -.5, -1, .1), (-5.4, 1.2, 1, 0))): s.person([(x, y, 0), (x + dx, y + dy, 0)], ((.85, .85, .82), (.14, .20, .32), (.85, .85, .82), (.30, .22, .12))[i], .2 * i, still=True)
        for x, y in ((-8, 6), (8.5, -4)): s.box((x, y, .5), (1.4, .8, 1.0), s.mat("cart", (.42, .06, .04), rough=.45))
        shoot(s, [(-11.5, -13.5, 2.0), (-7.5, -14.8, 2.5)], [(0, -1, 1.9), (.5, 0, 1.9)], 24, hand=.002, far=400); return
    s.sky(sky); hill = s.mat("hill", (.25, .165, .11), rough=1, vary=.4, scale=.02, bump=.3)
    def land(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        d = np.hypot(x / 1.25, y - 60) / 430; return np.where(d > 1, 150 * np.clip(d - 1, 0, 1.2) ** 1.3 * (.30 + 1.3 * air.fbm(x * .0045 + 40, y * .0045 + 40, 17, 5) ** 1.3) * 1.5, 0) + np.where(d > .9, .5 * np.sin(x * .05) * np.cos(y * .06), 0)
    n = 260; t = np.linspace(-1500, 1500, n); X, Y = np.meshgrid(t, t); Z = land(X, Y); v = np.stack([X, Y, Z - .05], -1).reshape(-1, 3); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); _mesh(s, None, "land", v.tolist(), f.tolist(), hill)
    a = np.linspace(0, TAU, 90)[:-1]; _mesh(s, None, "lake", [(470 * math.cos(q) * (1 + .05 * math.sin(q * 5)), 60 + 385 * math.sin(q) * (1 + .06 * math.sin(q * 4 + 1)), .02) for q in a], [tuple(range(len(a)))], white, False); s.box((0, 40, .06), (30, 620, .06), tar); [s.box((0, y, .11), (.9, 16, .02), white) for y in range(-250, 340, 36)]; s.box((70, 20, .05), (110, 190, .06), tar)
    for j, y in enumerate((-55, -5, 45, 95)):
        w, d, h = (36, 34, 13); s.box((125, y, h * .35), (d, w, h * .7), wall); r = _mesh(s, None, "roof", [(125 + e * (d / 2 + 1), y + math.cos(q) * (w / 2 + .6), h * .7 + math.sin(q) * 6) for e in (-1, 1) for q in np.linspace(0, math.pi, 17)], [(k, k + 1, k + 18, k + 17) for k in range(16)] + [tuple(range(17)), tuple(range(17, 34))], roof); s.box((107.8, y, 4.2), (.3, 26, 8.4), dark)
        s.ball((107, y, 11), .55, lamp, 10); night and area(s, (105, y, 11), (85, y, 0), 9000, (1, .78, .50), 2)
    for x, y in ((165, -80), (172, -50), (168, 130), (190, 0), (195, 60)): s.box((x, y, 3), (14, 24, 6), wall); s.box((x, y, 6.2), (15, 25, .5), roof)
    s.cyl((150, 150, 0), (150, 150, 24), 2.0, wall); s.box((150, 150, 26), (8, 8, 5), dark); s.box((150, 150, 29), (9, 9, .8), roof)
    if night: [s.ball((e * 16, y, .6), .45, s.glow("edge", (.45, .70, 1), 24), 8) for e in (-1, 1) for y in range(-260, 345, 40)]
    o, L, W = plane(s, style, True); o.location = (72, -5, 1.85); o.rotation_euler.z = -.9
    def truck(x: float, y: float, z: float, turn: float, c: tuple) -> Any:
        e = s.empty((x, y, z)); e.rotation_euler.z = turn; m = s.mat(f"truck{c[0]}", c, rough=.35); s.box((0, 0, .95), (1.9, 5.0, .55), m, parent=e); s.box((0, -.3, 1.55), (1.75, 1.9, .75), s.mat("cab", (.03, .035, .04), rough=.1), parent=e); s.box((0, -.3, 1.95), (1.7, 1.7, .08), m, parent=e)
        for a, b in ((-.9, -1.6), (.9, -1.6), (-.9, 1.6), (.9, 1.6)): s.cyl((a - .13, b, .42), (a + .13, b, .42), .42, dark, parent=e)
        return e
    if cam in (0, 3):
        gy = -560.0; gz = float(land(np.array([0.0]), np.array([gy]))[0]) + .2; s.box((0, gy, gz - .6), (26, 20, 1.2), sand)
        for _ in range(26): x, y = rng.uniform(-12, 12), rng.uniform(-9, 9); abs(x) > 1.6 and s.ball((x, gy + y, gz + .05), rng.uniform(.08, .32), sand if rng.random() < .5 else s.mat("bush", (.16, .15, .07), rough=1), 8)
        if cam == 0:
            _sign(s, (-.1, gy - 2, gz)); truck(7.4, gy + 9.5, gz, .9, (.62, .62, .60)); s.person([(4.9, gy + 7.0, gz), (4.6, gy + 6, gz)], (.22, .20, .14), .2, still=True); area(s, (-2.5, gy - 6, gz + 2.5), (0, gy - 2, gz + 1.3), 190 if not night else 60, (1, .88, .70), 1.5)
            x = -.55 if s.portrait else -.9; q = 1.35 if s.portrait else 1; shoot(s, [(x - .9, gy - 5.4 * q, gz + 1.0), (x - .3, gy - 4.7 * q, gz + 1.25)], [(x + .5, gy, gz + 1.45), (x + .7, gy, gz + 1.5)], 24, hand=.003, far=6000); return
        s.cyl((1.5, gy, gz), (1.5, gy, gz + 5), .08, roof); e = s.empty((1.5, gy, gz + 5.15)); body = s.box((0, .1, 0), (.34, .85, .30), wall, parent=e); s.cyl((0, .5, 0), (0, .66, 0), .11, dark, parent=e); s.ball((.12, -.34, .05), .03, s.glow("rec", (1, .05, .03), 60), 8, e); s.on(lambda t, u: setattr(e, "rotation_euler", (-.10, 0, .5 - .9 * (.5 - .5 * math.cos(math.pi * u)))))
        shoot(s, [(-.6, gy - 3.6, gz + 5.2), (-.2, gy - 3.0, gz + 5.5)], [(1.6, gy + 6, gz + 4.6), (1.5, gy + 6, gz + 4.5)], 20, hand=.003, far=6000); return
    if cam == 1:
        c = truck(-9, -120, .1, 0, (.55, .50, .40)); s.on(lambda t, u: setattr(c, "location", (40, -140 + 13 * t, .1))); shoot(s, [(-150, -330, 120), (-90, -290, 92)], [(60, 30, 0), (70, 20, 0)], 24, hand=.001, far=6000); return
    m, _, _ = plane(s, style, True); car = truck(0, 0, .1, math.pi, (.60, .58, .50))
    def roll(t: float, u: float) -> None:
        y = 60 - 26 * t; lift = max(0, t - T * .45) ** 2 * .55 if p.get("lifts") else 0; m.location = (-60, y, 1.85 + lift); m.rotation_euler = (-math.radians(min(7, lift * 3)), math.radians(.8 * math.sin(t * 3)), 0); car.location = (-49, y + 15, .1)
    s.on(roll); far = 1.35 if s.portrait else 1; shoot(s, [(-60 - 17 * far, 60 - 24 * far, 2.4), (-60 - 20 * far, 60 - 26 * T - 20 * far, 3.2)], [(-60, 60, 2), (-60, 60 - 26 * T, 2.2)], 24, hand=.004, far=6000)


SPY: dict[str, Any] = {f.__name__: f for f in (spy_plane, secret_base)}
