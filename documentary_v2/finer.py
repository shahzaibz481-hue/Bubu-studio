"""A finer picture for the 3D scenes: real depth in the surfaces, bevelled edges, small things on the ground, mirrors of standing
water, fog that light falls through, glow around lights, rain when the story has it.

`apply` works on a scene that is already built, so every place in the library gets it. PLACES says what always belongs to a place;
rain, fog and wet ground come from `told`: only when the words spoken at that moment mention them (owner's wish, 29 December)."""
from __future__ import annotations

import math
import random
import re
from typing import Any

# What belongs to a place at any time. wet: how much of the ground is standing water; stones: small things on the ground.
PLACES: dict[str, dict[str, float]] = {
    "night_village": {"grass": 700, "stones": 220}, "castle": {"grass": 700, "stones": 220}, "clay_army": {"stones": 200}, "cave": {"wet": .5, "stones": 140}, "jungle_temple": {"stones": 180}, "great_bath": {"stones": 100}, "train": {"grass": 700, "stones": 200},
    "ancient_city": {"stones": 200}, "excavation": {"stones": 240}, "desert_pyramid": {"stones": 200}, "old_well": {"stones": 180}, "river_city": {"stones": 160}, "drain": {"stones": 120}, "ice_camp": {"stones": 60}, "lighthouse": {"grass": 500, "stones": 120}, "tulip_field": {"grass": 300}, "canal_town": {}, "modern_city": {},
}
# Weather comes only from the words that are spoken while the shot is seen, and only where there is a sky, never as rain on polar ice or in space.
OPEN = {"lahore_fort", "bone_lake", "night_village", "ship_deck", "castle", "canal_town", "lighthouse", "clay_army", "jungle_temple", "great_bath", "train", "ancient_city", "excavation", "desert_pyramid", "old_well", "river_city", "drain", "lifeboat", "ocean_ship", "tulip_field", "airplane", "modern_city", "mountains", "terrain"}
AIRY = OPEN | {"cave", "cave_jungle", "factory", "ice_ship", "ice_camp"}
NOT = r"(?:\bno|\bnot|\bwithout|\bnever|n't|\bpassed|\bafter)\b[^.,;]{0,18}"
RAIN = re.compile(r"\brain(?!bow)(?:s|y|ed|ing|fall|storms?)?\b|monsoons?|thunder\w*|downpour|hurricanes?|cyclones?|typhoons?|(?<!dust )(?<!sand )(?<!snow )(?<!red )(?<!solar )\bstorm(?:s|y)?\b(?! (?:had )?(?:passed|was over|ended))", re.I)
FOG = re.compile(r"\bfogs?\b|\bfoggy\b|\bmists?\b|\bmisty\b|\bhazy?e?\b|\bsmok(?:e|ed|y|ing)\b|\bsteam\b|dust storm|sand ?storm|\bclouds of (?:dust|ash)\b", re.I)
WET = re.compile(r"\bfloods?(?:ed|ing)?\b|\bwet\b|\bdamp\b|\bpuddles?\b|\bmud(?:dy)?\b|\bmoist\w*", re.I)


DUST = re.compile(r"\bdust(?:y|s)?\b|\bsand(?:y|s|storms?)?\b|\bdeserts?\b|\bdug\b|\bdigging\b|\bwinds?\b|\bwindy\b|\bgallop\w*|\bmarch(?:ed|ing)\b", re.I)
DUSTY = {"lahore_fort", "clay_army", "ancient_city", "excavation", "desert_pyramid", "old_well", "river_city", "train"}      # dry ground that the wind can lift
HOURS = {"dusk": re.compile(r"\bdusk\b|\btwilight\b", re.I), "gold": re.compile(r"\bevening\b|\bsunset\b|\bsun (?:went|goes|was going|is going|sank) down\b", re.I), "dawn": re.compile(r"\bdawn\b|\bsunrise\b|\bdaybreak\b|\bmorning\b", re.I), "day": re.compile(r"\bnoon\b|\bmidday\b|\bafternoon\b|\bbroad daylight\b", re.I)}


def hour(words: str) -> str:
    """The sky of the hour that the words name first, or nothing."""
    found = [(m.start(), name) for name, p in HOURS.items() if (m := p.search(words))]; return min(found)[1] if found else ""


def matter_on() -> bool:
    """`matter` in finer_look.json: leaves cut by alpha, raised ground, light inside snow and leaves, moving water (`matter.py`). Only after the owner has seen it."""
    import json
    from pathlib import Path
    p = Path(__file__).resolve().parents[1] / "data/doc_v2/finer_look.json"; return p.is_file() and json.loads(p.read_text(encoding="utf-8")).get("matter") is True


def told(scene: str, words: str) -> dict[str, float]:
    """The weather that these words speak of, for this place. `cinema`: moving things streak, and the open sky has real clouds (owner, 29 December: in all films)."""
    out = weather(scene, words); return {**out, "cinema": 1, **({"matter": 1} if matter_on() else {}), **({"dust": 1} if scene in DUSTY and not out["rain"] and any(not re.search(NOT + "$", words[:m.start()], re.I) for m in DUST.finditer(words)) else {})}


def weather(scene: str, words: str) -> dict[str, float]:
    said = lambda p: any(not re.search(NOT + "$", words[:m.start()], re.I) for m in p.finditer(words)); out: dict[str, float] = {"stones": 0} if scene in SEA else {}
    if scene in OPEN and said(RAIN): out |= {"rain": .9, "fog": .005} | ({} if scene in SEA else {"wet": .55})
    from documentary_v2.air import SNOWS
    if scene in OPEN and said(SNOWS): out["snowfall"] = 1
    if scene in AIRY and said(FOG): out["fog"] = .012
    if scene == "mountains" and said(CLOUDS): out["fog"] = max(out.get("fog", 0), .010)
    if scene in {"mountains", "castle", "night_village"} and said(TREES): out["trees"] = 1
    if scene in AIRY - SEA and said(WET): out["wet"] = max(out.get("wet", 0), .5)
    return {"rain": 0, **out}


SEA = {"lifeboat", "ocean_ship", "airplane", "terrain", "mountains"}      # nothing here to stand water on
SPACE = {"black_hole", "infall", "star_orbits", "spacetime", "merger", "planet", "globe"}      # light and gas, drawn exactly as they are
WIDE = {"lahore_fort", "mountains", "terrain", "airplane", "ocean_ship", "modern_city", "ancient_city", "desert_pyramid", "river_city"}      # seen over hundreds of metres: the same fog has to be thinner
TREES = re.compile(r"\bforests?\b|\bwoods?\b(?!en)|\btrees?\b|\bpines?\b|jungle", re.I)
CLOUDS = re.compile(r"\bclouds?\b(?! of)|\bcloudy\b", re.I)
DARK = re.compile(r"\bdark(?:ness)?\b|\bat night\b|\bthat night\b|\bmidnight\b|\bno moon\b|o'clock at night|\bin the night\b", re.I)
SMOOTH = ("alu", "tail", "body", "car", "engine", "enamel", "steel", "white", "gold", "silver", "brass", "nacelle", "tower")      # painted or polished: clean, with fine scratches instead of dirt
QUIET = {"map3d", "bars", "timeline"}          # charts and maps have to be read, not admired
PLAIN = ("crown", "plant", "water", "sea", "glass", "bulb", "label", "sand", "flame", "coat", "skin", "sail")


def needs(shot: dict[str, Any]) -> dict[str, float]:
    if shot["scene"] in QUIET | SPACE or shot["scene"].startswith("pic_"): return {}
    own = (shot.get("params") or {}).get("fine"); return {"rain": 0, "wet": 0, "fog": 0, "stones": 0, "grass": 0, "trees": 0, **PLACES.get(shot["scene"], {}), **(own if isinstance(own, dict) else {})}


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
    clean = m.name.lower().startswith(SMOOTH) or bs.inputs["Metallic"].default_value > .5
    if m.name.lower().startswith("cloud"): return billow(m, bs)
    geo = n.new("ShaderNodeNewGeometry"); at = geo.outputs["Position"] if wet else n.new("ShaderNodeTexCoord").outputs["Object"]
    grain, blot, cells = node("ShaderNodeTexNoise", Scale=24, Detail=4, Roughness=.68), node("ShaderNodeTexNoise", Scale=2.6, Detail=4, Roughness=.62), node("ShaderNodeTexVoronoi", Scale=9)
    for x in (grain, blot, cells): l.new(at, x.inputs["Vector"])
    rough, metal = bs.inputs["Roughness"].default_value, bs.inputs["Metallic"].default_value; r = ranged(blot.outputs[0], .3, .7, max(.05, rough - (.05 if clean else .22)), min(1, rough + (.06 if clean else .12)))
    col = bs.inputs["Base Color"]; src = col.links[0].from_socket if col.links else None; shade = n.new("ShaderNodeMixRGB"); shade.blend_type = "MULTIPLY"; shade.inputs[0].default_value = .10 if clean else .55
    if src: l.new(src, shade.inputs[1])
    else: shade.inputs[1].default_value = col.default_value
    dirt = n.new("ShaderNodeValToRGB"); dirt.color_ramp.elements[0].position, dirt.color_ramp.elements[0].color = .30, (.52, .47, .43, 1); dirt.color_ramp.elements[1].position, dirt.color_ramp.elements[1].color = .66, (1.0, 1.0, 1.0, 1); l.new(math_("ADD", math_("MULTIPLY", blot.outputs[0], .62), math_("MULTIPLY", grain.outputs[0], .38)), dirt.inputs[0]); l.new(dirt.outputs[0], shade.inputs[2]); colour = shade.outputs[0]
    soft = node("ShaderNodeTexNoise", Scale=14, Detail=2, Roughness=.45); l.new(at, soft.inputs["Vector"]); relief = math_("ADD", math_("MULTIPLY", soft.outputs[0], .7), math_("MULTIPLY", cells.outputs["Distance"], .3)); bump = n.new("ShaderNodeBump"); bump.inputs["Distance"].default_value = .0012 if clean else .010; bump.inputs["Strength"].default_value = .45 if metal < .5 else .12; old = bs.inputs["Normal"]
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


def billow(m: Any, bs: Any) -> None:
    """A sea of clouds: soft heaps in three sizes instead of a smooth sheet."""
    n, l = m.node_tree.nodes, m.node_tree.links; geo = n.new("ShaderNodeNewGeometry"); last = None
    for scale, deep, power in ((.07, 6.0, .5), (.22, 1.6, .28), (.7, .3, .10)):
        x = n.new("ShaderNodeTexNoise"); x.inputs["Scale"].default_value, x.inputs["Detail"].default_value = scale, 3; l.new(geo.outputs["Position"], x.inputs["Vector"]); b = n.new("ShaderNodeBump"); b.inputs["Distance"].default_value, b.inputs["Strength"].default_value = deep, power; l.new(x.outputs[0], b.inputs["Height"])
        if last: l.new(last.outputs[0], b.inputs["Normal"])
        last = b
    l.new(last.outputs[0], bs.inputs["Normal"]); bs.inputs["Specular IOR Level"].default_value = 0


def soften(o: Any) -> None:
    """A round cloud gets an edge that fades away."""
    m = o.data.materials[0].copy(); m.name = "cloud soft"; o.data.materials[0] = m; n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == "OUTPUT_MATERIAL"); was = out.inputs["Surface"].links[0].from_socket
    side, ramp, clear, mix = n.new("ShaderNodeLayerWeight"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"); side.inputs[0].default_value = .5; ramp.interpolation_type = "SMOOTHSTEP"; ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = .02, .62
    l.new(side.outputs["Facing"], ramp.inputs["Value"]); l.new(ramp.outputs[0], mix.inputs[0]); l.new(was, mix.inputs[1]); l.new(clear.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs["Surface"]); o.visible_shadow = False


def panels(o: Any) -> None:
    """The skin of an aircraft: sheets with fine seams, around the body and across the wings."""
    m = o.data.materials[0].copy(); m.name = "alu sheets"; o.data.materials[0] = m; n, l = m.node_tree.nodes, m.node_tree.links; bs = n["Principled BSDF"]; at, cut = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"); l.new(at.outputs["Object"], cut.inputs[0]); way = n.new("ShaderNodeCombineXYZ")
    if o.name.startswith("lathe"):
        turn = n.new("ShaderNodeMath"); turn.operation = "ARCTAN2"; l.new(cut.outputs[1], turn.inputs[0]); l.new(cut.outputs[0], turn.inputs[1]); l.new(cut.outputs[2], way.inputs[0]); l.new(turn.outputs[0], way.inputs[1])
    else: l.new(cut.outputs[1], way.inputs[0]); l.new(cut.outputs[0], way.inputs[1])
    b = n.new("ShaderNodeTexBrick"); b.offset = 0; l.new(way.outputs[0], b.inputs["Vector"])
    for k, v in {"Scale": 1.0, "Mortar Size": .008, "Mortar Smooth": .3, "Brick Width": .95, "Row Height": .42}.items(): b.inputs[k].default_value = v
    b.inputs["Color1"].default_value, b.inputs["Color2"].default_value, b.inputs["Mortar"].default_value = (1, 1, 1, 1), (.90, .92, .94, 1), (.45, .46, .48, 1); col = bs.inputs["Base Color"]; mix = n.new("ShaderNodeMixRGB"); mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = .8
    if col.links: l.new(col.links[0].from_socket, mix.inputs[1])
    else: mix.inputs[1].default_value = col.default_value
    l.new(b.outputs["Color"], mix.inputs[2]); l.new(mix.outputs[0], col)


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


def grass(s: Any, n: int, rng: random.Random) -> None:
    """Tufts along the way, each a few bent blades."""
    import bpy
    cam = s.cam.location; look = s.cam.rotation_quaternion @ __import__("mathutils").Vector((0, 0, -1)); mats = [s.mat(f"grass{i}", c, rough=.8, vary=.4) for i, c in enumerate(((.10, .16, .05), (.17, .18, .07)))]; shapes = []
    for k in range(6):
        v, f = [], []
        for _ in range(13):
            a, h, w, x, y = rng.uniform(0, 6.3), rng.uniform(.5, 1), rng.uniform(.018, .034), rng.uniform(-.22, .22), rng.uniform(-.22, .22); dx, dy = math.cos(a), math.sin(a); i = len(v); v += [(x - dy * w, y + dx * w, 0), (x + dy * w, y - dx * w, 0), (x + dx * .12 * h + dy * w * .7, y + dy * .12 * h - dx * w * .7, h * .6), (x + dx * .12 * h - dy * w * .7, y + dy * .12 * h + dx * w * .7, h * .6), (x + dx * .42 * h, y + dy * .42 * h, h)]; f += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
        o = s.mesh("tuft", v, f, mats[k % 2]); o.location.z = -500; shapes.append(o.data)
    for _ in range(n):
        d, side = 2.2 + 34 * rng.random() ** 1.4, rng.uniform(-.85, .85); x, y = cam.x + look.x * d - look.y * side * d, cam.y + look.y * d + look.x * side * d
        if math.sin(x * .55 + 1.3) + math.sin(y * .48) + rng.uniform(-.8, .8) < .25: continue      # it grows in patches
        if (g := ground_at(s, x, y, max(8.0, cam.z + .5))) and g[0].z < min(cam.z - .4, .9) and not any(k in str(g[1].data.materials[:1]).lower() for k in ("water", "road", "pav", "stone", "brick")): o = s.link(bpy.data.objects.new("tuft", shapes[rng.randrange(6)])); o.location = g[0]; o.scale = (r := rng.uniform(.12, .30), r, r * rng.uniform(.8, 1.3)); o.rotation_euler.z = rng.uniform(0, 6.3)


def trees(s: Any, rng: random.Random) -> None:
    """A real forest of single conifers, wherever the slope would hold one."""
    import bpy
    wide = s.shot["scene"] == "mountains"; cam = s.cam.location; look = s.cam.rotation_quaternion @ __import__("mathutils").Vector((0, 0, -1)); green = [s.mat(f"needles{i}", c, rough=.9, vary=.5, scale=3) for i, c in enumerate(((.030, .075, .035), (.045, .095, .040), (.025, .060, .040)))]; shapes = []
    for k in range(6):
        v, f, seg = [], [], 11
        for q in range(7):
            low, top, r = .10 + q * .125, .10 + q * .125 + .24, .23 * (1 - q / 7.6); c = len(v); v.append((0, 0, min(1, top)))
            for i in range(seg * 2): a = math.pi * i / seg + q; e = r * (1 if i % 2 else .62) * rng.uniform(.82, 1.12); v.append((e * math.cos(a), e * math.sin(a), low - (.035 if i % 2 else 0)))
            f += [(c, c + 1 + i, c + 1 + (i + 1) % (seg * 2)) for i in range(seg * 2)]
        o = s.mesh("conifer", v, f, green[k % 3]); o.location.z = -500; shapes.append(o.data)
    for _ in range(5200 if wide else 260):
        d, side = (8 + 210 * rng.random() ** .8, rng.uniform(-.8, .8)) if wide else (14 + 50 * rng.random(), rng.uniform(-.9, .9)); x, y = cam.x + look.x * d - look.y * side * d, cam.y + look.y * d + look.x * side * d
        if (g := ground_at(s, x, y, 200.0)) and (g[1].name.startswith("terrain") and g[0].z < 24 + rng.uniform(-6, 6) if wide else g[0].z < 1): h = rng.uniform(2.6, 5.4) if wide else rng.uniform(4, 9); o = s.link(bpy.data.objects.new("conifer", shapes[rng.randrange(6)])); o.location = (g[0].x, g[0].y, g[0].z - .1); o.scale = (h * rng.uniform(.8, 1.15), h, h); o.rotation_euler.z = rng.uniform(0, 6.3)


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
    if k.get("matter"): from documentary_v2 import matter; matter.apply(s, k["wet"], random.Random(int(s.shot.get("seed", 7)) + 311)); bpy.context.view_layer.update()
    if k["trees"]: trees(s, rng)
    if k["grass"]: grass(s, int(k["grass"]), rng)
    if k["stones"]: stones(s, int(k["stones"]), rng)
    for o in [x for x in bpy.data.objects if x.type == "MESH" and x.data.materials and x.data.materials[0]]:
        name = o.data.materials[0].name.lower()
        if name == "cloud" and not o.name.startswith("grid"): soften(o)
        elif name == "alu" and o.name.startswith(("lathe", "wing", "stab")): panels(o)
        if s.shot["scene"] == "airplane" and not o.name.startswith("grid"): o.visible_shadow = False      # so far above the clouds there is no sharp shadow on them
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o.name.startswith("box"): edges(o)
    for o in [x for x in bpy.data.objects if x.type == "MESH" and x.name.startswith("roof") and len(x.data.polygons) <= 6]: tiles(s, o, rng)
    for m in list(bpy.data.materials):
        if m.use_nodes: surface(m, k["wet"], clock)
    if clock: s.on(lambda t, u: [setattr(w, "default_value", t * 5.0) for w in clock])
    if k["rain"]: rain(s, k["rain"], rng)
    s.scene.view_settings.exposure += .30 if k["rain"] else .75 if k["trees"] and s.p.get("sky") == "night" else 0 if s.p.get("sky") in ("day", "gold") else .10
    if k.get("cinema"): from documentary_v2 import cinema; cinema.clouds(s, 1.0 if k["rain"] else 0.0); cinema.smoke(s); cinema.blown(s, k["dust"], rng) if k.get("dust") else None
    if k.get("cinema"): from documentary_v2 import air as filled; filled.apply(s, rng, k.get("snowfall", 0))
    if k["fog"]: air(s, k["fog"] / (4 if s.shot["scene"] in WIDE else 1)); s.scene.cycles.volume_bounces = 0


def finish(im: Any) -> Any:
    """Glow around what shines. The colours stay those of every film (`pace.vivid`): the owner wants them as they are."""
    import numpy as np
    from PIL import Image, ImageFilter
    w, h = im.size; a = np.asarray(im.convert("RGB"), dtype=np.float32) / 255; lum = a @ np.array([.2126, .7152, .0722], dtype=np.float32); hot = a * np.clip((lum - .62) / .30, 0, 1)[..., None]; small = Image.fromarray((np.clip(hot, 0, 1) * 255).astype("uint8")).resize((w // 4, h // 4), Image.BOX); glow = np.zeros_like(a)
    for r, k in ((h / 260, .55), (h / 90, .42), (h / 30, .34)): glow += k * np.asarray(small.filter(ImageFilter.GaussianBlur(r)).resize((w, h), Image.BILINEAR), dtype=np.float32) / 255
    glow *= max(0.0, 1 - 4.5 * float(np.clip((lum - .62) / .30, 0, 1).mean()))      # lamps glow; a bright sky or a sea of clouds stays clear
    return Image.fromarray(((1 - (1 - a) * (1 - np.clip(glow, 0, 1))) * 255 + .5).astype("uint8"))
