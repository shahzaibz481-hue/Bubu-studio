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


# ---------- a person in any place of a film
STANDS = {"front": (24, 1.45, 1.16, 40), "side": (62, 1.30, 1.06, 42), "behind": (152, 1.50, 1.75, 34)}          # turned away from the lens by, first and last distance, lens


def person(s: Any) -> None:
    """Somebody stands in this place, close to the lens, and the place lies behind them out of focus. `params.person`: who, feel, was (the feeling before), how (front, side, behind), left.

    Works in every scene: the free space in front of the scene's own camera is measured, and the actor and the lens are made as small as that space asks for."""
    import bpy
    p = s.p["person"]; how = p.get("how", "front"); off, near, far, lens = STANDS[how]; T = (s.frames - 1) / s.fps; s.update((s.frames - 1) // 2); eye = s.cam.matrix_world.translation.copy(); d = s.cam.matrix_world.to_3x3() @ Vector((0, 0, -1)); flat = Vector((d.x, d.y, 0)); flat = flat.normalized() if flat.length > .05 else Vector((0, 1, 0))
    pitch = max(-.16, min(.14, math.atan2(d.z, Vector((d.x, d.y)).length))); d = flat * math.cos(pitch) + Vector((0, 0, math.sin(pitch))); right = d.cross(Vector((0, 0, 1))).normalized(); up = right.cross(d); g = bpy.context.evaluated_depsgraph_get(); w, h = (.36, .62) if s.portrait else (.62, .36); free = 1e9
    for i in range(-3, 4):
        for j in range(-3, 4):
            ok, at, *_ = s.scene.ray_cast(g, eye, (d + right * (w * i / 3) + up * (h * j / 3)).normalized()); free = min(free, (at - eye).dot(d)) if ok else free
    k = max(.02, min(1.0, free / 2.3)); side = (-1 if p.get("left") else 1) * (0 if s.portrait else .26 if how != "behind" else .32); turn = math.degrees(math.atan2(-flat.x, flat.y)) + off * (-1 if side > 0 else 1); feel, was = (actors.mix(actors.FEELS["calm"], actors.FEELS[p.get(n, "calm")], .62 if p.get(n) == "resolve" else .85) for n in ("feel", "was")); bright = .5 if s.sky_name and s.sky_name != "night" else .75; look = -1 if side > 0 else 1; cut = min(1.1, T * .35)
    def play(t: float) -> dict:
        q = smooth(min(1, max(0, (t - cut) / .8))); b = max(0, 1 - abs(t - cut) / .09); return {"pose": "standing01", "feel": actors.mix(was, feel, q), "gaze": (look * (14 - 10 * q), -5 + 6 * q), "blink": b if abs(t - cut) < .3 else None, "turn": {"neck01": (4 - 5 * q, 0, look * (3 - 6 * q)), "head": (7 - 9 * q, look * 2 * q, look * (6 - 14 * q)), "spine03": (1.5 * math.sin(t * .9), 0, look * 2 * q)}}
    a = actors.Actor(s, p.get("who", "engineer"), (0, 0, 0), turn, play, k); a.skin(k); goal = eye + d * (1.3 * k); a.root.location = goal - Vector(a.place("head")); f = goal + up * (.05 * k) - d * (.08 * k); s.scene.camera = None
    at = lambda x, y, z: f + right * (x * k) + up * (y * k) + d * (z * k)
    for place, power, colour, size in ((at(-look * .9, .6, -1.0), 13, (1, .87, .70), .6), (at(look * 1.0, -.1, -.6), 9, (.45, .68, 1), .7), (at(look * .5, .8, 1.0), 30, (.72, .85, 1), .5)): area(s, place, f, power * bright * k * k, colour, size * k)
    aim = lambda x: at(-side * x, -.07 if how != "behind" else -.18, 0); s.cam.name = "Place"; film(s, [at(-side, .02, -near), at(-side * .85, -.01, -far)], [aim(1), aim(.8)], lens, (2.0 if how != "behind" else 2.8) / k, lambda: Vector(a.place("head")) - d * (.11 * k), [(p["blow"], .8)] if p.get("blow") is not None else None, .005)


FIRE = {"ocean_ship", "airplane", "rocket", "factory", "train", "castle", "modern_city"}          # places outside, where something can blow up


def strike(s: Any) -> None:
    """The picture is knocked at `params.strike.at` seconds; with `fire`, something bursts where the camera looks."""
    import bpy
    p = s.p["strike"]; at = p.get("at", .5); cam = s.cam; s.update((s.frames - 1) // 2); g = bpy.context.evaluated_depsgraph_get(); eye = cam.matrix_world.translation.copy(); d = cam.matrix_world.to_3x3() @ Vector((0, 0, -1)); right = d.cross(Vector((0, 0, 1))).normalized(); up = right.cross(d); ok, r, best = False, 0, 9
    for i in range(-6, 7):          # what stands nearest to the middle of the picture, and stands out from what is behind it
        for j in range(-4, 5):
            hit_, at_, normal, _, thing, _ = s.scene.ray_cast(g, eye, (d + right * i * .06 + up * j * .06).normalized())
            if hit_ and abs(normal.z) < .75 and (away := math.hypot(i, j) * .1) < best: ok, spot, r, best = True, at_, (at_ - eye).length, away
    if p.get("fire") and ok: fireball(s, spot - d * (r * .04), at, r * .16); sparks(s, spot - d * (r * .04), at, 60, r * .35, None, tuple(-d))
    def shake(t: float, u: float) -> None:
        throw, roll = hit(t, [(at, p.get("force", .7))]); cam.location = cam.location + throw * r * .012 if r else cam.location
        if cam.rotation_mode == "QUATERNION": q = cam.rotation_quaternion.copy(); q.rotate(_roll(q @ Vector((0, 0, -1)), roll * .06)); cam.rotation_quaternion = q
    s.late.append(shake)


# ---------- the bench where the first digital camera was put together
def tv_picture() -> Any:
    """A head and shoulders in 100 by 100 grey dots: hair and shoulders are there, the face is only static."""
    import bpy
    rng = np.random.default_rng(1975); y, x = np.mgrid[0:100, 0:100] / 99.0; g = .62 + .10 * x; body = ((x - .5) / .40) ** 2 + ((y - 1.02) / .34) ** 2 < 1; hair = ((x - .5) / .205) ** 2 + ((y - .40) / .27) ** 2 < 1; face = ((x - .5) / .135) ** 2 + ((y - .44) / .19) ** 2 < 1; g[body] = .20; g[hair] = .07; noise = rng.random((100, 100)); g[face] = noise[face]; g = np.clip(np.round((g + (noise - .5) * .10) * 15) / 15, 0, 1)
    im = bpy.data.images.new("first_picture", 100, 100); a = np.ones((100, 100, 4), "f4"); a[..., :3] = g[::-1, :, None] * np.array((.80, .92, 1.0)); im.pixels.foreach_set(a.ravel()); im.pack(); return im


def workshop(s: Any) -> None:
    """A blue box with a lens, a cassette that turns while a picture is saved, and a television on which it appears line by line."""
    import bpy
    _studio(s, (.008, .008, .012)); wood, dark, steel, blue, board, brass, cream = s.mat("bench", (.30, .17, .09), rough=.45, vary=.3, scale=1.2, bump=.12), s.mat("black", (.025, .025, .03), rough=.45), s.mat("steel", (.62, .64, .66), rough=.28, metal=.9), s.mat("blue", (.05, .17, .42), rough=.38, vary=.12, scale=3), s.mat("board", (.04, .22, .10), rough=.5), s.mat("brass", (.75, .52, .16), rough=.35, metal=1), s.mat("cream", (.72, .67, .55), rough=.6); rng = s.rng
    s.box((0, 0, -.06), (6.4, 2.6, .12), wood); s.box((0, 1.75, 1.5), (9, .1, 4), s.mat("wall", (.10, .115, .12), rough=.9, vary=.15)); s.box((0, 1.66, 1.55), (3.6, .05, 1.3), s.mat("peg", (.36, .25, .15), rough=.9))
    for i in range(12): x = -1.6 + i * .29; h = rng.uniform(.28, .62); s.cyl((x, 1.58, 2.02), (x, 1.58, 2.02 - h), .016, steel, seg=8); s.cyl((x, 1.58, 2.02 - h), (x, 1.58, 1.86 - h), .034, s.mat(f"grip{i % 3}", ((.60, .08, .05), (.70, .45, .05), (.05, .05, .06))[i % 3], rough=.5), seg=10)
    cam = s.empty((-.55, 0, 0)); cam.rotation_euler.z = -.16          # the camera
    s.box((0, 0, .50), (.74, .56, .66), blue, parent=cam); [s.box((d * .39, e * .30, .46), (.035, .035, .92), steel, parent=cam) for d in (-1, 1) for e in (-1, 1)]; [s.box((0, e * .30, z), (.80, .035, .035), steel, parent=cam) for e in (-1, 1) for z in (.05, .90)]
    s.cyl((-.10, -.28, .60), (-.10, -.44, .60), .135, dark, seg=36, parent=cam); s.cyl((-.10, -.44, .60), (-.10, -.50, .60), .150, steel, seg=36, parent=cam); s.cyl((-.10, -.47, .60), (-.10, -.512, .60), .118, dark, seg=36, parent=cam); o = s.ball((-.10, -.47, .60), .115, s.mat("glass", (.05, .02, .09), rough=.03, coat=True), 32, cam); o.scale.y = .45; s.box((.20, -.29, .72), (.17, .02, .10), cream, parent=cam); s.cyl((.20, -.29, .42), (.20, -.325, .42), .035, s.mat("press", (.65, .05, .04), rough=.35), seg=20, parent=cam)
    s.box((.385, .02, .55), (.05, .40, .30), cream, parent=cam); s.box((.415, .02, .56), (.02, .30, .19), dark, parent=cam); reels = []          # the cassette on its side
    for e in (-1, 1):
        r = s.empty((.432, .02 + e * .072, .565)); r.parent = cam; r.rotation_euler.y = math.pi / 2; s.lathe([(.001, 0), (.047 if e < 0 else .031, 0), (.047 if e < 0 else .031, .012), (.001, .012)], s.mat("tape", (.10, .055, .035), rough=.35), (0, 0, 0), 28, r); [s.box((.017 * math.cos(q * TAU / 6), .017 * math.sin(q * TAU / 6), .016), (.010, .005, .012), cream, q * TAU / 6, r) for q in range(6)]; reels.append(r)
    lamp = s.glow("saving", (1, .10, .04), 6); s.ball((.418, .17, .66), .012, lamp, 12, cam); s.on(lambda t, u: ([setattr(r.rotation_euler, "x", 0) or setattr(r, "rotation_mode", "ZYX") or setattr(r.rotation_euler, "z", -t * 2.4) for r in reels], setattr(lamp.node_tree.nodes["Emission"].inputs[1], "default_value", 9 if t % .8 < .5 else .4)))
    for k in range(5): z = .30 + k * .10; s.box((.05, .34, z), (.60, .05, .07), board, parent=cam); [s.box((-.20 + q * .07, .37, z), (.045, .015, .03), dark, parent=cam) for q in range(8)]
    for i in range(16): s.cyl((.12 + (i % 8) * .075, -.72 + (i // 8) * .09, .032), (.12 + (i % 8) * .075 + .001, -.66 + (i // 8) * .09, .032), .030, s.mat("cell", (.05, .05, .06), rough=.35), seg=12); s.cyl((.12 + (i % 8) * .075, -.745 + (i // 8) * .09, .032), (.12 + (i % 8) * .075, -.72 + (i // 8) * .09, .032), .030, brass, seg=12)
    tv = s.empty((1.15, .35, 0)); tv.rotation_euler.z = -.24; s.box((0, 0, .52), (1.10, .70, .92), s.mat("cabinet", (.20, .10, .05), rough=.4, vary=.3), parent=tv); s.box((-.12, -.36, .54), (.80, .03, .74), dark, parent=tv)          # the television
    m = bpy.data.materials.new("tv"); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); i = T.nodes.new("ShaderNodeTexImage"); i.image, i.interpolation = tv_picture(), "Closest"; e = T.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = 1.5; T.links.new(i.outputs[0], e.inputs[0]); T.links.new(e.outputs[0], T.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    me = bpy.data.meshes.new("tube"); me.from_pydata([(-.36, 0, -.33), (.36, 0, -.33), (.36, 0, .33), (-.36, 0, .33)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(m); o = s.link(bpy.data.objects.new("tube", me)); o.location, o.parent = (-.12, -.382, .54), tv
    cover, line = s.box((0, 0, 0), (.722, .004, .66), s.mat("unlit", (.012, .016, .018), rough=.12), parent=tv), s.box((0, 0, 0), (.72, .005, .007), s.glow("scan", (.7, .95, 1), 5), parent=tv)
    def appear(t: float, u: float) -> None:
        k = min(1, max(0, (u - .06) / .60)) if int(s.shot.get("cam", 0)) % 9 == 2 else 1; h = .66 * (1 - k); cover.scale.z = max(.0005, 1 - k); cover.location = (-.12, -.386, .21 + h / 2); line.location = (-.12, -.388, .21 + h); line.hide_render = k >= 1 or k <= 0
    s.on(appear); [s.cyl((.40, -.35, z), (.40, -.40, z), .045, steel, seg=20, parent=tv) for z in (.76, .60)]; [s.box((.40, -.36, .20 + q * .035), (.17, .02, .012), dark, parent=tv) for q in range(7)]; s.path([(-.17, .10, .30), (.15, .55, .03), (.55, .60, .03), (.80, .45, .20)], .012, dark)
    for q in range(26): x, y = rng.choice((rng.uniform(-2.6, -1.25), rng.uniform(.05, .55))), rng.uniform(-.95, .5); (abs(x) < 1.2 and y > -.55) or s.box((x, y, .012), (rng.uniform(.02, .07), rng.uniform(.015, .05), .022), rng.choice((board, dark, steel, brass, cream)), rng.random() * 3)
    s.box((-1.95, .75, .42), (.85, .5, .8), cream); s.cyl((-2.08, .49, .52), (-2.08, .47, .52), .235, dark, seg=36); wave = s.glow("wave", (.15, 1, .42), 5); w = [s.ball((0, 0, 0), .012, wave, 6) for _ in range(34)]; s.on(lambda t, u: [setattr(q, "location", (-2.27 + n * .0115, .462, .52 + .09 * math.sin(n * .42 + t * 7) * math.exp(-((n - 17) / 13) ** 2))) for n, q in enumerate(w)]); [s.cyl((-1.70, .50, z), (-1.70, .465, z), .035, dark, seg=16) for z in (.35, .50, .65)]
    area(s, (-1.9, -1.7, 2.6), (-.4, 0, .4), 60, (1, .76, .48), .9); area(s, (2.6, -2.2, 1.8), (.3, 0, .4), 34, (.45, .66, 1), 1.4); area(s, (0, 1.2, 2.9), (0, 1.6, 1.4), 26, (1, .80, .55), 1.0); area(s, (-1.4, 1.2, 1.5), (-.5, 0, .7), 22, (.60, .80, 1), .6)
    s.pick([([(-1.75, -2.35, 1.10), (-1.05, -1.85, .85)], [(-.35, 0, .52), (-.55, -.1, .56)], 34), ([(.95, -1.25, .95), (.42, -.78, .74)], [(-.12, .02, .54), (-.14, .05, .56)], 38), ([(.05, -2.05, .95), (.72, -1.25, .66)], [(.92, 0, .52), (.99, 0, .54)], 36),
            ([(1.75, -1.75, .60), (1.35, -1.55, .42)], [(.36, -.55, .10), (.40, -.50, .16)], 40), ([(-2.55, -1.55, 1.05), (-2.25, -1.05, .82)], [(-1.55, .75, .62), (-1.75, .70, .56)], 36), ([(-1.30, -1.30, .72), (-.98, -1.12, .66)], [(-.62, -.40, .58), (-.64, -.42, .60)], 46),
            ([(2.70, -2.10, 1.25), (1.85, -2.35, 1.05)], [(.30, .10, .50), (.20, .10, .52)], 32), ([(-.35, -1.30, 2.05), (.25, -1.20, 1.85)], [(-.10, -.15, .25), (.25, -.20, .20)], 32), ([(.30, -1.70, .22), (.05, -1.45, .34)], [(.45, .10, .52), (.20, .10, .50)], 34)])


SCENES = {"cabin": cabin, "blast": blast, "control_face": control_face, "workshop": workshop}
