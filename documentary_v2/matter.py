"""What things are made of, all in our own code: leaves cut out of a picture by its alpha, drawn as many copies of a few shapes;
ground that is really raised instead of only shaded; light that goes into snow, ice, wax, skin and leaves; water whose small waves move.

`apply` is called by `finer.apply` for scenes whose shot has `fine.matter`."""
from __future__ import annotations

import math
import random
from pathlib import Path
from types import SimpleNamespace
from typing import Any

GREEN = {"jungle_temple": 420, "cave_jungle": 300, "night_village": 90, "castle": 150, "lighthouse": 110, "train": 170, "tulip_field": 60}          # low plants along the camera's way
SOFT = {"snow": (.45, (.55, .75, 1.0), .10), "snowice": (.45, (.45, .72, 1.0), .14), "firn": (.4, (.5, .75, 1.0), .12), "floe": (.6, (.18, .55, 1.0), .35), "ice": (.6, (.18, .55, 1.0), .30),
        "skin": (.30, (1.0, .35, .18), .012), "wax": (.7, (1.0, .55, .25), .03), "tulip": (.35, (1.0, .45, .35), .02), "paper": (.15, (1.0, .8, .6), .004)}      # how much, how far each colour goes, metres
GROUND = {"snow": (.17, "snow"), "snowice": (.18, "snow"), "firn": (.14, "snow"), "sand": (.055, "sand"), "dune": (.07, "sand"), "plain": (.05, "soil"), "ground": (.05, "soil"), "soil": (.09, "soil"), "earth": (.05, "soil"), "floor": (.09, "soil"), "moss": (.09, "soil"),
          "field": (.05, "soil"), "meadow": (.05, "soil"), "plateau": (.07, "soil"), "gravel": (.035, "soil"), "moon": (.06, "soil"), "pitfloor": (.04, "soil")}          # how high the ground is raised, metres
WATER = ("water", "sea", "flow", "wellwater", "canal", "river")


def kind(name: str) -> str:
    return name.lower().split(".")[0].rstrip("0123456789")


def leaf_pictures(folder: Path) -> list[Path]:
    """Three pictures with a transparent back: a twig with leaves, a fern, a spray of long blades."""
    from PIL import Image, ImageDraw, ImageFilter
    out = []
    for k, name in enumerate(("twig", "fern", "blades")):
        if not (p := folder / f"leaf_{name}.png").is_file():
            rng = random.Random(40 + k); S = 768; im = Image.new("RGBA", (S, S), (70, 110, 40, 0)); d = ImageDraw.Draw(im)
            def leaf(x: float, y: float, a: float, long: float, wide: float, tone: float) -> None:
                side = [(math.sin(math.pi * (i / 10) ** .8) * wide, long * i / 10) for i in range(11)]; pts = [(q, r) for q, r in side] + [(-q, r) for q, r in reversed(side)]; turn = lambda q, r: (x + r * math.cos(a) - q * math.sin(a), y + r * math.sin(a) + q * math.cos(a)); c = tuple(int(v * tone) for v in (94, 122, 56))
                d.polygon([turn(*q) for q in pts], fill=(*c, 255)); d.polygon([turn(*q) for q in pts[:11]], fill=(*(int(v * .82) for v in c), 255)); d.line([turn(0, 0), turn(0, long * .96)], fill=(140, 158, 92, 255), width=4)
                for i in range(2, 9): [d.line([turn(0, long * i / 10), turn(e * side[i][0] * .85, long * (i + 1.1) / 10)], fill=(*(int(v * 1.12) for v in c), 255), width=2) for e in (-1, 1)]
            if name == "twig":
                d.line([(S / 2, S), (S / 2 + 20, 120)], fill=(92, 74, 44, 255), width=11)
                for i in range(11): y = S - 40 - i * 58; [leaf(S / 2 + 20 * (1 - y / S), y, -math.pi / 2 + e * rng.uniform(.7, 1.15), rng.uniform(190, 290) * (1 - i * .045), rng.uniform(42, 60), rng.uniform(.75, 1.2)) for e in (-1, 1)]
                leaf(S / 2 + 20, 170, -math.pi / 2, 160, 42, 1.1)
            elif name == "fern":
                for i in range(30): u = i / 29; y = S - 20 - u * (S - 60); [leaf(S / 2, y, -math.pi / 2 + e * (1.25 - .5 * u), 30 + 330 * math.sin(math.pi * (.16 + .84 * (1 - u)) ** 1.0) * (.55 + .45 * (1 - u)) * .95, 13, rng.uniform(.75, 1.15)) for e in (-1, 1)]
                d.line([(S / 2, S), (S / 2, 30)], fill=(120, 130, 60, 255), width=8)
            else:
                for i in range(17): leaf(S / 2 + rng.uniform(-50, 50), S - 4, -math.pi / 2 + rng.uniform(-.75, .75), rng.uniform(430, 740), rng.uniform(13, 21), rng.uniform(.7, 1.2))
            a = im.getchannel("A"); back = im.convert("RGB").filter(ImageFilter.GaussianBlur(9)); back.paste(im.convert("RGB"), mask=a); back.putalpha(a.filter(ImageFilter.GaussianBlur(.8))); back.save(p)          # no pale rim around the leaves
        out.append(p)
    return out


def leaf_material(s: Any, picture: Path, name: str, tint: tuple[float, float, float], through: float = .38) -> Any:
    """The leaf is seen where its picture is solid, nothing at all where it is not; a part of the light shines through it."""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); im = n.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(picture), check_existing=True); im.extension = "CLIP"
    who = n.new("ShaderNodeObjectInfo"); geo = n.new("ShaderNodeNewGeometry"); tone = n.new("ShaderNodeHueSaturation"); add = n.new("ShaderNodeMath"); add.operation = "ADD"; l.new(who.outputs["Random"], add.inputs[0]); l.new(geo.outputs["Random Per Island"], add.inputs[1]); val = n.new("ShaderNodeMapRange"); l.new(add.outputs[0], val.inputs[0]); val.inputs["From Max"].default_value, val.inputs["To Min"].default_value, val.inputs["To Max"].default_value = 2.0, .55, 1.35
    mul = n.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value, mul.inputs[2].default_value = 1, (*tint, 1); l.new(im.outputs["Color"], mul.inputs[1]); l.new(mul.outputs[0], tone.inputs["Color"]); l.new(val.outputs[0], tone.inputs["Value"])
    b = n.new("ShaderNodeBsdfPrincipled"); b.inputs["Roughness"].default_value = .48; l.new(tone.outputs[0], b.inputs["Base Color"]); tr = n.new("ShaderNodeBsdfTranslucent"); l.new(tone.outputs[0], tr.inputs["Color"]); both = n.new("ShaderNodeMixShader"); both.inputs[0].default_value = through; l.new(b.outputs[0], both.inputs[1]); l.new(tr.outputs[0], both.inputs[2])
    hole, cut, out, hard = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeMath"); hard.operation = "GREATER_THAN"; hard.inputs[1].default_value = .5; l.new(im.outputs["Alpha"], hard.inputs[0]); l.new(hard.outputs[0], cut.inputs[0]); l.new(hole.outputs[0], cut.inputs[1]); (s._fog(n, l, both.outputs[0], SimpleNamespace(inputs=[cut.inputs[2]])) if s.fog_density else l.new(both.outputs[0], cut.inputs[2])); l.new(cut.outputs[0], out.inputs["Surface"]); return m


def crowns(s: Any, pictures: list[Path]) -> None:
    """The tree crowns of the library were plain diamonds: every one becomes a twig cut out by its alpha."""
    import bpy
    import numpy as np
    for o in [x for x in bpy.data.objects if x.type == "MESH" and x.name.startswith("leaves")]:
        me = o.data; k = len(me.polygons)
        if len(me.vertices) != 4 * k: continue
        c = np.empty(k * 12, np.float32); me.vertices.foreach_get("co", c); q = c.reshape(k, 4, 3); mid = q.mean(1); a, b = (q[:, 2] - q[:, 0]) * .66, (q[:, 1] - q[:, 3]) * 1.0          # the long and the short way of the old diamond
        me.vertices.foreach_set("co", np.stack([mid - a - b, mid - a + b, mid + a + b, mid + a - b], 1).ravel()); me.uv_layers.new(name="uv").data.foreach_set("uv", np.tile(np.array([0, 0, 1, 0, 1, 1, 0, 1], np.float32), k)); old = tuple(me.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value)[:3]
        lum = max(.02, sum(old)); tint = tuple(.62 + .85 * v / lum for v in old); me.materials[0] = leaf_material(s, pictures[0], "crown", tint); me.update()


def dressed(s: Any, pictures: list[Path], rng: random.Random) -> None:
    """Round and pointed crowns were smooth bodies: they are dressed in twigs. Four shapes of each serve every tree."""
    import bpy
    import numpy as np
    from mathutils import Vector
    old = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("lathe") and o.data.materials and kind(o.data.materials[0].name) in ("lime", "pine") and (c := o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"]) and (c.links[0].from_node.inputs[1].default_value if c.links else c.default_value)[1] > .06 and not (kind(o.data.materials[0].name) == "lime" and (c.links[0].from_node.inputs[1].default_value if c.links else c.default_value)[0] > .3)]
    if not old: return
    def shape(pointed: bool, mat: Any) -> Any:
        v, f, uv = [], [], []
        for _ in range(150 if pointed else 190):
            a = rng.uniform(0, math.tau); h = rng.random() ** 1.5 if pointed else rng.uniform(-.95, 1); w = (1 - h) * .72 if pointed else math.sqrt(1 - h * h) * .74; at = Vector((w * math.cos(a), w * math.sin(a), h * .92 if pointed else h * .74)); out = Vector((math.cos(a), math.sin(a), -.45 if pointed else h * 1.2 + rng.uniform(-.5, .3))).normalized()
            side = out.cross(Vector((rng.gauss(0, .5), rng.gauss(0, .5), 1))).normalized(); k = (.34 * (1.15 - h) if pointed else .30) * rng.uniform(.75, 1.25); i = len(v); v += [tuple(at - out * k * .7 - side * k * .75), tuple(at - out * k * .7 + side * k * .75), tuple(at + out * k * 1.3 + side * k * .75), tuple(at + out * k * 1.3 - side * k * .75)]; f.append((i, i + 1, i + 2, i + 3)); uv += [0, 0, 1, 0, 1, 1, 0, 1]
        o = s.mesh("dressed", v, f, mat); o.data.uv_layers.new(name="uv").data.foreach_set("uv", uv); o.location.z = -500; return o.data
    ready: dict[str, list[Any]] = {}
    for o in old:
        name = kind(o.data.materials[0].name); me = o.data; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); c = c.reshape(-1, 3); wide = float(np.hypot(c[:, 0], c[:, 1]).max()); low, top = float(c[:, 2].min()), float(c[:, 2].max())
        if name not in ready: ready[name] = [shape(name == "pine", leaf_material(s, pictures[name == "pine"], f"crown {name}", (.62, .85, .75) if name == "pine" else (.95, 1.1, .7))) for _ in range(4)]
        x = s.link(bpy.data.objects.new("dressed", rng.choice(ready[name]))); x.parent = o.parent; x.rotation_euler.z = rng.uniform(0, math.tau); x.location = o.location + Vector((0, 0, low if name == "pine" else (low + top) / 2)); x.scale = (wide * 1.12, wide * 1.12, (top - low) * (1.05 if name == "pine" else .56)); o.hide_render = o.hide_viewport = True


def plants(s: Any, count: int, pictures: list[Path], rng: random.Random) -> None:
    """Ferns, twigs and long grass on the ground: six shapes of crossed, bent cards, set down hundreds of times. The copies share one shape, so they cost almost no memory."""
    import bpy
    from mathutils import Vector
    from documentary_v2.finer import ground_at
    mats = [leaf_material(s, p, f"plant{i}", c) for i, (p, c) in enumerate(zip(pictures, ((.95, 1.0, .8), (.85, 1.05, .7), (1.05, 1.0, .75))))]; shapes = []
    for k in range(6):
        v, f, uv = [], [], []; which = k % 3
        for j in range(7 if which < 2 else 4):
            a = math.tau * j / (7 if which < 2 else 4) + rng.uniform(-.3, .3); out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); lean, w = rng.uniform(.45, .95) if which < 2 else rng.uniform(.05, .3), .5 if which < 2 else .55
            for q in range(5):
                u = q / 4; p = out * lean * u ** 1.4 + Vector((0, 0, 1)) * (u * .95 - lean * .55 * u ** 2.6); v += [tuple(p - side * w * .5 + Vector((0, 0, .06 * u))), tuple(p + side * w * .5 + Vector((0, 0, .06 * u)))]
                if q: i = len(v); f.append((i - 4, i - 3, i - 1, i - 2)); uv += [0, (q - 1) / 4, 1, (q - 1) / 4, 1, u, 0, u]
        o = s.mesh("plant", v, f, mats[which], smooth=True); o.data.uv_layers.new(name="uv").data.foreach_set("uv", uv); o.location.z = -500; shapes.append(o.data)
    cam = s.cam.location; look = s.cam.rotation_quaternion @ Vector((0, 0, -1)); swing = []
    for _ in range(count):
        d, side = 2.0 + 30 * rng.random() ** 1.5, rng.uniform(-.95, .95); x, y = cam.x + look.x * d - look.y * side * d, cam.y + look.y * d + look.x * side * d
        if abs(side) < .22 and d < 9 or math.sin(x * .7 + 2) + math.sin(y * .6) + rng.uniform(-.9, .9) < .1: continue          # the way of the camera stays free, and plants grow in patches
        if not (g := ground_at(s, x, y, max(8.0, cam.z + .5))) or g[0].z > cam.z - .3 or not g[1].data.materials or kind(g[1].data.materials[0].name) not in GROUND: continue
        o = s.link(bpy.data.objects.new("plant", shapes[rng.randrange(6)])); o.location = g[0]; h = rng.uniform(.35, .95); o.scale = (h * rng.uniform(.9, 1.3), h * rng.uniform(.9, 1.3), h); o.rotation_euler.z = rng.uniform(0, math.tau)
        if d < 14: swing.append((o, rng.uniform(0, 6), rng.uniform(.03, .06)))
    s.on(lambda t, u: [setattr(o.rotation_euler, "x", w * math.sin(t * 1.5 + p)) for o, p, w in swing])


def height(x: Any, y: Any, how: str) -> Any:
    """Between 0 and 1: wind ripples in sand, soft heaps and a crust on snow, clods and hollows in soil."""
    import numpy as np
    from documentary_v2.cinema import noise
    if how == "sand": r = .5 + .5 * np.sin((y + .6 * noise(x / 1.7, y / 1.7) + .2 * x) * 2 * np.pi / .32); return np.clip(.25 + .45 * r ** 1.5 * (.4 + .6 * noise(x / 3 + 9, y / 3)) + .3 * noise(x / .9, y / .9), 0, 1)
    if how == "snow": return np.clip(.55 * (1 - np.abs(noise(x / 1.6 + .5 * noise(x, y), y / .8))) ** 1.6 + .30 * np.abs(noise(x / .45 + 4, y / .32)) + .15 * np.abs(noise(x / .11, y / .11)), 0, 1)
    return np.clip(.42 * (.5 + .5 * noise(x / 1.1, y / 1.1)) + .33 * np.abs(noise(x / .33 + 7, y / .33)) + .25 * np.abs(noise(x / .10, y / .10 + 3)), 0, 1)


def raised(s: Any, wet: float) -> None:
    """The ground in front of the camera gets a fine net of points that are really lifted: it has its own shadows and edges, which a drawn relief has not."""
    import bpy
    import numpy as np
    from mathutils import Vector
    from documentary_v2.finer import ground_at
    cam = s.cam.location; look = s.cam.rotation_quaternion @ Vector((0, 0, -1)); flat = math.hypot(look.x, look.y)
    if flat < .2 or cam.z > 9: return          # from far above nobody sees it
    way = Vector((look.x, look.y, 0)) / flat; right = Vector((way.y, -way.x, 0)); found = None
    for d in (3, 5, 8, 12):
        g = ground_at(s, cam.x + way.x * d, cam.y + way.y * d, max(8.0, cam.z + .5))
        if g and g[1].name.startswith("grid") and g[1].data.materials and kind(g[1].data.materials[0].name) in GROUND: found = g[1]; break
    if not found: return
    high, how = GROUND[kind(found.data.materials[0].name)]; high *= .3 if wet else 1; n, m = 230, 250; back = found.matrix_world.inverted(); down = (back.to_3x3() @ Vector((0, 0, -1))).normalized(); d = 1.0 + 25 * np.linspace(0, 1, m) ** 1.7; side = np.linspace(-1, 1, n); D, S = np.meshgrid(d, side, indexing="ij"); wide = (2.2 + .62 * D) * S          # finer where it is near
    X, Y = cam.x + way.x * D + right.x * wide, cam.y + way.y * D + right.y * wide; Z = np.full(X.shape, np.nan)
    for i in range(0, m, 5):
        for j in range(0, n, 5):
            hit, p, _, _ = found.ray_cast(back @ Vector((X[i, j], Y[i, j], 200)), down)
            if hit: Z[i, j] = (found.matrix_world @ p).z
    co = Z[::5, ::5]
    if np.isnan(co).any(): co = np.where(np.isnan(co), np.nanmin(co) - .3 if not np.isnan(co).all() else -5, co)
    rows = np.stack([np.interp(np.arange(n), np.arange(0, n, 5), r) for r in co]); Z = np.stack([np.interp(np.arange(m), np.arange(0, m, 5), rows[:, j]) for j in range(n)], 1)
    edge = np.clip(np.minimum((1 - np.abs(S)) * 6, np.minimum((25.5 - D) / 5, (D - .9) * 2)), 0, 1); Z = Z + (high * height(X, Y, how) + .012) * edge - .02 * (1 - edge)
    at = np.stack([X, Y, Z], -1).reshape(-1, 3); q = np.arange((m - 1) * n).reshape(m - 1, n)[:, :-1].ravel(); o = s.mesh("raised", at.tolist(), np.stack([q, q + 1, q + n + 1, q + n], 1).tolist(), found.data.materials[0], smooth=True)
    if o.data.polygons[0].normal.z < 0: o.data.flip_normals()


def craters(s: Any) -> None:
    """The Moon was a smooth ball with rings laid on it: now every crater is a real bowl with a raised rim, from wide ones to hundreds of small ones."""
    import bpy
    import numpy as np
    from documentary_v2.cinema import noise
    ball = next((o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("lathe") and o.data.materials and kind(o.data.materials[0].name) == "moon" and o.dimensions.x > 10), None)
    if not ball: return
    R = ball.dimensions.x / 2; n, m = 820, 410; a, b = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(-np.pi / 2 + .004, np.pi / 2 - .004, m)); P = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1).reshape(-1, 3).astype(np.float32); rng = np.random.default_rng(int(s.shot.get("seed", 7)) + 5)
    h = .05 * noise(P[:, 0] * 5 + 9, P[:, 1] * 5 + P[:, 2] * 3) + .025 * noise(P[:, 0] * 17, P[:, 2] * 17 + P[:, 1] * 9) + .010 * noise(P[:, 0] * 60 + P[:, 1] * 31, P[:, 2] * 60)
    old = [o for o in bpy.data.objects if o.parent == ball and o.data and o.data.materials and kind(o.data.materials[0].name) == "crater"]; spots = [(np.array(o.location) / R, float(o.dimensions.x) / 2.3 * .95) for o in old][:16]          # the big ones stay where they were
    for _ in range(620): v = rng.normal(size=3); spots.append((v / np.linalg.norm(v), min(1.3, .10 * (1 - rng.random()) ** -.55)))
    for c, size in sorted(spots, key=lambda q: -q[1]):
        c = np.asarray(c, np.float32); c /= np.linalg.norm(c); near = np.flatnonzero(P @ c > math.cos(min(1.5, 2.2 * size / R))); d = np.linalg.norm(P[near] - c, axis=1) * R / size; d = d * (1 + .10 * noise(P[near, 0] * 40 / max(.4, size), P[near, 1] * 40 / max(.4, size) + P[near, 2] * 23)); bowl = np.where(d < 1, -.26 * size * (1 - d ** 2.4), 0); h[near] = h[near] * np.where(d < 1, .35 + .65 * d ** 4, 1) + bowl + .085 * size * np.exp(-((d - 1.04) / np.where(d < 1.04, .13, .34)) ** 2) + (.05 * size * np.exp(-(d / .16) ** 2) if size > .8 else 0)
    q = np.arange((m - 1) * n).reshape(m - 1, n); right = np.roll(q, -1, 1); o = s.mesh("moon ground", (P * (R + h)[:, None]).tolist(), np.stack([q.ravel(), right.ravel(), (right + n).ravel(), (q + n).ravel()], 1).tolist(), ball.data.materials[0], smooth=True); o.parent = ball; ball.data = bpy.data.meshes.new("empty")
    for x in old: x.hide_render = x.hide_viewport = True


def foil(m: Any) -> None:
    """The gold foil of a spacecraft is creased: hundreds of small flat faces, each with its own flash."""
    n, l = m.node_tree.nodes, m.node_tree.links; bs = next((x for x in n if x.type == "BSDF_PRINCIPLED"), None)
    if not bs or kind(m.name) != "foil" or bs.inputs["Metallic"].default_value < .5: return
    at = n.new("ShaderNodeTexCoord"); old = bs.inputs["Normal"]; last = old.links[0].from_socket if old.links else None
    for scale, deep in ((5.5, .10), (15, .03)):
        v = n.new("ShaderNodeTexVoronoi"); v.feature = "F2"; v.inputs["Scale"].default_value = scale; l.new(at.outputs["Object"], v.inputs["Vector"]); b = n.new("ShaderNodeBump"); b.inputs["Distance"].default_value, b.inputs["Strength"].default_value = deep, .8; l.new(v.outputs["Distance"], b.inputs["Height"])
        if last: l.new(last, b.inputs["Normal"])
        last = b.outputs[0]
    l.new(last, old); bs.inputs["Roughness"].default_value = .22


def mirror(s: Any) -> None:
    """A polished floor under lit screens shows them again, upside down."""
    import bpy
    if s.shot["scene"] not in ("mission_control", "laboratory", "auction_room"): return
    for m in bpy.data.materials:
        if m.use_nodes and kind(m.name) in ("floor", "step") and (bs := next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)): bs.inputs["Roughness"].default_value, bs.inputs["Specular IOR Level"].default_value = .08, .8; m.name = "glass floor"


def soak(m: Any) -> None:
    """Light goes into the material, spreads there and comes out again with its colour."""
    name = kind(m.name); bs = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if bs and name in SOFT: much, far, scale = SOFT[name]; bs.inputs["Subsurface Weight"].default_value, bs.inputs["Subsurface Radius"].default_value, bs.inputs["Subsurface Scale"].default_value = much, far, scale


def ripples(m: Any, clock: list[Any]) -> None:
    """Two layers of small waves run over the water; what is mirrored in it trembles with them."""
    n, l = m.node_tree.nodes, m.node_tree.links; bs = next((x for x in n if x.type == "BSDF_PRINCIPLED"), None)
    if not bs or not kind(m.name).startswith(WATER): return
    geo = n.new("ShaderNodeNewGeometry"); old = bs.inputs["Normal"]; last = old.links[0].from_socket if old.links else None
    for scale, deep, speed in ((1.6, .05, .55), (6.5, .012, 1.3)):
        x = n.new("ShaderNodeTexNoise"); x.noise_dimensions = "4D"; x.inputs["Scale"].default_value, x.inputs["Detail"].default_value = scale, 3; l.new(geo.outputs["Position"], x.inputs["Vector"]); b = n.new("ShaderNodeBump"); b.inputs["Distance"].default_value, b.inputs["Strength"].default_value = deep, .55; l.new(x.outputs[0], b.inputs["Height"])
        if last: l.new(last, b.inputs["Normal"])
        last = b.outputs[0]; clock.append((x.inputs["W"], speed))
    l.new(last, old); bs.inputs["Roughness"].default_value = min(bs.inputs["Roughness"].default_value, .06) if not bs.inputs["Roughness"].links else 1


def apply(s: Any, wet: float, rng: random.Random) -> None:
    import bpy
    s.scene.cycles.transparent_max_bounces = 24; clock: list[Any] = []; pictures = leaf_pictures(s.cache)
    craters(s); mirror(s); raised(s, wet); bpy.context.view_layer.update(); crowns(s, pictures); dressed(s, pictures, rng)
    if count := GREEN.get(s.shot["scene"]): plants(s, count, pictures, rng)
    for m in list(bpy.data.materials):
        if m.use_nodes: soak(m); foil(m); ripples(m, clock)
    if clock: s.on(lambda t, u: [setattr(w, "default_value", t * v) for w, v in clock])
