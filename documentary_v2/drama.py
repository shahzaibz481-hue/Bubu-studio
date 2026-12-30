"""Acted moments: a person inside an event, and the event itself. Camera, light and movement follow what happens, not a fixed ride.

`cabin` a spacecraft's inside with one actor, `blast` a tank bursts on a ship in space, `control_face` a flight controller hears it.
Tools for every scene: `film` (a camera with a lens that focuses), `hit` (the picture is knocked), `slow` (time stretches).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from mathutils import Vector

from documentary_v2 import actors
from documentary_v2.scenes import TAU, along, smooth
from documentary_v2.scenes_story import _studio, area


def hit(t: float, hits: list[tuple[float, float]]) -> tuple[Vector, float]:
    """How far the camera is thrown, and how it rolls, some time after each blow (second, strength)."""
    v, roll = Vector((0, 0, 0)), 0.0
    for at, k in hits:
        d = t - at
        if d < 0: continue
        e = k * math.exp(-d * 3.6) * min(1, d * 24); v += Vector((math.sin(d * 47), math.sin(d * 39 + 1), math.cos(d * 53))) * e; roll += e * 1.1 * math.sin(d * 31)
    return v, roll


def film(s: Any, eyes: list, looks: list, lens: float = 40, stop: float = 0, focus: Any = None, hits: list | None = None, hand: float = .004) -> None:
    """A camera on a path, held by a person: it breathes, takes the blows, and is sharp only where the story is."""
    import bpy
    c = bpy.data.cameras.new("Cam"); s.cam = s.link(bpy.data.objects.new("Cam", c)); s.scene.camera = s.cam; c.clip_start, c.clip_end, c.sensor_fit, c.sensor_height, c.lens = .02, 4000, "VERTICAL", 20.25, lens * (.74 if s.portrait else 1); E, L = [Vector(x) for x in eyes], [Vector(x) for x in looks]; s.cam.rotation_mode = "QUATERNION"
    if stop: c.dof.use_dof, c.dof.aperture_fstop, c.dof.aperture_blades = True, stop, 7
    def step(t: float, u: float) -> None:
        k = u * .35 + smooth(u) * .65; e, a = along(E, k), along(L, k); d = (a - e).length; e = e + Vector((math.sin(t * 1.3), math.cos(t * 1.7 + 1), math.sin(t * 2.1 + 2) * .7)) * d * hand; throw, roll = hit(t, hits or []); e, a = e + throw * d * .03, a + throw * d * .055
        s.cam.location = e; s.cam.rotation_quaternion = (a - e).to_track_quat("-Z", "Y"); s.cam.rotation_quaternion.rotate(_roll(a - e, roll * .05)); c.dof.focus_distance = (Vector(focus() if callable(focus) else focus or a) - e).length
    s.late.append(step)


def _roll(axis: Vector, a: float) -> Any:
    from mathutils import Quaternion
    return Quaternion(axis.normalized(), a)


def slow(s: Any, clock: Any) -> None:
    """Everything that moves follows another clock; the camera keeps its own time."""
    s.updates = [(lambda t, u, f=f: f(clock(t), clock(t) / max(.01, (s.frames - 1) / s.fps))) for f in s.updates]


# ---------- the inside of a spacecraft
def cabin(s: Any) -> None:
    """The commander in his seat. `jolt`: the second at which the ship is hit (before the shot if negative, never if left out); `mouth`: the shape of his mouth for every frame while he speaks; `cam` 0 comes nearer, 1 is very close."""
    p = s.p; cam = int(s.shot.get("cam", 0)); jolt = p.get("jolt", 1e6); mouth = p.get("mouth"); rng = s.rng; _studio(s, (.006, .008, .012)); late = lambda t: t - jolt
    grey, dark, steel, cloth = s.mat("alu", (.23, .245, .25), rough=.5, metal=.2, vary=.2, scale=5), s.mat("frame", (.045, .05, .055), rough=.55), s.mat("steel", (.50, .52, .54), rough=.3, metal=.9), s.mat("canvas", (.50, .47, .38), rough=.95, vary=.2, scale=14, bump=.3); lamp = {k: s.glow(k, c, 3.2) for k, c in (("amber", (1, .50, .08)), ("white", (.85, .93, 1)), ("green", (.20, 1, .45)))}; red = s.glow("alarm", (1, .05, .02), 0)
    s.box((0, 1.75, 1.4), (4.4, .1, 3.4), grey)          # lockers behind the seat
    for i in range(7):
        for j in range(5):
            x, z = -1.8 + i * .6, .35 + j * .52; s.box((x, 1.64 - .05 * rng.random(), z), (.54, .16, .46), grey if (i * 3 + j) % 4 else cloth); s.box((x + .15, 1.52, z + .13), (.10, .03, .03), steel)
    for i in range(9): x = -1.7 + i * .42 + rng.uniform(-.1, .1); s.path([(x, 1.50, 2.9), (x + rng.uniform(-.1, .1), 1.40, 2.2), (x + rng.uniform(-.25, .25), 1.46, 1.3), (x + rng.uniform(-.2, .2), 1.5, .2)], rng.uniform(.012, .028), rng.choice((dark, cloth, steel)))
    for side in (-1, 1):          # the walls are full of switches
        s.box((side * 1.45, .55, 1.55), (.08, 2.4, 2.6), grey)
        for i in range(9):
            for j in range(9):
                y, z = -.35 + i * .2, .75 + j * .2
                if side < 0 and 2 < i < 7 and 4 < j < 8: continue          # the window is here
                s.box((side * 1.395, y, z), (.03, .15, .13), dark)
                if (i * 5 + j * 3) % 4 == 0: s.box((side * 1.375, y, z), (.02, .10, .035), rng.choice(list(lamp.values())))
                elif (i + j) % 11 == 0: s.box((side * 1.375, y, z), (.02, .11, .07), red)
                else: s.cyl((side * 1.39, y, z), (side * 1.35, y, z + .02), .009, steel, seg=6)
    s.box((0, .55, 2.78), (3.0, 2.4, .1), grey)
    for i in range(12):
        for j in range(4): s.box((-1.2 + i * .22, -.1 + j * .42, 2.71), (.16, .10, .03), dark); (i * 7 + j) % 5 == 0 and s.box((-1.2 + i * .22, -.1 + j * .42, 2.69), (.09, .03, .02), rng.choice(list(lamp.values())))
    s.box((-1.39, .55, 2.02), (.02, .62, .46), outside()); [s.box(c, b, steel) for c, b in (((-1.36, .55, 2.27), (.06, .74, .05)), ((-1.36, .55, 1.77), (.06, .74, .05)), ((-1.36, .21, 2.02), (.06, .05, .5)), ((-1.36, .89, 2.02), (.06, .05, .5)))]
    s.box((0, .30, 1.35), (.62, .10, .95), dark); s.box((0, .28, 1.92), (.34, .10, .22), dark); [s.box((d * .20, .02, 1.18), (.05, .02, .62), s.mat("strap", (.35, .33, .28), rough=.9)) for d in (-1, 1)]
    def play(t: float) -> dict:
        d = late(t); before = d < 0; k = 0 if before else smooth(min(1, d / .22)); back = math.exp(-max(0, d) * 2.4) * math.sin(min(1, max(0, d) / .12) * math.pi / 2); away = 0 if before or mouth else smooth(min(1, max(0, d - p.get("turns", .55)) / .7)); feel = actors.mix(actors.FEELS["calm"], actors.FEELS["shock"], k); feel = actors.mix(feel, actors.FEELS["fear"], smooth(min(1, max(0, d - .8) / .6))) if not mouth else actors.mix(actors.FEELS["fear"], actors.FEELS["resolve"], .35)
        said = mouth[min(len(mouth) - 1, int(t * s.fps))] if mouth else None; nod = 0 if not said else 7 * said.get("JawDrop", 0)
        return {"pose": "standing01", "feel": feel, "mouth": said, "gaze": (-26 * away, 3 * away) if not mouth else (4 * math.sin(t * .9), 1), "blink": max(0, 1 - abs(d - .06) / .09) if 0 <= d < .4 else None,
                "turn": {"neck01": (-10 * back + 3, 0, -10 * away), "head": (-13 * back + 2 - nod, 8 * back, -24 * away), "neck03": (0, 0, -10 * away), "spine03": (-7 * back, 5 * back, -4 * away), "upperarm01.L": (0, -8 * back, 0), "upperarm01.R": (0, 8 * back, 0)}}
    a = actors.Actor(s, p.get("who", "commander"), (0, .12, p.get("seat", .32)), 0, play); s.on(lambda t, u: setattr(a.root, "location", (.008 * math.sin(t * .9), .12 + .02 * math.sin(max(0, late(t)) * 9) * math.exp(-max(0, late(t)) * 4), p.get("seat", .32) + .010 * math.sin(t * 1.1))))
    headset(s, a)
    for i in range(16):          # weightless things: they drift, and fly when the ship is hit
        x, y, z = rng.uniform(-1.1, 1.1), rng.uniform(-.2, 1.2), rng.uniform(1.2, 2.6)
        if abs(x) < .42: x += math.copysign(.45, x)
        o = s.box((x, y, z), ((.13, .004, .17), (.012, .012, .14), (.05, .05, .05), (.09, .03, .05))[i % 4], (s.mat("page", (.86, .85, .80), rough=.9), steel, cloth, dark)[i % 4]); v = Vector([rng.uniform(-1, 1) for _ in range(3)]); w = Vector([rng.uniform(-1, 1) for _ in range(3)]); at = Vector((x, y, z))
        s.on(lambda t, u, o=o, v=v, w=w, at=at: (lambda q: (setattr(o, "location", at + v * (.025 * t + .5 * q)), setattr(o, "rotation_euler", w * (.4 * t + 5 * q))))(1 - math.exp(-1.6 * max(0, late(t))) ))
    face = Vector(a.place("head")) + Vector((0, -.09, .03)); key = area(s, (.95, -1.5, 2.6), face, 34, (1, .90, .78), .7); area(s, (-1.28, .42, 2.05), face, 26, (.50, .68, 1), .5); area(s, (.6, 1.3, 2.6), face + Vector((0, .1, .1)), 20, (.75, .85, 1), .4); alarm = area(s, (1.15, -.35, 1.75), face, 0, (1, .06, .03), .35)
    def lights(t: float, u: float) -> None:
        d = late(t); on = d >= 0; beat = (.5 + .5 * math.sin(d * 11)) ** 1.5 if on else 0; dip = (.25 if (int(d * 22) % 3 == 0) else 1) if on and d < .55 else 1; key.data.energy = 34 * dip * (.62 if on else 1); alarm.data.energy = 15 * beat; red.node_tree.nodes["Emission"].inputs[1].default_value = 14 * beat if on else 0
    s.on(lights); eye = lambda: Vector(a.place("head")) + Vector((0, -.12, .035)); f = face; n = Vector((0, 0, 0)); hits = [(jolt, 1.0), (jolt + .28, .4)] 
    if cam == 1: film(s, [f + Vector((.17, -.62, -.01)), f + Vector((.09, -.47, .0))], [f + Vector((.03, 0, -.015)), f + Vector((.015, 0, -.012))], 50, 2.4, eye, hits, .006)
    else: film(s, [f + Vector((.62, -1.55, .10)), f + Vector((.34, -.98, .03))], [f + Vector((-.10, 0, -.10)), f + Vector((-.05, 0, -.04))], 38, 2.2, eye, hits, .006)


def outside() -> Any:
    """What the small window shows: black space, stars, and the blue Earth far away."""
    import bpy
    from documentary_v2.cinema import _maths, _node, _nodes
    m = bpy.data.materials.new("window"); _nodes(m); T = m.node_tree; at = _node(T, "TexCoord").outputs["Object"]; away = lambda c: _node(T, "VectorMath", {0: at, 1: c}, operation="DISTANCE").outputs["Value"]
    disc = _node(T, "MapRange", {0: away((0, .05, .02)), 1: .135, 2: .128, 3: 0, 4: 1}).outputs[0]; night = _node(T, "MapRange", {0: away((0, .13, .09)), 1: .10, 2: .20, 3: 1, 4: .04}).outputs[0]; cloud = _node(T, "TexNoise", {"Vector": at, "Scale": 17, "Detail": 7, "Distortion": 1.2}).outputs[0]; star = _node(T, "MapRange", {0: _node(T, "TexVoronoi", {"Vector": at, "Scale": 46}).outputs["Distance"], 1: .07, 2: .02, 3: 0, 4: 1.4}).outputs[0]
    earth = _node(T, "MixRGB", {0: _node(T, "MapRange", {0: cloud, 1: .50, 2: .64, 3: 0, 4: 1}).outputs[0], 1: (.02, .12, .50, 1), 2: (.85, .92, 1, 1)}).outputs[0]; full = _node(T, "MixRGB", {0: disc, 1: _node(T, "CombineXYZ", {0: star, 1: star, 2: star}).outputs[0], 2: _node(T, "MixRGB", {0: 1.0, 1: earth, 2: _node(T, "CombineXYZ", {0: night, 1: night, 2: night}).outputs[0]}, blend_type="MULTIPLY").outputs[0]}).outputs[0]
    T.links.new(_node(T, "Emission", {"Color": full, "Strength": 2.4}).outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m


def headset(s: Any, a: Any) -> None:
    """A headset with a microphone, fixed to the head."""
    import bpy
    h = s.empty(); black, foam = s.mat("shell", (.02, .02, .022), rough=.45), s.mat("foam", (.05, .05, .05), rough=1); rest = Vector(a.body.joints[a.body.moves.at["head"]]); v = a.body.parts["body"]["v"]; top = v[:, 2].max(); y = float(rest.y) - .005; wide = .088
    s.path([(wide * math.cos(b) * (1.0 if abs(math.cos(b)) > .5 else 1.02), y + .01, top - .085 + .105 * math.sin(b)) for b in np.linspace(-.15, math.pi + .15, 24)], .007, black).parent = h
    for d in (-1, 1): o = s.lathe([(.001, -.016), (.034, -.014), (.036, .010), (.001, .014)], black, (d * (wide + .003), y + .008, top - .115), 20, h); o.rotation_euler.y = math.pi / 2
    s.path([(-wide - .008, y, top - .12), (-wide - .004, y - .05, top - .165), (-.060, y - .105, top - .195), (-.034, y - .128, top - .196)], .0032, black).parent = h; s.ball((-.032, y - .130, top - .196), .011, foam, 12, h)
    def follow(t: float, u: float) -> None:
        from mathutils import Matrix
        i = a.body.moves.at["head"]; R, P = Matrix(a.R[i].tolist()), Vector(a.P[i]); h.parent = a.root; h.rotation_mode = "QUATERNION"; h.rotation_quaternion = R.to_quaternion(); h.location = P - R @ rest
    s.on(follow)


# ---------- the burst
def fireball(s: Any, at: Vector, born: float, size: float, parent: Any = None) -> None:
    """A burst: gas that glows from white over orange to black smoke while it grows."""
    import bpy
    from documentary_v2.cinema import _maths, _node, _nodes
    m = bpy.data.materials.new("burst"); _nodes(m); T = m.node_tree; c = _node(T, "TexCoord").outputs["Object"]; far = _node(T, "VectorMath", {0: c}, operation="LENGTH").outputs["Value"]; n1 = _node(T, "TexNoise", {"Vector": c, "Scale": 2.3, "Detail": 7, "Roughness": .62, "Distortion": .5}, noise_dimensions="4D"); lump = _maths(T, "ADD", far, _maths(T, "MULTIPLY", _maths(T, "SUBTRACT", .5, n1.outputs[0]), 1.7))
    inside = _node(T, "MapRange", {0: lump, 1: .82, 2: .58, 3: 0, 4: 1}).outputs[0]; dense = _maths(T, "MULTIPLY", inside, 9.0); heat = _node(T, "MapRange", {0: _maths(T, "ADD", lump, _maths(T, "MULTIPLY", n1.outputs[0], .5)), 1: 1.0, 2: .35, 3: 0, 4: 1}).outputs[0]; warm = _maths(T, "MULTIPLY", heat, 1.0)
    ramp = _node(T, "ValToRGB", {0: warm}); e = ramp.color_ramp.elements; e[0].position, e[0].color, e[1].position, e[1].color = .12, (.02, .004, .001, 1), .95, (1, .82, .45, 1); [setattr(e.new(q), "color", k) for q, k in ((.35, (.55, .06, .008, 1)), (.62, (1, .30, .04, 1)))]
    glow = _maths(T, "MULTIPLY", _maths(T, "MULTIPLY", inside, _maths(T, "POWER", warm, 2.2)), 60.0); v = _node(T, "VolumePrincipled", {"Color": (.10, .095, .09, 1), "Density": dense, "Emission Strength": glow, "Emission Color": ramp.outputs[0]}); out = T.nodes.new("ShaderNodeOutputMaterial"); T.links.new(v.outputs[0], out.inputs["Volume"])
    o = s.ball(tuple(at), 1.35, m, 24, parent); L = bpy.data.lights.new("burst", "POINT"); L.color, L.shadow_soft_size = (1, .58, .26), .5; q = s.link(bpy.data.objects.new("burst", L)); q.location = at + Vector((0, -1.2, .3)); q.parent = parent; s.scene.cycles.volume_max_steps, s.scene.cycles.volume_step_rate, s.scene.cycles.volume_bounces = 90, 1.6, 0
    def grow(t: float, u: float) -> None:
        d = t - born; o.hide_render = d < 0; r = size * (1 - math.exp(-3.4 * max(0, d))) + .02; o.scale = (r, r, r); n1.inputs["W"].default_value = d * 1.1; cool = math.exp(-1.9 * max(0, d)); glow.node.inputs[1].default_value = 190 * cool; dense.node.inputs[1].default_value = 10 / max(.35, r) * math.exp(-.55 * max(0, d)); L.energy = 0 if d < 0 else 5200 * math.exp(-3.2 * d)
    s.on(grow)


def plume(s: Any, at: Vector, parent: Any, reach: float = 6.5, wide: float = 2.6, way=(.10, -.55, .83)) -> None:
    """Gas that rushes out of a hole into nothing: thin, bright in the sun, and full of ice that glitters."""
    import bpy
    from documentary_v2.cinema import _maths, _node, _nodes
    hold = s.empty(tuple(at)); hold.parent = parent; hold.rotation_mode = "QUATERNION"; hold.rotation_quaternion = Vector((0, -1, 0)).rotation_difference(Vector(way)); at, parent = Vector((0, 0, 0)), hold
    m = bpy.data.materials.new("vented"); _nodes(m); T = m.node_tree; c = _node(T, "TexCoord").outputs["Object"]; x = _node(T, "SeparateXYZ", {0: c}); go = _maths(T, "MULTIPLY", _maths(T, "SUBTRACT", 1.0, x.outputs[1]), .5); side = _maths(T, "SQRT", _maths(T, "ADD", _maths(T, "MULTIPLY", x.outputs[0], x.outputs[0]), _maths(T, "MULTIPLY", x.outputs[2], x.outputs[2])))
    move = _node(T, "Mapping", {"Vector": c, "Scale": (2.4, 1.5, 2.4)}); n = _node(T, "TexNoise", {"Vector": move.outputs[0], "Scale": 1.7, "Detail": 7, "Roughness": .64, "Distortion": .7}, noise_dimensions="4D"); edge = _node(T, "MapRange", {0: _maths(T, "DIVIDE", side, _maths(T, "ADD", .07, _maths(T, "MULTIPLY", go, .85))), 1: 1.0, 2: .15, 3: 0, 4: 1}).outputs[0]
    body = _maths(T, "MULTIPLY", edge, _node(T, "MapRange", {0: n.outputs[0], 1: .42, 2: .70, 3: 0, 4: 1}).outputs[0]); fade = _maths(T, "POWER", _maths(T, "MAXIMUM", 0, _maths(T, "SUBTRACT", 1.0, go)), 1.4); thick = _maths(T, "MULTIPLY", _maths(T, "MULTIPLY", body, fade), 34.0); v = _node(T, "VolumePrincipled", {"Color": (.90, .95, 1, 1), "Density": thick, "Emission Color": (.55, .70, .90, 1), "Emission Strength": _maths(T, "MULTIPLY", thick, .045), "Anisotropy": .2}); T.links.new(v.outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs["Volume"])
    o = s.box(tuple(at + Vector((0, -reach / 2, 0))), (2, 2, 2), m, parent=parent); o.name = "gas"; o.scale = (wide / 2, reach / 2, wide / 2); s.scene.cycles.volume_max_steps, s.scene.cycles.volume_step_rate, s.scene.cycles.volume_bounces = 90, 1.6, 0
    s.on(lambda t, u: (setattr(n.inputs["W"], "default_value", t * .5), setattr(move.inputs["Location"], "default_value", (0, t * 1.9, 0)))); ice = s.mat("glint", (.92, .96, 1), rough=.12)
    for i in range(170):
        k = s.rng.uniform(.010, .030); q = s.mesh("ice", [(-k, 0, -k), (k, 0, -k * .4), (0, k * .6, k)], [(0, 1, 2)], ice); q.parent = parent; ph, a, b, w = i / 170, s.rng.gauss(0, .26), s.rng.gauss(0, .26), s.rng.uniform(3, 9)
        s.on(lambda t, u, q=q, ph=ph, a=a, b=b, w=w: (lambda g: (setattr(q, "location", at + Vector((a * (.1 + g) * wide, -reach * 1.25 * g, b * (.1 + g) * wide))), setattr(q, "rotation_euler", (w * t, w * .7 * t, w * t * 1.3))))((t * .30 + ph) % 1))


def earth_far(m: Any) -> None:
    """The far Earth gets seas, land and clouds."""
    from documentary_v2.cinema import _node
    T = m.node_tree; b = next(x for x in T.nodes if x.type == "BSDF_PRINCIPLED"); at = _node(T, "TexCoord").outputs["Object"]; land = _node(T, "MapRange", {0: _node(T, "TexNoise", {"Vector": at, "Scale": .42, "Detail": 8, "Roughness": .6}).outputs[0], 1: .53, 2: .56, 3: 0, 4: 1}).outputs[0]; cloud = _node(T, "MapRange", {0: _node(T, "TexNoise", {"Vector": at, "Scale": .75, "Detail": 9, "Roughness": .62, "Distortion": 1.6}).outputs[0], 1: .50, 2: .68, 3: 0, 4: 1}).outputs[0]
    T.links.new(_node(T, "MixRGB", {0: cloud, 1: _node(T, "MixRGB", {0: land, 1: (.012, .07, .28, 1), 2: (.16, .13, .06, 1)}).outputs[0], 2: (.86, .90, .95, 1)}).outputs[0], b.inputs["Base Color"])


def bits(s: Any, at: Vector, born: float, n: int, mats: list, speed: float, parent: Any = None, way=(0, -1, .1), spread: float = .75) -> None:
    """Torn metal and foil fly away, turning. In space nothing falls back."""
    for i in range(n):
        d = (Vector(way) + Vector([s.rng.gauss(0, spread) for _ in range(3)])).normalized() * speed * s.rng.uniform(.25, 1.3); k = s.rng.uniform(.03, .16) * (1.9 if i < 4 else 1); o = s.mesh("shard", [(-k, -k * .7, 0), (k * .9, -k, k * .2), (k * .6, k * .8, 0), (-k * .7, k, -k * .15)], [(0, 1, 2, 3)], mats[i % len(mats)]); o.parent = parent; w = Vector([s.rng.uniform(-7, 7) for _ in range(3)])
        s.on(lambda t, u, o=o, d=d, w=w: (setattr(o, "hide_render", t < born), setattr(o, "location", at + d * max(0, t - born)), setattr(o, "rotation_euler", w * max(0, t - born))))


def sparks(s: Any, at: Vector, born: float, n: int, speed: float, parent: Any = None, way=(0, -1, 0), life: float = 1.6) -> None:
    """Glowing grains drawn out by their own speed; they cool from yellow to red."""
    import bpy
    m = s.glow("spark", (1, .50, .14), 42); L = m.node_tree.nodes["Emission"]
    for i in range(n):
        d = (Vector(way) * .8 + Vector([s.rng.gauss(0, .8) for _ in range(3)])).normalized() * speed * s.rng.uniform(.3, 1.5); o = s.cyl((0, 0, -.5), (0, 0, .5), .5, m, .1, 5); o.parent = parent; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); r, dies = s.rng.uniform(.010, .024), life * s.rng.uniform(.4, 1)
        s.on(lambda t, u, o=o, d=d, r=r, dies=dies: (lambda q: (setattr(o, "hide_render", q <= 0 or q > dies), setattr(o, "location", at + d * q), setattr(o, "scale", (r * (1.3 - q / dies) + .004, r * (1.3 - q / dies) + .004, .06 + .035 * d.length))))(t - born))
    s.on(lambda t, u: setattr(L.inputs[1], "default_value", 42 * math.exp(-.9 * max(0, t - born))))


def blast(s: Any) -> None:
    """The side of the ship bursts open. `at`: the second; after it time slows down, then runs again. `cam` 0 beside the ship, 1 the gas streams out past the lens, 2 far away, very small before the Moon."""
    from documentary_v2 import scenes_story
    import bpy
    cam, at = int(s.shot.get("cam", 0)), s.p.get("at", .5); s.p = {**s.p, "leak": cam > 0}; s.shot = {**s.shot, "cam": 0}; before = set(bpy.data.objects); scenes_story.moon_ship(s); bpy.data.objects.remove(s.cam); s.updates.pop(0)
    hull = next(o for o in bpy.data.objects if o not in before and o.type == "EMPTY"); wound = Vector((-1.6, -1.06, .35)); foil, steel = s.mat("foil", (.86, .52, .12), rough=.3, metal=.9, vary=.25, scale=6, bump=.7), s.mat("steel", (.55, .57, .62), rough=.22, metal=.9)
    [earth_far(m) for m in bpy.data.materials if m.name.startswith("earth")]
    if cam: [setattr(o, "hide_render", True) for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0].name.startswith("gas")]; plume(s, wound, hull)
    if cam == 0:
        hole = s.box((-1.6, -.98, .35), (1.7, .12, .75), s.mat("torn", (.012, .010, .010), rough=.9), parent=hull); s.on(lambda t, u: setattr(hole, "hide_render", t < at)); lid = s.box((-1.6, -1.05, .35), (1.72, .05, .78), s.mat("hull", (.80, .81, .83), rough=.35, metal=.4, vary=.06), parent=hull); s.on(lambda t, u: (lambda d: (setattr(lid, "location", (-1.6 - .5 * d, -1.05 - 3.6 * d, .35 + 1.0 * d)), setattr(lid, "rotation_euler", (3.1 * d, .8 * d, 1.9 * d))))(max(0, t - at)))
        fireball(s, wound + Vector((0, -.55, .1)), at, 2.9, hull); bits(s, wound, at, 46, [foil, steel, foil], 5.5, hull); sparks(s, wound, at, 120, 9.0, hull)
        clock = lambda t: t if t < at + .16 else at + .16 + (t - at - .16) * .30; slow(s, clock); film(s, [(-6.6, -8.2, 1.9), (-4.4, -6.6, 1.0)], [(-3.6, 0, .3), (-3.9, -.3, .3)], 34, 0, None, [(at, .9), (at + .2, .5)], .003)
    elif cam == 1: film(s, [(-6.2, -7.6, -.6), (-3.2, -6.4, .4)], [(-3.6, -1.0, .2), (-2.8, -1.4, .2)], 30, 2.0, lambda: tuple(hull.matrix_world @ wound), None, .004)
    else:
        film(s, [(-6.5, -9, 1.6), (-15, -27, 6.5)], [(-2.0, 1.5, .4), (1.5, 9, .4)], 30, 0, None, None, .001)


def control_face(s: Any) -> None:
    """A flight controller at his desk hears the voice from the ship: he looks up and stops breathing."""
    import bpy
    from documentary_v2 import scenes_story
    scenes_story.mission_control(s); bpy.data.objects.remove(s.cam); s.updates.pop(0); T = (s.frames - 1) / s.fps; base = (0, -8.2, 0)
    def play(t: float) -> dict:
        k = smooth(min(1, max(0, t - .25) / .5)); return {"pose": "standing01", "feel": actors.mix(actors.mix(actors.FEELS["calm"], actors.FEELS["worry"], min(1, t)), actors.FEELS["shock"], k * .75), "gaze": (-6 + 10 * k, -14 + 18 * k), "blink": max(0, 1 - abs(t - .42) / .09), "turn": {"neck01": (12 - 12 * k, 0, 0), "head": (13 - 15 * k, 3 * k, 8 - 14 * k), "spine03": (4 - 5 * k, 0, 0)}}
    a = actors.Actor(s, "engineer", base, 8, play); headset(s, a); f = Vector(a.place("head")) + Vector((0, -.09, .05)); area(s, f + Vector((.9, -1.1, .5)), f, 15, (1, .84, .66), .6); area(s, f + Vector((-1.0, -.7, -.35)), f, 26, (.35, .62, 1), .7); area(s, f + Vector((.4, 1.2, .7)), f, 34, (.65, .82, 1), .5)
    film(s, [f + Vector((-.55, -1.25, .02)), f + Vector((-.22, -.88, .0))], [f + Vector((.08, 0, -.05)), f + Vector((.05, 0, -.02))], 44, 1.8, lambda: Vector(a.place("head")) + Vector((0, -.12, .05)), None, .006)


SCENES = {"cabin": cabin, "blast": blast, "control_face": control_face}
