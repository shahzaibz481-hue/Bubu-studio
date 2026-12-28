"""Draws the six workers of the Team page in Blender: `python scripts/team_faces.py OUT [name ...]`.

Every worker is one picture with the mouth shut and one with it open; the page swaps them while the worker speaks.
"""
import math
import sys
from pathlib import Path

import bpy

SIZE, SAMPLES = 384, 40
COLOURS = {"sheru": "F2A33A", "meenu": "F3E6D3", "rangeela": "2FB36B", "dakiya": "8FA6C4", "professor": "9A6A45", "rani": "E8682F"}
_made = {}


def linear(h): return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)


def mat(h, rough=.55):
    if (h, rough) not in _made:
        m = bpy.data.materials.new(h); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = linear(h); b.inputs["Roughness"].default_value = rough
        b.inputs["Subsurface Weight"].default_value = .12 if rough > .3 else 0; b.inputs["Subsurface Radius"].default_value = (.12, .06, .04); _made[h, rough] = m
    return _made[h, rough]


def done(o, h, rough=.55):
    o.data.materials.append(mat(h, rough)); bpy.ops.object.shade_smooth(); return o


def ball(at, size, h, turn=(0, 0, 0), rough=.55):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=at, rotation=turn); o = bpy.context.object; o.scale = size if isinstance(size, tuple) else (size,) * 3; return done(o, h, rough)


def cone(at, r, d, h, turn=(0, 0, 0), top=.03, flat=1.0):
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r, radius2=top, depth=d, location=at, rotation=turn); o = bpy.context.object; o.scale.y = flat; b = o.modifiers.new("b", "BEVEL"); b.width = .04; b.segments = 4; return done(o, h)


def ring(at, r, thick, h, turn=(math.pi / 2, 0, 0), rough=.35):
    bpy.ops.mesh.primitive_torus_add(location=at, rotation=turn, major_radius=r, minor_radius=thick, major_segments=64, minor_segments=16); return done(bpy.context.object, h, rough)


def block(at, size, h, turn=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=turn); o = bpy.context.object; o.scale = size; b = o.modifiers.new("b", "BEVEL"); b.width = .05; b.segments = 4; return done(o, h)


def eyes(x=.36, z=.16, r=.17, y=-.90, iris="1B1410"):
    for s in (-1, 1):
        ball((s * x, y, z), (r, r * .55, r * 1.08), "FFFFFF", rough=.15); ball((s * x * .95, y - r * .42, z), (r * .62, r * .25, r * .68), iris, rough=.1); ball((s * x * .95 + r * .22, y - r * .66, z + r * .3), r * .17, "FFFFFF", rough=.1)


def mouth(open_, y=-1.02, z=-.33, w=.17):
    if open_: ball((0, y, z - .04), (w, .07, w * .95), "4A1218", rough=.4); ball((0, y - .045, z - .12), (w * .66, .05, w * .42), "E8636B", rough=.3)
    else:
        for k in range(-6, 7): t = k / 6; ball((t * w, y - .02 + .05 * t * t, z - .03 + .05 * t * t), .026, "4A1218", rough=.4)


def body(h, scarf=""):
    ball((0, .05, -1.55), (.92, .72, .85), h)
    if scarf: ring((0, 0, -.86), .60, .15, scarf, (0, 0, 0), .7); block((.42, -.62, -1.14), (.24, .12, .55), scarf, (.15, 0, -.15))


def sheru(o):      # lion, video editor: headphones
    for k in range(18): a = k / 18 * math.tau; ball((1.02 * math.cos(a), .22, 1.02 * math.sin(a) + .02), (.34, .3, .34), "B5561C" if k % 2 else "C9682A")
    c = COLOURS["sheru"]; body(c, "D7263D"); ball((0, 0, 0), (1, .92, .95), c)
    for s in (-1, 1): ball((s * .72, .05, .78), (.24, .16, .24), c); ball((s * .72, -.08, .78), (.14, .08, .14), "F7D7A8"); ball((s * .15, -.93, -.22), (.23, .16, .18), "FCE6C4")
    ball((0, -1.05, -.08), (.13, .09, .09), "5A2A18", rough=.25); eyes(); mouth(o, z=-.42, y=-.98)
    for s in (-1, 1): ball((s * 1.06, -.05, .05), (.17, .3, .34), "23262F", rough=.3); ring((s * 1.2, -.05, .05), .17, .04, "FFD23F", (0, math.pi / 2, 0))
    ring((0, -.02, .1), 1.13, .065, "23262F", (math.pi / 2, 0, 0), .3)


def meenu(o):      # cat, script writer: glasses and a pencil
    c = COLOURS["meenu"]; body("7A4FBF"); ball((0, 0, 0), (1, .9, .88), c)
    for s in (-1, 1):
        cone((s * .62, .05, .86), .34, .62, "D98B4A" if s > 0 else c, (0, s * .38, 0), flat=.55); cone((s * .61, -.12, .82), .2, .4, "F2A9A9", (0, s * .38, 0), flat=.35); ball((s * .13, -.9, -.24), (.18, .12, .14), "FFFFFF"); ring((s * .37, -1.03, .12), .25, .035, "C2185B")
        for k in (-1, 0, 1): b = ball((s * .66, -.84, -.24 + k * .1), (.28, .012, .012), "FFFFFF", (0, -s * k * .18, s * .5))
    ball((.5, -.55, .55), (.4, .32, .3), "D98B4A"); block((0, -1.05, .14), (.16, .04, .04), "C2185B"); ball((0, -1.0, -.14), (.08, .06, .055), "E87C86", rough=.3); eyes(.37, .12, .17, -.86, "2E7D4F"); mouth(o, y=-.95, z=-.37, w=.13)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.065, depth=.85, location=(1.0, -.35, .42), rotation=(.4, .45, 0)); done(bpy.context.object, "FFC83D"); cone((1.21, -.52, .84), .065, .16, "3A2A1E", (.4, .45, 0), .005)


def rangeela(o):      # parrot, thumbnails: a beret in many colours
    c = COLOURS["rangeela"]; body(c); ball((0, 0, 0), (.95, .9, .95), c); ball((0, -.28, -.05), (.74, .68, .66), "F9E04C")
    for s in (-1, 1): ball((s * .82, .05, -1.35), (.22, .5, .62), "2A6FD6", (0, s * .25, 0)); ball((s * .62, -.7, -.22), (.15, .1, .11), "FF7A59")
    cone((0, -1.06, -.1), .24, .5, "E23B3B", (math.pi * .60, 0, 0), .04)
    if o: cone((0, -.9, -.42), .17, .36, "B92A2A", (math.pi * .72, 0, 0), .03); ball((0, -.93, -.29), (.11, .1, .07), "4A1218")
    else: cone((0, -.92, -.3), .15, .28, "B92A2A", (math.pi * .60, 0, 0), .03)
    eyes(.37, .2, .18, -.80, "1B1410"); ball((.12, .02, .84), (.72, .66, .2), "7B2FBE", (0, .2, 0)); ball((.16, .02, 1.05), .08, "FFD23F")
    for x, h in ((-.36, "FFD23F"), (.0, "2BC4D8"), (.42, "FF5DA2")): ball((x + .06, -.52, .93 - abs(x) * .1 - (.12 if x > .2 else 0)), (.1, .06, .07), h)


def dakiya(o):      # pigeon, posting: a postman's cap and a letter
    c = COLOURS["dakiya"]; body(c, "2F8F83"); ball((0, 0, 0), (.92, .88, .92), c)
    for s in (-1, 1): ball((s * .86, .0, -1.4), (.22, .5, .6), "6F86A6", (0, s * .25, 0)); ball((s * .14, -.94, -.02), (.12, .1, .08), "FFFFFF")
    cone((0, -1.08, -.17), .15, .44, "F2A65A", (math.pi * .54, 0, 0), .03)
    cone((0, -1.0, -.33 if o else -.24), .12, .34, "D98B3F", (math.pi * (.66 if o else .55), 0, 0), .03)
    if o: ball((0, -.9, -.26), (.1, .08, .07), "4A1218")
    eyes(.37, .17, .17, -.77, "7A3B12"); ball((0, .05, .66), (.80, .76, .34), "1F3A6E"); ball((0, .05, .94), (.86, .8, .15), "284A8A"); ball((0, -.72, .60), (.5, .32, .05), "14264A", (.28, 0, 0), .25); ball((0, -.77, .84), (.13, .06, .12), "FFD23F", rough=.25)
    block((.78, -.8, -1.0), (.62, .06, .42), "FFF6E3", (.1, 0, .25)); ball((.80, -.86, -1.0), (.09, .04, .09), "D7263D")


def professor(o):      # owl, numbers: round glasses and a graduate's cap
    c = COLOURS["professor"]; body("6E4528"); ball((0, -.42, -1.5), (.6, .42, .62), "D9B48A"); ball((0, 0, 0), (1.02, .9, .92), c)
    for s in (-1, 1): ball((s * .38, -.66, .08), (.42, .26, .44), "F0DABA"); ring((s * .38, -1.0, .1), .31, .045, "E0B030", rough=.2); cone((s * .74, .02, .78), .2, .5, "6E4528", (0, s * .5, 0), flat=.6); ball((s * .88, 0, -1.4), (.22, .48, .6), "57361F", (0, s * .25, 0))
    block((0, -1.05, .13), (.16, .04, .045), "E0B030"); eyes(.38, .1, .21, -.86, "3A2313"); cone((0, -1.02, -.2), .11, .3, "F2A33A", (math.pi * .72, 0, 0), .02)
    if o: ball((0, -.93, -.44), (.13, .07, .11), "4A1218"); ball((0, -.98, -.48), (.08, .04, .05), "E8636B")
    ball((0, .05, .78), (.62, .58, .24), "1D1F2A"); block((0, .02, 1.04), (1.5, 1.3, .07), "262936", (.12, 0, .5)); ball((0, .0, 1.1), .06, "FFD23F"); bpy.ops.mesh.primitive_cylinder_add(radius=.025, depth=.55, location=(.80, -.42, .74)); done(bpy.context.object, "FFD23F"); cone((.80, -.42, .44), .08, .2, "FFD23F", (0, 0, 0), .03)


def rani(o):      # fox, brand deals: a crown and pearls
    c = COLOURS["rani"]; body("B5236B"); ball((0, 0, 0), (1, .9, .86), c)
    for s in (-1, 1): cone((s * .64, .06, .84), .33, .74, c, (0, s * .32, 0), flat=.55); cone((s * .63, -.1, .8), .19, .48, "3A1D14", (0, s * .32, 0), flat=.35); ball((s * .4, -.58, -.34), (.36, .32, .25), "FFF1E0", (0, s * .5, 0))
    ball((0, -.88, -.22), (.24, .3, .17), "FFF1E0"); ball((0, -1.17, -.14), (.09, .07, .07), "2A1410", rough=.2); eyes(.37, .14, .165, -.84, "4A2A10"); mouth(o, y=-1.08, z=-.33, w=.12)
    ring((0, 0, .84), .34, .055, "FFD23F", (0, 0, 0), .2)
    for k in range(7): a = k / 7 * math.tau - math.pi / 2; cone((.34 * math.cos(a), .34 * math.sin(a), 1.0), .09, .3, "FFD23F", top=.02); ball((.34 * math.cos(a), .34 * math.sin(a), 1.17), .045, "E0245E", rough=.15)
    for k in range(-6, 7): a = k / 6 * 1.15 - math.pi / 2; ball((.66 * math.cos(a), .6 * math.sin(a) - .06, -.98 - .12 * math.cos(k / 6 * 1.2)), .065, "FFFDF6", rough=.12)


def light(at, size, watts, tint):
    bpy.ops.object.light_add(type="AREA", location=at); o = bpy.context.object; o.data.size = size; o.data.energy = watts; o.data.color = tint; o.rotation_euler = (-o.location).to_track_quat("-Z", "Y").to_euler()


def draw(name, open_, out):
    bpy.ops.wm.read_factory_settings(use_empty=True); _made.clear(); s = bpy.context.scene; globals()[name](open_)
    light((-3.2, -4.5, 4.2), 3, 420, (1, .95, .88)); light((4, -3.5, 1.2), 4, 160, (.85, .92, 1)); light((1.5, 4, 3.5), 2.5, 420, (1, .85, .7))
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .8, .9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .45
    bpy.ops.object.camera_add(location=(0, -9.2, .02)); c = bpy.context.object; c.data.lens = 104; c.rotation_euler = (math.radians(90), 0, 0); s.camera = c
    s.render.engine = "CYCLES"; s.cycles.samples = SAMPLES; s.cycles.use_denoising = True; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = SIZE; s.view_settings.view_transform = "Standard"; s.render.image_settings.file_format = "WEBP"; s.render.image_settings.color_mode = "RGBA"; s.render.image_settings.quality = 88
    s.render.filepath = str(Path(out) / f"{name}{'-talk' if open_ else ''}.webp"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    out = sys.argv[1]; Path(out).mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or COLOURS:
        for o in (False, True): draw(n, o, out)
