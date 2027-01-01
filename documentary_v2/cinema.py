"""Twelve cinematic means, all in our own code and free: procedural noise, fine relief, roughness, contact shade, a real sky, soft
shadows, tracks pressed into the ground, springs, flying sand, light in the haze, motion blur and colour grading.

`desert_drive` is the scene that shows them together. `motion` gives any scene the blur of what moves: the scenes here move by
functions, not by key frames, so the place of everything half a shutter before and after a frame is written down for Blender."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

TAU = math.tau
SHUTTER = .28                     # a little over a quarter of a frame: fast things streak, the ripples of the sand stay readable
SUN = (math.radians(13), math.radians(128))          # height and direction (from +x): low, ahead and to the left of the way

_rng = np.random.default_rng(41); _ANG = _rng.uniform(0, TAU, (256, 256)); _GX, _GY = np.cos(_ANG), np.sin(_ANG)


def noise(x: Any, y: Any) -> Any:
    """Smooth random hills between about -0.7 and 0.7; the same place always gives the same height."""
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = x - i, y - j
    fa, fb = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10); g = lambda p, q: _GX[(i + p) % 256, (j + q) % 256] * (a - p) + _GY[(i + p) % 256, (j + q) % 256] * (b - q)
    return (g(0, 0) * (1 - fa) + g(1, 0) * fa) * (1 - fb) + (g(0, 1) * (1 - fa) + g(1, 1) * fa) * fb


def smooth(a: float, b: float, x: Any) -> Any:
    k = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)


def way(y: Any) -> Any:
    return 3.2 * np.sin(np.asarray(y, float) / 23.0)


def ground(x: Any, y: Any) -> Any:
    """Sand: long dunes with a sharp crest beside the way, a gently rolling and bumpy floor on it."""
    x, y = np.asarray(x, float), np.asarray(y, float); d = np.abs(x - way(y)); u = x / 58 + .35 * noise(x / 90 + 7, y / 90) + y / 210
    ridge = 1 - np.abs(((u % 1) - .62) / np.where((u % 1) > .62, .38, .62)); ridge = ridge ** 1.5 * (.62 + .75 * noise(x / 75 + 3, y / 75 + 9))
    return 15 * np.clip(ridge, 0, None) * smooth(9, 62, d) + 1.5 * noise(x / 26, y / 26) * (.35 + .65 * smooth(5, 25, d)) + .17 * noise(x / 3.1 + 50, y / 3.1) + .06 * noise(x / 1.1, y / 1.1 + 30)


def _nodes(m: Any) -> tuple[Any, Any]:
    m.use_nodes = True; m.node_tree.nodes.clear(); return m.node_tree.nodes, m.node_tree.links


def _node(tree: Any, kind: str, inputs: dict[Any, Any] | None = None, **attrs: Any) -> Any:
    x = tree.nodes.new("ShaderNode" + kind)
    for k, v in attrs.items(): setattr(x, k, v)
    for k, v in (inputs or {}).items():
        if hasattr(v, "is_output"): tree.links.new(v, x.inputs[k])
        else: x.inputs[k].default_value = v
    return x


def _maths(tree: Any, op: str, *v: Any) -> Any:
    return _node(tree, "Math", dict(enumerate(v)), operation=op).outputs[0]


def _between(tree: Any, v: Any, a: float, b: float, lo: float = 0, hi: float = 1) -> Any:
    return _node(tree, "MapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": lo, "To Max": hi}, interpolation_type="SMOOTHSTEP").outputs[0]


def _mix(tree: Any, k: Any, a: Any, b: Any) -> Any:
    return _node(tree, "MixRGB", {0: k, 1: a, 2: b}).outputs[0]


HAZE = (.70, .47, .34, 1)


def sky(s: Any) -> None:
    """An evening sky as a camera sees it: warm at the sun, blue above, and banks of cloud that are lit from the sun's side."""
    import bpy
    w = bpy.data.worlds.new("Evening"); s.scene.world = w; w.use_nodes = True; T = w.node_tree; T.nodes.clear(); el, az = SUN; to = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    at = _node(T, "TexCoord").outputs["Generated"]; at = _node(T, "VectorMath", {0: at}, operation="NORMALIZE").outputs[0]; sep = _node(T, "SeparateXYZ", {0: at}); z = sep.outputs[2]
    near = _node(T, "VectorMath", {0: at, 1: to}, operation="DOT_PRODUCT").outputs["Value"]
    high = _mix(T, _between(T, z, .0, .55), (.72, .42, .30, 1), (.13, .19, .38, 1)); low = _mix(T, _between(T, near, -.2, 1), (.52, .34, .36, 1), (1.0, .52, .24, 1)); base = _mix(T, _between(T, z, .30, -.02), high, low)
    flat = _maths(T, "ADD", _maths(T, "MAXIMUM", z, 0.0), .13); px, py = _maths(T, "DIVIDE", sep.outputs[0], flat), _maths(T, "DIVIDE", sep.outputs[1], flat); clouds = []
    for shift in (0.0, .16):
        v = _node(T, "CombineXYZ", {0: _maths(T, "ADD", px, shift * to[0]), 1: _maths(T, "ADD", _maths(T, "MULTIPLY", py, .42), shift * to[1])}); move = _node(T, "Mapping", {0: v.outputs[0]}); s.on(lambda t, u, m=move: setattr(m.inputs["Location"], "default_value", (t * .012, t * .004, 0)))
        clouds.append(_node(T, "TexNoise", {"Vector": move.outputs[0], "Scale": .85, "Detail": 8, "Roughness": .58, "Distortion": .55}).outputs[0])
    thick = _between(T, clouds[0], .47, .70); lit = _between(T, _maths(T, "SUBTRACT", clouds[0], clouds[1]), -.05, .07)
    cloud = _mix(T, lit, (.34, .23, .32, 1), _mix(T, _between(T, near, -.3, 1), (.86, .50, .42, 1), (1.25, .74, .42, 1))); col = _mix(T, _maths(T, "MULTIPLY", thick, _between(T, z, .02, .16, 0, .92)), base, cloud)
    halo = _maths(T, "MULTIPLY", _maths(T, "POWER", _maths(T, "MAXIMUM", near, 0.0), 26.0), .9); col = _node(T, "MixRGB", {0: 1.0, 1: col, 2: _mix(T, halo, (0, 0, 0, 1), (1.0, .55, .22, 1))}, blend_type="ADD").outputs[0]
    T.links.new(_node(T, "Background", {0: col, 1: .95}).outputs[0], T.nodes.new("ShaderNodeOutputWorld").inputs[0])
    L = bpy.data.lights.new("Sun", "SUN"); L.color, L.energy, L.angle = (1, .68, .43), 6.0, math.radians(2.4); o = s.link(bpy.data.objects.new("Sun", L))
    from mathutils import Vector
    o.rotation_euler = Vector(to).to_track_quat("Z", "Y").to_euler()


def clouds(s: Any, cover: float = 0.0) -> None:
    """Clouds as a camera sees them, for any place under the open sky: heaps with a side that the sun lights and a side in shade, and light around
    the sun. The hour, its colours and the sun itself stay those of the scene. `cover`: 0 broken clouds, 1 a closed sky for rain."""
    from documentary_v2.scenes import SKIES
    name = s.sky_name
    if name not in ("dawn", "day", "gold", "dusk", "night") or not s.scene.world: return
    if not any(x.type == "BACKGROUND" and x.inputs[0].links for x in s.scene.world.node_tree.nodes): return          # a tunnel or a room: no sky is drawn here
    sun_c, _, el, az, zen, hor, *_ = SKIES[name]; el, az = math.radians(el), math.radians(az); to = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)); T = s.scene.world.node_tree
    bg = next(x for x in T.nodes if x.type == "BACKGROUND"); ramp = bg.inputs[0].links[0].from_socket if name == "night" else next(x for x in T.nodes if x.type == "VALTORGB").outputs[0];          # at night the stars stay behind the clouds
    at = _node(T, "VectorMath", {0: _node(T, "TexCoord").outputs["Generated"]}, operation="NORMALIZE").outputs[0]; sep = _node(T, "SeparateXYZ", {0: at}); z = sep.outputs[2]
    near = _node(T, "VectorMath", {0: at, 1: to}, operation="DOT_PRODUCT").outputs["Value"]; flat = _maths(T, "ADD", _maths(T, "MAXIMUM", z, 0.0), .13); px, py = _maths(T, "DIVIDE", sep.outputs[0], flat), _maths(T, "DIVIDE", sep.outputs[1], flat); n = []
    for shift in (0.0, .16):
        v = _node(T, "CombineXYZ", {0: _maths(T, "ADD", px, shift * to[0]), 1: _maths(T, "ADD", _maths(T, "MULTIPLY", py, .55), shift * to[1]), 2: float(s.shot.get("seed", 7) % 97)}); move = _node(T, "Mapping", {0: v.outputs[0]}); s.on(lambda t, u, m=move: setattr(m.inputs["Location"], "default_value", (t * .012, t * .004, 0)))
        n.append(_node(T, "TexNoise", {"Vector": move.outputs[0], "Scale": .85, "Detail": 7, "Roughness": .58, "Distortion": .55}).outputs[0])
    grey = lambda c: tuple(v + (sum(c) / 3 * .8 - v) * .75 * cover for v in c) + (1,); light = grey((1.0, .98, .95) if name == "day" else tuple(min(1.25, .55 * a + .62 * b) for a, b in zip(hor, sun_c))); shade = grey(tuple(.42 * a + .40 * b + .05 for a, b in zip(hor, zen)))
    if name == "night": light, shade = (.085, .115, .19, 1), (.012, .018, .036, 1)          # under the moon
    lit = _between(T, _maths(T, "SUBTRACT", n[0], n[1]), -.05, .07); far = _mix(T, .35, light, shade); cloud = _mix(T, lit, shade, _mix(T, _between(T, near, -.5, .9), far, light)); thick = _between(T, n[0], .50 - .22 * cover, .72 - .24 * cover)
    col = _mix(T, _maths(T, "MULTIPLY", thick, _between(T, z, .01, .16, 0, .88)), ramp, cloud); halo = _maths(T, "MULTIPLY", _maths(T, "POWER", _maths(T, "MAXIMUM", near, 0.0), 26.0), (.10 if name == "night" else .55) * (1 - cover)); col = _node(T, "MixRGB", {0: 1.0, 1: col, 2: _mix(T, halo, (0, 0, 0, 1), (*sun_c, 1))}, blend_type="ADD").outputs[0]
    T.links.new(col, bg.inputs[0])
    for o in s.scene.objects:
        if o.type == "LIGHT" and o.data.type == "SUN" and o.name.startswith("Sun"): o.data.angle = math.radians(2.2 + 10 * cover)          # softer edges of the shadows; hardly any under a closed sky


def _puffs(s: Any, light: tuple[float, float, float], through: tuple[float, float, float]) -> Any:
    """A square that shows a soft heap of dust; its own number gives every one another shape, its alpha how thick it is."""
    import bpy
    m = bpy.data.materials.new("dust"); _nodes(m); T = m.node_tree; uv = _node(T, "TexCoord"); info = _node(T, "ObjectInfo"); r = _node(T, "VectorMath", {0: uv.outputs["Object"]}, operation="LENGTH").outputs["Value"]
    tex = _node(T, "TexNoise", {"Vector": _node(T, "VectorMath", {0: uv.outputs["Object"], 1: _node(T, "CombineXYZ", {0: _maths(T, "MULTIPLY", info.outputs["Random"], 40.0)}).outputs[0]}, operation="ADD").outputs[0], "Scale": 1.7, "Detail": 5, "Roughness": .62}).outputs[0]
    a = _maths(T, "MULTIPLY", _maths(T, "MULTIPLY", _between(T, r, 1.0, .05), _between(T, tex, .30, .72)), info.outputs["Alpha"]); lit = _node(T, "MixShader", {0: .55, 1: _node(T, "BsdfDiffuse", {0: (*light, 1)}).outputs[0], 2: _node(T, "BsdfTranslucent", {0: (*through, 1)}).outputs[0]}).outputs[0]
    T.links.new(_node(T, "MixShader", {0: a, 1: T.nodes.new("ShaderNodeBsdfTransparent").outputs[0], 2: lit}).outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    me = bpy.data.meshes.new("puff"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); return me


def smoke(s: Any) -> None:
    """Rocket, chimney and volcano smoke was made of smooth balls that looked like boulders: each ball becomes a soft puff that faces the camera and moves as the ball did."""
    import bpy
    heaps: dict[str, Any] = {}
    for o in [x for x in bpy.data.objects if x.type == "MESH" and x.data.materials and x.data.materials[0] and x.data.materials[0].name.split(".")[0] in ("puff", "smoke", "steam") and len(x.data.polygons) > 4]:
        m = o.data.materials[0]; c = tuple(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
        if m.name not in heaps: heaps[m.name] = _puffs(s, c, tuple(min(1.0, x * 1.15) for x in c))
        o.data = heaps[m.name]; o.delta_scale = (2.1,) * 3; o.color = (1, 1, 1, .95); o.visible_shadow = False; k = o.constraints.new("COPY_ROTATION"); k.target = s.cam
    if heaps: s.scene.cycles.transparent_max_bounces = max(20, s.scene.cycles.transparent_max_bounces)


def blown(s: Any, amount: float, rng: Any) -> None:
    """Dust that the wind carries over the ground: only where the words speak of dust, sand, wind or digging."""
    import bpy
    from mathutils import Vector
    from documentary_v2.finer import ground_at
    me = _puffs(s, (.62, .50, .38), (.76, .60, .44)); cam = s.cam.location.copy(); look = s.cam.rotation_quaternion @ Vector((0, 0, -1)); side = Vector((look.y, -look.x, 0)).normalized(); s.scene.cycles.transparent_max_bounces = max(48, s.scene.cycles.transparent_max_bounces)
    down = -look.z / max(.05, math.hypot(look.x, look.y)); reach = min(90.0, max(9.0, (cam.z - (g[0].z if (g := ground_at(s, cam.x, cam.y, cam.z + .5)) else 0)) / max(.04, down)))          # where the middle of the picture meets the ground
    for i in range(26):
        d = reach * (.45 + 1.5 * rng.random()); start = cam + Vector((look.x, look.y, 0)) * d + side * rng.uniform(-.8, .8) * d; g = ground_at(s, start.x, start.y, max(8.0, cam.z + .5))
        if not g or g[0].z > cam.z: continue
        o = s.link(bpy.data.objects.new("puff", me)); c = o.constraints.new("COPY_ROTATION"); c.target = s.cam; o.visible_shadow = False; size, life, phase, speed, low = rng.uniform(.8, 2.0) * max(1.0, (d / 13) ** .8), rng.uniform(3.5, 6), rng.random(), rng.uniform(.9, 1.8), g[0].z
        def step(t: float, u: float, o=o, start=start, size=size, life=life, phase=phase, speed=speed, low=low) -> None:
            k = (t / life + phase) % 1; p = start + side * speed * life * (k - .5); r = size * (.6 + .9 * k); o.location = (p.x, p.y, low + r * .30 + .5 * k); o.scale = (r * 1.5, r * .8, r); o.color = (1, 1, 1, .42 * amount * math.sin(math.pi * k))
        s.on(step)


def _haze(T: Any, shader: Any, far: float = 650.0) -> None:
    """The further away, the more of the air's colour."""
    k = _node(T, "CameraData").outputs["View Distance"]; k = _maths(T, "SUBTRACT", 1.0, _maths(T, "EXPONENT", _maths(T, "DIVIDE", k, -far))); em = _node(T, "Emission", {0: HAZE, 1: .85})
    T.links.new(_node(T, "MixShader", {0: _maths(T, "MULTIPLY", k, .92), 1: shader, 2: em.outputs[0]}).outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs[0])


def sand() -> Any:
    """Colour, wind ripples and grain of sand. Where a tyre has pressed it (the mesh says where) the ripples are gone and it is darker."""
    import bpy
    m = bpy.data.materials.new("sand"); _nodes(m); T = m.node_tree; at = _node(T, "NewGeometry").outputs["Position"]; pressed = _node(T, "Attribute", attribute_name="track").outputs["Fac"]
    big = _node(T, "TexNoise", {"Vector": at, "Scale": .11, "Detail": 4}).outputs[0]; fine = _node(T, "TexNoise", {"Vector": at, "Scale": 60, "Detail": 3, "Roughness": .7}).outputs[0]
    bend = _node(T, "TexNoise", {"Vector": at, "Scale": .55, "Detail": 2}).outputs["Color"]; bent = _node(T, "VectorMath", {0: at, 1: _node(T, "VectorMath", {0: bend, 1: (.9, .9, 0)}, operation="MULTIPLY").outputs[0]}, operation="ADD").outputs[0]
    ripple = _node(T, "TexWave", {"Vector": bent, "Scale": .42, "Distortion": 1.5, "Detail": 2, "Detail Scale": 1.4}, wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="SAW").outputs["Fac"]
    ripple = _maths(T, "MULTIPLY", _maths(T, "POWER", ripple, 1.6), _between(T, _node(T, "TexNoise", {"Vector": at, "Scale": .16}).outputs[0], .34, .62, .35, 1)); free = _maths(T, "SUBTRACT", 1.0, pressed)
    h = _maths(T, "ADD", _maths(T, "MULTIPLY", _maths(T, "MULTIPLY", ripple, free), .16), _maths(T, "MULTIPLY", fine, .005)); bump = _node(T, "Bump", {"Strength": 1.0, "Distance": 1.0, "Height": h}).outputs[0]
    col = _mix(T, _between(T, big, .3, .7), (.44, .28, .165, 1), (.58, .40, .25, 1)); col = _mix(T, _maths(T, "MULTIPLY", ripple, .45), col, (.70, .52, .35, 1)); col = _mix(T, _maths(T, "MULTIPLY", fine, .30), col, (.30, .185, .105, 1)); col = _mix(T, _maths(T, "MULTIPLY", pressed, .35), col, (.25, .155, .09, 1))
    b = _node(T, "BsdfPrincipled", {"Base Color": col, "Roughness": _between(T, fine, .3, .7, .72, .98), "Normal": bump}); _haze(T, b.outputs[0]); return m


def paint(name: str, color: tuple[float, float, float], rough: float, metal: float = 0, dirt: float = .6, coat: float = 0) -> Any:
    """Lacquer, metal or rubber that has driven through sand: dust lies thick at the bottom and in patches, and dust does not shine."""
    import bpy
    m = bpy.data.materials.new(name); _nodes(m); T = m.node_tree; at = _node(T, "TexCoord").outputs["Object"]; z = _node(T, "SeparateXYZ", {0: _node(T, "NewGeometry").outputs["Position"]}); own = _node(T, "SeparateXYZ", {0: at}).outputs[2]
    patch = _node(T, "TexNoise", {"Vector": at, "Scale": 5, "Detail": 6, "Roughness": .68}).outputs[0]; grain = _node(T, "TexNoise", {"Vector": at, "Scale": 90, "Detail": 2}).outputs[0]
    k = _maths(T, "MULTIPLY", _between(T, _maths(T, "ADD", patch, _between(T, own, 1.25, .45, 0, .42)), .52, .86), dirt)
    b = _node(T, "BsdfPrincipled", {"Base Color": _mix(T, k, (*color, 1), (.36, .25, .165, 1)), "Metallic": metal, "Roughness": _maths(T, "ADD", _maths(T, "MULTIPLY", k, .55), _maths(T, "ADD", rough, _maths(T, "MULTIPLY", grain, .08))), "Coat Weight": coat, "Coat Roughness": .08,
                                    "Normal": _node(T, "Bump", {"Strength": .25, "Distance": .004, "Height": _maths(T, "ADD", _maths(T, "MULTIPLY", grain, .4), k)}).outputs[0]}); _haze(T, b.outputs[0]); return m


def _solid(s: Any, name: str, outline: list[tuple[float, float]], half: Any, mat: Any, parent: Any, bevel: float = .03) -> Any:
    """A body from its outline seen from the side (y, z); `half` is its half width, which may depend on the height."""
    import bpy
    w = half if callable(half) else (lambda z: half); n = len(outline); v = [(-w(z), y, z) for y, z in outline] + [(w(z), y, z) for y, z in outline]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.validate(); me.materials.append(mat); o = s.link(bpy.data.objects.new(name, me)); o.parent = parent
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    if bevel:
        x = o.modifiers.new("edge", "BEVEL"); x.width, x.segments, x.limit_method, x.angle_limit = bevel, 3, "ANGLE", math.radians(28); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); y = o.modifiers.new("n", "WEIGHTED_NORMAL"); y.keep_sharp = True
    return o


def _pane(s: Any, name: str, pts: list[tuple[float, float, float]], mat: Any, parent: Any) -> Any:
    import bpy
    me = bpy.data.meshes.new(name); me.from_pydata(pts, [], [tuple(range(len(pts)))]); me.materials.append(mat); o = s.link(bpy.data.objects.new(name, me)); o.parent = parent; x = o.modifiers.new("t", "SOLIDIFY"); x.thickness, x.offset = .012, 0; return o


R, AXLE, TRACK = .43, (1.36, -1.36), .80


def _wheel(s: Any, rubber: Any, rim: Any, parent: Any) -> Any:
    """Tyre with blocks of tread, a pressed steel rim with holes and a hub."""
    import bpy
    root = s.empty((0, 0, 0)); root.parent = parent; prof = [(.25, -.12), (.33, -.145), (.395, -.14), (.418, -.10), (.418, .10), (.395, .14), (.33, .145), (.25, .12)]
    def turn(pr: list[tuple[float, float]], mat: Any, seg: int = 40, close: bool = False) -> Any:
        v = [(x, r * math.cos(TAU * k / seg), r * math.sin(TAU * k / seg)) for k in range(seg) for r, x in pr]; n = len(pr); f = [(k * n + i, k * n + i + 1, (k + 1) % seg * n + i + 1, (k + 1) % seg * n + i) for k in range(seg) for i in range(n - 1)]
        me = bpy.data.meshes.new("turned"); me.from_pydata(v, [], f); me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(f)); o = s.link(bpy.data.objects.new("turned", me)); o.parent = root; return o
    turn(prof + [prof[0]], rubber); turn([(.262, -.12), (.262, .12)], rim); v, f = [], []
    for k in range(26):
        for side in (-1, 1):
            a = TAU * (k + .25 * side) / 26; c, d = math.cos(a), math.sin(a); b = len(v)
            for r in (.405, R + .006):
                for x, q in ((.012, -.030), (.148, -.022), (.148, .030), (.012, .022)): v.append((x * side, r * c - q * d, r * d + q * c))
            f += [(b + i, b + (i + 1) % 4, b + 4 + (i + 1) % 4, b + 4 + i) for i in range(4)] + [(b + 4, b + 5, b + 6, b + 7)]
    me = bpy.data.meshes.new("tread"); me.from_pydata(v, [], f); me.materials.append(rubber); s.link(bpy.data.objects.new("tread", me)).parent = root
    for side in (-1, 1):
        turn([(.0, side * .085), (.07, side * .085), (.08, side * .06), (.16, side * .045), (.235, side * .075), (.262, side * .115)], rim)
        for k in range(8):
            a = TAU * k / 8; hole = turn([(0, side * .064), (.026, side * .064)], s.black, 12); hole.location = (0, .165 * math.cos(a), .165 * math.sin(a))
    return root


def car(s: Any) -> tuple[Any, list[Any], Any]:
    """An old four-wheel drive, ready for a long way: (body, wheels, flag). Forward is +y."""
    import bpy
    blue, white, dark = paint("lacquer", (.030, .095, .17), .20, .1, .60, .7), paint("cream", (.74, .72, .66), .28, 0, .5, .5), paint("trim", (.022, .022, .024), .55, 0, .55); s.black = dark; glass, steel, rubber, rim = paint("glass", (.012, .016, .02), .04, 0, .35, 1), paint("steel", (.28, .28, .29), .42, .8, .7), paint("rubber", (.018, .017, .016), .82, 0, .72), paint("rim", (.60, .60, .58), .38, .4, .5)
    body = s.empty((0, 0, 0)); arc = lambda y: [(y + .56 * math.cos(a), .50 + .53 * math.sin(a)) for a in np.linspace(0.12, math.pi - .12, 9)]
    low = [(2.10, .60), (2.14, .98), (2.04, 1.13), (.86, 1.19), (-2.02, 1.19), (-2.10, 1.10), (-2.10, .60)] + list(reversed(arc(AXLE[1]))) + list(reversed(arc(AXLE[0]))); _solid(s, "hull", low, lambda z: .87 if z < 1.12 else .84, blue, body, .035)
    wide = lambda z: .83 - max(0.0, z - 1.17) * .17; _solid(s, "cabin", [(.80, 1.17), (.26, 1.80), (-1.94, 1.80), (-2.02, 1.17)], wide, blue, body, .03); _solid(s, "top", [(.24, 1.80), (.10, 1.875), (-1.84, 1.875), (-1.96, 1.80)], .75, white, body, .03); _solid(s, "under", [(1.95, .52), (1.95, 1.08), (-2.0, 1.08), (-2.0, .52)], .62, dark, body)
    for side in (-1, 1):
        q = lambda y, z: (side * (wide(z) + .008), y, z)
        for a, b, c, d in ((.60, -.18, -.18, .19), (-.27, -1.04, -1.04, -.27), (-1.13, -1.86, -1.83, -1.13)): _pane(s, "pane", [q(a, 1.26), q(b, 1.26), q(c, 1.72), q(d, 1.72)], glass, body)
        for y in AXLE:
            pts = [(side * .885, y + .575 * math.cos(a), .50 + .55 * math.sin(a)) for a in np.linspace(-.02, math.pi + .02, 14)]; s.path(pts, .045, dark).parent = body
        s.box((side * .878, -.05, 1.03), (.012, 4.0, .055), white, parent=body); s.box((side * .92, 0, .52), (.18, 1.55, .05), steel, parent=body); s.box((side * .98, .72, 1.34), (.17, .07, .15), dark, parent=body); s.cyl((side * .84, .70, 1.24), (side * .97, .72, 1.32), .02, dark, seg=8, parent=body)
        for y in (.05, -.92): s.box((side * .885, y - .02, 1.12), (.02, .13, .028), steel, parent=body)
        lamp = s.lathe([(0, .03), (.10, .02), (.115, 0), (.115, -.05)], s.glow("lamp", (1, .87, .62), 26), (side * .60, 2.15, .90), 24, body); lamp.rotation_euler = (-math.pi / 2, 0, 0); s.torus(.125, .02, steel, (side * .60, 2.15, .90), 32, 8, body).rotation_euler = (math.pi / 2, 0, 0)
        s.box((side * .74, -2.12, .98), (.13, .03, .24), s.glow("tail", (1, .05, .02), 5), parent=body); s.box((side * .74, -2.125, .80), (.13, .03, .08), s.glow("blink", (1, .45, .05), 2), parent=body)
        s.box((side * .55, -2.16, .44), (.30, .02, .26), dark, parent=body)
    _pane(s, "screen", [(-.70, .752, 1.245), (.70, .752, 1.245), (.66, .335, 1.735), (-.66, .335, 1.735)], glass, body); _pane(s, "rear", [(-.66, -2.018, 1.28), (.66, -2.018, 1.28), (.62, -1.963, 1.72), (-.62, -1.963, 1.72)], glass, body)
    for k in range(9): s.box((-.36 + k * .09, 2.145, .90), (.03, .03, .20), steel, parent=body)
    s.box((0, 2.22, .60), (1.72, .16, .17), steel, parent=body); s.box((0, -2.20, .60), (1.70, .15, .16), steel, parent=body); s.path([(-.55, 2.28, .55), (-.50, 2.34, 1.05), (.50, 2.34, 1.05), (.55, 2.28, .55)], .032, dark).parent = body
    s.path([(.90, .95, 1.12), (.92, .80, 1.35), (.84, .42, 1.86), (.84, .42, 1.98), (.84, .52, 2.02)], .035, dark).parent = body
    for z in (1.93, 2.06): s.path([(-.72, .1, z), (.72, .1, z), (.72, -1.88, z), (-.72, -1.88, z), (-.72, .1, z)], .016, dark).parent = body
    for y in np.linspace(.1, -1.88, 6):
        for a, b in (((-.72, y, 1.93), (.72, y, 1.93)), ((-.72, y, 1.88), (-.72, y, 2.06)), ((.72, y, 1.88), (.72, y, 2.06))): s.cyl(a, b, .012, dark, seg=8, parent=body)
    s.box((-.28, -.55, 2.07), (.72, .85, .24), paint("canvas", (.17, .16, .09), .9, 0, .5), parent=body); s.cyl((-.55, -1.35, 2.08), (.30, -1.35, 2.08), .15, paint("roll", (.33, .06, .035), .9, 0, .4), seg=20, parent=body)
    for x in (.36, .56): s.box((x, -.45, 2.10), (.16, .34, .32), paint("can", (.05, .12, .06), .5, 0, .5), parent=body)
    s.box((0, .16, 2.03), (1.02, .06, .08), s.glow("bar", (1, .9, .7), 9), parent=body); wheels = []
    for y in AXLE:
        for side in (-1, 1): w = _wheel(s, rubber, rim, None); w["at"] = (side * TRACK, y); wheels.append(w)
    spare = _wheel(s, rubber, rim, body); spare.location, spare.rotation_euler = (.12, -2.30, 1.12), (0, 0, math.pi / 2); spare.scale = (.8, .92, .92)
    s.cyl((-.78, -1.98, 1.15), (-.80, -2.02, 2.75), .009, dark, seg=6, parent=body); me = bpy.data.meshes.new("flag"); n = 10; me.from_pydata([(0, -.42 * i / n, z * (1 - .75 * i / n)) for i in range(n + 1) for z in (-.13, .13)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]); me.materials.append(paint("cloth", (.72, .10, .02), .8, 0, .2)); flag = s.link(bpy.data.objects.new("flag", me)); flag.parent, flag.location = body, (-.80, -2.02, 2.60)
    for o in bpy.data.objects:
        if o.name.startswith("box") and not o.modifiers: x = o.modifiers.new("edge", "BEVEL"); x.width, x.segments = .012, 2
    return body, wheels, flag


class Ride:
    """The way of the car, worked out once: where it is, how the four springs work on the bumpy sand."""

    def __init__(self, start: float, speed: float, seconds: float) -> None:
        self.start, self.speed, self.dt = start, speed, 1 / 240; n = int((seconds + 4.5) / self.dt); t = np.arange(n) * self.dt - 2.5; y = start + speed * t; self.t0 = t[0]
        wheel = lambda side, a: self.under(way(y) + side * TRACK, y + a); f, b = .5 * (wheel(-1, AXLE[0]) + wheel(1, AXLE[0])), .5 * (wheel(-1, AXLE[1]) + wheel(1, AXLE[1])); left, right = .5 * (wheel(-1, AXLE[0]) + wheel(-1, AXLE[1])), .5 * (wheel(1, AXLE[0]) + wheel(1, AXLE[1]))
        self.z, self.pitch, self.roll = self.spring((f + b) / 2, 1.5, .22), self.spring((f - b) / 2.72, 1.7, .24), self.spring((left - right) / (2 * TRACK), 1.9, .26)

    @staticmethod
    def under(x: Any, y: Any) -> Any:
        """A tyre spans the small ripples: the height it feels is a mean over its footprint, pressed in a little."""
        return sum(ground(x, y + d) for d in (-.18, -.09, 0, .09, .18)) / 5 - .045

    def spring(self, goal: Any, hertz: float, damping: float) -> Any:
        w = TAU * hertz; x, v, out = float(goal[0]), 0.0, np.empty(len(goal))
        for i, g in enumerate(goal): v += self.dt * (w * w * (g - x) - 2 * damping * w * v); x += self.dt * v; out[i] = x
        return out

    def at(self, line: Any, t: float) -> float:
        k = (t - self.t0) / self.dt; i = int(k); return float(line[i] + (line[i + 1] - line[i]) * (k - i))


def dust(s: Any, ride: Ride, amount: float = 1.0) -> None:
    """Sand thrown up by the tyres: soft clouds that grow, drift and thin out, and single grains that fall back."""
    import bpy
    m = bpy.data.materials.new("dust"); _nodes(m); T = m.node_tree; uv = _node(T, "TexCoord"); info = _node(T, "ObjectInfo"); at = _node(T, "VectorMath", {0: uv.outputs["Object"], 1: info.outputs["Random"]}, operation="ADD").outputs[0]
    r = _node(T, "VectorMath", {0: uv.outputs["Object"]}, operation="LENGTH").outputs["Value"]; tex = _node(T, "TexNoise", {"Vector": _node(T, "VectorMath", {0: at, 1: _node(T, "CombineXYZ", {0: _maths(T, "MULTIPLY", info.outputs["Random"], 40.0)}).outputs[0]}, operation="ADD").outputs[0], "Scale": 1.7, "Detail": 5, "Roughness": .62}).outputs[0]
    a = _maths(T, "MULTIPLY", _maths(T, "MULTIPLY", _between(T, r, 1.0, .05), _between(T, tex, .30, .72)), info.outputs["Alpha"]); lit = _node(T, "MixShader", {0: .55, 1: _node(T, "BsdfDiffuse", {0: (.66, .49, .36, 1)}).outputs[0], 2: _node(T, "BsdfTranslucent", {0: (.80, .59, .42, 1)}).outputs[0]}).outputs[0]
    lit = _node(T, "AddShader", {0: lit, 1: _node(T, "Emission", {0: (.72, .50, .36, 1), 1: .10}).outputs[0]}).outputs[0]; T.links.new(_node(T, "MixShader", {0: a, 1: T.nodes.new("ShaderNodeBsdfTransparent").outputs[0], 2: lit}).outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    me = bpy.data.meshes.new("puff"); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); LIFE, GAP = 2.5, .085; n = int(LIFE / GAP); rnd = np.random.default_rng(5).uniform(-1, 1, (997, 6))
    for lane, (side, axle, k) in enumerate(((-1, AXLE[1], 1.0), (1, AXLE[1], 1.0), (-1, AXLE[0], .5), (1, AXLE[0], .5))):
        for i in range(n if lane < 2 else n // 2):
            o = s.link(bpy.data.objects.new("puff", me)); c = o.constraints.new("COPY_ROTATION"); o.visible_shadow = lane < 2 and i % 2 == 0; life = LIFE if lane < 2 else LIFE / 2
            def step(t: float, u: float, o=o, i=i, side=side, axle=axle, k=k, life=life, lane=lane, count=(n if lane < 2 else n // 2)) -> None:
                gap = life / count; born = math.floor((t - i * gap) / life) * life + i * gap; age = t - born; q = rnd[(int(round(born / gap)) * 4 + lane) % 997]; y = ride.start + ride.speed * born + axle - .25; x = float(way(y)) + side * TRACK; grow = (age / life) ** .6
                o.location = (x + side * .5 * age * (1 + .5 * q[0]) + .55 * age, y + 2.6 * (1 - math.exp(-1.5 * age)) * (1 + .3 * q[1]), float(ground(x, y)) + .15 + (.55 + .25 * q[2]) * grow + .32 * age); r = (.26 + 1.75 * grow * (1 + .25 * q[3])) * (.6 + .4 * k); o.scale = (r, r, r); o.color = (1, 1, 1, amount * k * .62 * min(1, age / .10) * (1 - age / life) ** 1.4)
            s.on(step)
    grain = bpy.data.meshes.new("grain"); grain.from_pydata([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]); grain.materials.append(s.mat("grain", (.62, .37, .18), rough=.9))
    for i in range(int(150 * amount)):
        o = s.link(bpy.data.objects.new("grain", grain)); size = .004 + .007 * abs(rnd[i][5]) ** 2; o.scale = (size, size, size); o.visible_shadow = False
        def fly(t: float, u: float, o=o, i=i) -> None:
            life = .75; phase = i / 150 * life; born = math.floor((t - phase) / life) * life + phase; age = t - born; q = rnd[(int(round(born / life * 150)) + i) % 997]; side = 1 if i % 2 else -1; y = ride.start + ride.speed * born + AXLE[1] - .3; x = float(way(y)) + side * TRACK; z = .1 + (2.6 + 1.3 * q[0]) * age - 4.9 * age * age
            o.location = (x + side * (.5 + .9 * abs(q[1])) * age, y + (2.4 + 2.5 * q[2]) * age, float(ground(x, y)) + max(-.05, z))
        s.on(fly)


def sands(s: Any, ride: Ride) -> None:
    """The whole desert, and along the way a fine strip of ground that the tyres press in as they roll over it."""
    import bpy
    m = sand(); lo, hi = ride.start - 60, ride.start + 620
    def sheet(name: str, X: Any, Y: Any, Z: Any) -> Any:
        h, w = X.shape; me = bpy.data.meshes.new(name); me.vertices.add(h * w); me.vertices.foreach_set("co", np.stack([X, Y, Z], -1).astype("f4").ravel()); k = np.arange(h * w).reshape(h, w); f = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel().astype("i4")); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(len(f), dtype="i4") * 4); me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.materials.append(m); me.update(calc_edges=True); me.attributes.new("track", "FLOAT", "POINT"); return s.link(bpy.data.objects.new(name, me))
    off = np.sinh(np.linspace(-5.2, 5.2, 300)) * 4.2; ys = np.concatenate([np.linspace(lo - 420, lo, 90)[:-1], lo + (hi - lo) * np.linspace(0, 1, 620) ** 1.6]); D, Y = np.meshgrid(off, ys); X = D + way(Y); a, b = ride.start - 34, ride.start + ride.speed * s.frames / s.fps + 60; inner = smooth(a + 3, a + 6, Y) * (1 - smooth(b - 6, b - 3, Y)); Z = ground(X, Y) - .5 * (1 - smooth(2.6, 3.3, np.abs(D))) * inner; sheet("sands", X, Y, Z)
    rows = int((b - a) / .085); off = np.linspace(-3.8, 3.8, 190); D, Y = np.meshgrid(off, np.linspace(a, b, rows)); X = D + way(Y); base = ground(X, Y) - .06 * smooth(3.4, 3.8, np.abs(D)) - .4 * (1 - smooth(a, a + 3, Y) * (1 - smooth(b - 3, b, Y))); strip = sheet("strip", X, Y, base)
    d = np.abs(np.abs(D) - TRACK) + .018 * noise(X * 3, Y * 3); pressed = 1 - smooth(.105, .175, d); lug = .5 + .5 * np.sign(np.sin(Y * TAU / .19 + np.sign(np.abs(D) - TRACK) * 1.4)); berm = np.exp(-((d - .215) / .055) ** 2); soft = .5 + .5 * noise(X * 1.3, Y * 1.3 + 5)
    cut = -(.080 + .020 * lug) * pressed + (.045 + .05 * soft) * berm; co = np.stack([X, Y, base], -1).astype("f4")
    def press(t: float, u: float) -> None:
        front = ride.start + ride.speed * t + AXLE[0]; done = 1 - smooth(front - .16, front + .10, Y); co[..., 2] = base + cut * done; strip.data.vertices.foreach_set("co", co.ravel()); strip.data.attributes["track"].data.foreach_set("value", (pressed * done).astype("f4").ravel()); strip.data.update()
    s.on(press); bush, dry = paint("bush", (.075, .085, .035), .9, 0, .25), paint("dry", (.30, .22, .10), .9, 0, .3)
    for i in range(70):          # thorn bushes and dry tufts: clumps of thin leaves
        y = s.rng.uniform(ride.start - 10, ride.start + 170); side = s.rng.choice((-1, 1)); x = float(way(y)) + side * (4.2 + s.rng.random() ** 2 * 60); big = i % 3 == 0; size = s.rng.uniform(.5, 1.1) if big else s.rng.uniform(.18, .4); v, f = [], []
        for k in range(420 if big else 60):
            p, q = s.rng.uniform(0, TAU), s.rng.random() ** .5; h = s.rng.uniform(.05, 1) * math.sqrt(max(0, 1 - q * q * .8)); e = [q * math.cos(p) * (1 if big else .25 + h * .6), q * math.sin(p) * (1 if big else .25 + h * .6), h * .8]; w = .05 if big else .025; g, c = s.rng.uniform(0, TAU), len(v)
            v += [(size * (e[0] + w * math.cos(g)), size * (e[1] + w * math.sin(g)), size * e[2]), (size * (e[0] - w * math.cos(g)), size * (e[1] - w * math.sin(g)), size * (e[2] - (0 if big else .3))), (size * (e[0] + .03), size * e[1], size * (e[2] + (.10 if big else .35)))]; f.append((c, c + 1, c + 2))
        me = bpy.data.meshes.new("bush"); me.from_pydata(v, [], f); me.materials.append(bush if big else dry); s.link(bpy.data.objects.new("bush", me)).location = (x, y, float(ground(x, y)) - .04)


def fort(s: Any, y: float, x: float) -> None:
    """Round bastions in a row, like the desert fort of Derawar in Cholistan."""
    brick = paint("brick", (.30, .185, .12), .9, 0, .5); base = float(ground(x, y)) - 5
    for side, (dx, dy) in enumerate(((1, 0), (0, 1))):
        for i in range(11): px, py = x + dx * i * 9, y + dy * i * 9 + (0 if side == 0 else 0); s.lathe([(4.2, 0), (3.7, 24), (4.1, 24.5), (4.1, 26.5), (0, 26.5)], brick, (px, py, base), 22)
        s.box((x + 45 * dx, y + 45 * dy, base + 11), (90 if dx else 3, 90 if dy else 3, 22), brick)


def motion(s: Any, frame: int) -> None:
    """Motion blur for scenes that move by functions: write the place of everything at the shutter's opening and closing as two keys."""
    import bpy
    r = s.scene.render; r.use_motion_blur, r.motion_blur_shutter = True, 1.0; r.motion_blur_position = "START"; objs = [o for o in bpy.data.objects if o.type in ("MESH", "EMPTY", "CAMERA", "LIGHT", "CURVE")]
    for o in objs: o.animation_data_clear()
    turn = {o: "rotation_quaternion" if o.rotation_mode == "QUATERNION" else "rotation_euler" for o in objs}; look = lambda: {o: (o.location.copy(), getattr(o, turn[o]).copy(), o.scale.copy()) for o in objs}; s.update(frame - SHUTTER / 2); a = look(); s.update(frame + SHUTTER / 2); b = look(); s.update(frame); s.scene.frame_set(1); jumped = 6.0
    for o in objs:
        if a[o] == b[o] or (a[o][0] - b[o][0]).length > jumped: continue          # what stands still, or a cloud that has just begun again somewhere else
        for i, name in enumerate(("location", turn[o], "scale")):
            if a[o][i] == b[o][i]: continue
            if name == "rotation_quaternion": b[o][i].make_compatible(a[o][i])
            for f, v in ((1, a[o][i]), (2, b[o][i])): setattr(o, name, v); o.keyframe_insert(name, frame=f)
    try: curves = [c for o in objs if o.animation_data and o.animation_data.action for c in _curves(o)]
    except Exception: curves = []
    for c in curves:
        for k in c.keyframe_points: k.interpolation = "LINEAR"
    s.scene.frame_set(1); bpy.context.view_layer.update()


def _curves(o: Any) -> list[Any]:
    act = o.animation_data.action
    if hasattr(act, "fcurves"): return list(act.fcurves)
    return [c for lay in act.layers for st in lay.strips for bag in st.channelbags for c in bag.fcurves]


def desert_drive(s: Any) -> None:
    """A four-wheel drive crosses the dunes at evening. `cam`: 0 behind and low, 1 beside the wheels, 2 from the front, 3 from above."""
    import bpy
    cam = s.shot.get("cam", 0); speed = 13.5; ride = Ride(s.p.get("start", 20.0 + 70 * cam), speed, s.frames / s.fps); s.fog, s.fog_density = HAZE[:3], .002; sky(s); sands(s, ride); body, wheels, flag = car(s); fort(s, ride.start + 210, -62) if s.p.get("fort", True) else None; dust(s, ride, s.p.get("dust", 1.0))
    slope = lambda y: float(way(y + .5) - way(y - .5)); wave = np.array([v.co[:] for v in flag.data.vertices], dtype="f4")
    def drive(t: float, u: float) -> None:
        y = ride.start + speed * t; x = float(way(y)); yaw = -math.atan(slope(y)); z, p, r = ride.at(ride.z, t), ride.at(ride.pitch, t), ride.at(ride.roll, t); body.location = (x, y, z + .02); body.rotation_euler = (math.atan(p) * 1.15, math.atan(r) * 1.2, yaw)
        for w in wheels:
            side, a = w["at"]; wx, wy = x + side * math.cos(yaw) - a * math.sin(yaw), y + a * math.cos(yaw) + side * math.sin(yaw); w.location = (wx, wy, float(Ride.under(wx, wy)) + R); w.rotation_mode = "ZYX" if False else "XYZ"; w.rotation_euler = (-(y / R) % TAU + TAU * 0, 0, yaw - (.6 * (slope(y + 3) - slope(y)) if a > 0 else 0))
        now = wave.copy(); k = -now[:, 1] / .42; now[:, 0] += .06 * k * np.sin(t * 21 - k * 7); now[:, 2] += .03 * k * np.sin(t * 17 - k * 5); flag.data.vertices.foreach_set("co", now.ravel()); flag.data.update()
    s.on(drive); c = bpy.data.cameras.new("Cam"); o = s.link(bpy.data.objects.new("Cam", c)); s.scene.camera = o; s.cam = o; c.clip_end = 2000; c.lens = (30, 38, 46, 30)[cam]; from mathutils import Vector
    def film(t: float, u: float) -> None:
        y = ride.start + speed * t; x = float(way(y)); wob = lambda k: .5 * float(noise(t * 2.1 + k, k * 3.7)); e = u * u * (3 - 2 * u)
        eye, to = (((x + 3.4 - 2.4 * e, y - 9.6 + 1.2 * e, 2.0 + .7 * e), (x - .4, y + 2.2, .85)), ((x + 7.0, y - 2.2 + 2.6 * e, .85), (x, y + .1 + .3 * e, .95)), ((x + 3.6 - 1.8 * e, y + 7.4 - 1.3 * e, .95), (x + .1, y + .6, .95)), ((x + 7 - 3 * e, y - 13 - 3 * e, 4.2 + 3.4 * e), (x - 2.5, y + 9, 1.5)))[cam]
        back = 1.55 if s.portrait else 1.0; eye = tuple(b + (a - b) * back for a, b in zip(eye, to)); base = ride.at(ride.z, t) * .75 + .25 * float(ground(x, y)); eye, to = Vector(eye), Vector(to); eye.z += base; to.z += base; eye.z = max(eye.z, float(ground(eye.x, eye.y)) + .38); eye += Vector((wob(1), wob(2), wob(3))) * .07; o.location = eye; o.rotation_euler = (to - eye).to_track_quat("-Z", "Y").to_euler()
        c.dof.focus_distance = (Vector((x, y, eye.z)) - eye).length
    s.late.append(film); c.dof.use_dof, c.dof.aperture_fstop = True, (2.8, 2.8, 2.4, 5.6)[cam]; film(0, 0); s.scene.cycles.transparent_max_bounces = 128; s.scene.view_settings.exposure = float(s.p.get("exposure", .15))
    if cam == 2:          # headlights in the flying sand: a thin haze that light can be seen in
        for side in (-1, 1):
            L = bpy.data.lights.new("beam", "SPOT"); L.energy, L.color, L.spot_size, L.spot_blend, L.shadow_soft_size = 420, (1, .86, .62), math.radians(34), .8, .06; q = s.link(bpy.data.objects.new("beam", L)); q.parent, q.location, q.rotation_euler = body, (side * .60, 2.24, .90), (math.radians(86), 0, side * .02)
        m = bpy.data.materials.new("air"); _nodes(m); T = m.node_tree; T.links.new(_node(T, "VolumeScatter", {0: (1, .80, .58, 1), "Density": .010, "Anisotropy": .55}).outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"]); air = s.box((0, 0, 0), (30, 34, 9), m); s.on(lambda t, u: setattr(air, "location", (float(way(ride.start + speed * t)), ride.start + speed * t + 6, 2.5 + ride.at(ride.z, t)))); s.scene.cycles.volume_bounces, s.scene.cycles.sample_clamp_direct = 0, 2.5
