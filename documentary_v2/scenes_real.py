"""3D scenes built from the subject itself: real pictures of it and the real landscape around it.

Every film gets its own files (see `looks.py`), so these scenes never look the same twice. A picture is always shown
whole or panned, never repainted; its credit is written on the frame by `render_shard`.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = [Path(".")]            # the folder of the film's files; the renderer sets it
PICTURES = ("pic_depth", "pic_wall", "pic_table", "pic_hall", "pic_tiles")
FRAME = 20.25                 # camera sensor height, see Stage.camera


def _size(img) -> float: return img.size[0] / max(1, img.size[1])


def _image(name: str): return bpy.data.images.load(str((ROOT[0] / name).resolve()), check_existing=True)


def _picture(s, img, glow: float = .55, rough: float = .6, dim: float = 1.0):
    """A print that is lit by the room and also shines a little, so that it stays readable in the dark."""
    m = bpy.data.materials.new("picture"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; t = n.new("ShaderNodeTexImage"); t.image = img; t.extension = "EXTEND"; mul = n.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1; mul.inputs[2].default_value = (dim, dim, dim, 1)
    l.new(t.outputs[0], mul.inputs[1]); l.new(mul.outputs[0], b.inputs["Base Color"]); l.new(mul.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = glow; b.inputs["Roughness"].default_value = rough; return m


def _sheet(s, w: float, h: float, mat, crop=(0, 0, 1, 1), thick: float = .0):
    """An upright rectangle facing -Y with the picture on it."""
    a, b, c, d = crop; me = bpy.data.meshes.new("sheet"); me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for i, q in enumerate(((a, b), (c, b), (c, d), (a, d))): uv.data[i].uv = q
    me.materials.append(mat); return s.link(bpy.data.objects.new("sheet", me))


def _light(s, loc, to, energy, color=(1, .9, .76), size=2.0):
    L = bpy.data.lights.new("key", "AREA"); L.energy, L.color, L.size = energy, color, size; o = s.link(bpy.data.objects.new("key", L)); o.location = loc; o.rotation_euler = (Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler(); return o


def _dark(s, color=(.004, .005, .008)):
    w = bpy.data.worlds.new("Room"); s.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*color, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1; s.scene.view_settings.view_transform = "Standard"; s.scene.view_settings.look = "None"; s.scene.view_settings.exposure = 0


def _air(s, mood: str, near: float, far: float, w: float, h: float) -> None:
    """What floats between the viewer and the picture: it belongs to the subject (embers, snow, spray, dust, stars, rain)."""
    look = {"embers": ((1, .20, .02), 1.8, .9, 90), "snow": ((.92, .96, 1), 1.0, -.5, 110), "spray": ((.70, .86, .95), .7, .5, 40), "dust": ((1, .84, .56), .8, .10, 36), "stars": ((.75, .86, 1), 3, .03, 40), "rain": ((.70, .80, .95), .8, -4.5, 54)}[mood if mood in ("embers", "snow", "spray", "stars", "rain") else "dust"]
    m = s.glow("air", look[0], look[1])
    for _ in range(look[3]):
        y, x, z, ph = s.rng.uniform(near, far), s.rng.uniform(-w, w), s.rng.uniform(-h, h), s.rng.uniform(0, 6.3); r = (.0007 + .0019 * s.rng.random() ** 3) * abs(near) * 2.2; o = s.box((0, 0, 0), (r * .25, r * .25, r * 9), m) if mood == "rain" else s.ball((0, 0, 0), r, m, 6)
        k = abs(y) / abs(near); sp = look[2] * s.rng.uniform(.6, 1.3) * h * .22
        s.on(lambda t, u, o=o, x=x, y=y, z=z, ph=ph, k=k, sp=sp: setattr(o, "location", (k * .8 * (x + .10 * w * math.sin(t * .7 + ph)), y, k * .8 * ((z + h + sp * t) % (2 * h) - h))))


VEIL = {"embers": ((.30, .17, .13), .62), "snow": ((.80, .88, .96), .42), "spray": ((.60, .74, .82), .40), "dust": ((.62, .48, .32), .40), "stars": ((.20, .16, .42), .45), "rain": ((.30, .36, .44), .55)}      # smoke, blown snow, sea mist, dust, nebula


def _veil(s, mood: str, y: float, w: float, h: float) -> None:
    """Thin smoke or mist that drifts between the viewer and the picture, thicker at the edges, so the middle stays clear."""
    color, most = VEIL.get(mood, VEIL["dust"]); m = bpy.data.materials.new("veil"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); out, mix, clear, em = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeEmission"); em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = .8
    tc, mp, no, ramp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMapRange"); no.inputs["Scale"].default_value = 2.1; no.inputs["Detail"].default_value = 5; no.inputs["Roughness"].default_value = .58; ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .44, .68
    ce, le, ed, mu = n.new("ShaderNodeVectorMath"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeMath"); ce.operation, le.operation, mu.operation = "SUBTRACT", "LENGTH", "MULTIPLY"; ce.inputs[1].default_value = (.5, .5, 0); ed.inputs["From Min"].default_value, ed.inputs["From Max"].default_value = .12, .52; ed.inputs["To Max"].default_value = min(.8, most * 1.3)
    for a, b in ((tc.outputs["UV"], mp.inputs[0]), (mp.outputs[0], no.inputs["Vector"]), (no.outputs[0], ramp.inputs["Value"]), (tc.outputs["UV"], ce.inputs[0]), (ce.outputs[0], le.inputs[0]), (le.outputs["Value"], ed.inputs["Value"]), (ramp.outputs[0], mu.inputs[0]), (ed.outputs[0], mu.inputs[1]), (mu.outputs[0], mix.inputs[0]), (clear.outputs[0], mix.inputs[1]), (em.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])): l.new(a, b)
    o = _sheet(s, w, h, m); o.location.y = y; ph = s.rng.uniform(0, 50); s.on(lambda t, u, mp=mp: setattr(mp.inputs["Location"], "default_value", (ph + t * .055, -t * .075, t * .03)))


def pic_depth(s) -> None:
    """The picture fills the screen and gets real depth: its ground is nearer than its sky, so the moving camera sees space in it."""
    _dark(s); img = _image(s.p["file"]); ar = _size(img); view = 9 / 16 if s.portrait else 16 / 9; cam = int(s.shot.get("cam", 0)); lens = (30, 34, 40)[cam % 3]; real = lens * (.74 if s.portrait else 1); D = 10.0; vh = D * FRAME / real; vw = vh * view; H = max(vh * 1.17, vw * 1.17 / ar); W = H * ar
    room_x, room_z = (W - vw * 1.10) / 2, (H - vh * 1.10) / 2; nx, nz = 72, 44; v, f, uvs = [], [], []; way = 1 if s.rng.random() < .5 else -1; c0 = Vector((0, -D, 0))
    for j in range(nz + 1):
        for i in range(nx + 1):
            a, b = i / nx, j / nz; p = Vector(((a - .5) * W, 0, (b - .5) * H)); low = max(0.0, 1 - b / .62); mid = math.exp(-((a - .5) ** 2 / .05 + (b - .45) ** 2 / .06)); k = 1.06 - .27 * low ** 1.4 - .08 * mid; v.append(tuple(c0 + (p - c0) * k)); uvs.append((a, b))
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(nz) for i in range(nx)]; me = bpy.data.meshes.new("depth"); me.from_pydata(v, [], f); uv = me.uv_layers.new()
    for q in me.polygons:
        for li, vi in zip(q.loop_indices, q.vertices): uv.data[li].uv = uvs[vi]
    m = bpy.data.materials.new("shown"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); o, e, t = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeEmission"), n.new("ShaderNodeTexImage"); t.image = img; t.extension = "EXTEND"; l.new(t.outputs[0], e.inputs[0]); l.new(e.outputs[0], o.inputs[0]); me.materials.append(m); s.link(bpy.data.objects.new("depth", me))
    mood = s.p.get("mood", "dust"); _air(s, mood, -D * .62, -D * .25, vw * .55, vh * .55); _veil(s, mood, -D * .42, vw * .86, vh * .86)
    sx, sz = max(.03 * vw, min(room_x * .85, vw * .42)) * way, min(max(0, room_z) * .8, vh * .34) * (1 if cam % 2 else -1); push = (.6, 1.25, .3)[cam % 3]
    if room_x > .06 * vw or room_z > .06 * vh: keys, looks = [(-sx, -D, -sz), (sx, -D + push * .5, sz)], [(-sx * .96, 0, -sz), (sx * .96, 0, sz)]
    else: keys, looks = [(-sx, -D, 0), (sx * .6, -D + push, 0)], [(-sx * .35, 0, 0), (sx * .2, 0, 0)]
    if s.p.get("hook"): up = abs(sz); keys, looks = [(-sx * .3, -D, up * .35), (sx * .2, -D * .74, up * .6)], [(-sx * .28, 0, up * .35), (sx * .19, 0, up * .6)]      # the first seconds rush towards the subject
    s.camera(keys, looks, lens, shake=.002)
    if s.p.get("blast"):       # the ground trembles, then calms down
        s.on(lambda t, u: setattr(s.cam, "location", s.cam.location + Vector((math.sin(t * 41) + math.sin(t * 27 + 1), 0, math.sin(t * 36 + 2) + math.sin(t * 23))) * .035 * math.exp(-1.6 * t)))


def pic_wall(s) -> None:
    """A dark gallery: the picture in a frame under its lamp, others beside it, visitors in front."""
    t = [max(.02, c) for c in s.p.get("tone", (.2, .2, .2))]; _dark(s, tuple(.02 * c for c in t)); ar = _size(img := _image(s.p["file"])); H = 3.0 if ar > .9 else 3.8; W = H * ar
    if W > 5.6: H, W = H * 5.6 / W, 5.6
    s.box((0, .25, 3), (60, .3, 14), s.mat("wall", tuple(.05 + .16 * c for c in t), rough=.95, vary=.12, scale=1.5, bump=.12, fog=False)); s.box((0, -9, -.05), (60, 18, .1), s.mat("floor", (.05, .04, .035), rough=.16, vary=.25, scale=.8, fog=False)); gold = s.mat("frame", ((.62, .42, .14), (.10, .08, .07), (.35, .20, .10), (.72, .72, .70))[s.shot.get("seed", 0) % 4], rough=.35, metal=.5, fog=False)
    def hang(name, x, h, z=2.75):
        i = _image(name); w = h * _size(i); o = _sheet(s, w, h, _picture(s, i, .34)); o.location = (x, .02, z); b = .13
        for c, d in (((x, .03, z + h / 2 + b / 2), (w + 2 * b, .16, b)), ((x, .03, z - h / 2 - b / 2), (w + 2 * b, .16, b)), ((x - w / 2 - b / 2, .03, z), (b, .16, h)), ((x + w / 2 + b / 2, .03, z), (b, .16, h))): s.box(c, d, gold)
        _light(s, (x, -2.1, z + h / 2 + 1.7), (x, 0, z - .1), 170, (1, .86, .66), .7); return w
    hang(s.p["file"], 0, H); x = [W / 2 + 1.0] * 2
    for k, name in enumerate((s.p.get("more") or [])[:2]): w = 2.0 * _size(_image(name)); hang(name, (-1) ** k * (x[k] + w / 2), 2.0)
    if not s.portrait: s.person([(-W * .42, -2.7, 0), (-W * .41, -2.7, 0)], (.10, .12, .16), .3, .1, 1.0, still=True).rotation_euler.z = math.pi / 2
    s.pick([([(-3.2, -8.2, 2.2), (-.5, -5.6, 2.6)], [(-.6, 0, 2.6), (0, 0, 2.7)], 26), ([(3.6, -5.2, 2.4), (.8, -4.9, 2.7)], [(.6, 0, 2.7), (0, 0, 2.75)], 27), ([(0, -9.6, 1.7), (0, -6.2, 2.6)], [(0, 0, 2.6), (0, 0, 2.75)], 30)])


def pic_table(s) -> None:
    """Prints on the table of somebody who is looking into the story, with a magnifying glass and a warm lamp."""
    t = s.p.get("tone", (.3, .25, .2)); _dark(s); wood = ((.13, .065, .035), (.05, .055, .06), (.20, .15, .10), (.045, .07, .06))[s.shot.get("seed", 0) % 4]; s.box((0, 0, -.1), (30, 24, .2), s.mat("desk", wood, rough=.45, vary=.35, scale=.7, bump=.15, fog=False)); paper = s.mat("print", (.86, .83, .76), rough=.9, fog=False)
    def lay(name, x, y, h, rot, z):
        i = _image(name); w = h * _size(i)
        if w > 5.4: h, w = h * 5.4 / w, 5.4
        root = s.empty((x, y, z)); root.rotation_euler.z = rot; s.box((0, 0, 0), (w + .34, h + .34, .03), paper, parent=root); o = _sheet(s, w, h, _picture(s, i, .20, .5)); o.rotation_euler.x = -math.pi / 2; o.location = (0, 0, .02); o.parent = root; return w, h
    for k, name in enumerate((s.p.get("more") or [])[:4]): lay(name, (-4.6, 4.7, -3.4, 3.9)[k], (1.9, 1.5, -3.2, -3.3)[k], 3.0, (.28, -.24, -.18, .33)[k], .02 + .035 * k)
    w, h = lay(s.p["file"], 0, 0, 3.7, .03 * (1 if s.rng.random() < .5 else -1), .20); brass = s.mat("brass", (.60, .40, .12), rough=.25, metal=.9, fog=False); g = s.empty((w * .32, -h * .30, .34)); s.torus(.62, .07, brass, parent=g, seg=48, ring=10); s.cyl((.64, 0, 0), (2.0, -.5, 0), .10, s.mat("grip", (.05, .03, .02), fog=False), parent=g)
    s.on(lambda t, u: setattr(g, "location", (w * (.40 - .62 * smooth(u)), -h * (.34 - .30 * smooth(u)), .36)))
    _light(s, (-4.4, 3.4, 5.6), (0, 0, 0), 620, (1, .76, .48), 1.3); _light(s, (6, -4, 6), (0, 0, 0), 150, (.55, .70, 1), 3); _air(s, "dust", -6, -2.5, 3, 2)
    s.pick([([(-2.2, -6.0, 6.2), (.5, -3.9, 5.4)], [(-.2, .1, 0), (0, .1, 0)], 30), ([(3.4, -4.6, 4.6), (1.0, -3.8, 5.2)], [(.4, .2, 0), (0, .1, 0)], 30), ([(0, -1.2, 9.2), (.3, -1.6, 6.4)], [(0, 0, 0), (0, 0, 0)], 28)])


def smooth(x: float) -> float: x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def pic_hall(s) -> None:
    """A dark hall of large glowing pictures; the camera flies past them to the one this moment is about."""
    t = s.p.get("tone", (.2, .25, .3)); _dark(s, tuple(.07 * c for c in t)); s.box((0, 14, -2.55), (60, 90, .1), s.mat("floor", (.012, .013, .016), rough=.10, vary=.2, scale=.5, fog=False)); names = (s.p.get("more") or [])[:3]; edge = s.glow("edge", tuple(.35 + .65 * c for c in t), 1.6)
    def stand(name, x, y, h, rot):
        i = _image(name); w = h * _size(i)
        if w > 7.6: h, w = h * 7.6 / w, 7.6
        root = s.empty((x, y, h / 2 - 2.3)); root.rotation_euler.z = rot; o = _sheet(s, w, h, _picture(s, i, .92, .4, .95)); o.parent = root; s.box((0, .05, -h / 2 - .06), (w, .06, .05), edge, parent=root); return h
    for k, name in enumerate(names): sg = -1 if k % 2 == 0 else 1; stand(name, sg * (3.3 if s.portrait else 4.8), 1.5 + k * 3.8, 4.4, sg * -.72)
    end = 1.5 + len(names) * 3.8 + 2.2; h = stand(s.p["file"], 0, end, 6.4, 0); mid = h / 2 - 2.3; _air(s, s.p.get("mood", "dust"), -6, -2, 4, 3); stop = end - (11.5 if s.portrait else 9.2)
    s.pick([([(-.9, -7.5, .4), (0, stop, mid)], [(.2, end, .2), (0, end, mid)], 27), ([(1.6, -6, 2.2), (.4, stop, mid + .2)], [(0, end, 0), (0, end, mid)], 27), ([(0, -8, -1.4), (0, stop, mid - .3)], [(0, end, .6), (0, end, mid)], 25)])


def pic_tiles(s) -> None:
    """The picture puts itself together from turning tiles, then the camera moves in."""
    t = [max(.03, c) for c in s.p.get("tone", (.2, .2, .2))]; _dark(s); img = _image(s.p["file"]); ar = _size(img); cols = max(5, min(14, round(8 * math.sqrt(ar)))); rows = max(4, round(cols / ar)); view = 9 / 16 if s.portrait else 16 / 9; lens = 32; real = lens * (.74 if s.portrait else 1); D = 11.0; vh = D * FRAME / real; H = min(vh * .98, vh * view * 1.02 / ar) if not s.portrait else vh * view * 1.35 / ar; H = max(H, vh * .55 if s.portrait else H); W = H * ar; m = _picture(s, img, .95, .7, .9); back = s.mat("back", tuple(.10 + .35 * c for c in t), rough=.4, fog=False); w, h = W / cols, H / rows; order = s.rng.choice((lambda i, j: i / cols, lambda i, j: (i / cols + j / rows) / 2, lambda i, j: math.hypot(i / cols - .5, j / rows - .5) * 1.3, lambda i, j: s.rng.random()))
    for i in range(cols):
        for j in range(rows):
            root = s.empty(((i + .5) * w - W / 2, 0, (j + .5) * h - H / 2)); o = _sheet(s, w * 1.004, h * 1.004, m, (i / cols, j / rows, (i + 1) / cols, (j + 1) / rows)); o.parent = root; b = _sheet(s, w * .985, h * .985, back); b.location.y = .02; b.rotation_euler.z = math.pi; b.parent = root; a = .24 * order(i, j)
            s.on(lambda t, u, r=root, a=a: setattr(r.rotation_euler, "z", math.pi * (1 - smooth((min(u, t / 6.0) - a) / .16))))
    _light(s, (-5, -9, 7), (0, 0, 0), 900, (1, .9, .8), 4); _light(s, (6, -7, -3), (0, 0, 0), 320, tuple(.5 + .5 * c for c in t), 4); _air(s, s.p.get("mood", "dust"), -7, -3, 4, 3)
    s.pick([([(-2.6, -D - .6, .4), (0, -D * .86, 0)], [(-.4, 0, 0), (0, 0, 0)], lens), ([(2.8, -D, -.8), (.3, -D * .84, .1)], [(.4, 0, 0), (0, 0, 0)], lens), ([(0, -D * 1.25, 1.6), (0, -D * .86, 0)], [(0, 0, 0), (0, 0, 0)], lens)])


LANDS: dict[str, tuple] = {   # low ground, middle, heights, rock, water
    "tropic": ((.10, .20, .05), (.16, .22, .07), (.30, .26, .15), (.20, .15, .11), (.010, .10, .16)), "desert": ((.52, .34, .17), (.58, .36, .18), (.44, .26, .15), (.34, .18, .11), (.02, .14, .18)), "temperate": ((.14, .20, .07), (.22, .23, .10), (.34, .30, .22), (.24, .21, .18), (.012, .07, .12)), "ice": ((.70, .78, .86), (.80, .86, .92), (.92, .95, .98), (.32, .34, .38), (.01, .07, .13)), "ash": ((.13, .11, .10), (.17, .13, .11), (.24, .17, .13), (.10, .08, .08), (.015, .09, .13))}


def terrain(s) -> None:
    """The real ground around the place, from measured heights (Mapzen/AWS terrain tiles), with a pin where the story happens."""
    import numpy as np
    d = np.load(ROOT[0] / s.p["file"]); Z = d["z"].astype(np.float32); n = Z.shape[0] - 1; km = float(d["km"]); size = 40.0; up = size / (km * 1000) * float(s.p.get("lift", 1.8)); s.sky(s.p.get("sky", "gold"), fog=.0035); low, midc, top, rock, sea = LANDS[s.p.get("land", "temperate")]; here = float(Z[n // 2 - 3:n // 2 + 4, n // 2 - 3:n // 2 + 4].max()); shore = 2.5 if here > 6 else .5; wet = bool((Z <= shore).mean() > .03); base = 0.0 if wet else float(Z.min()); hi = max(1.0, float(np.percentile(Z, 99.7)) - base); up = min(up, 9.0 / hi); up = max(up, 2.2 / hi)
    ax = np.linspace(-size / 2, size / 2, n + 1); X, Y = np.meshgrid(ax, ax); V = np.where(Z <= shore, np.maximum((Z - shore) * up * .5 - .12, -1.2), (Z - base) * up + (.05 if wet else 0)); N = n + 1; quads = [(j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i) for j in range(n) for i in range(n)]; m = s.mat("ground", midc, rough=.95, vary=.12, scale=1.6, bump=.35); nt, l = m.node_tree.nodes, m.node_tree.links; bs = nt["Principled BSDF"]; geo, sp, mp, ramp = nt.new("ShaderNodeNewGeometry"), nt.new("ShaderNodeSeparateXYZ"), nt.new("ShaderNodeMapRange"), nt.new("ShaderNodeValToRGB"); mp.inputs["From Max"].default_value = hi * up
    l.new(geo.outputs["Position"], sp.inputs[0]); l.new(sp.outputs[2], mp.inputs["Value"]); l.new(mp.outputs[0], ramp.inputs[0]); r = ramp.color_ramp; r.elements[0].color, r.elements[1].color = (*low, 1), (*top, 1); e = r.elements.new(.35); e.color = (*midc, 1)
    if wet: e = r.elements.new(.012); e.color = (.52, .44, .30, 1); e = r.elements.new(.03); e.color = (*low, 1)
    ns, st, mx = nt.new("ShaderNodeSeparateXYZ"), nt.new("ShaderNodeMapRange"), nt.new("ShaderNodeMixRGB"); st.inputs["From Min"].default_value, st.inputs["From Max"].default_value = .86, .55; mx.inputs[2].default_value = (*rock, 1); l.new(geo.outputs["Normal"], ns.inputs[0]); l.new(ns.outputs[2], st.inputs["Value"]); l.new(st.outputs[0], mx.inputs[0]); l.new(ramp.outputs[0], mx.inputs[1]); l.new(mx.outputs[0], bs.inputs["Base Color"])
    s.mesh("ground", np.stack([X, Y, V], -1).reshape(-1, 3).tolist(), quads, m, smooth=True)
    if wet: s.water(260, 260, (0, 0, 0), color=sea, amp=.012, n=120, wl=.5)
    px, py = float(d["x"]) * size, float(d["y"]) * size; j, i = min(n, max(0, round((py / size + .5) * n))), min(n, max(0, round((px / size + .5) * n))); z = max(.05, float(V[max(0, j - 2):j + 3, max(0, i - 2):i + 3].max())); pin = s.glow("pin", tuple(s.p.get("accent", (1, .62, .12))), 3.2); root = s.empty((px, py, z)); q = s.torus(.6, .035, pin, (0, 0, .08), 40, 6, root)
    if not s.p.get("plume"): s.lathe([(.015, 0), (.05, 2.0)], pin, parent=root, seg=10); s.ball((0, 0, 2.0), .20, pin, 14, root)
    s.on(lambda t, u: setattr(q, "scale", (.4 + 1.5 * ((t * .5) % 1),) * 3))
    if s.p.get("plume"):       # the eruption: glowing crater, thrown embers, ash cloud
        hot, ash = s.glow("lava", (1, .16, .02), 2.2), (.16, .14, .14); s.smoke((px + .15, py, z + .1), 26, 1.0, 1.25, ash); s.ball((px, py, z - .02), .22, hot, 12)
        L = bpy.data.lights.new("fire", "POINT"); L.color, L.shadow_soft_size = (1, .34, .08), .5; o = s.link(bpy.data.objects.new("fire", L)); o.location = (px, py, z + .7); o.visible_glossy = False; s.on(lambda t, u, L=L: setattr(L, "energy", 420 + 160 * math.sin(t * 9) * math.sin(t * 5.3)))
        for _ in range(42):
            a, v, up2, ph = s.rng.uniform(0, 6.3), s.rng.uniform(.25, 1.1), s.rng.uniform(2.2, 4.4), s.rng.random(); o = s.ball((0, 0, 0), s.rng.uniform(.025, .07), hot, 6)
            s.on(lambda t, u, o=o, a=a, v=v, up2=up2, ph=ph: setattr(o, "location", (px + math.cos(a) * v * (q := ((t * .62 + ph) % 1) * 1.7), py + math.sin(a) * v * q, max(.02, z + up2 * q - 1.75 * q * q))))
    if s.p.get("rings"):       # the blast and its waves run out over sea and land
        m = s.glow("ring", (1, .86, .62), 1.5)
        for k in range(3): o = s.torus(1, .006, m, (px, py, z * .35 + .1), 72, 6); s.on(lambda t, u, o=o, k=k: setattr(o, "scale", ((r := .3 + 17 * ((t * .16 + k / 3) % 1)), r, 1 + r * .5)))
    if s.p.get("label"): s.label(s.p["label"], (px - ((1.7 if s.portrait else 3.4) if s.p.get("plume") else 0), py, z + (3.4 if s.p.get("plume") else 2.9)), 1.0, (255, 246, 228), appear=.10)
    T = (px, py, z + .8)
    s.pick([([(px - 15, py - 17, z + 9), (px + 1, py - 13, z + 5)], [T, T], 30), ([(px + 15, py - 6, z + 4.5), (px + 7, py - 12, z + 5.5)], [T, T], 30), ([(px, py - 3, z + 26), (px - 5, py - 14, z + 9)], [(px, py, 0), T], 30), ([(px + 4, py + 15, z + 6), (px + 13, py + 7, z + 4.5)], [T, T], 32)])


REAL: dict[str, Any] = {f.__name__: f for f in (pic_depth, pic_wall, pic_table, pic_hall, pic_tiles, terrain)}
