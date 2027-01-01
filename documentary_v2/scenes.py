"""Procedural, animated 3D scene library (runs inside Blender's Python, Cycles on CPU).

Every scene builds real geometry and registers per-frame update functions, so people walk,
water flows, dishes turn and charts grow. `build(shot, ...)` returns a `Stage`; the renderer
calls `stage.update(frame)` before each frame. Labels are Urdu/Latin images shaped by Pillow.
"""
from __future__ import annotations

import math
import random
import tempfile
from pathlib import Path
from typing import Any, Callable

import bpy
from mathutils import Vector

from documentary_v2.geography import topology

TAU = math.tau

# name: (sun colour, sun strength, elevation, azimuth, zenith, horizon, ground/fog, sky strength)
SKIES: dict[str, tuple] = {
    "dawn": ((1.0, .62, .36), 4.4, 14, -40, (.10, .19, .42), (.98, .58, .34), (.62, .42, .34), .75),
    "day": ((1.0, .93, .80), 4.6, 44, -58, (.10, .28, .68), (.62, .76, .90), (.62, .66, .68), .80),
    "gold": ((1.0, .74, .44), 5.2, 26, -128, (.13, .25, .52), (.96, .74, .50), (.72, .56, .42), .80),
    "dusk": ((1.0, .42, .24), 3.6, 12, -150, (.05, .07, .22), (.86, .34, .22), (.36, .20, .22), .70),
    "night": ((.55, .68, 1.0), 1.1, 38, -130, (.006, .011, .032), (.035, .06, .13), (.02, .035, .075), 1.0),
    "studio": ((.80, .90, 1.0), 2.4, 52, 35, (.008, .016, .040), (.030, .062, .13), (.012, .026, .060), 1.0),
    "space": ((1.0, .95, .88), 4.2, 18, -48, (0, 0, .002), (.001, .002, .005), (0, 0, 0), 1.0),
}


class Stage:
    def __init__(self, shot: dict[str, Any], frames: int, fps: int, portrait: bool, cache: Path) -> None:
        self.shot, self.frames, self.fps, self.portrait, self.cache = shot, max(2, frames), fps, portrait, cache
        self.p = shot.get("params") or {}
        self.rng = random.Random(shot.get("seed", 7))
        self.updates: list[Callable[[float, float], None]] = []
        self.late: list[Callable[[float, float], None]] = []
        self.mats: dict[str, Any] = {}
        self.fog, self.fog_density = (0, 0, 0), 0.0
        self.scene = bpy.context.scene
        self.sky_name = ""

    # ---------- basics
    def on(self, fn: Callable[[float, float], None]) -> None:
        self.updates.append(fn)

    def update(self, frame: int) -> None:
        t = frame / self.fps
        u = frame / (self.frames - 1)
        for fn in self.updates + self.late:
            fn(t, u)
        bpy.context.view_layer.update()

    def link(self, obj):
        bpy.context.collection.objects.link(obj)
        return obj

    def empty(self, loc=(0, 0, 0)):
        o = self.link(bpy.data.objects.new("rig", None))
        o.location = loc
        return o

    def sky(self, name: str, fog: float = 0.0, stars: bool = False) -> None:
        sun_c, sun_s, el, az, zen, hor, gnd, strength = SKIES[name]
        self.fog, self.fog_density = tuple(c * strength for c in (gnd if name not in {"day"} else hor)), fog
        self.sky_name = name
        w = bpy.data.worlds.new("Sky")
        self.scene.world = w
        w.use_nodes = True
        n, l = w.node_tree.nodes, w.node_tree.links
        n.clear()
        out, bg = n.new("ShaderNodeOutputWorld"), n.new("ShaderNodeBackground")
        geo, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
        ramp = n.new("ShaderNodeValToRGB")
        l.new(geo.outputs["Generated"], sep.inputs[0])
        m = n.new("ShaderNodeMapRange")
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = -1, 1
        l.new(sep.outputs["Z"], m.inputs["Value"])
        l.new(m.outputs[0], ramp.inputs[0])
        cr = ramp.color_ramp
        cr.elements[0].position, cr.elements[0].color = 0.47, (*gnd, 1)
        cr.elements[1].position, cr.elements[1].color = 0.505, (*hor, 1)
        e = cr.elements.new(0.60); e.color = tuple(h * .45 + z * .55 for h, z in zip(hor, zen)) + (1,)
        e = cr.elements.new(0.80); e.color = (*zen, 1)
        col = ramp.outputs[0]
        if name in {"dawn", "day", "gold", "dusk"}:  # soft moving cloud bands
            noise, mapn = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapping")
            mapn.inputs["Scale"].default_value = (1.4, 1.4, 6.5)
            noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.2, 5
            l.new(geo.outputs["Generated"], mapn.inputs[0]); l.new(mapn.outputs[0], noise.inputs["Vector"])
            cl = n.new("ShaderNodeMapRange"); cl.interpolation_type = "SMOOTHSTEP"
            cl.inputs["From Min"].default_value, cl.inputs["From Max"].default_value = .50, .74
            cl.inputs["To Max"].default_value = .62
            l.new(noise.outputs[0], cl.inputs["Value"])
            mix = n.new("ShaderNodeMixRGB"); mix.inputs[2].default_value = tuple(min(1, c * 1.12 + .12) for c in hor) + (1,)
            l.new(cl.outputs[0], mix.inputs[0]); l.new(col, mix.inputs[1]); col = mix.outputs[0]
            self.on(lambda t, u: setattr(mapn.inputs["Location"], "default_value", (t * .006, 0, 0)))
        if stars or name in {"space", "night"}:
            vor = n.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 95
            l.new(geo.outputs["Generated"], vor.inputs["Vector"])
            thr = n.new("ShaderNodeMapRange")
            thr.inputs["From Min"].default_value, thr.inputs["From Max"].default_value = .055, .0
            l.new(vor.outputs["Distance"], thr.inputs["Value"])
            nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.1; nz.inputs["Detail"].default_value = 6
            l.new(geo.outputs["Generated"], nz.inputs["Vector"])
            band = n.new("ShaderNodeMapRange"); band.inputs["From Min"].default_value, band.inputs["From Max"].default_value = .48, .80
            band.inputs["To Max"].default_value = .20 if name == "space" else .05
            l.new(nz.outputs[0], band.inputs["Value"])
            neb = n.new("ShaderNodeMixRGB"); neb.blend_type = "MULTIPLY"; neb.inputs[0].default_value = 1
            hue, tint = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB"); hue.inputs["Scale"].default_value = 1.5; l.new(geo.outputs["Generated"], hue.inputs["Vector"]); l.new(hue.outputs[0], tint.inputs[0])
            for e, (at, c) in zip([*tint.color_ramp.elements, tint.color_ramp.elements.new(.5)], ((.36, (.05, .75, .95, 1)), (.64, (1, .16, .55, 1)), (.5, (.36, .24, 1, 1)))): e.position, e.color = at, c
            l.new(tint.outputs[0], neb.inputs[2])
            l.new(band.outputs[0], neb.inputs[1])
            a1, a2 = n.new("ShaderNodeMixRGB"), n.new("ShaderNodeMixRGB")
            for a in (a1, a2):
                a.blend_type = "ADD"; a.inputs[0].default_value = 1
            l.new(col, a1.inputs[1]); l.new(thr.outputs[0], a1.inputs[2])
            l.new(a1.outputs[0], a2.inputs[1]); l.new(neb.outputs[0], a2.inputs[2]); col = a2.outputs[0]
        bg.inputs[1].default_value = strength
        l.new(col, bg.inputs[0]); l.new(bg.outputs[0], out.inputs[0])
        L = bpy.data.lights.new("Sun", "SUN"); L.color, L.energy, L.angle = sun_c, sun_s, math.radians(1.2)
        s = self.link(bpy.data.objects.new("Sun", L))
        d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
        s.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

    def mat(self, name: str, color, rough=.8, metal=0.0, emit=0.0, vary=.0, scale=2.0, bump=.0, brick=False, fog=True, coat=False):
        key = f"{name}{color}{emit}{brick}"
        if key in self.mats:
            return self.mats[key]
        m = bpy.data.materials.new(name); m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links
        bs, out = n["Principled BSDF"], n["Material Output"]
        bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value = rough, metal
        bs.inputs["Base Color"].default_value = (*color, 1)
        if emit:
            bs.inputs["Emission Color"].default_value = (*color, 1); bs.inputs["Emission Strength"].default_value = emit
        if vary or bump or brick:
            tc = n.new("ShaderNodeTexCoord"); src = tc.outputs["Object"]
            nz = n.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 6
            l.new(src, nz.inputs["Vector"])
            mix = n.new("ShaderNodeMixRGB"); mix.inputs[1].default_value = tuple(c * (1 - vary) for c in color) + (1,)
            mix.inputs[2].default_value = tuple(min(1, c * (1 + vary)) for c in color) + (1,)
            l.new(nz.outputs[0], mix.inputs[0]); colour, height = mix.outputs[0], nz.outputs[0]
            if brick:
                # Box-map bricks: x+y runs along both wall directions, z is height.
                sep, add, comb = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeMath"), n.new("ShaderNodeCombineXYZ")
                l.new(src, sep.inputs[0]); l.new(sep.outputs[0], add.inputs[0]); l.new(sep.outputs[1], add.inputs[1])
                l.new(add.outputs[0], comb.inputs[0]); l.new(sep.outputs[2], comb.inputs[1])
                br = n.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 1.0
                br.inputs["Brick Width"].default_value, br.inputs["Row Height"].default_value = .56, .16
                br.inputs["Mortar Size"].default_value = .012
                br.inputs["Mortar"].default_value = tuple(c * .52 for c in color) + (1,)
                l.new(comb.outputs[0], br.inputs["Vector"]); l.new(colour, br.inputs["Color1"])
                dk = n.new("ShaderNodeMixRGB"); dk.blend_type = "MULTIPLY"; dk.inputs[0].default_value = .32
                dk.inputs[2].default_value = (.72, .62, .58, 1); l.new(colour, dk.inputs[1]); l.new(dk.outputs[0], br.inputs["Color2"])
                colour = br.outputs[0]
            l.new(colour, bs.inputs["Base Color"])
            if emit:
                l.new(colour, bs.inputs["Emission Color"])
            if bump:
                bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
                l.new(height, bp.inputs["Height"]); l.new(bp.outputs[0], bs.inputs["Normal"])
        if fog and self.fog_density:
            self._fog(n, l, bs.outputs[0], out)
        self.mats[key] = m
        return m

    def _fog(self, n, l, shader, out) -> None:
        cam, mul, ex, sub = n.new("ShaderNodeCameraData"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
        mul.operation, ex.operation, sub.operation = "MULTIPLY", "EXPONENT", "SUBTRACT"
        mul.inputs[1].default_value = -self.fog_density
        l.new(cam.outputs["View Distance"], mul.inputs[0]); l.new(mul.outputs[0], ex.inputs[0])
        sub.inputs[0].default_value = 1; l.new(ex.outputs[0], sub.inputs[1])
        lp, gate = n.new("ShaderNodeLightPath"), n.new("ShaderNodeMath"); gate.operation = "MULTIPLY"
        l.new(lp.outputs["Is Camera Ray"], gate.inputs[0]); l.new(sub.outputs[0], gate.inputs[1])
        em, mx = n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader"); em.inputs[0].default_value = (*self.fog, 1)
        l.new(gate.outputs[0], mx.inputs[0]); l.new(shader, mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])

    def glow(self, name, color, strength=3.0):
        m = bpy.data.materials.new(name); m.use_nodes = True
        n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
        o, e = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission")
        e.inputs[0].default_value, e.inputs[1].default_value = (*color, 1), strength
        l.new(e.outputs[0], o.inputs[0]); return m

    # ---------- geometry
    def mesh(self, name, verts, faces, mat, loc=(0, 0, 0), smooth=False):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        if smooth:
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(mat)
        o = self.link(bpy.data.objects.new(name, me)); o.location = loc
        return o

    def box(self, c, s, mat, rot=0.0, parent=None):
        x, y, z = (v / 2 for v in s)
        v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
        o = self.mesh("box", v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, c)
        o.rotation_euler.z = rot
        if parent:
            o.parent = parent
        return o

    def lathe(self, profile, mat, loc=(0, 0, 0), seg=24, parent=None, smooth=True):
        v, f = [], []
        for r, z in profile:
            v += [(r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), z) for i in range(seg)]
        for k in range(len(profile) - 1):
            f += [(k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i) for i in range(seg)]
        if profile[0][0] > .001: f.append(tuple(reversed(range(seg))))
        if profile[-1][0] > .001: f.append(tuple(range((len(profile) - 1) * seg, len(profile) * seg)))
        o = self.mesh("lathe", v, f, mat, loc, smooth)
        if parent: o.parent = parent
        return o

    def cyl(self, a, b, r, mat, r2=None, seg=14, parent=None):
        a, b = Vector(a), Vector(b); d = b - a
        o = self.lathe([(r, 0), (r if r2 is None else r2, d.length)], mat, a, seg, parent)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
        return o

    def ball(self, c, r, mat, seg=20, parent=None, squash=1.0):
        k = max(6, seg // 2)
        return self.lathe([(max(.0005, r * math.sin(math.pi * i / k)), -r * squash * math.cos(math.pi * i / k)) for i in range(k + 1)], mat, c, seg, parent)

    def torus(self, R, r, mat, loc=(0, 0, 0), seg=96, ring=12, parent=None):
        v, f = [], []
        for i in range(seg):
            for j in range(ring):
                q = R + r * math.cos(TAU * j / ring)
                v.append((q * math.cos(TAU * i / seg), q * math.sin(TAU * i / seg), r * math.sin(TAU * j / ring)))
                f.append((i * ring + j, ((i + 1) % seg) * ring + j, ((i + 1) % seg) * ring + (j + 1) % ring, i * ring + (j + 1) % ring))
        o = self.mesh("torus", v, f, mat, loc, True)
        if parent: o.parent = parent
        return o

    def grid(self, sx, sy, nx, ny, mat, height=lambda x, y: 0.0, loc=(0, 0, 0), smooth=True):
        v = [((i / nx - .5) * sx, (j / ny - .5) * sy, height((i / nx - .5) * sx + loc[0], (j / ny - .5) * sy + loc[1])) for j in range(ny + 1) for i in range(nx + 1)]
        f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        return self.mesh("grid", v, f, mat, loc, smooth)

    def wave(self, obj, fn) -> None:
        """Animate mesh heights every frame: fn(x, y, t) -> z."""
        import numpy as np
        co = np.empty(len(obj.data.vertices) * 3, dtype=np.float32); obj.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        def step(t, u):
            co[:, 2] = fn(co[:, 0], co[:, 1], t, u)
            obj.data.vertices.foreach_set("co", co.ravel()); obj.data.update()
        self.on(step)

    def path(self, pts, r, mat, grow=None):
        cu = bpy.data.curves.new("path", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for q, p in zip(sp.points, pts): q.co = (*p, 1)
        cu.materials.append(mat); o = self.link(bpy.data.objects.new("path", cu))
        if grow:
            a, b = grow
            self.on(lambda t, u: setattr(cu, "bevel_factor_end", max(.002, ease((u - a) / max(.01, b - a)))))
        return o

    def water(self, sx, sy, loc, color=(.02, .10, .13), amp=.05, n=90, wl=1.0):
        import numpy as np
        o = self.grid(sx, sy, n, max(4, int(n * sy / sx)), self.mat("water", color, rough=.08, bump=.05, scale=3), loc=loc)
        self.wave(o, lambda x, y, t, u: amp * (np.sin(x * 1.3 / wl + t * 1.4) + .6 * np.sin(y * 1.9 / wl - t * 1.1 + x * .4 / wl) + .35 * np.sin((x + y) * 3.1 / wl + t * 2.3)))
        return o

    # ---------- text
    def label(self, text, loc, height=1.0, color=(255, 255, 255), align="C", face=True, strength=1.6, flat=False, appear=None, plate=False):
        from documentary_v2.graphics import label_image
        img_path, w, h, lines = label_image(str(text), color, self.cache, plate=plate)
        H = height * (1.0 if lines == 1 else lines * .92); W = H * w / h
        ox = {"C": -W / 2, "L": 0.0, "R": -W}[align]
        me = bpy.data.meshes.new("label")
        me.from_pydata([(ox, -H / 2, 0), (ox + W, -H / 2, 0), (ox + W, H / 2, 0), (ox, H / 2, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", c) for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
        m = bpy.data.materials.new("label"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
        o_, tex, em, tr, mx = (n.new(x) for x in ("ShaderNodeOutputMaterial", "ShaderNodeTexImage", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
        tex.image = bpy.data.images.load(str(img_path), check_existing=True); tex.extension = "CLIP"
        mul = n.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1
        l.new(tex.outputs[0], em.inputs[0]); em.inputs[1].default_value = strength
        l.new(tex.outputs[1], mul.inputs[0]); l.new(mul.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o_.inputs[0])
        me.materials.append(m); o = self.link(bpy.data.objects.new("label", me)); o.location = loc
        if face:
            c = o.constraints.new("COPY_ROTATION"); c.target = self.cam
        elif not flat:
            o.rotation_euler.x = math.pi / 2
        if appear is not None:
            self.on(lambda t, u: setattr(mul.inputs[1], "default_value", ease((u - appear) / .06)))
        return o

    # ---------- camera
    def camera(self, keys, looks, lens=35.0, shake=.012) -> None:
        cam = bpy.data.cameras.new("Cam"); self.cam = self.link(bpy.data.objects.new("Cam", cam)); self.scene.camera = self.cam
        cam.clip_end, cam.clip_start = 4000, .05
        cam.sensor_fit = "VERTICAL"; cam.sensor_height = 20.25; cam.lens = lens * (.74 if self.portrait else 1.0)
        k, q = [Vector(x) for x in keys], [Vector(x) for x in looks]
        def step(t, u):
            s = u * .82 + smooth(u) * .18
            p, a = along(k, s), along(q, s)
            d = (a - p).length * shake
            a = a + Vector((math.sin(t * .9) + .5 * math.sin(t * 2.1), math.cos(t * .7), .7 * math.sin(t * 1.3 + 1))) * d * .35
            self.cam.location = p; self.cam.rotation_mode = "QUATERNION"; self.cam.rotation_quaternion = (a - p).to_track_quat("-Z", "Y")
        self.updates.insert(0, step)

    def pick(self, options):
        """Choose one camera preset: (positions, look targets, lens)."""
        k, l, lens = options[int(self.shot.get("cam", 0)) % len(options)]
        if self.p.get("mirror"): k, l = [[(-x, y, z) for x, y, z in q] for q in (k, l)]
        if self.p.get("near"):          # the same place from nearer and a little round the side: another picture of it
            c, n = math.cos(.30), math.sin(.30); ends = [l[min(len(l) - 1, round(i * (len(l) - 1) / max(1, len(k) - 1)))] for i in range(len(k))]; k = [(b[0] + .60 * ((a[0] - b[0]) * c - (a[1] - b[1]) * n), b[1] + .60 * ((a[0] - b[0]) * n + (a[1] - b[1]) * c), b[2] + .60 * (a[2] - b[2])) for a, b in zip(k, ends)]; lens *= 1.12
        self.camera(k, l, lens)

    # ---------- reusable props
    def person(self, path, color, phase=0.0, speed=1.0, size=1.0, carry=False, still=False):
        skin = self.mat("skin", (.34, .19, .11), rough=.7); cloth = self.mat("cloth" + "_".join(f"{c:.2f}" for c in color), color, rough=.95)
        clad = self.shot.get("scene") not in {"ancient_city", "drain", "great_bath", "desert_pyramid", "old_well", "river_city"}; leg, sleeve = (self.mat("trousers", (.045, .045, .055), rough=.9), cloth) if clad else (skin, skin); root = self.empty(); root.scale = (size,) * 3
        self.lathe([(.17, .62), (.23, .74), (.20, 1.05), (.25, 1.36), (.10, 1.46)], cloth, seg=12, parent=root)
        self.lathe([(.25, .62 if clad else .34), (.20, .92)], cloth, seg=12, parent=root)
        self.ball((0, 0, 1.63), .135, skin, 14, root, 1.18); self.cyl((0, 0, 1.42), (0, 0, 1.54), .055, skin, seg=8, parent=root)
        self.ball((-.02, 0, 1.68), .145, self.mat("hair", (.02, .015, .012)), 12, root, .95)
        for y in (-.05, .05): self.ball((.118, y, 1.655), .017, self.mat("eye", (.012, .010, .010), rough=.2), 6, root)
        self.ball((.138, 0, 1.612), .022, skin, 6, root, 1.3)
        legs, arms = [], []
        for s in (-1, 1):
            j = self.empty((0, s * .10, .82)); j.parent = root; self.lathe([(.075 if clad else .055, -.80), (.095 if clad else .075, 0)], leg, seg=8, parent=j); self.box((.05, 0, -.79), (.24, .10 if clad else .09, .10 if clad else .06), leg, parent=j); legs.append((j, s))
            j = self.empty((0, s * .27, 1.36)); j.parent = root; self.lathe([(.055 if clad else .04, -.56 if clad else -.60), (.07 if clad else .055, 0)], sleeve, seg=8, parent=j); clad and self.ball((0, 0, -.60), .05, skin, 8, j); arms.append((j, s))
        if carry: self.pot((0, 0, 1.80), .24, root)
        pts = [Vector(p) for p in path]; total = sum((b - a).length for a, b in zip(pts, pts[1:])) or 1.0
        def step(t, u):
            d = 0 if still else (t * 1.15 * speed + phase * total) % total; rest = d
            for a, b in zip(pts, pts[1:]):
                L = (b - a).length
                if rest <= L or b is pts[-1]:
                    root.location = a.lerp(b, min(1, rest / max(L, .001))); root.rotation_euler.z = math.atan2(b.y - a.y, b.x - a.x); break
                rest -= L
            g = t * 5.4 * speed + phase * 9
            sw = .06 * math.sin(t * 1.7 + phase * 9) if still else .52 * math.sin(g)
            root.location.z += 0 if still else .025 * abs(math.cos(g))
            for j, s in legs: j.rotation_euler.y = 0 if still else sw * s
            for j, s in arms: j.rotation_euler.y = (-2.75 if carry else -sw * s * .8 if not still else -.5 + sw * s)
        self.on(step); return root

    def crowd(self, routes, n, colors=((.85, .72, .42), (.80, .12, .06), (.03, .34, .52), (.92, .50, .05), (.10, .42, .20), (.62, .08, .32))):
        for i in range(n):
            r = routes[i % len(routes)]; off = Vector((self.rng.uniform(-.7, .7), self.rng.uniform(-.7, .7), 0))
            pts = [Vector(p) + off for p in (r if self.rng.random() < .5 else r[::-1])]
            self.person(pts, colors[i % len(colors)], self.rng.random(), self.rng.uniform(.8, 1.15), self.rng.uniform(.92, 1.06), carry=i % 4 == 1)

    def pot(self, loc, s, parent=None):
        return self.lathe([(.30 * s, -.5 * s), (.62 * s, .1 * s), (.60 * s, .5 * s), (.30 * s, .9 * s), (.38 * s, 1.1 * s)], self.mat("clay", (.46, .17, .08), rough=.7, vary=.2), loc, 14, parent)

    def palm(self, loc, h=6.0):
        tr, lf = self.mat("trunk", (.20, .13, .08), vary=.3), self.mat("leaf", (.06, .17, .04), rough=.6)
        x, y, z = loc; lean = self.rng.uniform(-.6, .6); pts = [(x + lean * (i / 5) ** 2, y, z + h * i / 5) for i in range(6)]
        self.path(pts, .15, tr); top = self.empty(pts[-1])
        for i in range(13):
            a = TAU * i / 13; v, f = [], []
            for k in range(6):
                r = k * .46; dz = .55 * math.sin(k / 5 * 2.3) - .055 * k * k; w = .20 * math.sin(math.pi * (k + .6) / 6)
                for s in (-1, 1): v.append((r * math.cos(a) - s * w * math.sin(a), r * math.sin(a) + s * w * math.cos(a), dz - .10))
                if k: f.append((2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k))
            self.mesh("frond", v, f, lf).parent = top
        ph = self.rng.random() * 6; self.on(lambda t, u: setattr(top, "rotation_euler", (.05 * math.sin(t * 1.3 + ph), .05 * math.cos(t + ph), 0)))

    def birds(self, center, n=9, r=16.0):
        m = self.mat("bird", (.03, .03, .035), fog=False)
        for i in range(n):
            root = self.empty(); wings = []
            for s in (-1, 1): wings.append((self.mesh("wing", [(-.12, 0, 0), (.16, 0, 0), (.02, s * .62, 0)], [(0, 1, 2)], m), s)); wings[-1][0].parent = root
            ph, rr, dz = self.rng.random() * 1.2, r + self.rng.uniform(-3, 3), self.rng.uniform(-1.5, 1.5)
            def step(t, u, root=root, wings=wings, ph=ph, rr=rr, dz=dz):
                a = t * .22 + ph; root.location = (center[0] + rr * math.cos(a), center[1] + rr * math.sin(a), center[2] + dz + .4 * math.sin(t + ph * 5)); root.rotation_euler.z = a + math.pi / 2
                for w, s in wings: w.rotation_euler.x = s * .65 * math.sin(t * 8 + ph * 20)
            self.on(step)

    def smoke(self, loc, n=9, size=.5, rise=1.1, color=(.42, .40, .38)):
        m = self.mat("smoke", color, rough=1)
        for i in range(n):
            b = self.ball(loc, 1, m, 12); ph = i / n
            def step(t, u, b=b, ph=ph, i=i):
                k = (t * .16 * rise + ph) % 1; b.location = (loc[0] + k * 2.4 * size + .25 * size * math.sin(i * 2.4 + t), loc[1] + .3 * size * math.cos(i * 1.7), loc[2] + k * 7 * size)
                b.scale = (size * (.25 + k) * math.sin(math.pi * min(1, k * 1.02 + .02)) + .001,) * 3
            self.on(step)

    def house(self, x, y, w, d, h, mat, base=0.0, detail=True):
        """Flat-roofed courtyard house with parapet, doorway and roof stair-head."""
        self.box((x, y, base + h / 2), (w, d, h), mat); t = .22; top = base + h; dark = self.mat("opening", (.035, .022, .016))
        for c, s in (((x, y - d / 2 + t / 2, top + .28), (w, t, .56)), ((x, y + d / 2 - t / 2, top + .28), (w, t, .56)), ((x - w / 2 + t / 2, y, top + .28), (t, d - 2 * t, .56)), ((x + w / 2 - t / 2, y, top + .28), (t, d - 2 * t, .56))): self.box(c, s, mat)
        if not detail: return
        side = self.rng.choice((-1, 1)); self.box((x + side * w * .2, y - d / 2 - .01, base + .95), (.95, .10, 1.9), dark); self.box((x + side * w * .2, y - d / 2 - .06, base + 2.0), (1.35, .20, .20), self.mat("lintel", (.20, .11, .06)))
        self.box((x + w / 2 + .01, y + side * d * .2, base + .95), (.10, .95, 1.9), dark)
        for k in (-1, 1):
            if h > 3: self.box((x + k * w * .3, y - d / 2 - .01, base + h * .74), (.5, .08, .42), dark); self.box((x + w / 2 + .01, y + k * d * .3, base + h * .74), (.08, .5, .42), dark)
        if self.rng.random() < .6: self.box((x - side * w * .22, y + d * .18, top + .95), (w * .42, d * .42, 1.9), mat)
        if self.rng.random() < .5: self.pot((x + side * w * .25, y - d * .25, top + .25), .5)
        if self.rng.random() < .85:
            c = self.rng.randrange(len(CLOTH)); m = self.mat(f"cloth{c}", CLOTH[c], rough=.95); aw = self.box((x, y - d / 2 - .8, base + 2.5), (w * .55, 1.6, .05), m); aw.rotation_euler.x = .22
        if self.rng.random() < .55:   # dyed cloth and mats drying on the roof
            c = self.rng.randrange(len(CLOTH)); self.box((x + side * w * .18, y + d * .20, top + .06), (w * .34, d * .30, .05), self.mat(f"cloth{c}", CLOTH[c], rough=.95))


CLOTH = ((.78, .07, .05), (.02, .36, .46), (.92, .46, .03), (.05, .10, .46), (.05, .36, .12), (.70, .08, .30))   # strong dyed colours


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def smooth(x: float) -> float:
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def along(pts, u):
    if len(pts) == 1: return pts[0].copy()
    f = max(0, min(.99999, u)) * (len(pts) - 1); i = int(f); return pts[i].lerp(pts[i + 1], f - i)


def noise2(x, y, seed=0.0):
    return (math.sin(x * .9 + seed) * math.cos(y * .8 - seed) + .5 * math.sin(x * 2.1 - y * 1.3 + seed * 2) + .25 * math.cos(x * 3.7 + y * 4.3 + seed)) / 1.75


# ================================================================ scenes
def ancient_city(s: Stage):
    s.sky(s.p.get("sky", "day"), fog=.0009)
    brick = [s.mat(f"brick{i}", c, vary=.18, scale=1.5, brick=True) for i, c in enumerate(((.52, .20, .10), (.66, .38, .19), (.74, .56, .36)))]
    s.grid(700, 700, 60, 60, s.mat("plain", (.56, .34, .15), vary=.22, scale=.08, bump=.2), lambda x, y: 0 if abs(x) < 75 and abs(y) < 75 else .8 * noise2(x * .05, y * .05))
    s.grid(150, 150, 1, 1, s.mat("street", (.47, .34, .22), vary=.18, scale=.9, bump=.3), loc=(0, 0, .02))
    B, N = 19.0, 3   # block pitch gives straight main streets
    for bx in range(-N, N + 1):
        for by in range(-N, N + 1):
            if (bx, by) in {(-2, 1), (-2, 2), (-1, 1), (-1, 2)}: continue
            far = max(abs(bx), abs(by)) >= 3
            for i in range(2):
                for j in range(2):
                    w, d, h = s.rng.uniform(6.0, 6.9), s.rng.uniform(6.0, 6.9), s.rng.choice((3.1, 3.4, 5.4, 5.8, 6.2))
                    s.house(bx * B + 9.5 + (i - .5) * 7.0, by * B + 9.5 + (j - .5) * 7.0, w, d, h, s.rng.choice(brick), detail=not far)
    # Raised citadel mound
    s.box((-19, 38, 2.0), (36, 36, 4.0), brick[2]); s.box((-19, 38, 4.6), (31, 31, 1.2), brick[0])
    for k in range(6): s.box((-19 + (k % 3 - 1) * 9, 32 + (k // 3) * 12, 7.2), (6.5, 8, 4), brick[k % 3])
    for k in range(9): s.box((-19, 19.4 - k * .5, 4.0 - k * .45), (7, .55, .45), brick[1])
    for x, y in ((3.6, -28), (-3.4, 12), (22.6, -8), (3.8, 42), (-60, -70), (62, -74), (70, 40), (-78, 10), (22, 26), (-22, -30), (41, 6), (41, -34), (3.5, 6), (22.4, -44), (60, -20), (-41, -8)): s.palm((x, y, 0), s.rng.uniform(5.5, 8))
    s.water(46, 600, (118, 0, .15), amp=.04, n=40, wl=5)
    s.crowd([[(-2.4, -6, 0), (-2.4, 62, 0)], [(-55, 0, 0), (58, 0, 0)], [(19, -50, 0), (19, 50, 0)]], 16)
    for x, y in ((14, 14), (-24, -24), (34, 33)): s.smoke((x, y, 6), 8, .55)
    s.birds((5, 10, 24), 10)
    s.pick([
        ([(70, -92, 46), (30, -78, 30)], [(-4, 6, 0), (-6, 14, 2)], 30),
        ([(1.2, -46, 1.75), (.4, -24, 1.9)], [(0, 10, 3.0), (0, 30, 3.4)], 26),
        ([(26, 2, 17), (4, -8, 13)], [(-19, 38, 5), (-19, 38, 5)], 34),
        ([(-1.8, -17, 1.1), (1.6, -13, 1.4)], [(6, 2, 2.4), (3, 16, 2.8)], 24),
        ([(0, -4, 62), (0, 12, 44)], [(0, 6, 0), (0, 22, 0)], 28),
    ])


def drain(s: Stage):
    """Cut-away street: covered brick drain, house outlets, flowing water, cover slabs lifting."""
    import numpy as np
    s.sky(s.p.get("sky", "day"), fog=.003)
    b1, b2 = s.mat("dbrick", (.52, .27, .15), vary=.2, brick=True, scale=1.5), s.mat("dbrick2", (.70, .48, .27), vary=.2, brick=True, scale=1.5)
    earth = s.mat("earth", (.26, .165, .10), vary=.3, scale=1.2, bump=.6); street = s.mat("st", (.48, .35, .23), vary=.18, scale=1.1, bump=.3)
    for side in (-1, 1):
        s.box((side * 4.6, 0, -1.6), (7.4, 44, 3.0), earth); s.box((side * 4.6, 0, -.05), (7.4, 44, .10), street)
        s.box((side * .77, 0, -.72), (.26, 44, 1.36), b1)
    s.box((0, 0, -1.50), (1.8, 44, .22), b2)
    w = s.grid(1.26, 44, 8, 240, s.mat("flow", (.03, .15, .19), rough=.05, bump=.1, scale=4), loc=(0, 0, -1.12))
    s.wave(w, lambda x, y, t, u: .035 * np.sin(y * 4.5 + t * 7) + .02 * np.sin(y * 9 + x * 5 + t * 11))
    for k in range(5):
        y = -14 + k * 8
        for side in (-1, 1):
            s.house(side * 6.4, y, 4.8, 6.4, 3.5 + (k % 2) * 1.4, b1 if k % 2 else b2)
            c = CLOTH[(k * 2 + (side > 0)) % len(CLOTH)]; aw = s.box((side * 3.6, y - 1.6, 2.45), (1.1, 2.6, .05), s.mat("cloth", c, rough=.95)); aw.rotation_euler.y = side * .25; s.box((side * 3.96, y + 1.7, 1.5), (.05, .95, 1.5), s.mat("cloth", CLOTH[(k + 3) % len(CLOTH)], rough=.95))
            s.box((side * 2.4, y + 1.4, -.12), (3.0, .5, .34), b2); s.box((side * 2.4, y + 1.4, .07), (3.0, .26, .06), s.mat("flow", (.03, .15, .19)))
            fall = s.box((side * .60, y + 1.4, -.55), (.07, .24, 1.05), s.mat("spill", (.45, .66, .74), rough=.1, emit=.12))
            s.on(lambda t, u, f=fall, p=k: setattr(f, "scale", (1 + .25 * math.sin(t * 13 + p), 1 + .12 * math.sin(t * 9 + p), 1)))
    slab = s.mat("slab", (.60, .49, .37), vary=.15, scale=2, bump=.4); lift = s.p.get("lift", True)
    for i in range(26):
        y = -20 + i * .92; o = s.box((0, y, .06), (1.95, .86, .15), slab)
        if lift:
            a = .06 + max(0, (y + 13)) * .020
            def up(t, u, o=o, a=a, y=y):
                k = smooth((u - a) / .20) if y > -13 else 0
                o.location = (k * 2.35, y, .06 + math.sin(math.pi * min(1, k)) * 1.5 + k * .06); o.rotation_euler.y = k * math.pi
            s.on(up)
    pit = s.lathe([(1.0, -1.35), (1.0, .02), (1.28, .02), (1.28, -1.6)], b1, (0, 7.6, 0), 28)
    s.crowd([[(3.3, 1, 0), (3.3, 24, 0)], [(-3.0, -6, 0), (-3.0, 22, 0)]], 6)   # nobody walks into the lens
    s.pick([
        ([(2.6, -19, 3.3), (1.9, -8, 2.7)], [(0, -8, -.6), (0, 4, -.9)], 26),
        ([(.35, -16, -.45), (.1, -4, -.55)], [(0, 0, -.9), (0, 14, -.95)], 22),
        ([(4.2, 1, 5.6), (-3.8, 3, 5.0)], [(0, 6, -.8), (0, 7.6, -1)], 28),
    ])


def great_bath(s: Stage):
    s.sky(s.p.get("sky", "gold"), fog=.002)
    b1, b2 = s.mat("bb", (.53, .28, .16), vary=.2, brick=True, scale=1.4), s.mat("bb2", (.45, .23, .14), vary=.2, brick=True, scale=1.4)
    # Archaeological dimensions: about 12 m x 7 m x 2.4 m deep
    L, W, D = 12.0, 7.0, 2.4
    s.grid(400, 400, 30, 30, s.mat("bg", (.42, .30, .19), vary=.2, scale=.1), loc=(0, 0, -4.05))
    s.box((0, 0, -3.3), (44, 36, 1.7), b2)
    for c, d in (((0, W / 2 + 4, -1.3), (30, 8, 2.6)), ((0, -W / 2 - 4, -1.3), (30, 8, 2.6)), ((L / 2 + 4.5, 0, -1.3), (9, W, 2.6)), ((-L / 2 - 4.5, 0, -1.3), (9, W, 2.6))): s.box(c, d, b1)
    for e in (-1, 1):
        for k in range(8): s.box((e * (L / 2 - .16 - k * .30), 0, -.18 - k * .29), (.32, 2.6, .30), b2)
    s.water(L, W, (0, 0, -.75), color=(.03, .20, .24), amp=.022, n=130, wl=.6)
    wood = s.mat("wood", (.24, .13, .07), vary=.25)
    for i in range(9):
        for y in (-1, 1):
            s.box((-12 + i * 3, y * 6.2, 1.5), (.75, .75, 3.0), b1)
    for x in (-1, 1):
        for i in (-1, 0, 1): s.box((x * 12, i * 3.1, 1.5), (.75, .75, 3.0), b1)
    for y in (-1, 1): s.box((0, y * 7.4, 3.15), (27, 3.6, .30), wood); s.box((0, y * 11, 2.2), (30, 3.6, 4.4), b2)
    for x in (-1, 1): s.box((x * 13.2, 0, 3.15), (3.6, 12, .30), wood); s.box((x * 16.6, 0, 2.2), (3.2, 25, 4.4), b2)
    s.crowd([[(-11, -5.3, 0), (11, -5.3, 0)], [(11, 4.6, 0), (-11, 4.6, 0)], [(8.6, -4, 0), (8.6, 4, 0)]], 8)
    for x, y in ((-7.6, 4.3), (7.4, 4.5), (7.9, -4.2)): s.pot((x, y, .3), .7)
    s.birds((0, 0, 15), 7, 14)
    s.pick([
        ([(15, -16, 17), (6, -17, 13.5)], [(0, 0, -.5), (0, 0, -.6)], 30),
        ([(-5.4, -3.75, 1.55), (2.8, -3.75, 1.75)], [(1.5, 1, -.5), (3, 2.5, -.3)], 24),
        ([(0, 0, 21), (2, -5, 13)], [(0, .1, -1), (0, .4, -1)], 30),
    ])


def excavation(s: Stage):
    s.sky(s.p.get("sky", "gold"), fog=.0028)
    b = s.mat("ruin", (.52, .31, .19), vary=.25, brick=True, scale=1.4); sand = s.mat("sand", (.56, .40, .26), vary=.2, scale=.35, bump=.35)
    s.grid(500, 500, 110, 110, sand, lambda x, y: (.35 * noise2(x * .22, y * .22) if max(abs(x), abs(y)) < 34 else 1.4 * noise2(x * .06, y * .06) + min(3, (max(abs(x), abs(y)) - 34) * .06)) - .25)
    for gx in range(-4, 5):
        for gy in range(-4, 4):
            if gx in (0,) : continue
            for (dx, dy, w, d) in ((0, -2.6, 6, .55), (-2.8, 0, .55, 5.4), (2.8, 0, .55, 5.4), (.4, 2.5, 4, .5)):
                h = s.rng.uniform(.5, 2.3)
                if s.rng.random() < .86: s.box((gx * 7.2 + dx, gy * 7.2 + dy, h / 2 - .2), (w * s.rng.uniform(.6, 1), d if d < 1 else d * s.rng.uniform(.6, 1), h), b)
    for r, z, h in ((13, 2, 4), (10.5, 5, 2.4), (6.2, 7.2, 4.6), (5.0, 11.6, 1.4)): s.lathe([(r, 0), (r * .93, h)], b, (-6, 47, z - 2), 36, smooth=False)
    for i, (x, y) in enumerate(((1.4, -7), (-1.2, -2), (1.0, 4), (.6, 13))): s.person([(x, y, 0), (x + .5, y + .5, 0)], ((.72, .70, .62), (.24, .34, .46), (.60, .46, .28), (.36, .42, .32))[i], i * .23, still=True)
    s.crowd([[(0, -26, 0), (0, 32, 0)]], 3, ((.70, .68, .60), (.25, .33, .42)))
    s.birds((-6, 44, 19), 8, 11)
    s.pick([
        ([(17, -34, 9), (6, -29, 5.5)], [(-3, 20, 3), (-5, 42, 5)], 30),
        ([(1.6, -21, 1.6), (.4, -9, 1.7)], [(-1, 6, 1.4), (-4, 40, 5)], 28),
        ([(-32, 6, 21), (-24, 20, 17)], [(-6, 40, 5), (-6, 45, 7)], 34),
    ])


def desert_pyramid(s: Stage):
    s.sky(s.p.get("sky", "gold"), fog=.0009)
    st = s.mat("lime", (.66, .52, .35), vary=.2, brick=True, scale=.6)
    s.grid(1600, 1600, 130, 130, s.mat("dune", (.70, .50, .31), vary=.12, scale=.06, bump=.3), lambda x, y: 0 if math.hypot(x, y - 40) < 120 else 5 * noise2(x * .02, y * .017))
    for cx, cy, b, h, n in ((0, 60, 115, 73, 60), (-150, 170, 107, 68, 44), (-255, 262, 55, 33, 28)):
        for k in range(n):
            q = b * (1 - k / n); s.box((cx, cy, h * (k + .5) / n), (q, q, h / n), st)
    stone = s.mat("block", (.68, .55, .38), vary=.15, bump=.3)
    for k in range(3):
        y = -26 - k * 11; sled = s.empty(); s.box((0, 0, .85), (2.3, 1.5, 1.3), stone, parent=sled); s.box((0, 0, .15), (3.0, 1.7, .16), s.mat("wood", (.24, .13, .07)), parent=sled)
        s.on(lambda t, u, o=sled, y=y, k=k: setattr(o, "location", (-16 + t * .62 + k * 7, y, 0)))
        for i in range(8):
            x0 = -12.6 + k * 7 + (i // 2) * 1.15; s.person([(x0, y + (i % 2 - .5) * 1.3, 0), (x0 + 60, y + (i % 2 - .5) * 1.3, 0)], (.82, .76, .64), 0, .54, .97)
    for x, y in ((30, -20), (34, -26), (-38, -14)): s.palm((x, y, 0), 7)
    s.birds((0, 0, 32), 8, 22)
    s.pick([([(70, -95, 20), (34, -86, 11)], [(-6, 40, 22), (-6, 50, 26)], 28), ([(-10, -44, 1.7), (3, -43, 2.1)], [(-2, -20, 3), (4, 40, 20)], 24), ([(120, -30, 92), (80, -70, 78)], [(0, 60, 20), (0, 60, 24)], 32)])


# ---------------------------------------------------------------- maps, charts, timeline
def map3d(s: Stage):
    """Real Natural Earth geography, extruded, with pins at true coordinates."""
    from shapely.geometry import Polygon, box as sbox
    from shapely.validation import make_valid
    p = s.p; lat0, lon0 = p["center"]; span = float(p.get("span", 24)); k = 40.0 / span; cl = math.cos(math.radians(lat0)); hi = set(p.get("highlight") or [])
    s.sky("studio"); s.grid(400, 400, 1, 1, s.mat("sea", (.010, .045, .085), rough=.32, vary=.25, scale=.12, bump=.15))
    X, Y = lambda lon: (lon - lon0) * cl * k, lambda lat: (lat - lat0) * k
    land, high, line = s.mat("land", (.19, .22, .20), rough=.85, vary=.25, scale=.35, bump=.35), s.mat("high", (.56, .33, .13), rough=.75, vary=.25, scale=.35, bump=.35), s.glow("border", (.55, .68, .78), .55)
    win = sbox(lon0 - span * 1.7 / cl, lat0 - span * 1.4, lon0 + span * 1.7 / cl, lat0 + span * 1.7)
    for name, polys in topology():
        H = .85 if name in hi else .5
        for rings in polys:
            if len(rings[0]) < 4: continue
            g = Polygon(rings[0], rings[1:]); g = g if g.is_valid else make_valid(g)
            if not g.intersects(win): continue
            g = g.intersection(win)
            for q in getattr(g, "geoms", [g]):
                if q.geom_type != "Polygon" or q.area < .0015: continue
                cu = bpy.data.curves.new("land", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = H / 2
                for r in [q.exterior, *q.interiors]:
                    co = [(X(a), Y(b)) for a, b in r.coords[:-1]]; sp = cu.splines.new("POLY"); sp.points.add(len(co) - 1); sp.use_cyclic_u = True
                    for pt, c in zip(sp.points, co): pt.co = (*c, 0, 1)
                    if q.area > .02: s.path([(*c, H + .015) for c in co + co[:1]], .022, line)
                cu.materials.append(high if name in hi else land); o = s.link(bpy.data.objects.new("land", cu)); o.location.z = H / 2
    top = .87 if hi else .52; pin, water = s.glow("pin", (1, .62, .12), 3.2), s.glow("river", (.10, .55, 1), 1.5)
    for r in p.get("rivers") or []: s.path([(X(b), Y(a), top + .04) for a, b in r], .10, water, grow=(.02, .45))
    for r in p.get("routes") or []:
        pts = [Vector((X(b), Y(a), top)) for a, b in r]
        for a, b in zip(pts, pts[1:]): s.path([a.lerp(b, i / 24) + Vector((0, 0, .12 + (b - a).length * .16 * math.sin(math.pi * i / 24))) for i in range(25)], .075, pin, grow=(.18, .72))
    ms = p.get("markers") or []
    for i, m in enumerate(ms):
        x, y, a = X(m["lon"]), Y(m["lat"]), .10 + .55 * i / max(1, len(ms)); big = m.get("main"); h = 3.4 if big else 2.2
        root = s.empty((x, y, top)); s.lathe([(.02, 0), (.07, h)], pin, parent=root, seg=10); s.ball((0, 0, h), .34 if big else .24, pin, 16, root); ring = s.torus(.7, .05, pin, (0, 0, .06), 40, 6, root)
        s.on(lambda t, u, r=root, a=a: setattr(r, "scale", (1, 1, max(.001, ease((u - a) / .10))) if u > a else (.001,) * 3))
        s.on(lambda t, u, q=ring, i=i: setattr(q, "scale", (.5 + 1.1 * ((t * .6 + i * .3) % 1),) * 3))
        dx, dy = m.get("offset", (0, 0)); s.label(m["label"], (x + dx, y + dy, top + h + (1.25 if big else .95)), 1.9 if big else 1.35, (255, 214, 140) if big else (240, 246, 255), appear=a + .05)
    L = bpy.data.lights.new("key", "AREA"); L.energy, L.size, L.color = 5200, 16, (1, .84, .64); o = s.link(bpy.data.objects.new("key", L)); o.location = (-18, -6, 20); o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat("-Z", "Y").to_euler()
    s.pick([([(5, -31, 27), (-2, -23, 22)], [(0, 1, 0), (0, 1.5, 0)], 32), ([(-20, -20, 14), (-8, -21, 13)], [(0, 1, 0), (1, 2, 0)], 32), ([(0, -9, 46), (0, -17, 27)], [(0, 0, 0), (0, 1.5, 0)], 34)])


def bars(s: Stage):
    """Animated 3D column chart. Heights are proportional to the sourced values."""
    s.sky("studio"); p = s.p; vals = [float(v) for v in p["values"]]; labs = p["labels"]; n = len(vals); peak = max(vals); unit = p.get("unit", "")
    floor = s.mat("floor", (.018, .034, .062), rough=.22); s.grid(300, 300, 1, 1, floor)
    cols = [(.95, .52, .12), (.10, .52, .92), (.10, .68, .52), (.62, .36, .92), (.90, .28, .30), (.85, .78, .30)]; gap = min(4.4, 17.6 / n); W = gap * .52; log = p.get("scale") == "log"; lo = math.log10(min(vals)) - .6 if log else 0
    for g in range(1, 6): s.box((0, 2.2, g * 1.55), (n * gap + 2, .02, .02), s.glow("gridl", (.20, .34, .52), .35))
    for i, v in enumerate(vals):
        H = 7.6 * ((math.log10(v) - lo) / (math.log10(peak) - lo) if log else v / peak); x = (i - (n - 1) / 2) * gap; hot = p.get("focus") in (None, i); c = cols[i % 6] if hot else tuple(q * .40 for q in cols[i % 6])
        b = s.box((x, 0, .5), (W, W, 1), s.mat(f"bar{i}", c, rough=.28, emit=.10)); cap = s.box((x, 0, 1), (W * 1.08, W * 1.08, .07), s.glow(f"cap{i}", c, 2.6)); a = .06 + .34 * i / n
        lab = s.label(f"{v:,.10g}{(' ' + unit) if unit else ''}", (x, -.2, 1), .98, (255, 244, 220), appear=a + .02); s.label(labs[i], (x, -W * .5 - 1.5, .55), .92, (214, 228, 246), appear=a)
        def step(t, u, b=b, cap=cap, lab=lab, H=H, a=a):
            h = max(.02, H * ease((u - a) / .30)); b.scale.z = h; b.location.z = h / 2; cap.location.z = h + .035; lab.location.z = h + .85
        s.on(step)
    if p.get("title"): s.label(p["title"], (0, 2.6, 10.4), 1.55, (255, 214, 140))
    L = bpy.data.lights.new("key", "AREA"); L.energy, L.size, L.color = 1700, 10, (.70, .84, 1); o = s.link(bpy.data.objects.new("key", L)); o.location = (-9, -12, 13); o.rotation_euler = (Vector((0, 0, 3)) - o.location).to_track_quat("-Z", "Y").to_euler()
    z = 1.55 if s.portrait else 1.0
    s.pick([([(-8, -24 * z, 7.5), (4, -21.5 * z, 6.6)], [(0, 0, 4.6), (0, 0, 5.0)], 30), ([(9, -23 * z, 4.2), (-3, -22 * z, 7.0)], [(0, 0, 4.4), (0, 0, 5.0)], 30)])


def timeline(s: Stage):
    """Camera travels past monuments, one per dated event."""
    s.sky("studio", fog=.016); ev = s.p["events"]; gap = 9.0; s.grid(400, 400, 1, 1, s.mat("floor", (.02, .036, .066), rough=.20)); n = len(ev); L = (n - 1) * gap
    s.path([(-gap, 0, .10), (L + gap, 0, .10)], .07, s.glow("rail", (1, .60, .14), 3), grow=(0, .9)); stone = s.mat("slab", (.10, .15, .24), rough=.35, vary=.15)
    for i, e in enumerate(ev):
        x = i * gap; s.box((x, 2.2, 2.7), (5.4, .5, 5.4), stone); s.box((x, 1.92, 5.44), (5.4, .06, .08), s.glow("trim", (1, .60, .14), 2.6)); s.lathe([(.9, 0), (.8, .35), (.2, .5)], stone, (x, 0, 0), 28); orb = s.ball((x, 0, 1.0), .34, s.glow("orb", (1, .66, .20), 4), 18); a = max(0, (i - .55) / max(1, n))
        s.label(e["when"], (x, 1.90, 4.0), 1.55, (255, 206, 120), face=False, appear=a); s.label(e["label"], (x, 1.90, 1.95), 1.02, (236, 243, 255), face=False, appear=a + .03); s.on(lambda t, u, o=orb, i=i: setattr(o.location, "z", 1.05 + .10 * math.sin(t * 2 + i)))
    d = 12.5 if s.portrait else 9.2
    s.camera([(-2.2, -d, 2.7), (L + .8, -d, 3.0)], [(.6, 1.6, 2.9), (L + .2, 1.6, 2.9)], 30)


# ---------------------------------------------------------------- space
def _disk_mat(s, inner, outer, spin, tilt_glow=2.2):
    m = bpy.data.materials.new("disk"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); N = n.new
    tc, sep = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sep.inputs[0])
    ln = N("ShaderNodeVectorMath"); ln.operation = "LENGTH"; l.new(tc.outputs["Object"], ln.inputs[0]); rad = N("ShaderNodeMapRange"); rad.inputs["From Min"].default_value, rad.inputs["From Max"].default_value = inner, outer; l.new(ln.outputs["Value"], rad.inputs["Value"])
    at = N("ShaderNodeMath"); at.operation = "ARCTAN2"; l.new(sep.outputs[1], at.inputs[0]); l.new(sep.outputs[0], at.inputs[1])
    # Spiral coordinate so rings shear as they rotate; sin/cos avoids an angular seam.
    sh = N("ShaderNodeMath"); sh.operation = "MULTIPLY_ADD"; sh.inputs[1].default_value = -3.0; l.new(rad.outputs[0], sh.inputs[0]); l.new(at.outputs[0], sh.inputs[2]); rot = N("ShaderNodeMath"); rot.operation = "ADD"; l.new(sh.outputs[0], rot.inputs[0])
    si, co = N("ShaderNodeMath"), N("ShaderNodeMath"); si.operation, co.operation = "SINE", "COSINE"; l.new(rot.outputs[0], si.inputs[0]); l.new(rot.outputs[0], co.inputs[0]); r5 = N("ShaderNodeMath"); r5.operation = "MULTIPLY"; r5.inputs[1].default_value = 9; l.new(rad.outputs[0], r5.inputs[0])
    cb, nz = N("ShaderNodeCombineXYZ"), N("ShaderNodeTexNoise"); l.new(si.outputs[0], cb.inputs[0]); l.new(co.outputs[0], cb.inputs[1]); l.new(r5.outputs[0], cb.inputs[2]); nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.7, 8; l.new(cb.outputs[0], nz.inputs["Vector"])
    ramp = N("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.elements[0].color = (1, .86, .62, 1); cr.elements[1].color = (.30, .035, .008, 1); e = cr.elements.new(.35); e.color = (1, .42, .09, 1); l.new(rad.outputs[0], ramp.inputs[0])
    fall = N("ShaderNodeValToRGB"); f = fall.color_ramp; f.elements[0].position, f.elements[0].color = 0, (0, 0, 0, 1); f.elements[1].position, f.elements[1].color = 1, (0, 0, 0, 1); q = f.elements.new(.05); q.color = (1, 1, 1, 1); q = f.elements.new(.45); q.color = (.42, .42, .42, 1); l.new(rad.outputs[0], fall.inputs[0])
    ct = N("ShaderNodeMapRange"); ct.inputs["From Min"].default_value, ct.inputs["From Max"].default_value = .36, .68; l.new(nz.outputs[0], ct.inputs["Value"]); dens = N("ShaderNodeMath"); dens.operation = "MULTIPLY"; l.new(ct.outputs[0], dens.inputs[0]); l.new(fall.outputs[0], dens.inputs[1])
    # Relativistic beaming: the side turning towards us is brighter.
    bm = N("ShaderNodeMapRange"); bm.inputs["From Min"].default_value, bm.inputs["From Max"].default_value = -outer, outer; bm.inputs["To Min"].default_value, bm.inputs["To Max"].default_value = 1.9, .55; l.new(sep.outputs[0], bm.inputs["Value"])
    st = N("ShaderNodeMath"); st.operation = "MULTIPLY"; l.new(bm.outputs[0], st.inputs[0]); st.inputs[1].default_value = tilt_glow
    em, tr, mx, o = N("ShaderNodeEmission"), N("ShaderNodeBsdfTransparent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial"); l.new(ramp.outputs[0], em.inputs[0]); l.new(st.outputs[0], em.inputs[1]); l.new(dens.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    s.on(lambda t, u: setattr(rot.inputs[1], "default_value", -t * spin)); return m


def _ring(s, r0, r1, mat, seg=160, parent=None):
    v = [(r * math.cos(TAU * i / seg), r * math.sin(TAU * i / seg), 0) for r in (r0, r1) for i in range(seg)]; o = s.mesh("ring", v, [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)], mat)
    if parent: o.parent = parent
    return o


def hole(s, loc=(0, 0, 0), R=2.0, disk=True, spin=.55):
    """Shadow, orbiting disk and the light the hole bends over its poles (drawn as a camera-facing halo)."""
    root = s.empty(loc); s.ball((0, 0, 0), R, s.glow("shadow", (0, 0, 0), 0), 48, root)
    if disk: _ring(s, R * 1.45, R * 4.6, _disk_mat(s, R * 1.45, R * 4.6, spin, 3.0), parent=root)
    halo = s.empty(loc); _ring(s, R * 1.02, R * (1.75 if disk else 1.16), _disk_mat(s, R * 1.02, R * (1.75 if disk else 1.16), spin * .5, 2.4), parent=halo); s.torus(R * 1.05, R * .018, s.glow("photon", (1, .82, .58), 6), seg=128, ring=6, parent=halo)
    s.late.append(lambda t, u: (setattr(halo, "rotation_mode", "QUATERNION"), setattr(halo, "rotation_quaternion", (s.cam.location - Vector(root.location)).to_track_quat("Z", "Y")), setattr(halo, "location", root.location))); return root


def black_hole(s: Stage):
    s.sky("space"); hole(s); s.pick([([(4, -27, 5.2), (-3, -17, 2.6)], [(0, 0, 0), (0, 0, 0)], 34), ([(-13, -12, 1.4), (-9, -14, 2.4)], [(1, 0, 0), (0, 0, 0)], 28), ([(2, -15, 15), (9, -14, 9)], [(0, 0, 0), (0, 0, 0)], 34)])


def infall(s: Stage):
    """Gas and a stretched star spiralling into the disk."""
    s.sky("space"); hole(s); hot, star = s.glow("gas", (1, .50, .16), 3.4), s.glow("star", (.72, .84, 1), 5)
    for i in range(110):
        o = s.ball((0, 0, 0), s.rng.uniform(.03, .10), star if i % 9 == 0 else hot, 8); r0, a0, z0, ph = s.rng.uniform(9, 16), s.rng.random() * TAU, s.rng.uniform(-.6, .6), s.rng.random()
        def step(t, u, o=o, r0=r0, a0=a0, z0=z0, ph=ph):
            k = (t * .075 + ph) % 1; r = 2.2 + (r0 - 2.2) * (1 - k) ** .8; a = a0 + 26 / (r + 2.4) * k * 1.7; o.location = (r * math.cos(a), r * math.sin(a), z0 * (r - 2) / 12); o.scale = (1 + k * 3.0, 1, 1); o.rotation_euler.z = a + math.pi / 2
        s.on(step)
    s.pick([([(-6, -17, 7.5), (3, -13, 5)], [(0, 0, 0), (0, 0, 0)], 28), ([(12, -5, 1.6), (8, -10, 2.2)], [(0, 0, 0), (0, 0, 0)], 24)])


def star_orbits(s: Stage):
    """Stars circling an unseen mass on Kepler ellipses, with the S2 star highlighted."""
    s.sky("space"); focus = s.ball((0, 0, 0), .16, s.glow("shadow", (0, 0, 0), 0), 24); s.torus(.24, .02, s.glow("mark", (1, .55, .14), 5), seg=48, ring=6)
    data = [(5.2, .88, 16.0, .4, .6, (.20, .55, 1), .20), (3.6, .55, 12, 2.0, -.5, (1, .50, .10), .13), (6.8, .40, 26, 3.4, .35, (1, .18, .12), .14), (4.4, .72, 14, 4.6, .9, (.15, .85, .80), .12), (7.8, .62, 32, 5.5, -.3, (1, .78, .15), .13), (2.6, .30, 9, 1.2, .2, (.75, .25, 1), .10)]
    for i, (a, e, T, w, inc, c, r) in enumerate(data):
        ro = s.empty(); ro.rotation_euler = (inc, 0, w); pt = lambda E, a=a, e=e: Vector((a * (math.cos(E) - e), a * math.sqrt(1 - e * e) * math.sin(E), 0)); s.path([pt(TAU * k / 140) for k in range(141)], .028 if i == 0 else .012, s.glow(f"orb{i}", c, 1.6 if i == 0 else .5)).parent = ro; st = s.ball((0, 0, 0), r, s.glow(f"s{i}", c, 3.2), 18); st.parent = ro
        def step(t, u, st=st, pt=pt, e=e, T=T, i=i):
            M = TAU * (t / T * 1.6 + i * .21 + .35); E = M
            for _ in range(7): E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
            st.location = pt(E)
        s.on(step)
    if s.p.get("label"): s.label(s.p["label"], (0, 0, -1.3), .85, (255, 206, 130), appear=.25)
    s.pick([([(3, -17, 9), (-5, -13, 6)], [(0, 0, 0), (0, 0, 0)], 30), ([(-9, -6, 11), (-3, -9, 7)], [(0, 0, 0), (0, 0, 0)], 30)])


def spacetime(s: Stage):
    """Gravity well: a glowing grid bends as mass collapses to a point."""
    import numpy as np
    s.sky("space"); depth = float(s.p.get("depth", 7.5)); wire = s.glow("wire", (.12, .50, 1), 1.5); lines = []
    for ax in (0, 1):
        for i in range(-12, 13):
            pts = [((i * 1.2, q * .4) if ax else (q * .4, i * 1.2)) for q in range(-38, 39)]; o = s.path([(*q, 0) for q in pts], .022, wire); lines.append((o.data.splines[0], pts))
    star = s.ball((0, 0, 0), 1.0, s.glow("star", (1, .78, .42), 5), 32); bh = s.ball((0, 0, 0), .62, s.glow("bh", (0, 0, 0), 0), 32); rim = s.torus(.70, .035, s.glow("rim", (1, .60, .20), 6), seg=64, ring=6)
    def step(t, u):
        k = smooth((u - .15) / .5); D = 1.3 + (depth - 1.3) * k; w = 2.6 - 1.7 * k
        for sp, pts in lines:
            for q, (x, y) in zip(sp.points, pts): q.co = (x, y, -D * w / math.sqrt(x * x + y * y + w * w), 1)
        z = -D + 1.0 + .2 * k; star.location = bh.location = rim.location = (0, 0, z); star.scale = (max(.001, 1.5 * (1 - smooth((u - .30) / .22))),) * 3; bh.scale = rim.scale = (max(.001, smooth((u - .48) / .08)),) * 3
    s.on(step)
    m = s.glow("photon", (1, .92, .62), 7)
    for i in range(16):
        b = s.ball((0, 0, 0), .09, m, 8); a0 = TAU * i / 16
        def fly(t, u, b=b, a0=a0, i=i):
            k = (t * .12 + i * .23) % 1; r = 13 * (1 - k); a = a0 + 2.4 * k * k; kk = smooth((u - .15) / .5); D, w = 1.3 + (depth - 1.3) * kk, 2.6 - 1.7 * kk; b.location = (r * math.cos(a), r * math.sin(a), -D * w / math.sqrt(r * r + w * w) + .15)
        s.on(fly)
    s.pick([([(0, -19, 10), (7, -14, 6.5)], [(0, 0, -2), (0, 0, -3)], 28), ([(-11, -11, 3.5), (-6, -13, 6)], [(0, 0, -2), (0, 0, -3)], 28)])


def merger(s: Stage):
    """Two black holes spiral together and send out ripples."""
    import numpy as np
    s.sky("space"); a, b = hole(s, R=.85, disk=False), hole(s, R=.70, disk=False); g = s.grid(64, 64, 210, 210, s.mat("sheet", (.02, .12, .34), rough=.25, metal=.4, emit=.10), loc=(0, 0, -2.2)); st = {"p": 0.0}; T = s.frames / s.fps
    def phase(t): k = min(1, t / (T * .72)); return 2.2 * t + 9.0 * k ** 4, max(.02, 4.2 * (1 - k ** 2.6))
    def move(t, u): p, r = phase(t); a.location, b.location = (r * math.cos(p), r * math.sin(p), 0), (-r * math.cos(p), -r * math.sin(p), 0)
    s.on(move)
    def rip(x, y, t, u):
        r = np.sqrt(x * x + y * y); th = np.arctan2(y, x); p, _ = phase(t); amp = .20 + .75 * smooth(t / (T * .72)) * (1 if t < T * .74 else max(0, 1 - (t - T * .74) / (T * .3))); return amp * np.sin(2 * p - 2 * th - r * .62) * np.exp(-r / 26) * np.clip(r / 5, 0, 1) - 1.6 / np.sqrt(1 + r * r * .12)
    s.wave(g, rip); s.pick([([(0, -25, 12), (9, -21, 8)], [(0, 0, -1), (0, 0, -1)], 30), ([(-14, -13, 5), (-8, -16, 6.5)], [(0, 0, -1), (0, 0, -1)], 28)])


def radio_dishes(s: Stage):
    s.sky(s.p.get("sky", "night"), fog=.0028, stars=True); s.grid(900, 900, 120, 120, s.mat("plateau", (.24, .17, .125), vary=.25, scale=.2, bump=.5), lambda x, y: .25 * noise2(x * .12, y * .12) if y < 90 else .02 * (y - 90) ** 1.18 * (1 + .7 * noise2(x * .022, y * .02)))
    white, steel = s.mat("dish", (.74, .77, .80), rough=.45), s.mat("steel", (.30, .33, .37), rough=.4, metal=.6); red = s.glow("beacon", (1, .10, .06), 9)
    for i, (x, y, k) in enumerate(((0, 0, 1.0), (-15, 13, 1), (14, 15, 1), (-29, 31, 1), (27, 37, 1), (2, 40, 1), (-10, 62, 1), (46, 58, 1))):
        s.lathe([(2.4, 0), (1.7, .5), (.85, .9), (.75, 4.2)], steel, (x, y, 0), 20); head = s.empty((x, y, 5.0)); s.box((0, 0, -.5), (2.2, 1.5, 1.3), steel, parent=head); di = s.empty((0, 0, .5)); di.parent = head
        s.lathe([(max(.02, r), .078 * r * r) for r in [q * .42 for q in range(11)]] + [(4.25, 1.45), (4.1, 1.28)] + [(max(.02, r), .078 * r * r - .14) for r in [q * .42 for q in range(9, -1, -1)]], white, (0, 0, .5), 40, di)
        for q in range(4): an = TAU * q / 4 + .4; s.cyl((3.3 * math.cos(an), 3.3 * math.sin(an), 1.4), (.18 * math.cos(an), .18 * math.sin(an), 4.0), .05, steel, seg=6, parent=di)
        s.ball((0, 0, 4.0), .34, steel, 12, di); lamp = s.ball((0, 0, 4.42), .09, red, 8, di); s.on(lambda t, u, l=lamp, i=i: setattr(l, "scale", (1.0 if (t + i * .2) % 1.6 < .8 else .02,) * 3))
        s.on(lambda t, u, h=head, d=di: (setattr(h.rotation_euler, "z", -.75 + .95 * smooth(u)), setattr(d.rotation_euler, "x", .95 - .38 * smooth(u))))
    s.pick([([(-13, -25, 2.2), (-4, -22, 3.2)], [(1, 8, 6), (2, 10, 7.5)], 26), ([(24, -20, 14), (12, -26, 11)], [(-2, 16, 4), (0, 18, 6)], 30), ([(-5, -11, 1.3), (4, -12, 1.5)], [(0, 0, 7.5), (0, 2, 8.5)], 22)])


def globe(s: Stage):
    """Earth from real coastlines, with markers and links at true coordinates."""
    from PIL import Image, ImageDraw
    s.sky("space"); W, H = 4096, 2048; im = Image.new("RGB", (W, H), (7, 26, 54)); d = ImageDraw.Draw(im); P = lambda r: [((a + 180) / 360 * W, (90 - b) / 180 * H) for a, b in r]
    for name, polys in topology():
        for rings in polys:
            if len(rings[0]) > 3: lat = sum(q[1] for q in rings[0]) / len(rings[0]); d.polygon(P(rings[0]), fill=(222, 230, 238) if abs(lat) > 66 else (104, 96, 62) if 12 < abs(lat) < 33 else (46, 82, 50), outline=(130, 150, 130))
    f = s.cache / "earth.png"; im.save(f); m = bpy.data.materials.new("earth"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; tex = n.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(f)); l.new(tex.outputs[0], n["Principled BSDF"].inputs["Base Color"]); n["Principled BSDF"].inputs["Roughness"].default_value = .55
    R, A, B = 5.0, 128, 64; v = [(R * math.cos(math.pi * (j / B - .5)) * math.cos(TAU * i / A - math.pi), R * math.cos(math.pi * (j / B - .5)) * math.sin(TAU * i / A - math.pi), R * math.sin(math.pi * (j / B - .5))) for j in range(B + 1) for i in range(A + 1)]
    fc = [(j * (A + 1) + i, j * (A + 1) + i + 1, (j + 1) * (A + 1) + i + 1, (j + 1) * (A + 1) + i) for j in range(B) for i in range(A)]; o = s.mesh("earth", v, fc, m, smooth=True); uv = o.data.uv_layers.new(); uv.data.foreach_set("uv", [c for poly in o.data.polygons for li in poly.loop_indices for c in ((o.data.loops[li].vertex_index % (A + 1)) / A, (o.data.loops[li].vertex_index // (A + 1)) / B)])
    root = s.empty(); o.parent = root; ll = lambda lat, lon, r=R: Vector((r * math.cos(math.radians(lat)) * math.cos(math.radians(lon)), r * math.cos(math.radians(lat)) * math.sin(math.radians(lon)), r * math.sin(math.radians(lat)))); mk = s.p.get("markers") or []; pin, arc = s.glow("pin", (1, .60, .12), 5), s.glow("arc", (.25, .75, 1), 3)
    for i, q in enumerate(mk): s.ball(ll(q["lat"], q["lon"], R + .04), .11, pin, 12, root); tag = s.label(q["label"], ll(q["lat"], q["lon"], R + .75), .52, (255, 226, 170), appear=.08 + .5 * i / len(mk)); tag.parent = root
    if s.p.get("links"):
        for i, a in enumerate(mk):
            for b in mk[i + 1:]:
                pa, pb = ll(a["lat"], a["lon"], 1).normalized(), ll(b["lat"], b["lon"], 1).normalized(); w = math.acos(max(-1, min(1, pa.dot(pb))))
                if w < .02: continue
                s.path([(pa * math.sin((1 - k / 30) * w) + pb * math.sin(k / 30 * w)) / math.sin(w) * (R + .05 + .9 * w / 2 * math.sin(math.pi * k / 30)) for k in range(31)], .022, arc, grow=(.15 + .4 * i / len(mk), .7)).parent = root
    lon0 = float(s.p.get("lon", mk[0]["lon"] if mk else 70)); s.on(lambda t, u: setattr(root.rotation_euler, "z", math.radians(-90 - lon0 - 22 + 34 * u))); lat = float(s.p.get("lat", 15)); z = 1.5 if s.portrait else 1.0
    s.pick([([(0, -19 * z, 3 + lat * .22), (0, -14.5 * z, 2 + lat * .2)], [(0, 0, 0), (0, 0, .2)], 30), ([(-3, -11 * z, 3 + lat * .1), (2, -12 * z, 2 + lat * .1)], [(0, 0, .8), (0, 0, .4)], 24)])


# ---------------------------------------------------------------- general-purpose sets for researched topics
def ocean_ship(s: Stage):
    import numpy as np
    s.sky(s.p.get("sky", "dusk"), fog=.0024); amp = float(s.p.get("storm", .55)); sea = s.grid(420, 420, 230, 230, s.mat("sea", (.012, .065, .085), rough=.10, bump=.25, scale=.6)); H = lambda x, y, t: amp * (np.sin(x * .16 + t * .9) + .7 * np.sin(y * .21 - t * .8 + x * .05) + .32 * np.sin((x + y) * .48 + t * 1.7) + .16 * np.sin(x * .9 - t * 2.6)); s.wave(sea, lambda x, y, t, u: H(x, y, t)); ship = s.empty(); wood, dark, sail = s.mat("hull", (.20, .10, .055), vary=.25, bump=.2), s.mat("deck", (.36, .23, .13), vary=.2), s.mat("sail", (.80, .74, .62), rough=.95, vary=.06)
    v, f, secs = [], [], 15
    for i in range(secs):
        k = i / (secs - 1); x = -9 + 18 * k; w = 2.5 * math.sin(math.pi * min(.97, .12 + .86 * k)) ** .6; z = 1.6 + 1.7 * (2 * k - 1) ** 2; v += [(x, -w, z), (x, -w * .75, -.5), (x, 0, -1.5), (x, w * .75, -.5), (x, w, z)]
        if i: f += [((i - 1) * 5 + j, (i - 1) * 5 + j + 1, i * 5 + j + 1, i * 5 + j) for j in range(4)] + [((i - 1) * 5 + 4, (i - 1) * 5, i * 5, i * 5 + 4)]
    f += [(0, 1, 2, 3, 4), tuple(reversed([(secs - 1) * 5 + j for j in range(5)]))]; s.mesh("hull", v, f, wood).parent = ship; s.box((-6.8, 0, 3.4), (3.4, 3.4, 1.6), dark, parent=ship)
    for x, h, ws in ((-4.5, 9, 5.4), (1, 12, 7.2), (6, 9.5, 5.6)):
        s.cyl((x, 0, 1), (x, 0, h + 2), .16, dark, .09, parent=ship)
        for z0, sc in ((h * .30, 1), (h * .66, .74)):
            q = [(x + .2 + 1.2 * math.sin(math.pi * j / 6), (i / 8 - .5) * ws * sc, z0 + 1.4 + j / 6 * h * .30) for j in range(7) for i in range(9)]; o = s.mesh("sail", q, [(j * 9 + i, j * 9 + i + 1, (j + 1) * 9 + i + 1, (j + 1) * 9 + i) for j in range(6) for i in range(8)], sail, smooth=True); o.parent = ship; s.cyl((x, -ws * sc * .53, z0 + 1.4 + h * .30), (x, ws * sc * .53, z0 + 1.4 + h * .30), .08, dark, parent=ship)
    s.on(lambda t, u: (setattr(ship, "location", (t * .8 - 5, 0, float(H(np.float32(t * .8 - 5), np.float32(0), t)) * .7 + .3)), setattr(ship, "rotation_euler", (.09 * amp * math.sin(t * .8), .07 * amp * math.sin(t * 1.1 + 1), .02 * math.sin(t * .4))))); s.birds((4, 0, 17), 7, 12)
    s.pick([([(24, -30, 5), (13, -25, 4)], [(0, 0, 5), (3, 0, 5.5)], 30), ([(-26, -18, 13), (-10, -30, 9)], [(0, 0, 4), (3, 0, 4)], 30), ([(33, 5, 2.4), (24, -7, 3)], [(0, 0, 5), (3, 0, 6)], 34)])


def mountains(s: Stage):
    import numpy as np
    polar = s.p.get("style") == "polar"; volcano = s.p.get("style") == "volcano"; s.sky(s.p.get("sky", "dawn"), fog=.0013); rng = np.random.default_rng(s.shot.get("seed", 7)); n = 230; ax = np.linspace(-1, 1, n + 1); X, Y = np.meshgrid(ax * 210, ax * 210); Z = np.zeros_like(X); fr, am = .012, 1.0
    for _ in range(6):
        a, b, c = rng.uniform(0, 6.3, 3); th = rng.uniform(0, 3.14); u_, w_ = X * math.cos(th) + Y * math.sin(th), Y * math.cos(th) - X * math.sin(th); Z += am * (1 - np.abs(np.sin(u_ * fr + a + .8 * np.sin(w_ * fr * .7 + b)) * np.cos(w_ * fr * .8 + c))) ** 2; fr *= 1.95; am *= .47
    Z = (Z - Z.min()) / np.ptp(Z); near = np.clip((Y + 60) / 120, 0, 1); Z = Z * (12 + 46 * near) - 6
    if volcano: r = np.hypot(X, Y - 60); cone = 62 * np.exp(-r / 46); cone = np.where(r < 9, 62 * math.exp(-9 / 46) - (9 - r) * 1.2, cone); Z = np.maximum(Z * .35, cone)
    snow, rock = (.86, .90, .95), (.20, .165, .14) if not volcano else (.11, .085, .08); m = s.mat("rock", rock, vary=.3, scale=.12, bump=.6); nt, l = m.node_tree.nodes, m.node_tree.links; bs = nt["Principled BSDF"]; geo, sp, mx = nt.new("ShaderNodeNewGeometry"), nt.new("ShaderNodeSeparateXYZ"), nt.new("ShaderNodeMixRGB"); pr = nt.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Position"], pr.inputs[0]); l.new(geo.outputs["Normal"], sp.inputs[0]); st, hi, mu = nt.new("ShaderNodeMapRange"), nt.new("ShaderNodeMapRange"), nt.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = .55, .82; hi.inputs["From Min"].default_value, hi.inputs["From Max"].default_value = (-9, -4) if polar else (999, 1000) if volcano else (15, 26); l.new(sp.outputs[2], st.inputs["Value"]); l.new(pr.outputs[2], hi.inputs["Value"]); l.new(st.outputs[0], mu.inputs[0]); l.new(hi.outputs[0], mu.inputs[1]); old = bs.inputs["Base Color"].links[0].from_socket; l.new(mu.outputs[0], mx.inputs[0]); l.new(old, mx.inputs[1]); mx.inputs[2].default_value = (*snow, 1); l.new(mx.outputs[0], bs.inputs["Base Color"])
    N = n + 1; s.mesh("terrain", np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(n) for i in range(n)], m, smooth=True)
    if volcano:
        s.smoke((0, 60, 48), 26, 7.5, .9, (.16, .14, .14)); lava = s.glow("lava", (1, .20, .02), 7); s.ball((0, 60, 47), 7, lava, 24, squash=.25)
        for i in range(40):
            b = s.ball((0, 60, 50), s.rng.uniform(.3, .8), lava, 8); an, vv, ph = s.rng.random() * TAU, s.rng.uniform(3, 9), s.rng.random()
            s.on(lambda t, u, b=b, an=an, vv=vv, ph=ph: setattr(b, "location", (vv * 2.4 * ((t * .4 + ph) % 1) * math.cos(an), 60 + vv * 2.4 * ((t * .4 + ph) % 1) * math.sin(an), 49 + 60 * ((t * .4 + ph) % 1) * (.95 - ((t * .4 + ph) % 1)))))
    elif s.p.get("people", True): z = float(Z[int((-95 / 210 + 1) / 2 * n), n // 2]); [s.person([(-14 + i * 2.0, -95, z + .4), (40 + i * 2.0, -95, z + .4)], ((.65, .16, .10), (.12, .26, .46), (.72, .52, .14))[i % 3], 0, .55, 1.15) for i in range(4)]
    else: z = 0
    s.birds((0, -40, 42), 8, 20); s.pick([([(-46, -150, 42), (-20, -128, 32)], [(0, 40, 22), (0, 60, 26)], 28), ([(52, -118, 26), (34, -92, 30)], [(-20, 60, 20), (-14, 60, 24)], 32), ([(0, -140, 84), (0, -92, 62)], [(0, 50, 10), (0, 60, 18)], 30)])


def modern_city(s: Stage):
    s.sky(s.p.get("sky", "dusk"), fog=.0028); s.grid(900, 900, 1, 1, s.mat("asphalt", (.05, .052, .058), rough=.5, vary=.2, scale=.2)); lit = s.glow("win", (1, .74, .40), 1.9); body = [s.mat(f"tower{i}", c, rough=.25, metal=.35) for i, c in enumerate(((.10, .14, .20), (.16, .17, .19), (.08, .16, .19), (.20, .17, .15)))]
    for bx in range(-7, 8):
        for by in range(-3, 11):
            if bx == 0: continue
            c = math.hypot(bx, by - 4); h = max(8, s.rng.uniform(26, 78) * math.exp(-c * .16) + s.rng.uniform(4, 14)); w = s.rng.uniform(10, 14); x, y = bx * 19 - (8 if bx > 0 else -8), by * 19; s.box((x, y, h / 2), (w, w, h), s.rng.choice(body)); v, f = [], []
            for z in range(2, int(h) - 1, 2):
                for q in range(int(w // 1.5)):
                    if s.rng.random() < .52: a = -w / 2 + .7 + q * 1.5; k = len(v); v += [(x + a, y - w / 2 - .06, z), (x + a + .8, y - w / 2 - .06, z), (x + a + .8, y - w / 2 - .06, z + 1.1), (x + a, y - w / 2 - .06, z + 1.1)]; f.append((k, k + 1, k + 2, k + 3))
                    if s.rng.random() < .45: a = -w / 2 + .7 + q * 1.5; sx = x + (-w / 2 - .06 if x > 0 else w / 2 + .06); k = len(v); v += [(sx, y + a, z), (sx, y + a + .8, z), (sx, y + a + .8, z + 1.1), (sx, y + a, z + 1.1)]; f.append((k, k + 1, k + 2, k + 3))
            if f: s.mesh("windows", v, f, lit)
    hd, tl = s.glow("head", (1, .95, .82), 8), s.glow("tail", (1, .06, .03), 6)
    for i in range(26):
        sg = 1 if i % 2 else -1; o = s.empty(); s.box((0, 0, .7), (1.9, 4.2, 1.1), body[i % 4], parent=o); s.box((0, -2.15 * sg * -1, .7), (1.6, .1, .28), hd, parent=o); s.box((0, 2.15 * sg * -1, .7), (1.6, .1, .22), tl, parent=o); ph, vv = s.rng.random(), s.rng.uniform(9, 14); s.on(lambda t, u, o=o, sg=sg, ph=ph, vv=vv, i=i: setattr(o, "location", (sg * (2.4 + 3 * (i % 4 // 2)), sg * (((t * vv + ph * 260) % 260) - 100) + (0 if sg > 0 else 60), 0)))
    s.pick([([(0, -96, 26), (0, -66, 20)], [(0, 60, 24), (0, 70, 28)], 28), ([(66, -78, 72), (34, -86, 60)], [(0, 60, 22), (0, 70, 26)], 30), ([(3.5, -58, 2.4), (3.5, -34, 3)], [(0, 40, 18), (0, 50, 26)], 24)])


def factory(s: Stage):
    s.sky("dusk", fog=.012); fl, steel, cu = s.mat("floor", (.085, .09, .10), rough=.35, vary=.2, scale=.6), s.mat("steel", (.30, .33, .37), rough=.35, metal=.7), s.mat("copper", (.62, .28, .12), rough=.3, metal=.8); s.grid(200, 200, 1, 1, fl); lamp = s.glow("lamp", (1, .82, .55), 9); hot = s.glow("hot", (1, .34, .06), 6)
    for i in range(-6, 7):
        for x in (-13, 13): s.box((x, i * 7, 6), (.7, .7, 12), steel)
        s.box((0, i * 7, 12), (27, .5, .9), steel); [s.box((x, i * 7, 10.9), (1.8, .5, .16), lamp) for x in (-7, 0, 7)]
    for lane in (-5, 5):
        s.box((lane, 0, 1.1), (2.6, 80, .22), steel); [s.box((lane, y, .5), (2.0, .3, 1.0), steel) for y in range(-38, 40, 6)]
        for i in range(16): o = s.box((lane, 0, 1.75), (1.3, 1.7, 1.05), hot if i % 4 == 0 else cu); s.on(lambda t, u, o=o, i=i, lane=lane: setattr(o, "location", (lane, ((t * 1.7 + i * 5) % 80) - 40, 1.75)))
        for y in (-18, -6, 6, 18):
            base = s.empty((lane + (3 if lane < 0 else -3), y, 0)); s.lathe([(.8, 0), (.6, 1.1)], cu, seg=18, parent=base); sh = s.empty((0, 0, 1.2)); sh.parent = base; s.box((0, 0, 1.3), (.5, .5, 2.6), cu, parent=sh); el = s.empty((0, 0, 2.6)); el.parent = sh; s.box((-1.0 * (1 if lane < 0 else -1), 0, 0), (2.2, .4, .4), cu, parent=el); s.on(lambda t, u, b=base, a=sh, e=el, y=y: (setattr(b.rotation_euler, "z", .5 * math.sin(t * 1.1 + y)), setattr(a.rotation_euler, "y", .25 * math.sin(t * 1.4 + y)), setattr(e.rotation_euler, "y", .35 * math.sin(t * 1.9 + y))))
    [s.lathe([(1.6, .7), (.3, 1.3), (.3, 5), (1.6, 5.6)], steel, (x, 30, 0), 24) for x in (-10, 10)]
    s.crowd([[(0, -30, 0), (0, 36, 0)]], 5, ((.10, .22, .42), (.72, .40, .08))); s.pick([([(0, -34, 5), (0, -20, 4)], [(0, 10, 3), (0, 20, 3)], 26), ([(9.5, -17, 4.4), (9, -5, 3.4)], [(4, 0, 1.8), (4, 10, 1.8)], 26)])


def archive(s: Stage):
    """Lamp-lit archive: turning pages, books, moving dust. Used for documents and people-led stories."""
    s.sky("night", fog=.0); wd, pa, le = s.mat("desk", (.17, .085, .045), rough=.38, vary=.3, scale=1.2, bump=.1), s.mat("paper", (.74, .64, .46), rough=.95, vary=.1, scale=4), [s.mat(f"bk{i}", c, rough=.6) for i, c in enumerate(((.26, .055, .04), (.05, .12, .19), (.08, .16, .09), (.30, .19, .07)))]; s.box((0, 0, -.1), (9, 5, .2), wd); s.box((0, 5.5, 3), (24, .3, 12), s.mat("wall", (.055, .045, .042)))
    for r in range(5):
        s.box((0, 4.9, r * 1.5 - .1), (16, 1.0, .1), wd); x = -7.8
        while x < 7.8: w, h = s.rng.uniform(.10, .26), s.rng.uniform(.8, 1.25); s.box((x + w / 2, 4.8, r * 1.5 - .05 + h / 2), (w * .92, .75, h), s.rng.choice(le)); x += w
    for side in (-1, 1): s.box((side * .78, 0, .09), (1.5, 2.1, .16), pa); [s.box((side * .78, .72 - i * .19, .175), (1.12 * s.rng.uniform(.75, 1), .035, .004), s.mat("ink", (.05, .035, .03))) for i in range(9)]
    for i in range(4):
        hinge, z = s.empty((0, 0, .235)), (3 - i) * .012; s.box((.74, 0, z), (1.46, 2.04, .008), pa, parent=hinge)      # each leaf has its own height: leaves in one plane render as black triangles
        [s.box((.74, .74 - q * .17, z), (1.12 * s.rng.uniform(.7, 1), .032, .014), s.mat("ink", (.05, .035, .03)), parent=hinge) for q in range(10)]; s.on(lambda t, u, h=hinge, i=i: setattr(h.rotation_euler, "y", -math.pi * smooth((u - .10 - i * .22) / .16)))
    for i, (x, y) in enumerate(((-3, .8), (-3.05, .85), (2.9, 1.0))): s.box((x, y, .16 + (i == 1) * .30), (1.5, 1.05, .28), le[i], rot=.2 * i)
    s.lathe([(.42, 0), (.38, .06), (.05, .12), (.04, 1.7)], s.mat("brass", (.55, .36, .10), rough=.25, metal=.9), (2.1, 1.2, 0), 24); s.lathe([(.62, 1.55), (.30, 2.1)], s.glow("shade", (1, .62, .24), 3.4), (2.1, 1.2, 0), 28); L = bpy.data.lights.new("lamp", "POINT"); L.energy, L.color, L.shadow_soft_size = 210, (1, .70, .38), .3; s.link(bpy.data.objects.new("lamp", L)).location = (1.7, .6, 1.75); L2 = bpy.data.lights.new("rim", "AREA"); L2.energy, L2.color, L2.size = 160, (.45, .62, 1), 5; q = s.link(bpy.data.objects.new("rim", L2)); q.location = (-6, -3, 5); q.rotation_euler = (Vector((0, 1, 0)) - q.location).to_track_quat("-Z", "Y").to_euler()
    s.pick([([(-2.4, -4.3, 2.7), (.6, -3.7, 2.1)], [(.2, .3, .3), (.2, .2, .2)], 28), ([(3.6, -2.4, 1.2), (1.9, -2.7, 1.5)], [(-.2, .6, .4), (0, .3, .2)], 28)])


def planet(s: Stage):
    s.sky("space"); c = s.p.get("color", [.62, .28, .14]); s.ball((0, 0, 0), 5, s.mat("planet", tuple(c), vary=.45, scale=.55, bump=.5, rough=.9), 96); body = bpy.context.collection.objects[-1]; s.on(lambda t, u: setattr(body.rotation_euler, "z", t * .05))
    if s.p.get("rings"): _ring(s, 6.4, 10.5, s.mat("rings", (.62, .54, .42), vary=.3, scale=1.4)).rotation_euler.x = .25
    pr, pan = s.empty(), s.mat("panel", (.03, .08, .28), rough=.2, metal=.5); s.box((0, 0, 0), (.42, .42, .6), s.mat("foil", (.72, .50, .16), rough=.3, metal=.8), parent=pr); [s.box((k * .95, 0, 0), (1.2, .04, .5), pan, parent=pr) for k in (-1, 1)]; s.on(lambda t, u: (setattr(pr, "location", (7.4 * math.cos(-1.9 + t * .06), 7.4 * math.sin(-1.9 + t * .06), 1.6 + .3 * math.sin(t * .2))), setattr(pr.rotation_euler, "z", t * .1)))
    for i in range(50): r, a = s.rng.uniform(12, 26), s.rng.random() * TAU; s.ball((r * math.cos(a), r * math.sin(a), s.rng.uniform(-3, 3)), s.rng.uniform(.04, .2), s.mat("rock", (.25, .22, .20)), 7)
    s.pick([([(-8, -17, 5), (-3, -13, 3.2)], [(0, 0, 0), (-1, 0, .8)], 28), ([(6, -10, 1.5), (2, -11, 3)], [(-1, 0, .5), (-2, -4, 1.4)], 26)])


SCENES: dict[str, Callable[[Stage], None]] = {f.__name__: f for f in (ancient_city, drain, great_bath, excavation, desert_pyramid, map3d, bars, timeline, black_hole, infall, star_orbits, spacetime, merger, radio_dishes, globe, ocean_ship, mountains, modern_city, factory, archive, planet)}
from documentary_v2 import scenes_real      # noqa: E402  (needs Blender, like this file)
SCENES.update(scenes_real.REAL)
from documentary_v2 import scenes_story      # noqa: E402
SCENES.update(scenes_story.STORY)
from documentary_v2 import cinema      # noqa: E402
SCENES["desert_drive"] = cinema.desert_drive
from documentary_v2 import drama  # noqa: E402  acted moments

SCENES.update(drama.SCENES)
from documentary_v2 import homeland  # noqa: E402  places for stories from home
SCENES.update(homeland.SCENES)
from documentary_v2 import film_scenes  # noqa: E402  an airliner, its flight deck, a hand on paper, a face

SCENES.update(film_scenes.FILM)
from documentary_v2 import salt  # noqa: E402  horses at a salt rock, pink salt, a sea that dries up

SCENES.update(salt.SCENES)

from documentary_v2 import spy_planes  # noqa: E402  secret aircraft above the clouds, the base on the dry lake

SCENES.update(spy_planes.SPY)
from documentary_v2 import story_set  # noqa: E402  any place and things that a sentence names, put together by the tool itself

SCENES.update(story_set.SCENES)


def build(shot: dict[str, Any], frames: int, fps: int, width: int, height: int, cache: Path | None = None) -> Stage:
    """Reset Blender, configure Cycles for free 4-core CPU runners and construct one shot."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r, c = sc.render, sc.cycles if hasattr(sc, "cycles") else None
    r.engine = "CYCLES"; c = sc.cycles; c.device, c.samples, c.use_adaptive_sampling = "CPU", int(shot.get("samples", 12)), False
    c.use_denoising, c.denoiser, c.denoising_quality, c.denoising_prefilter = True, "OPENIMAGEDENOISE", "HIGH", "ACCURATE"; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 3, 2, 2, 12, 4.0, False, False
    r.use_persistent_data = True; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = width, height, 100, fps; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 5; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float((shot.get("params") or {}).get("exposure", .1))
    cache = cache or Path(tempfile.mkdtemp(prefix="docv2_")); cache.mkdir(parents=True, exist_ok=True); st = Stage(shot, frames, fps, height > width, cache)
    # Labels copy the camera's rotation, so the camera must exist first: scenes create it last, labels resolve it here.
    st.cam = None; SCENES[shot["scene"]](st)
    for o in bpy.data.objects:
        for k in o.constraints: k.target = st.cam
    if (shot.get("params") or {}).get("fine"): from documentary_v2 import finer; finer.apply(st)          # the finer picture: only where a film asks for it
    if st.p.get("person") or st.p.get("strike"):
        from documentary_v2 import drama
        if st.p.get("strike"): drama.strike(st)
        if st.p.get("person"): drama.person(st)          # last: the actor stands in the finished place
    return st
