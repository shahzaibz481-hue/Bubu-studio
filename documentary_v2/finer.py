"""A finer picture for the 3D scenes: real depth in the surfaces, bevelled edges, small things on the ground, mirrors of standing
water, fog that light falls through, glow around lights, rain where the scene has it, and a film's colours at the end.

`apply` works on a scene that is already built, so every place in the library gets it. What a scene needs is in PLACES."""
from __future__ import annotations

import math
import random
from typing import Any

# rain: how much; wet: how much of the ground is standing water; fog: density of the air; stones: small things on the ground
PLACES: dict[str, dict[str, float]] = {
    "night_village": {"rain": 1.0, "wet": .62, "fog": .008, "stones": 260}, "ship_deck": {"rain": .9, "wet": .55, "fog": .008}, "castle": {"rain": .8, "wet": .5, "fog": .006, "stones": 260},
    "canal_town": {"rain": .7, "wet": .5, "fog": .004}, "lighthouse": {"wet": .4, "fog": .006}, "ice_camp": {"fog": .006, "stones": 120}, "ice_ship": {"fog": .006}, "clay_army": {"fog": .006, "stones": 240}, "cave": {"wet": .55, "fog": .020, "stones": 160},
    "cave_jungle": {"wet": .4, "fog": .012}, "jungle_temple": {"wet": .35, "fog": .010, "stones": 200}, "laboratory": {"wet": 0, "fog": .010}, "factory": {"wet": .35, "fog": .012}, "great_bath": {"wet": .30, "fog": .003, "stones": 120}, "train": {"fog": .003, "stones": 200},
}
QUIET = {"map3d", "bars", "timeline"}          # charts and maps have to be read, not admired
PLAIN = ("water", "sea", "glass", "bulb", "label", "sand", "flame", "coat", "skin", "sail")


def needs(shot: dict[str, Any]) -> dict[str, float]:
    if shot["scene"] in QUIET or shot["scene"].startswith("pic_"): return {}
    own = (shot.get("params") or {}).get("fine"); return {"rain": 0, "wet": 0, "fog": .003, "stones": 0, **PLACES.get(shot["scene"], {}), **(own if isinstance(own, dict) else {})}


def surface(m: Any, wet: float, clock: list[Any]) -> None:
    """Colour, roughness and relief each get their own fine pattern, as in a measured (PBR) material; rain darkens and mirrors what lies flat."""
    n, l = m.node_tree.nodes, m.node_tree.links; bs = next((x for x in n if x.type == "BSDF_PRINCIPLED"), None)
    if not bs or bs.inputs["Emission Strength"].default_value > .3 or any(k in m.name.lower() for k in PLAIN): return
    def node(kind: str, **inputs: Any) -> Any:
        x = n.new(kind)
        for k, v in inputs.items(): x.inputs[k.replace("_", " ")].default_value = v
        return x
    def math_(op: str, a: Any, b: Any) -> Any:
        x = n.new("ShaderNodeMath"); x.operation = op; x.use_clamp = op in ("MULTIPLY", "ADD")
        for i, v in enumerate((a, b)): l.new(v, x.inputs[i]) if hasattr(v, "links") else setattr(x.inputs[i], "default_value", v)
        return x.outputs[0]
    def ranged(v: Any, a: float, b: float, c: float, d: float) -> Any:
        x = n.new("ShaderNodeMapRange"); x.interpolation_type = "SMOOTHSTEP"; l.new(v, x.inputs["Value"])
        for k, w in zip(("From Min", "From Max", "To Min", "To Max"), (a, b, c, d)): x.inputs[k].default_value = w
        return x.outputs[0]
    geo = n.new("ShaderNodeNewGeometry"); at = geo.outputs["Position"] if wet else n.new("ShaderNodeTexCoord").outputs["Object"]
    grain, blot, cells = node("ShaderNodeTexNoise", Scale=24, Detail=7, Roughness=.68), node("ShaderNodeTexNoise", Scale=2.6, Detail=6, Roughness=.62), node("ShaderNodeTexVoronoi", Scale=9)
    for x in (grain, blot, cells): l.new(at, x.inputs["Vector"])
    rough, metal = bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value; r = ranged(blot.outputs[0], .3, .7, max(.05, rough - .22), min(1, rough + .12))
    col = bs.inputs["Base Color"]; src = col.links[0].from_socket if col.links else None; shade = n.new("ShaderNodeMixRGB"); shade.blend_type = "MULTIPLY"; shade.inputs[0].default_value = .55 if metal < .5 else .25
    if src: l.new(src, shade.inputs[1])
    else: shade.inputs[1].default_value = col.default_value
    dirt = n.new("ShaderNodeValToRGB"); dirt.color_ramp.elements[0].position, dirt.color_ramp.elements[0].color = .30, (.52, .47, .43, 1); dirt.color_ramp.elements[1].position, dirt.color_ramp.elements[1].color = .66, (1.0, 1.0, 1.0, 1); l.new(math_("ADD", math_("MULTIPLY", blot.outputs[0], .62), math_("MULTIPLY", grain.outputs[0], .38)), dirt.inputs[0]); l.new(dirt.outputs[0], shade.inputs[2]); colour = shade.outputs[0]
    soft = node("ShaderNodeTexNoise", Scale=14, Detail=4, Roughness=.45); l.new(at, soft.inputs["Vector"]); relief = math_("ADD", math_("MULTIPLY", soft.outputs[0], .7), math_("MULTIPLY", cells.outputs["Distance"], .3)); bump = n.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = .010; bump.inputs["Strength"].default_value = .45 if metal < .5 else .12; old = bs.inputs["Normal"]
    if old.links: l.new(old.links[0].from_socket, bump.inputs["Normal"])
    l.new(relief, bump.inputs["Height"]); normal = bump.outputs[0]
    if wet:
        sep = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["True Normal"], sep.inputs[0]); flat = ranged(sep.outputs[2], .80, .96, 0, 1); spots = node("ShaderNodeTexNoise", Scale=.42, Detail=4, Roughness=.55); l.new(geo.outputs["Position"], spots.inputs["Vector"]); edge = .72 - wet * .45
        pool = math_("MULTIPLY", ranged(spots.outputs[0], edge, edge + .07, 0, 1), flat); damp = math_("ADD", math_("MULTIPLY", flat, .62), .12)
        dark = n.new("ShaderNodeMixRGB"); dark.blend_type = "MULTIPLY"; l.new(damp, dark.inputs[0]); l.new(colour, dark.inputs[1]); dark.inputs[2].default_value = (.36, .37, .40, 1); colour = dark.outputs[0]
        r = math_("MULTIPLY", r, ranged(pool, 0, 1, .62, .05)); drops = node("ShaderNodeTexNoise", Scale=26, Detail=1); drops.noise_dimensions = "4D"; l.new(geo.outputs["Position"], drops.inputs["Vector"]); clock.append(drops.inputs["W"])
        ring = n.new("ShaderNodeBump"); ring.inputs["Distance"].default_value = .006; ring.inputs["Strength"].default_value = .35; l.new(drops.outputs[0], ring.inputs["Height"]); up = n.new("ShaderNodeCombineXYZ"); up.inputs[2].default_value = 1; l.new(up.outputs[0], ring.inputs["Normal"])
        mix = n.new("ShaderNodeMix"); mix.data_type = "VECTOR"; l.new(pool, mix.inputs[0]); v = [next(i for i in mix.inputs if i.identifier == k) for k in ("A_Vector", "B_Vector")]; l.new(normal, v[0]); l.new(ring.outputs[0], v[1]); normal = next(o for o in mix.outputs if o.type == "VECTOR"); bs.inputs["Specular IOR Level"].default_value = .75
    l.new(colour, col); l.new(r, bs.inputs["Roughness"]); l.new(normal, old)


def edges(o: Any) -> None:
    """Nothing real has a knife edge: a small bevel catches the light."""
    size = min(o.dimensions)
    if size < .04 or len(o.data.polygons) > 60 or any(m and any(s.type == "EMISSION" for s in m.node_tree.nodes) and "Principled BSDF" not in m.node_tree.nodes for m in o.data.materials): return
    b = o.modifiers.new("edge", "BEVEL"); b.width, b.segments, b.limit_method = min(.045, size * .10), 2, "ANGLE"


def tiles(s: Any, o: Any, rng: random.Random) -> None:
    """Rows of single tiles on a roof that was one flat face."""
    from mathutils import Vector
    v, f = [], []
    for p in o.data.polygons:
        if len(p.vertices) != 4: continue
        c = sorted((o.data.vertices[i].co.copy() for i in p.vertices), key=lambda q: q.z); a, b = c[:2]; q = c[2:]; t = min(q, key=lambda w: (w - a).length); across, up = b - a, t - a; n = across.cross(up).normalized(); n = n if n.z > 0 else -n
        if across.length < 1.5 or up.length < 1: continue
        rows, cols = int(up.length / .34), int(across.length / .30)
        for i in range(rows):
            for j in range(-1, cols + 1):
                x0 = max(0, (j + .5 * (i % 2) + .02) / cols); x1 = min(1, (j + .5 * (i % 2) + .98) / cols)
                if x1 - x0 < .2 / cols: continue
                lift, lean = .055 + rng.uniform(-.012, .016), rng.uniform(-.02, .02); low, high = a + up * max(0, i / rows - .01 + lean / 8), a + up * min(1, (i + 1.12) / rows); k = len(v); v += [low + across * x0 + n * lift, low + across * x1 + n * (lift + lean * .5), high + across * x1 + n * .015, high + across * x0 + n * .015, low + across * x0, low + across * x1]; f += [(k, k + 1, k + 2, k + 3), (k, k + 4, k + 5, k + 1), (k, k + 3, k + 4), (k + 1, k + 5, k + 2)]
    if v: r = s.mesh("tiles", [tuple(Vector(x)) for x in v], f, o.data.materials[0]); r.parent = o.parent; r.location = o.location; r.rotation_euler = o.rotation_euler


def ground_at(s: Any, x: float, y: float, top: float = 60.0) -> Any:
    import bpy
    hit, where, normal, _, o, _ = s.scene.ray_cast(bpy.context.view_layer.depsgraph, (x, y, top), (0, 0, -1)); return (where, o) if hit and normal.z > .7 else None


def stones(s: Any, n: int, rng: random.Random, clear: float = 0.0) -> None:
    """Pebbles and clods near the camera's way: the eye measures the size of a place by them."""
    import bpy
    cam = s.cam.location; look = s.cam.rotation_quaternion @ __import__("mathutils").Vector((0, 0, -1)); mat = s.mat("pebble", (.26, .24, .21), rough=.75, vary=.4, scale=6); shapes = []
    for k in range(5):
        o = s.ball((0, 0, -500), 1, mat, 14, squash=rng.uniform(.45, .8))
        for v in o.data.vertices: v.co *= 1 + .28 * math.sin(v.co.x * 3.1 + k) * math.cos(v.co.y * 2.7 + 2 * k) + .10 * math.sin(v.co.z * 9 + k)
        shapes.append(o.data)
    for _ in range(n):
        d, side = 2.0 + 26 * rng.random() ** 1.6, rng.uniform(-.75, .75); x, y = cam.x + look.x * d - look.y * side * d, cam.y + look.y * d + look.x * side * d
        if (g := ground_at(s, x, y, max(8.0, cam.z + .5))) and g[0].z < min(cam.z - .4, .6) and "water" not in str(g[1].data.materials[:1]).lower():
            r = .02 + .085 * rng.random() ** 3; o = s.link(bpy.data.objects.new("pebble", shapes[rng.randrange(5)])); o.location = (x, y, g[0].z + r * .2); o.scale = (r * rng.uniform(.8, 1.5), r, r); o.rotation_euler.z = rng.uniform(0, 6.3)


def rain(s: Any, amount: float, rng: random.Random) -> None:
    """Streaks around the camera, drops that break on the ground. One mesh for all streaks, so a downpour costs little."""
    import bpy
    import numpy as np
    n = int(2600 * amount); base = np.array([[rng.uniform(-9, 9), rng.uniform(-9, 9), rng.uniform(-6, 7)] for _ in range(n)]); speed = np.array([rng.uniform(8.5, 11.5) for _ in range(n)]); size = np.array([rng.uniform(.0018, .0038) for _ in range(n)])[:, None]
    m = bpy.data.materials.new("rain"); m.use_nodes = True; nd, l = m.node_tree.nodes, m.node_tree.links; nd.clear(); out, mix, clear, glow = nd.new("ShaderNodeOutputMaterial"), nd.new("ShaderNodeMixShader"), nd.new("ShaderNodeBsdfTransparent"), nd.new("ShaderNodeBsdfDiffuse"); shine = nd.new("ShaderNodeEmission"); both = nd.new("ShaderNodeAddShader"); shine.inputs[0].default_value = (.62, .74, .90, 1); shine.inputs[1].default_value = .16 if s.p.get("sky", "night") == "night" else .10; glow.inputs[0].default_value = (.9, .95, 1, 1); mix.inputs[0].default_value = .30 if s.p.get("sky", "night") == "night" else .20; l.new(glow.outputs[0], both.inputs[0]); l.new(shine.outputs[0], both.inputs[1]); l.new(clear.outputs[0], mix.inputs[1]); l.new(both.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    o = s.mesh("rain", np.zeros((n * 4, 3)).tolist(), [(i * 4, i * 4 + 1, i * 4 + 2, i * 4 + 3) for i in range(n)], m); o.visible_shadow = o.visible_glossy = o.visible_diffuse = False; wind = np.array([1.1, .4, 0.0])
    def fall(t: float, u: float) -> None:
        c = np.array(s.cam.location); p = base + wind * t - np.array([0, 0, 1.0]) * (speed * t)[:, None]; q = (p - c + np.array([9, 9, 6])) % np.array([18, 18, 13]) - np.array([9, 9, 6]) + c; way = q - c; far = np.linalg.norm(way, axis=1, keepdims=True); side = np.cross(way, [0, 0, 1.0]); side /= np.maximum(1e-6, np.linalg.norm(side, axis=1, keepdims=True)); w = size * np.clip(far / 3.5, .45, 1.6); tail = (np.array([-.10, -.04, 1.0]) * (.30 + speed / 30)[:, None]); q[far[:, 0] < 1.1] += 400
        o.data.vertices.foreach_set("co", np.stack([q - side * w, q + side * w, q + side * w * .3 + tail, q - side * w * .3 + tail], 1).astype(np.float32).ravel()); o.data.update()
    s.late.append(fall); cam = s.cam.location; look = s.cam.rotation_quaternion @ __import__("mathutils").Vector((0, 0, -1)); ring = s.mat("splash glass", (.55, .62, .72), rough=.12)
    for _ in range(int(130 * amount)):
        d, side = 1.8 + 13 * rng.random(), rng.uniform(-.7, .7); x, y = cam.x + look.x * d - look.y * side * d, cam.y + look.y * d + look.x * side * d
        if not (g := ground_at(s, x, y, max(8.0, cam.z + .5))) or g[0].z > cam.z - .4: continue
        c = s.torus(1, .03, ring, (x, y, g[0].z + .004), 20, 4); ph = rng.random(); s.late.append(lambda t, u, c=c, ph=ph: (lambda k: setattr(c, "scale", (.015 + .16 * k, .015 + .16 * k, .10 * (1 - k)) if k < .5 else (0, 0, 0)))((t * 2.3 + ph) % 1))


def air(s: Any, density: float) -> None:
    """A little real fog in the whole place: every lamp gets its halo and every window its shaft of light."""
    import bpy
    m = bpy.data.materials.new("air"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); out, v = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeVolumeScatter"); v.inputs["Color"].default_value = (.86, .92, 1, 1); v.inputs["Density"].default_value = density; v.inputs["Anisotropy"].default_value = .45; l.new(v.outputs[0], out.inputs["Volume"]); c = s.cam.location
    o = s.box((c.x, c.y, 24.0), (170, 170, 60), m); o.name = "air"; o.visible_shadow = False


def apply(s: Any) -> None:
    import bpy
    k = needs(s.shot); clock: list[Any] = []; rng = random.Random(int(s.shot.get("seed", 7)) + 977)
    if not k: return
    s.update(0); bpy.context.view_layer.update()
    if k["stones"]: stones(s, int(k["stones"]), rng)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name.startswith("box"): edges(o)
    for o in [x for x in bpy.data.objects if x.type == "MESH" and x.name.startswith("roof") and len(x.data.polygons) <= 6]: tiles(s, o, rng)
    for m in list(bpy.data.materials):
        if m.use_nodes: surface(m, k["wet"], clock)
    if clock: s.on(lambda t, u: [setattr(w, "default_value", t * 5.0) for w in clock])
    if k["rain"]: rain(s, k["rain"], rng)
    s.scene.view_settings.exposure += .30 if k["rain"] else .10
    if k["fog"]: air(s, k["fog"]); s.scene.cycles.volume_bounces = 0


def finish(im: Any, night: bool = False) -> Any:
    """Glow around what shines, then a film's colours: cool shadows, warm lights, soft ends."""
    import numpy as np
    from PIL import Image, ImageFilter
    w, h = im.size; a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255; lum = a @ np.array([.2126, .7152, .0722], dtype=np.float32); hot = a * np.clip((lum - .62) / .30, 0, 1)[..., None]; small = Image.fromarray((np.clip(hot, 0, 1) * 255).astype("uint8")).resize((w // 4, h // 4), Image.BOX); glow = np.zeros_like(a)
    for r, k in ((h / 260, .55), (h / 90, .42), (h / 30, .34)): glow += k * np.asarray(small.filter(ImageFilter.GaussianBlur(r)).resize((w, h), Image.BILINEAR), dtype=np.float32) / 255
    a = 1 - (1 - a) * (1 - np.clip(glow, 0, 1)); lum = (a @ np.array([.2126, .7152, .0722], dtype=np.float32))[..., None]; low, high = np.clip(1 - lum * 2.4, 0, 1), np.clip(lum * 1.7 - .55, 0, 1)
    a = a + low * np.array([-.012, .004, .020], dtype=np.float32) + high * np.array([.030, .008, -.030], dtype=np.float32); return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("uint8"))
