"""Places for stories from home: a hall of salt, the walls of Lahore with a caravan, a great diamond, a lake of bones in the snow.

Shapes only, no pictures and no text in the picture; nothing here is a likeness of a real person.
"""
from __future__ import annotations

import math
from typing import Any

from mathutils import Vector

from documentary_v2.scenes import TAU
from documentary_v2.scenes_story import _studio, area, falling, lamp


def _bricks(s: Any, places: list[tuple], mats: list) -> None:
    """Many small blocks as one mesh for each colour: (centre, size)."""
    sets: list[tuple[list, list]] = [([], []) for _ in mats]
    for (cx, cy, cz), (w, d, h) in places:
        v, f = sets[s.rng.randrange(len(mats))]; n = len(v); w, d, h = w / 2, d / 2, h / 2
        v += [(cx + i * w, cy + j * d, cz + k * h) for k in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f += [tuple(n + q for q in x) for x in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    for (v, f), m in zip(sets, mats):
        if v: s.mesh("bricks", v, f, m)


def salt_mine(s: Any) -> None:
    """A hall cut out of pink salt: a bridge of salt over brine, a small mosque of lit salt bricks, a train for visitors."""
    _studio(s, (.004, .002, .003)); rng = s.rng
    rock, floor, seam = s.mat("salt", (.56, .35, .30), rough=.42, vary=.40, scale=.55, bump=.9), s.mat("saltfloor", (.34, .24, .21), rough=.5, vary=.35, scale=1.2, bump=.5), s.mat("whitesalt", (.78, .68, .64), rough=.35, vary=.25, scale=2, bump=.4)
    n, m, v = 96, 60, []
    for j in range(m + 1):
        y = -18 + 52 * j / m
        for i in range(n + 1): a = math.pi * i / n; step = .55 * round(2 * math.sin(y * .5 + 3 * math.sin(a * 5))) / 2; r = 1 + .05 * math.sin(a * 9 + y * .35) + .03 * math.sin(a * 23 - y * 1.3); v.append(((12 + step) * r * math.cos(a), y, (11.5 + step) * r * math.sin(a) - .2))
    s.mesh("vault", v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)], rock, smooth=True); s.box((0, 34, 5), (30, 1, 16), rock)
    for c, e in (((-9, 8, -.5), (8, 54, 1)), ((9, 8, -.5), (8, 54, 1)), ((0, -8, -.5), (10, 20, 1)), ((0, 25, -.5), (10, 20, 1))): s.box(c, e, floor)
    s.box((0, 8.5, -2.4), (10, 13, .3), floor); s.water(10, 13, (0, 8.5, -.55), color=(.02, .10, .10), amp=.010, n=60, wl=.6)
    for side in (-1, 1):          # layers in the wall and columns of salt left standing
        for y in (-9, 19): s.box((side * 9.6, y, 3.6), (2.4, 3.0, 8.4), rock); [s.box((side * 9.6, y, .9 + k * 1.5), (2.5, 3.1, .22), seam) for k in range(5)]
    glows = [s.glow(f"lit{i}", c, k) for i, (c, k) in enumerate((((1, .36, .24), .75), ((1, .55, .38), 1.0), ((1, .80, .66), 1.25), ((.85, .20, .15), .55)))]
    blocks = [((side * 1.15, 2.1 + k * .66, .20 + .95 * math.sin(math.pi * (k + .5) / 20) + z * .30), (.24, .60, .26)) for side in (-1, 1) for k in range(20) for z in (1, 2)]; _bricks(s, blocks, glows)          # the bridge
    arch = [(x, 1.9 + 13.2 * k / 30, .10 + .95 * math.sin(math.pi * k / 30)) for k in range(31) for x in (-1.25, 1.25)]; s.mesh("deck", arch + [(x, y, z - .35) for x, y, z in arch], [f for k in range(30) for q in (2 * k,) for f in ((q, q + 1, q + 3, q + 2), (q + 62, q + 64, q + 65, q + 63), (q, q + 2, q + 64, q + 62), (q + 1, q + 63, q + 65, q + 3))], seam)
    wall = []          # the mosque
    for i in range(-11, 12):
        for k in range(17):
            x, z = i * .44 + (.22 if k % 2 else 0), .16 + k * .32; near = min(abs(x - q) for q in (-3.2, 0, 3.2)); door = 1.25 if abs(x) < 1.7 else 1.0; top = (4.1 if door == 1.25 else 3.3)
            if near < door * min(1, max(0, (top - z)) ** .6): continue
            wall.append(((x, 23.4, z), (.40, .5, .28)))
    for x in (-5.6, 5.6): wall += [((x + .42 * math.cos(TAU * q / 8 + k * .39), 23.4 + .42 * math.sin(TAU * q / 8 + k * .39), .16 + k * .32), (.30, .30, .28)) for k in range(23) for q in range(8)]; s.lathe([(.62, 7.4), (.60, 7.6), (.42, 8.2), (.03, 8.9)], seam, (x, 23.4, 0), 20)
    _bricks(s, wall, glows); s.lathe([(1.7, 5.4), (1.95, 6.0), (1.7, 6.9), (.9, 7.7), (.10, 8.2), (.03, 8.8)], seam, (0, 24.4, 0), 32); s.box((0, 26.5, 2.4), (11, .3, 5.4), s.mat("inside", (.10, .04, .03), rough=.8, vary=.3)); [lamp(s, (x, 25.0, 1.9), 90, (1, .62, .34), .3) for x in (-3.2, 0, 3.2)]
    iron, red = s.mat("rail", (.30, .30, .31), rough=.35, metal=.9), s.mat("wagon", (.62, .10, .05), rough=.45)          # the train
    [s.box((x, 6, .06), (.07, 50, .10), iron) for x in (6.35, 7.25)]; [s.box((6.8, -17 + q * .8, .02), (1.4, .22, .05), s.mat("sleeper", (.12, .07, .05))) for q in range(60)]; train = s.empty(); head = s.glow("headlamp", (1, .88, .62), 22)
    s.box((0, 0, .85), (1.05, 2.1, .85), s.mat("engine", (.75, .47, .04), rough=.4), parent=train); s.box((0, .35, 1.6), (1.05, 1.0, .75), red, parent=train); s.ball((0, -1.08, 1.0), .15, head, 12, train); lamp(s, (0, -1.6, 1.1), 260, (1, .85, .6), .1, train)
    for w in range(3):
        y = 2.5 + w * 2.35; s.box((0, y, .45), (1.05, 2.1, .16), red, parent=train); [s.box((e * .5, y, .75), (.05, 2.1, .5), red, parent=train) for e in (-1, 1)]; [s.box((0, y + e * .5, .72), (.95, .34, .10), s.mat("seat", (.10, .07, .05)), parent=train) for e in (-1, 1)]
        for e in (-1, 1): c = ((.12, .26, .46), (.60, .16, .10), (.16, .36, .20), (.72, .52, .14))[(w * 2 + e) % 4]; s.lathe([(.20, .74), (.25, 1.18), (.09, 1.36)], s.mat(f"rider{c}", c, rough=.9), (.05 * e, y + e * .5, 0), 12, train); s.ball((.05 * e, y + e * .5, 1.52), .13, s.mat("skin", (.34, .19, .11), rough=.7), 12, train)
    s.on(lambda t, u: setattr(train, "location", (6.8, 5 - 1.5 * t, .02)))
    for i, (a, b) in enumerate((((-6.2, -4, 0), (-6.2, 18, 0)), ((-7.4, 16, 0), (-6.6, -6, 0)), ((0, 3, .75), (0, 14, .75)))): s.person([a, b], ((.60, .16, .10), (.12, .30, .46), (.75, .52, .16))[i], .15 * i, .5)
    for x, y, z, e, c in ((-10.4, 2, 1.0, 620, (1, .60, .46)), (10.6, 5, 1.0, 620, (1, .60, .46)), (-10.4, 15, 1.0, 560, (1, .52, .44)), (10.6, 16, 1.0, 560, (1, .66, .46)), (-10.4, -7, 1.0, 480, (1, .66, .48)), (0, 6, 10.2, 620, (.80, .86, 1)), (0, 8.5, -1.6, 500, (.30, .85, .85))): lamp(s, (x, y, z), e, c, .5)
    area(s, (0, -13, 9), (0, 9, 1), 900, (1, .72, .56), 5); falling(s, 40, (-6, 6, -8, 14, .5, 8), s.glow("mote", (1, .70, .50), .8), .04, .1, .012)
    s.pick([([(-3.4, -12.5, 2.0), (-1.0, -6.5, 2.4)], [(.4, 12, 2.6), (.2, 18, 3.0)], 22), ([(3.6, -10.5, 1.3), (4.6, -8.5, 1.5)], [(6.6, 3, 1.2), (5.4, 6, 1.6)], 26), ([(-4.4, .4, 1.3), (-3.2, 2.8, 1.7)], [(1.0, 10, .6), (.6, 17, 2.4)], 24),
            ([(5.2, 17.2, 1.5), (4.2, 18.4, 1.9)], [(.6, 23.4, 3.2), (-.4, 23.4, 3.9)], 26), ([(4.9, -6.4, .75), (4.7, -5.2, .85)], [(6.9, 3.5, 1.1), (6.9, 2.0, 1.1)], 30), ([(2.9, 3.4, .25), (2.2, 5.0, .35)], [(-.6, 12, 1.5), (-.4, 15, 2.2)], 22), ([(-8.2, -7, 2.1), (-7.6, -3.5, 2.0)], [(-8.9, 9, 4.4), (-8.0, 14, 6.2)], 24)])


def camel(s: Any, path: list, phase: float, box: Any, cloth: Any) -> Any:
    """A camel that walks and carries one locked box on its back."""
    hide, dark, root = s.mat("hide", (.42, .27, .14), rough=.95, vary=.25, scale=3, bump=.3), s.mat("hoof", (.10, .06, .04)), s.empty(); o = s.ball((0, 0, 1.62), .52, hide, 22, root, .84); o.scale.x = 1.75; s.lathe([(.44, 0), (.32, .26), (.10, .46), (.01, .50)], hide, (-.02, 0, 1.98), 18, root)
    neck = [(.70, 1.66, .34), (1.10, 1.52, .20), (1.38, 1.66, .15), (1.52, 2.02, .125), (1.60, 2.36, .115)]
    for (x, z, r), (x2, z2, r2) in zip(neck, neck[1:]): s.cyl((x, 0, z), (x2, 0, z2), r, hide, r2, 12, root); s.ball((x2, 0, z2), r2 * 1.02, hide, 12, root)
    o = s.ball((1.74, 0, 2.44), .15, hide, 14, root, .85); o.scale.x = 1.45; o = s.ball((1.96, 0, 2.36), .09, hide, 12, root); o.scale.x = 1.3; [(s.ball((1.78, e * .125, 2.50), .022, dark, 6, root), s.cyl((1.60, e * .09, 2.52), (1.56, e * .13, 2.64), .035, hide, .008, 6, root)) for e in (-1, 1)]; s.cyl((-.88, 0, 1.75), (-1.02, 0, 1.15), .035, hide, .02, 6, root)
    s.box((-.02, 0, 2.02), (1.15, 1.02, .10), cloth, parent=root); [s.box((-.02, e * .52, 1.72), (1.05, .05, .62), cloth, parent=root) for e in (-1, 1)]; s.box((-.02, 0, 2.50), (.72, .52, .46), box, parent=root); iron = s.mat("band", (.70, .52, .20), rough=.3, metal=1); [s.box((-.02 + q, 0, 2.50), (.05, .54, .48), iron, parent=root) for q in (-.24, .24)]; s.box((-.02, -.27, 2.52), (.10, .04, .13), iron, parent=root)
    legs = []
    for x, e, off in ((.62, -1, 0), (.62, 1, .5), (-.62, -1, .25), (-.62, 1, .75)): j = s.empty((x, e * .24, 1.42)); j.parent = root; s.lathe([(.055, -1.34), (.062, -.72), (.095, -.66), (.13, -.1), (.12, .08)], hide, seg=10, parent=j); s.ball((.03, 0, -1.36), .095, dark, 10, j, .55); legs.append((j, off))
    a, b = Vector(path[0]), Vector(path[1]); L = (b - a).length; turn = math.atan2(b.y - a.y, b.x - a.x)
    def step(t: float, u: float) -> None:
        g = t * .55 + phase; root.location = a.lerp(b, ((t * .95 / L) + phase) % 1); root.location.z += .035 * math.sin(g * TAU * 2); root.rotation_euler = (.025 * math.sin(g * TAU), 0, turn)
        for j, off in legs: j.rotation_euler.y = -.34 * math.sin((g + off) * TAU)
    s.on(step); return root


def lahore_fort(s: Any) -> None:
    """The brick walls and white domes of old Lahore, and a caravan in which every camel carries the same box."""
    s.sky(s.p.get("sky", "gold"), fog=.0040); sand, brick, stone, white, dark = s.mat("dryland", (.42, .29, .17), rough=.95, vary=.3, scale=.4, bump=.6), s.mat("redbrick", (.46, .19, .11), rough=.9, vary=.25, brick=True), s.mat("redstone", (.40, .15, .09), rough=.85, vary=.2, scale=2, bump=.3), s.mat("marble", (.80, .74, .66), rough=.35, vary=.08, scale=2), s.mat("shade", (.05, .03, .025))
    s.grid(400, 300, 110, 90, sand, lambda x, y: .10 * math.sin(x * .5) * math.cos(y * .4) + (0 if y < 22 else 0)); rng = s.rng
    def merlons(x0: float, x1: float, y: float, z: float) -> None:
        k = int((x1 - x0) / 1.1); [s.lathe([(.42, 0), (.42, .55), (.30, .85), (.02, 1.15)], stone, (x0 + (q + .5) * (x1 - x0) / k, y, z), 8) for q in range(k)]
    def chattri(x: float, y: float, z: float, r: float) -> None:
        s.lathe([(r * 1.2, 0), (r * 1.2, .2)], stone, (x, y, z), 16); [s.cyl((x + r * math.cos(TAU * q / 6), y + r * math.sin(TAU * q / 6), z + .2), (x + r * math.cos(TAU * q / 6), y + r * math.sin(TAU * q / 6), z + r * 1.7), .09, white, seg=8) for q in range(6)]; s.lathe([(r * 1.45, r * 1.7), (r * 1.4, r * 1.85), (r * 1.05, r * 1.9), (r * 1.15, r * 2.3), (r * .95, r * 2.8), (r * .3, r * 3.3), (.04, r * 3.6), (.03, r * 4.1)], white, (x, y, z), 24)
    for x0, x1 in ((-70, -9), (9, 70)): s.box(((x0 + x1) / 2, 14, 5), (x1 - x0, 3, 10), brick); merlons(x0, x1, 12.7, 10); s.box(((x0 + x1) / 2, 12.42, 8.7), (x1 - x0, .2, .35), white)
    for x in (-60, -46, -32, 32, 46, 60): s.lathe([(3.4, 0), (3.0, 10.5), (3.3, 11)], brick, (x, 12.4, 0), 28); [s.lathe([(.42, 0), (.42, .55), (.02, 1.15)], stone, (x + 3.0 * math.cos(TAU * q / 14), 12.4 + 3.0 * math.sin(TAU * q / 14), 11), 8) for q in range(14)]
    for x in (-8, 8):          # the great gate between two ribbed towers
        s.lathe([(4.6, 0), (3.9, 3), (3.7, 14), (4.1, 14.6)], brick, (x, 11, 0), 40); [s.cyl((x + 4.2 * math.cos(-math.pi * q / 12), 11 + 4.2 * math.sin(-math.pi * q / 12), .5), (x + 3.72 * math.cos(-math.pi * q / 12), 11 + 3.72 * math.sin(-math.pi * q / 12), 13.6), .22, stone, seg=8) for q in range(13)]; chattri(x, 11, 14.6, 1.9); [s.lathe([(4.15, z), (4.3, z + .18), (4.15, z + .36)], white, (x, 11, 0), 40) for z in (13.0, 3.0)]
    s.box((-3.9, 13, 7), (3.4, 3, 14), stone); s.box((3.9, 13, 7), (3.4, 3, 14), stone); s.box((0, 13, 12), (6, 3, 4), stone); merlons(-5, 5, 11.6, 14)
    ogee = [(-2.3, 6.2), (-2.1, 7.6), (-1.4, 8.7), (0, 9.8), (1.4, 8.7), (2.1, 7.6), (2.3, 6.2)]; s.mesh("arch", [(x, 11.6, z) for x, z in ogee] + [(x, 11.6, 10.3) for x, _ in ogee], [(k, k + 1, k + 8, k + 7) for k in range(6)], white); s.box((0, 14.2, 5), (5, .2, 10), dark); [s.box((e * 1.15, 13.6, 4.4), (2.2, .2, 8.8), s.mat("door", (.16, .08, .04), vary=.3)) for e in (-1, 1)]; [s.ball((e * 1.15 + p * .55, 13.46, 1 + q * 1.1), .09, s.mat("stud", (.65, .45, .15), rough=.3, metal=1), 8) for e in (-1, 1) for p in (-1, 0, 1) for q in range(7)]
    for x, r in ((-13, 5.0), (0, 6.6), (13, 5.0)): s.lathe([(r * .92, 0), (r * .92, 2.4), (r, 3.1), (r * 1.04, 4.6), (r * .9, 6.6), (r * .5, 8.4), (r * .08, 9.4), (.06, 11.2)], white, (x, 46, 13), 40)          # the mosque behind the walls
    s.box((0, 48, 7), (44, 12, 14), stone)
    for x in (-27, 27): s.lathe([(2.0, 0), (1.5, 26), (2.1, 26.6), (2.1, 27.2), (1.3, 27.4)], stone, (x, 42, 0), 20); chattri(x, 42, 27.2, 1.3)
    leaf, trunk = s.mat("leaf", (.09, .20, .05), rough=.9, vary=.5, scale=2, bump=.9), s.mat("trunk", (.16, .10, .06), rough=.9)
    for x, y, h in ((-23, 3, 5.4), (-38, 1, 6.2), (24, 4, 5.8), (41, 2, 6.6), (17, 8, 4.4), (-17, 8, 4.6)): s.cyl((x, y, 0), (x + .3, y, h * .6), .28, trunk, .16); [s.ball((x + rng.uniform(-1.7, 1.7), y + rng.uniform(-1.4, 1.4), h * rng.uniform(.62, 1.0)), rng.uniform(.9, 1.5), leaf, 12) for _ in range(9)]
    box = s.mat("chest", (.13, .07, .035), rough=.5, vary=.3, scale=3); cloths = [s.mat(f"saddle{i}", c, rough=.95, vary=.15, scale=6) for i, c in enumerate(((.55, .06, .05), (.05, .20, .34), (.62, .38, .05), (.08, .28, .14)))]
    for row, y in enumerate((-9.0, -15.5)): [camel(s, [(-27, y, .05), (27, y, .05)], (k + .5 * row) / 9 + .03, box, cloths[(k + row) % 4]) for k in range(9)]; [s.person([(-27, y - 1.5, .05), (27, y - 1.5, .05)], ((.72, .68, .58), (.40, .10, .07), (.15, .24, .30))[k % 3], k / 4 + .08, .826) for k in range(4)]
    s.birds((0, 24, 25), 9, 14); s.pick([([(-17, -33, 5.2), (-11, -27, 4.4)], [(-1, 4, 6.6), (1, 6, 7.4)], 27), ([(8.5, -20.8, 1.35), (4.8, -20.2, 1.6)], [(-1.5, -13, 1.9), (-1.0, -12, 2.4)], 30), ([(3.5, -30, 6.5), (1.5, -25, 5.0)], [(0, 4, 4.0), (0, 11, 8.6)], 30)])


def _gem(s: Any, cut: bool, size: float) -> Any:
    """An oval stone with flat faces: the old Indian cut (a low dome) or the brilliant that London made of it."""
    import bpy
    rings = [(0, .20, 8, 0), (.50, .20, 8, 0), (.80, .10, 16, .5), (1.0, .02, 16, 0), (1.0, -.02, 16, 0), (.55, -.28, 8, .5), (.05, -.52, 8, 0)] if cut else [(0, .46, 6, 0), (.34, .42, 6, 0), (.68, .27, 12, .5), (.94, .08, 12, 0), (1.0, -.05, 12, .5), (.80, -.16, 12, 0), (0, -.17, 6, 0)]
    v = [(size * 1.18 * r * math.cos(TAU * (k + o) / n), size * r * math.sin(TAU * (k + o) / n), size * z) for r, z, n, o in rings for k in range(max(n, 1))]
    me = bpy.data.meshes.new("gem"); import bmesh; bm = bmesh.new(); [bm.verts.new(q) for q in v]; bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges); bm.to_mesh(me); bm.free()          # flat faces, whatever the cut
    m = bpy.data.materials.new("diamond"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.97, .985, 1, 1); b.inputs["Roughness"].default_value = 0; b.inputs["IOR"].default_value = 2.2; b.inputs["Transmission Weight"].default_value = 1; me.materials.append(m); return s.link(bpy.data.objects.new("gem", me))


def diamond(s: Any) -> None:
    """The stone itself on dark velvet in an open iron box, set in its armlet; it turns and throws light."""
    _studio(s, (.010, .007, .012)); c = s.scene.cycles; c.max_bounces, c.transmission_bounces, c.glossy_bounces = 9, 9, 4; rng = s.rng; cut = s.p.get("cut") == "new"
    velvet, iron, gold, table = s.mat("velvet", (.16, .008, .030), rough=1, vary=.25, scale=9, bump=.25), s.mat("iron", (.16, .15, .15), rough=.42, metal=.85, vary=.3, scale=5, bump=.2), s.mat("gold", (.95, .60, .16), rough=.22, metal=1), s.mat("oldwood", (.10, .05, .028), rough=.4, vary=.35, scale=2, bump=.2)
    s.box((0, 0, -.62), (16, 12, .2), table); s.box((0, 0, -.48), (3.7, 2.7, .10), iron)
    for x, y, w, d in ((0, -1.32, 3.7, .10), (0, 1.32, 3.7, .10), (-1.80, 0, .10, 2.7), (1.80, 0, .10, 2.7)): s.box((x, y, -.08), (w, d, .80), iron)
    lid = s.empty((0, 1.36, .32)); lid.rotation_euler.x = -.32; s.box((0, 0, 1.3), (3.7, .12, 2.6), iron, parent=lid); s.box((0, -.08, 1.3), (3.4, .05, 2.3), velvet, parent=lid); [s.ball((x, -.10, z), .05, gold, 10, lid) for x in (-1.72, 1.72) for z in (.15, .9, 1.7, 2.45)]
    s.grid(3.5, 2.5, 50, 36, velvet, lambda x, y: -.02 + .16 * ((x / 1.75) ** 4 + (y / 1.25) ** 4) - .20 * math.exp(-(x * x / 1.1 + y * y / .5)) + .02 * math.sin(x * 7) * math.sin(y * 9), loc=(0, 0, 0))
    turn = s.empty((0, 0, .30)); turn.rotation_euler.x = .34; g = _gem(s, cut, .52 if cut else .66); g.parent = turn; g.location.z = .10
    k = .52 if cut else .66; ring = [(k * 1.22 * math.cos(TAU * q / 26), k * 1.05 * math.sin(TAU * q / 26), .02) for q in range(27)]; s.path(ring, .035, gold).parent = turn; pearl = s.mat("pearl", (.86, .82, .76), rough=.18, coat=True)
    for q in range(24): o = s.ball((k * 1.40 * math.cos(TAU * q / 24), k * 1.24 * math.sin(TAU * q / 24), .0), .062, pearl if q % 6 else s.mat("ruby", (.55, .01, .03), rough=.06, coat=True), 12, turn)
    s.on(lambda t, u: setattr(turn.rotation_euler, "z", -.35 + .7 * u + .05 * t)); star = s.glow("glint", (1, .96, .88), 9); glints = []
    for q in range(7): a = rng.random() * TAU; r = k * rng.uniform(.3, .9); e = s.empty((1.1 * r * math.cos(a), r * math.sin(a), .22 + .12 * rng.random())); e.parent = turn; w = rng.uniform(.10, .19); [s.box((0, 0, 0), b, star, parent=e) for b in ((w * 2, .004, .004), (.004, .004, w * 2))]; e.rotation_euler.z = -.3; glints.append((e, rng.random(), rng.uniform(.5, .9)))
    s.on(lambda t, u: [setattr(e, "scale", (max(.001, max(0, math.sin((t * sp + ph) * TAU)) ** 8),) * 3) for e, ph, sp in glints])
    for q in range(9): a = .4 + q * .69; area(s, (3.2 * math.cos(a), 2.2 * math.sin(a) - .6, 2.4 + 1.2 * math.sin(q * 2.1)), (0, 0, .3), 26, ((1, .84, .62), (.55, .74, 1), (1, .52, .70), (.60, 1, .86))[q % 4], .28)
    area(s, (-2.6, -3.2, 3.0), (0, .3, .3), 190, (1, .82, .60), .9); area(s, (3.4, 2.2, 2.2), (0, 0, .4), 90, (.42, .60, 1), .8); area(s, (0, -.4, 4.4), (0, 0, .2), 120, (1, .95, .88), .5); falling(s, 30, (-2.4, 2.4, -2, 1.2, .2, 2.4), s.glow("dustlight", (1, .85, .6), 1), .03, .08, .005); z = 1.35 if s.portrait else 1
    s.pick([([(-1.7, -3.4 * z, 1.75), (-.7, -2.7 * z, 1.35)], [(0, .1, .30), (0, .05, .32)], 34), ([(1.15, -1.45 * z, 1.35), (.35, -1.40 * z, 1.25)], [(0, 0, .36), (0, 0, .38)], 40), ([(2.7, -3.0 * z, .95), (1.5, -3.2 * z, 1.15)], [(0, .3, .50), (0, .2, .42)], 34)])


def _skull(s: Any, loc: tuple, turn: tuple, k: float, bone: Any, dark: Any) -> None:
    r = s.empty((loc[0], loc[1], loc[2] + .035 * k)); r.rotation_euler, r.scale = turn, (k,) * 3; o = s.ball((0, .02, .17), .145, bone, 22, r, .90); o.scale.x, o.scale.y = .90, 1.24
    s.lathe([(.040, -.085), (.062, -.070), (.070, -.02), (.088, .05), (.098, .10), (.090, .15)], bone, (0, -.075, 0), 16, r)          # face and jaw
    for e in (-1, 1): s.ball((e * .050, -.150, .098), .036, dark, 12, r); s.ball((e * .090, -.090, .055), .026, bone, 10, r); o = s.ball((e * .050, -.150, .142), .030, bone, 10, r); o.scale.z = .45
    s.lathe([(.017, 0), (.003, .048)], dark, (0, -.155, .022), 8, r); s.box((0, -.140, -.034), (.094, .02, .007), dark, parent=r); [s.box((-.042 + q * .012, -.142, z), (.009, .012, .020), bone, parent=r) for q in range(8) for z in (-.021, -.048)]


def bone_lake(s: Any) -> None:
    """A small green lake in a bowl of snow, five thousand metres up; at its edge the ice gives back what it kept."""
    s.sky(s.p.get("sky", "day"), fog=.0045); rng = s.rng; rock, bone, old, dark = s.mat("scree", (.22, .19, .17), rough=.95, vary=.4, scale=.8, bump=.9), s.mat("bone", (.58, .54, .45), rough=.65, vary=.3, scale=7, bump=.35), s.mat("oldbone", (.40, .34, .25), rough=.75, vary=.35, scale=7, bump=.4), s.mat("socket", (.025, .018, .014))
    def land(x: float, y: float) -> float:
        d = math.hypot(x / 1.25, y - 9); rim = max(0, d - 13); return -.9 + .9 * min(1, max(0, (d - 8.2) / 2.2)) + .045 * max(0, d - 10.4) + .022 * rim ** 1.9 * (1 + .35 * math.sin(x * .16 + 1) + .30 * math.sin(math.atan2(y - 9, x) * 7) + .12 * math.sin(math.atan2(y - 9, x) * 19)) * (1 if y > 4 else max(.05, (y + 34) / 38)) + .10 * math.sin(x * 1.3) * math.sin(y * 1.1)
    m = s.mat("scarp", (.17, .15, .14), rough=.95, vary=.4, scale=.6, bump=.9); nt = m.node_tree.nodes; l = m.node_tree.links; bs = nt["Principled BSDF"]; geo, up, at, mx, both = nt.new("ShaderNodeNewGeometry"), nt.new("ShaderNodeSeparateXYZ"), nt.new("ShaderNodeSeparateXYZ"), nt.new("ShaderNodeMixRGB"), nt.new("ShaderNodeMath"); both.operation = "MULTIPLY"; l.new(geo.outputs["Normal"], up.inputs[0]); l.new(geo.outputs["Position"], at.inputs[0])          # snow lies where it is flat and above the shore
    for k, (sock, lo, hi) in enumerate(((up.outputs[2], .62, .84), (at.outputs[2], .16, .42))): q = nt.new("ShaderNodeMapRange"); q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = lo, hi; l.new(sock, q.inputs["Value"]); l.new(q.outputs[0], both.inputs[k])
    old_c = bs.inputs["Base Color"].links[0].from_socket; l.new(both.outputs[0], mx.inputs[0]); l.new(old_c, mx.inputs[1]); mx.inputs[2].default_value = (.82, .87, .94, 1); l.new(mx.outputs[0], bs.inputs["Base Color"]); s.grid(150, 130, 210, 180, m, land, loc=(0, 24, 0))
    s.water(23, 19, (0, 9, -.16), color=(.02, .17, .15), amp=.012, n=90, wl=.7)
    ice = s.mat("ice", (.68, .84, .92), rough=.18, vary=.10, scale=1.5, bump=.2)
    for _ in range(26): a = rng.random() * TAU; r = rng.uniform(3.5, 8.0); w = rng.uniform(.3, 1.1); k = rng.randint(5, 8); q = [(w * rng.uniform(.7, 1.1) * math.cos(TAU * i / k), w * rng.uniform(.7, 1.1) * math.sin(TAU * i / k)) for i in range(k)]; s.mesh("floe", [(x, y, z) for z in (0, .07) for x, y in q], [tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], ice, (r * 1.2 * math.cos(a), 9 + r * math.sin(a), -.14))
    for i in range(260): x, y = rng.uniform(-9, 9), rng.uniform(-5.5, 1.2); w = .04 + .15 * rng.random() ** 2; o = s.ball((x, y, land(x, y) + w * .2), w, rock, 7, squash=rng.uniform(.5, .8)); o.rotation_euler = (rng.random(), rng.random(), rng.random() * 6)
    for x, y, a, tilt, k in ((-.35, -2.55, .35, -.25, 1.25), (.85, -1.7, -.5, .15, 1.15), (-1.75, -1.35, .9, .5, 1.1), (2.3, -2.4, -.9, -.4, 1.1), (-3.1, -2.3, .2, .9, 1.05), (.15, -.55, 2.6, .3, 1.1), (3.6, -.9, -.2, .2, 1.05), (-2.5, -.2, -.4, -.2, 1.05), (1.5, -3.4, .7, 1.2, 1.1)): _skull(s, (x, y, land(x, y) + .02), (tilt, .15 * math.sin(x * 9), a), k, bone if x * 7 % 2 < 1.2 else old, dark)
    for i in range(80):
        x, y = rng.uniform(-4.6, 4.6), rng.uniform(-4.0, .4); a, L, r = rng.random() * TAU, rng.uniform(.22, .46), rng.uniform(.014, .024); z = land(x, y) + .035; m = bone if i % 3 else old; d = Vector((math.cos(a) * L / 2, math.sin(a) * L / 2, rng.uniform(-.03, .05)))
        if i % 4: s.cyl(Vector((x, y, z)) - d, Vector((x, y, z)) + d, r, m, seg=9); [s.ball(tuple(Vector((x, y, z)) + d * e), r * 1.75, m, 8) for e in (-1, 1)]
        else: s.path([(x + .24 * math.cos(a + q * .28), y + .24 * math.sin(a + q * .28), z + .10 * math.sin(math.pi * q / 8)) for q in range(9)], .010, m)          # a rib
    s.torus(.030, .007, s.mat("ring", (.80, .56, .18), rough=.25, metal=1), (.02, -3.12, land(.02, -3.12) + .012), 24, 8)
    if s.p.get("hail"): falling(s, 130, (-7, 7, -6, 9, 0, 9), s.mat("hail", (.85, .92, .97), rough=.2), 9, .6, .045)
    else: falling(s, 110, (-7, 7, -6, 9, 0, 6), s.mat("flake", (.92, .95, 1), rough=.6), .55, .8, .012)
    if s.p.get("people", True): s.person([(-6.6, .2, land(-6.6, .2)), (-6.5, .3, land(-6.5, .3))], (.42, .30, .12), .0, .1, 1.05, still=True)
    area(s, (-4, -7, 4), (0, -1, 0), 120, (1, .88, .74), 2); s.pick([([(-1.3, -5.9, .85), (-.5, -4.9, .72)], [(.1, -1.0, .15), (.3, 3, .5)], 24), ([(7.5, -7.5, 4.6), (4.5, -7.5, 3.6)], [(-1.0, 7, .4), (-1.2, 9, 1.4)], 23), ([(1.55, -4.1, .42), (.75, -3.75, .46)], [(-.3, -2.3, .18), (-.35, -2.2, .22)], 30)])


SCENES = {"salt_mine": salt_mine, "lahore_fort": lahore_fort, "diamond": diamond, "bone_lake": bone_lake}
