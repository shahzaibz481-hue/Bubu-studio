"""Scenes for stories of salt and of old seas: horses that lick a rock, pink salt as we buy it, and a sea that dries up and leaves its salt.
Like every other place they are chosen by the words of the script (places.py), so any later film about these things has them too."""
from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from documentary_v2.scenes_story import _studio, area, falling, lamp, smooth

COATS = ((.125, .050, .022), (.060, .024, .012), (.30, .17, .085), (.26, .25, .235))


def _horse_body() -> Any:
    """One horse with its head lowered, made of many round pieces melted into one skin. It stands along +x, its mouth at (1.60, 0, .60)."""
    if (me := bpy.data.meshes.get("horse")): return me
    b = bmesh.new()
    def ball(c: tuple, r: tuple, tilt: float = 0) -> None: bmesh.ops.create_icosphere(b, subdivisions=3, radius=1, matrix=Matrix.Translation(c) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Diagonal((*r, 1)))
    def limb(pts: list[tuple]) -> None:
        for (p, r), (q, t) in zip(pts, pts[1:]):
            a, c = Vector(p), Vector(q); n = max(2, int((c - a).length / .035))
            for i in range(n + 1): u = i / n; bmesh.ops.create_icosphere(b, subdivisions=2, radius=r + (t - r) * u, matrix=Matrix.Translation(a.lerp(c, u)))
    ball((0, 0, 1.16), (.66, .29, .335)); ball((.48, 0, 1.17), (.33, .245, .36)); ball((-.52, 0, 1.23), (.37, .275, .34)); ball((.40, 0, 1.40), (.30, .10, .14), .15); ball((-.18, 0, 1.06), (.40, .27, .28))
    limb([((.60, 0, 1.26), .225), ((.88, 0, 1.17), .175), ((1.12, 0, 1.05), .135), ((1.27, 0, .99), .115)]); limb([((1.27, 0, .99), .115), ((1.36, 0, .90), .112), ((1.47, 0, .76), .080), ((1.56, 0, .645), .066), ((1.585, 0, .61), .058)]); limb([((1.30, 0, .86), .085), ((1.42, 0, .74), .050), ((1.51, 0, .62), .040)])
    for e in (-1, 1):
        ball((1.345, e * .052, .955), (.05, .03, .035)); limb([((.54, e * .15, 1.02), .135), ((.55, e * .155, .78), .085), ((.555, e * .155, .52), .058), ((.55, e * .155, .46), .048), ((.55, e * .155, .18), .034), ((.56, e * .155, .13), .045), ((.60, e * .155, .07), .050), ((.61, e * .155, .03), .058)])
        ball((-.62, e * .15, 1.03), (.20, .125, .27), .2); limb([((-.58, e * .16, .92), .135), ((-.62, e * .16, .74), .088), ((-.76, e * .16, .54), .060), ((-.765, e * .16, .48), .046), ((-.73, e * .16, .19), .036), ((-.71, e * .16, .13), .046), ((-.67, e * .16, .07), .050), ((-.66, e * .16, .03), .058)])
        limb([((1.245, e * .065, 1.085), .032), ((1.235, e * .085, 1.16), .024), ((1.245, e * .09, 1.21), .006)])
    me = bpy.data.meshes.new("raw"); b.to_mesh(me); b.free(); o = bpy.data.objects.new("raw", me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("melt", "REMESH"); m.mode, m.voxel_size = "VOXEL", .017; m = o.modifiers.new("soft", "SMOOTH"); m.factor, m.iterations = .6, 9
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.name = "horse"; me.use_fake_user = True; bpy.data.objects.remove(o); me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); return me


def _shaded(m: Any) -> None:
    """Lets the material be darker where the skin of this animal is."""
    T = m.node_tree
    if T.nodes.get("points"): return
    b = next(n for n in T.nodes if n.type == "BSDF_PRINCIPLED"); at = T.nodes.new("ShaderNodeAttribute"); at.name, at.attribute_name = "points", "points"; mix = T.nodes.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1; sock = b.inputs["Base Color"]
    if sock.links: T.links.new(sock.links[0].from_socket, mix.inputs[1])
    else: mix.inputs[1].default_value = sock.default_value
    T.links.new(at.outputs["Color"], mix.inputs[2]); T.links.new(mix.outputs[0], sock)


def horse(s: Any, at: tuple, turn: float, coat: int, phase: float, licks: bool = True) -> Any:
    """A horse that stands there: it licks and looks up now and then, its tail swings, its weight shifts."""
    me = _horse_body().copy(); o = s.link(bpy.data.objects.new("horse", me)); o.location, o.rotation_euler = at, (0, 0, turn); c = COATS[coat % 4]; hide = s.mat(f"hide{coat % 4}", c, rough=.60, vary=.30, scale=6, bump=.06); dark = s.mat("points", (.018, .012, .009), rough=.55); me.materials.clear(); me.materials.append(hide); me.materials.append(dark); me.materials.append(s.mat("hoof", (.035, .026, .02), rough=.4))
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); mid = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("center", mid); mid = mid.reshape(-1, 3)
    kind = np.where(mid[:, 2] < .06, 2, 0).astype(np.int32); me.polygons.foreach_set("material_index", kind)
    soft = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1)); shade = np.clip(1 - .82 * soft(1.36, 1.54, V[:, 0]) * (V[:, 2] < .95) - (.85 * soft(.66, .40, V[:, 2]) if coat % 4 != 3 else .45 * soft(.60, .30, V[:, 2])) * (V[:, 0] < 1.0), .08, 1); tint = me.attributes.new("points", "FLOAT", "POINT"); tint.data.foreach_set("value", shade.astype(np.float32)); _shaded(hide)          # dark nose and legs, without an edge
    pivot = np.array((.72, 0, 1.22)); w = np.clip((V[:, 0] - .62) / .55, 0, 1) * (V[:, 2] > .55); w = w * w * (3 - 2 * w); head = s.empty(); head.parent = o; rng = np.random.default_rng(int(phase * 100) + coat)
    def on_head(x: Any) -> Any: x.parent = head; x.matrix_parent_inverse = Matrix.Identity(4); return x
    eye = s.mat("eye", (.010, .006, .005), rough=.08); tongue = s.mat("tongue", (.42, .13, .13), rough=.3)
    lick = on_head(s.ball((1.575, 0, .562), .022, tongue, 12)); lick.scale = (1.5, 1.0, .5)
    def strand(pts: list[Vector], r: float, parent: Any) -> Any:
        cu = bpy.data.curves.new("hair", "CURVE"); cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r, 1; sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
        for q, p in zip(sp.bezier_points, pts): q.co = p; q.handle_left_type = q.handle_right_type = "AUTO"
        sp.bezier_points[-1].radius = .15; h = s.link(bpy.data.objects.new("hair", cu)); cu.materials.append(dark if coat % 4 != 3 else s.mat("greymane", (.13, .125, .12), rough=.6)); h.parent = parent; return h
    for e in (-1, 1): on_head(s.ball((1.362, e * .088, .925), .024, eye, 18)); lid = on_head(s.ball((1.358, e * .084, .934), .030, dark, 16)); lid.scale = (1.15, .8, .8); nose = on_head(s.ball((1.588, e * .040, .648), .015, s.mat("nostril", (.006, .004, .004)), 12)); nose.scale = (.9, .7, 1.25); on_head(strand([Vector((1.600, e * .012, .585)), Vector((1.570, e * .046, .592)), Vector((1.515, e * .060, .640))], .0035, head))
    for i in range(46):          # the mane falls to one side
        u = i / 45; p = Vector((.62 + .66 * u, 0, 1.50 - .09 * u - .30 * u * u)); side = 1 if rng.random() < .85 else -1; h = strand([p, p + Vector((.02, side * .075, -.02)), p + Vector((rng.uniform(-.02, .05), side * (.15 + .03 * rng.random()) * (1 - .25 * u), -.22 - .08 * rng.random()))], .011, head)
    tail = s.empty((-.86, 0, 1.34)); tail.parent = o
    for i in range(26): a = rng.uniform(0, math.tau); d = .035 * rng.random(); strand([Vector((.02, d * math.cos(a), 0)), Vector((-.10, 1.5 * d * math.cos(a), -.13)), Vector((-.14 + d, 2.2 * d * math.cos(a), -.45)), Vector((-.10 + 2 * d, 2.0 * d * math.sin(a), -.82 - .1 * rng.random()))], .011, tail)
    base = np.array((1.585, 0, .58)); own = Matrix.Translation(Vector(pivot)); last = [None]
    def step(t: float, u: float) -> None:
        g = (t * 1.05 + phase) % 1; stroke = math.sin(g * math.tau); rest = smooth(min(1, max(0, (math.sin(t * .55 + phase * 5 + 3.4) - .72) / .2))) if licks else .5 + .3 * math.sin(t * .5 + phase * 6); a = -(.045 * stroke * (1 - rest) + .50 * rest) ; y = .06 * math.sin(t * .6 + phase * 9) * rest
        R = Matrix.Rotation(a, 4, "Y") @ Matrix.Rotation(y, 4, "Z"); M = own @ R @ own.inverted(); head.matrix_local = M
        if last[0] != (a, y): r = np.array(R.to_3x3(), np.float32); W = (V - pivot) @ r.T + pivot; me.vertices.foreach_set("co", (V + (W - V) * w[:, None]).ravel()); me.update(); last[0] = (a, y)
        lick.location = (1.575 + .030 * max(0, math.cos(g * math.tau)) * (1 - rest), 0, .580 - .018 * stroke); lick.scale = (1.5 * (1 - rest) + .01, 1, .5); tail.rotation_euler = (.16 * math.sin(t * 1.3 + phase * 7), .05 * math.sin(t * .9), 0)
    s.on(step); return o


def _rock(s: Any, at: tuple, size: float, mat: Any, seed: int, flat: float = .75) -> Any:
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=4, radius=1); r = np.random.default_rng(seed); cuts = [(Vector(r.normal(size=3)).normalized(), r.uniform(.62, .92)) for _ in range(13)]
    for v in b.verts:
        for n, d in cuts:
            if (x := v.co.dot(n)) > d: v.co -= n * (x - d) * .92
        v.co *= 1 + .02 * math.sin(v.co.x * 11 + seed) * math.cos(v.co.y * 13)
    me = bpy.data.meshes.new("rock"); b.to_mesh(me); b.free(); me.materials.append(mat); o = s.link(bpy.data.objects.new("rock", me)); o.location, o.scale, o.rotation_euler = at, (size, size * .9, size * flat), (0, 0, seed * 1.7); return o


def salt_horses(s: Any) -> None:
    """Dry hills in evening light, a resting army far behind, and horses that lick the pale pink stones."""
    sky = s.p.get("sky", "gold"); s.sky(sky if sky != "night" else "gold", fog=.0035); rng = np.random.default_rng(4); earth = s.mat("dryhill", (.34, .215, .13), rough=.95, vary=.35, scale=.7, bump=.7); pink = s.mat("rocksalt", (.66, .37, .30), rough=.38, vary=.45, scale=2.2, bump=.45); pale = s.mat("rocksalt2", (.74, .55, .48), rough=.34, vary=.35, scale=3, bump=.4)
    def land(x: float, y: float) -> float: far = max(0, y - 16); rough = min(1, max(.12, (math.hypot(x - 1, y - 2) - 6) / 6)); return rough * (.07 * math.sin(x * .7) * math.cos(y * .6) + .035 * math.sin(x * 2.3 + y)) + 1.0 * far ** 1.18 * .16 * (1 + .55 * math.sin(x * .07 + 1.3) + .35 * math.sin(x * .17 + y * .05) + .18 * math.sin(x * .43 - y * .21)) * min(1, .25 + far / 50)
    s.grid(260, 170, 210, 150, earth, land, (0, 50, 0))
    for i, (x, y, z, k) in enumerate(((1.62, .02, .20, .44), (2.15, -.62, .12, .34), (2.35, .85, .22, .52), (1.05, -1.25, .05, .20), (3.4, -.2, .25, .62), (-.2, 2.6, .18, .48), (4.3, 1.9, .5, 1.1), (-3.2, 3.4, .4, .95))): _rock(s, (x, y, z), k, pink if i % 2 == 0 else pale, 3 + i)
    for i in range(60): x, y = rng.uniform(-9, 9), rng.uniform(-3.5, 12); _rock(s, (x, y, land(x, y)), rng.uniform(.03, .13), (pink, pale, earth)[i % 3], 40 + i)
    horse(s, (0, 0, 0), 0, 0, .10); horse(s, (3.75, 1.35, 0), math.radians(168), 3, .46); horse(s, (-.7, 2.75, 0), math.radians(-14), 1, .72, licks=False); horse(s, (-4.6, 5.2, 0), math.radians(25), 2, .31, licks=False)
    cloth = [s.mat(f"tent{i}", c, rough=.95, vary=.15) for i, c in enumerate(((.55, .46, .34), (.42, .14, .09), (.50, .40, .26)))]; pole = s.mat("pole", (.14, .08, .04))
    for i in range(9): x, y, h = -19 + i * 4.9 + rng.uniform(-.8, .8), 19 + (i % 3) * 3.6, rng.uniform(2.0, 2.8); z = land(x, y); s.lathe([(h * .95, 0), (h * .80, h * .45), (.06, h)], cloth[i % 3], (x, y, z - .1), 14); s.cyl((x, y, z + h * .9), (x, y, z + h * 1.35), .035, pole, seg=6)
    for x, y, c, ph in ((-1.9, .9, (.46, .11, .07), .2), (2.9, 4.6, (.52, .44, .32), .6), (-4.4, 8.5, (.30, .24, .16), .1), (5.8, 9.5, (.46, .11, .07), .8)): s.person([(x, y, land(x, y)), (x + 1.2, y - .5, land(x, y))], c, ph, still=True)
    s.cyl((-1.55, .78, .05), (-1.50, .72, 2.55), .016, pole, seg=8); s.lathe([(.001, .26), (.030, .07), (.016, 0)], s.mat("iron", (.45, .42, .38), rough=.35, metal=1), (-1.50, .72, 2.53), 8)
    falling(s, 60, (-6, 7, -2, 8, .1, 3.5), s.glow("dust", (1, .72, .45), .7), .03, .12, .010)
    s.pick([([(1.18, -1.25, .86), (1.30, -.98, .80)], [(1.50, .05, .66), (1.53, .03, .64)], 34), ([(3.9, -4.3, 1.55), (2.6, -4.1, 1.35)], [(1.0, .8, .95), (.9, .8, 1.0)], 30), ([(-7.0, -5.0, 3.2), (-4.6, -4.8, 2.6)], [(1.0, 4.5, 1.3), (1.0, 4.5, 1.5)], 27), ([(3.0, -2.2, .95), (2.7, -2.0, 1.05)], [(1.75, .6, .72), (1.8, .7, .74)], 34)])


def pink_salt(s: Any) -> None:
    """Pink salt as we meet it: a packet on a kitchen table, a lamp that glows, and a pinch that falls on a plate."""
    _studio(s, (.040, .034, .030)); rng = np.random.default_rng(6); wood = s.mat("oak", (.27, .145, .070), rough=.38, vary=.30, scale=5, bump=.08); s.box((0, 0, -.03), (3.2, 1.8, .06), wood); s.box((0, 2.2, .9), (7, .1, 3), s.mat("kitchen", (.30, .255, .205), rough=.9, vary=.12)); [s.box((0, 2.05, z), (5, .3, .04), wood) for z in (.62, 1.10)]
    for i in range(13): s.lathe([(.075, 0), (.085, .06), (.085, .16), (.06, .19), (.06, .22)], s.mat(f"jar{i % 3}", ((.30, .13, .08), (.34, .28, .20), (.13, .20, .19))[i % 3], rough=.3), (-2.0 + i * .33, 2.0, .64 if i % 2 else 1.12), 18)
    salt, pale = s.mat("grain", (.80, .42, .35), rough=.28, vary=.35, scale=14), s.mat("grain2", (.88, .66, .60), rough=.25, vary=.2, scale=14)
    me = bpy.data.meshes.new("grain"); b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.bevel(b, geom=b.edges[:], offset=.16, segments=1); b.to_mesh(me); b.free()
    def grain(p: tuple, size: float, m: Any) -> Any: o = s.link(bpy.data.objects.new("grain", me if me.materials else me)); o.location, o.scale, o.rotation_euler = p, tuple(size * rng.uniform(.7, 1.25, 3)), tuple(rng.uniform(0, 6, 3)); o.data.materials or me.materials.append(salt); o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = m; return o
    def heap(x: float, y: float, z: float, r: float, h: float, n: int, size: float) -> None:
        s.lathe([(r, 0), (r * .6, h * .48), (r * .2, h * .85), (.002, h * .95)], salt, (x, y, z), 30)
        for i in range(n): d = r * math.sqrt(rng.random()) * 1.06; a = rng.uniform(0, math.tau); grain((x + d * math.cos(a), y + d * math.sin(a), z + max(.2 * size, h * max(0, 1 - d / r) ** 1.05)), size * rng.uniform(.6, 1.3), salt if i % 3 else pale)
    bag = s.mat("bag", (.60, .47, .32), rough=.8, vary=.1, scale=3); s.box((-.24, .12, .20), (.26, .12, .40), bag).rotation_euler.z = .10; s.box((-.24, .12, .415), (.262, .05, .035), bag).rotation_euler.z = .10
    lab = s.box((-.233, .0575, .20), (.215, .004, .25), s.mat("paper", (.86, .80, .70), rough=.75)); lab.rotation_euler.z = .10
    def words(text: str, size: float, z: float, c: tuple) -> None:
        cu = bpy.data.curves.new("t", "FONT"); cu.body, cu.size, cu.align_x, cu.align_y = text, size, "CENTER", "CENTER"; from documentary_v2 import flightdeck; cu.font = flightdeck.letters() if hasattr(flightdeck, "letters") else bpy.data.fonts.load(str(__import__("documentary_v2.graphics", fromlist=["x"]).ENGLISH)); o = s.link(bpy.data.objects.new("t", cu)); o.location, o.rotation_euler = (-.2325, .0535, z), (math.pi / 2, 0, .10); cu.materials.append(s.mat(f"ink{text[:3]}", c, rough=.6))
    words("HIMALAYAN", .034, .275, (.36, .07, .05)); words("PINK SALT", .034, .232, (.36, .07, .05)); words("finest rock salt", .0155, .185, (.10, .07, .05))
    s.lathe([(.10, 0), (.16, .008), (.175, .020), (.168, .022), (.11, .010), (0, .009)], s.mat("plate", (.80, .78, .73), rough=.2), (.16, -.14, .0), 48); heap(.16, -.14, .010, .070, .036, 420, .0058); heap(-.16, -.10, 0, .085, .040, 380, .0070)
    for i in range(70): grain((rng.uniform(-.34, .40), rng.uniform(-.30, .02), .003), .0055, salt if i % 2 else pale)
    glowing = s.mat("lamp", (.80, .30, .16), rough=.4, vary=.5, scale=6, bump=.4)
    for x, y, k, e in ((.50, .30, .135, 5.0), (.86, .55, .10, 3.0), (-.78, .50, .11, 3.0)):
        r = _rock(s, (x, y, .045 + k), k, glowing, int(x * 90) % 50, 1.25); N = glowing.node_tree.nodes["Principled BSDF"]; N.inputs["Emission Color"].default_value = (1, .30, .11, 1); N.inputs["Emission Strength"].default_value = 1.15; s.box((x, y, .022), (k * 1.6, k * 1.5, .044), s.mat("base", (.11, .055, .025), rough=.5)); lamp(s, (x, y - k * 1.3, .06 + k), e, (1, .42, .18), .08)
    drops = [(grain((0, 0, 0), .0055, salt), rng.random(), rng.uniform(-.016, .016, 2)) for _ in range(60)]
    def fall(t: float, u: float) -> None:
        for o, ph, (dx, dy) in drops: q = (t / .55 + ph) % 1; o.location = (.16 + dx * (1 + q), -.14 + dy * (1 + q), .36 - .318 * q * q); o.rotation_euler = (q * 9, q * 7, ph * 6)
    s.on(fall); area(s, (-.9, -.9, 1.3), (0, 0, .1), 26, (1, .84, .66), .7); area(s, (1.2, .9, 1.0), (.1, 0, .1), 15, (1, .55, .30), .5); area(s, (.2, -1.6, .7), (0, 0, .2), 5, (.60, .75, 1), 1.2); s.scene.view_settings.exposure = .1
    s.pick([([(-.16, -.74, .27), (-.20, -.60, .25)], [(-.16, .05, .20), (-.20, .05, .205)], 34), ([(.34, -.62, .17), (.25, -.50, .13)], [(.15, -.14, .075), (.16, -.14, .055)], 42), ([(.16, -.55, .32), (.38, -.45, .30)], [(.50, .30, .20), (.55, .32, .20)], 36), ([(-.62, -.48, .09), (-.42, -.50, .10)], [(-.12, -.05, .07), (-.10, -.05, .08)], 36)])


def drying_sea(s: Any) -> None:
    """An old sea under a hard sun: the water sinks, and a crust of pink and white salt comes up in many-sided plates."""
    s.sky(s.p.get("sky", "gold"), fog=.0022); T = (s.frames - 1) / s.fps; rng = np.random.default_rng(9); cells = rng.uniform((-60, -25), (60, 110), (2600, 2)); near = rng.uniform((-9, -12), (9, 12), (420, 2)); cells = np.concatenate([cells[(abs(cells[:, 0]) > 9) | (abs(cells[:, 1]) > 12)], near]); crust = s.mat("crust", (.74, .55, .48), rough=.45, vary=.30, scale=1.2, bump=.35); n, m = 300, 330
    X = np.sign(np.linspace(-1, 1, n)) * np.abs(np.linspace(-1, 1, n)) ** 2.0 * 62; Y = -14 + 124 * np.linspace(0, 1, m) ** 2.1; P = np.stack(np.meshgrid(X, Y), -1).reshape(-1, 2); out = np.empty(len(P), np.float32); tree = __import__("mathutils").kdtree.KDTree(len(cells)); [tree.insert((x, y, 0), i) for i, (x, y) in enumerate(cells)]; tree.balance()
    for i, (x, y) in enumerate(P): a, b = tree.find_n((x, y, 0), 2); e = (b[2] - a[2]); out[i] = .085 * math.exp(-(e / (.16 + .012 * max(0, y))) ** 2) + .05 * math.sin(x * .23 + 1) * math.cos(y * .19)
    dune = .06 * np.clip(Y.repeat(n) - 70, 0, None) ** 1.25 * (1 + .5 * np.sin(P[:, 0] * .11) + .25 * np.sin(P[:, 0] * .31 + 2)); Z = out + dune
    s.mesh("crust", [(float(x), float(y), float(z)) for (x, y), z in zip(P, Z)], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(m - 1) for i in range(n - 1)], crust, smooth=True)
    w = s.water(140, 150, (0, 45, .16), color=(.03, .13, .15), amp=.006, n=70, wl=1.4); start = .15; s.on(lambda t, u: setattr(w, "location", (w.location.x, w.location.y, w.location.z if False else start - .20 * smooth(min(1, .08 + u * .92))))) if hasattr(w, "location") else None
    spark = s.mat("crystal", (.86, .70, .65), rough=.15, vary=.15)
    for i in range(70): x, y = rng.uniform(-5, 5), rng.uniform(-8, 9); k = rng.uniform(.03, .10); o = s.box((x, y, .05 + k * .4), (k, k, k), spark); o.rotation_euler = tuple(rng.uniform(0, 1.5, 3))
    falling(s, 50, (-6, 6, -8, 12, .2, 4), s.glow("haze", (1, .80, .60), .6), .02, .2, .010)
    s.pick([([(-1.2, -12.2, 1.35), (-.6, -10.4, .95)], [(.2, 0, .1), (.4, 2, .2)], 24), ([(4.5, -11, 4.6), (2.5, -9.5, 6.4)], [(0, 6, 0), (0, 9, 0)], 26), ([(.9, -9.1, .42), (.2, -8.7, .34)], [(-.2, -6.6, .08), (-.3, -6, .10)], 30)])


SCENES: dict[str, Any] = {f.__name__: f for f in (salt_horses, pink_salt, drying_sea)}
