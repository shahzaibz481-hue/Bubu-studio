"""3D renderer for Bubu Toons (Blender Cycles through the free `bpy` Python module, no paid service).

render(story, out_path, fmt, scene_range, size, crf) has the same signature as engine.render, so the whole
pipeline (stories, voices, music, review) stays the same; only the picture becomes 3D:
  - the family (Bunty, Pari, Ammi, Abbu, Dadi) as soft 3D toy-like people with glossy eyes, hair, clothes,
    jointed arms and legs (walk, wave, jump, clap, dance...) and lip-sync from their voice;
  - real-shaped 3D animals on four legs (Mano the cat, the lion, cow, dog, elephant...);
  - 3D sets for every place (living room, kitchen, bedroom, street, park, garden, jungle, beach, school...);
  - a camera that follows the 2D story camera (zooms, punch-ins, shakes);
  - text, sparkles, confetti, transitions and the logo are the 2D engine's own overlay, drawn on top.
The 3D picture is rendered at half size (Cycles, few samples + denoiser) and scaled up; the overlay is drawn
at full size so words stay sharp."""
import math
import os
import random
import subprocess
import tempfile
import time

import cairo
import numpy as np

import audio
import bpy
import draw
import engine
from engine import ACTION_MOOD, active_item, animate, keyframes

FPS3D = int(os.environ.get("BUBU_3D_FPS", "30"))  # studio-v2: 30 fps, smoother motion (was 24)
SAMPLES = int(os.environ.get("BUBU_3D_SAMPLES", "5"))
HALF = 3.7  # story x 0..1 -> world X -3.7..3.7 (at the characters' depth); the camera sees about -4.2..4.2
KID_H, ADULT_H = 2.15, 2.9


def hexc(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    # sRGB -> linear (Blender colours are linear)
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), a)


# ------------------------------------------------------------------ scene helpers
_MATS = {}


def no_light(m):
    """Dec 14: a material whose small glow is only there so its shade is never black (leaves, roof tiles, clouds,
    pictures, the name board) is not sampled as a light. Cycles otherwise puts every one of its triangles in the
    light list (every leaf clump of every tree), which costs render time and adds nothing visible."""
    try:
        m.cycles.emission_sampling = "NONE"
    except (AttributeError, TypeError):
        pass
    return m


def mat(color, rough=0.5, emit=0.0, metal=0.0, coat=0.0, alpha=1.0, sss=0.0, sheen=0.0):
    key = (color, rough, emit, metal, coat, alpha, sss, sheen)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"m{len(_MATS)}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = hexc(color) if isinstance(color, str) else color
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
        if emit < 0.5:
            no_light(m)
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    if sss:  # studio-v2: soft skin, light glows a little through it (the Pixar look)
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.9, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.05
    if sheen:  # cloth: a soft velvet edge
        b.inputs["Sheen Weight"].default_value = sheen
    m.diffuse_color = c
    _MATS[key] = m
    return m


def tex_mat(c1, c2, scale=6.0, rough=0.9, detail=3.0, emit=0.0, kind="noise"):
    """Dec 9: a surface with soft colour variation (grass, path, sky gradient) instead of one flat colour."""
    key = ("tex", c1, c2, scale, rough, detail, emit, kind)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"t{len(_MATS)}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexc(c1)
    ramp.color_ramp.elements[1].color = hexc(c2)
    if kind == "gradient":  # by world height (a sky panel: horizon -> high sky)
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 14.0
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    else:
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = detail
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[1].position = 0.65
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    if emit:
        nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
        if emit < 0.5:
            no_light(m)
    m.diffuse_color = hexc(c1)
    _MATS[key] = m
    return m


def parts_mesh(name, parts, mats, seg=(12, 8)):
    """One mesh made of several smooth ellipsoids/boxes (a flower, a picket): built once, then shared by many objects
    (instances render as fast as one). parts: (kind 'ball'|'box', (x,y,z), (sx,sy,sz), material index, rot_z)."""
    import bmesh
    from mathutils import Matrix
    bm = bmesh.new()
    from mathutils import Euler
    for kind, loc, sc, mi, rz in parts:
        R = Euler(rz if isinstance(rz, (tuple, list)) else (0.0, 0.0, rz)).to_matrix().to_4x4()
        M = Matrix.Translation(loc) @ R @ Matrix.Diagonal((sc[0], sc[1], sc[2], 1.0))
        before = set(bm.faces)
        if kind == "ball":
            bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=1.0, matrix=M)
        else:
            bmesh.ops.create_cube(bm, size=2.0, matrix=M)
        for f in set(bm.faces) - before:
            f.material_index = mi
            f.smooth = kind == "ball"
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m_ in mats:
        me.materials.append(m_)
    return me


def inst(name, me, loc, rz=0.0, s=1.0, rx=0.0):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (rx, 0, rz)
    o.scale = (s, s, s)
    return o


def _new(obj, name, parent=None, material=None):
    obj.name = name
    if parent is not None:
        obj.parent = parent
    if material is not None:
        obj.data.materials.append(material)
    return obj


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent is not None:
        o.parent = parent
    return o


def _made(name, fill, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    """Dec 15: a new object from a bmesh recipe. The same shapes as Blender's "add ..." operators, which redraw the whole
    scene on every call (0.1 s each: a place took 5-10 s to build, on every machine, for every video)."""
    import bmesh
    bm = bmesh.new()
    fill(bmesh.ops, bm)
    for f in bm.faces:
        f.smooth = smooth
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    bpy.context.view_layer.objects.active = o  # (some callers go on with bpy.context.object)
    return o


def ball(name, r, loc=(0, 0, 0), scale=(1, 1, 1), parent=None, material=None, seg=24):
    o = _made(name, lambda op, bm: op.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r), loc)
    o.scale = scale
    return _new(o, name, parent, material)


def box(name, size, loc=(0, 0, 0), parent=None, material=None, bevel=0.04, rot=(0, 0, 0)):
    def fill(op, bm):
        op.create_cube(bm, size=1.0)
        if bevel:  # the size goes into the mesh, so the rounded edges are even on all sides
            for v in bm.verts:
                v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    o = _made(name, fill, loc, rot, smooth=bool(bevel))
    if bevel:
        md = o.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 3
    else:
        o.scale = size
    return _new(o, name, parent, material)


def cyl(name, r, depth, loc=(0, 0, 0), parent=None, material=None, rot=(0, 0, 0), r2=None, verts=32):
    o = _made(name, lambda op, bm: op.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=depth), loc, rot)
    return _new(o, name, parent, material)


def cone(name, r, depth, loc=(0, 0, 0), parent=None, material=None, rot=(0, 0, 0)):
    return cyl(name, r, depth, loc, parent, material, rot, r2=0.0, verts=16)


def torus(name, R, r, loc=(0, 0, 0), parent=None, material=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=24, minor_segments=8)
    o = bpy.context.object
    bpy.ops.object.shade_smooth()
    return _new(o, name, parent, material)


def limb(name, length, r, parent, material, r_end=None):
    """A rounded limb hanging down (-Z) from its parent pivot: a tube with round ends (like a real arm or leg)."""
    o = cyl(name, r, length, (0, 0, -length / 2), parent, material, verts=16)
    ball(name + "_j1", r, (0, 0, 0), (1, 1, 1), parent, material, seg=14)
    ball(name + "_j2", r, (0, 0, -length), (1, 1, 1), parent, material, seg=14)
    return o


def set_hidden(objs, hidden):
    for o in objs:
        o.hide_render = hidden


def smile_arc(name, R_, r, loc, parent, material):
    """A smiling mouth: the lower half of a thin ring, facing the camera."""
    import bmesh
    bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0),
                                     major_segments=32, minor_segments=8)
    o = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > -R_ * 0.25], context="VERTS")
    bm.to_mesh(o.data); bm.free()
    bpy.ops.object.shade_smooth()
    o.location = (loc[0], loc[1], loc[2] + R_ * 0.55)
    return _new(o, name, parent, material)


# ------------------------------------------------------------------ people
class Person:
    """A jointed 3D person built from soft shapes. look: the story's cast look (draw_kid keys)."""

    def __init__(self, key, look):
        self.key, self.look = key, look
        grown = bool(look.get("grown"))
        H = (ADULT_H * float(look.get("height", 1.0))) if grown else KID_H
        self.H = H
        skin = mat(look.get("skin", "#F2C9A0"), 0.5, sss=0.18)
        shirt = mat(look.get("shirt", "#FF6F91"), 0.75, sheen=0.5)
        pants = mat(look.get("pants", "#4A6FE3"), 0.8, sheen=0.4)
        shoes = mat(look.get("shoes", "#6B4A2E" if look.get("grown") else "#FFFFFF"), 0.4)
        hair = mat(look.get("hair_color", "#3B2A20"), 0.45, coat=0.3)
        dark = mat("#1A0F0A", 0.3)
        self.root = empty(f"{key}_root")
        self.body = empty(f"{key}_body", (0, 0, 0), self.root)
        self.objs = []
        r = self.body
        if grown:
            hip, sh, head_r = H * 0.47, H * 0.78, H * 0.105
        else:
            hip, sh, head_r = H * 0.42, H * 0.66, H * 0.165  # kids: a bigger, cute head (about 3 heads tall)
        self.hip, self.sh, self.head_r = hip, sh, head_r
        legw = H * (0.048 if grown else 0.07)  # studio-v2: softer, chubbier legs
        dress = look.get("dress")
        # legs
        self.legs = []
        for side in (-1, 1):
            hp = empty(f"{key}_hip{side}", (side * H * 0.055, 0, hip), r)
            thigh_l = hip * 0.5
            leg_mat = (shirt if dress else pants) if not grown else pants
            limb(f"{key}_thigh{side}", thigh_l, legw * (1.25 if grown else 1.0), hp, leg_mat if not dress else skin)
            kn = empty(f"{key}_knee{side}", (0, 0, -thigh_l), hp)
            limb(f"{key}_shin{side}", hip * 0.46, legw * (1.15 if grown else 0.9), kn, leg_mat if not dress else skin)
            ball(f"{key}_shoe{side}", 1, (0, -legw * 0.6, -hip * 0.47), (legw * 1.15, legw * 2.0, legw * 0.8), kn, shoes, seg=16)
            self.legs.append((hp, kn))
        # body
        if grown:
            cyl(f"{key}_kameez", H * 0.155, sh - H * 0.27, (0, 0, (sh + H * 0.27) / 2), r, shirt, r2=H * 0.12)
            ball(f"{key}_chest", 1, (0, 0, sh - H * 0.05), (H * 0.13, H * 0.09, H * 0.08), r, shirt)
            if look.get("dupatta"):
                torus(f"{key}_dupatta", H * 0.12, H * 0.03, (0, 0, sh - H * 0.03), r, mat(look["dupatta"], 0.8), rot=(0.25, 0, 0))
        elif dress:
            cyl(f"{key}_dress", H * 0.17, sh - H * 0.26, (0, 0, (sh + H * 0.26) / 2), r, shirt, r2=H * 0.1)
            ball(f"{key}_chest", 1, (0, 0, sh - H * 0.04), (H * 0.11, H * 0.08, H * 0.07), r, shirt)
        else:
            ball(f"{key}_torso", 1, (0, 0, (hip + sh) / 2 + H * 0.01), (H * 0.12, H * 0.09, (sh - hip) / 2 + H * 0.04), r, shirt)
            ball(f"{key}_waist", 1, (0, 0, hip + H * 0.02), (H * 0.115, H * 0.085, H * 0.05), r, pants)
            if look.get("pattern") == "star":
                ball(f"{key}_badge", 1, (0, -H * 0.09, (hip + sh) / 2 + H * 0.03), (H * 0.035, H * 0.01, H * 0.035), r, mat("#FFFFFF", 0.4))
        # arms
        self.arms = []
        arm_l = H * (0.36 if grown else 0.3)
        for side in (-1, 1):
            spv = empty(f"{key}_shoulder{side}", (side * H * (0.13 if grown else 0.12), 0, sh - H * 0.02), r)
            aw = H * (0.04 if grown else 0.048)  # studio-v2: no more stick arms
            limb(f"{key}_upper{side}", arm_l * 0.5, aw, spv, shirt)
            el = empty(f"{key}_elbow{side}", (0, 0, -arm_l * 0.5), spv)
            limb(f"{key}_fore{side}", arm_l * 0.45, aw * 0.85, el, skin)
            ball(f"{key}_hand{side}", aw * 1.25, (0, 0, -arm_l * 0.48), (0.85, 0.7, 1.1), el, skin, seg=16)
            self.arms.append((spv, el))
        # head
        self.neck = empty(f"{key}_neck", (0, 0, sh), r)
        ball(f"{key}_neckb", 1, (0, 0, H * 0.02), (H * 0.03, H * 0.03, H * 0.04), self.neck, skin, seg=12)
        hd = empty(f"{key}_head", (0, 0, head_r * 0.95 + H * 0.02), self.neck)
        self.head = hd
        R = head_r
        ball(f"{key}_skull", R, (0, 0, 0), (1, 0.95, 1.02), hd, skin, seg=32)
        for side in (-1, 1):
            ball(f"{key}_ear{side}", R * 0.22, (side * R * 0.96, 0.02, -R * 0.05), (0.5, 0.8, 1.0), hd, skin, seg=12)
        # eyes (glossy, a little big: what kids love)
        self.eyes = []
        er = R * (0.3 if not grown else 0.21)
        iris = mat("#6B3E1E", 0.15, coat=1.0)
        white = mat("#FFFFFF", 0.2, coat=0.5)
        for side in (-1, 1):
            ep = empty(f"{key}_eye{side}", (side * R * 0.36, -R * 0.82, R * 0.08), hd)
            ball(f"{key}_white{side}", er, (0, 0, 0), (1, 0.6, 1.1), ep, white, seg=20)
            ball(f"{key}_iris{side}", er * 0.62, (0, -er * 0.38, -er * 0.05), (1, 0.45, 1.05), ep, iris, seg=16)
            ball(f"{key}_pupil{side}", er * 0.33, (0, -er * 0.55, -er * 0.05), (1, 0.4, 1.05), ep, dark, seg=12)
            ball(f"{key}_shine{side}", er * 0.13, (-er * 0.22, -er * 0.66, er * 0.25), (1, 0.5, 1), ep, mat("#FFFFFF", 0.1, emit=3.0), seg=8)
            brow = ball(f"{key}_brow{side}", 1, (side * R * 0.36, -R * 0.86, R * 0.36), (er * 1.0, er * 0.2, er * 0.18), hd, hair, seg=12)
            brow.rotation_euler = (0, side * 0.12, 0)
            self.eyes.append(ep)
        ball(f"{key}_nose", R * 0.1, (0, -R * 0.98, -R * 0.12), (1, 0.8, 0.9), hd, skin, seg=12)
        for side in (-1, 1):
            ball(f"{key}_cheek{side}", R * 0.16, (side * R * 0.55, -R * 0.75, -R * 0.25), (1, 0.4, 0.7), hd, mat("#FF8FA8", 0.6), seg=12)
        self.mouth = ball(f"{key}_mouth", 1, (0, -R * 0.9, -R * 0.4), (R * 0.2, R * 0.08, R * 0.05), hd, mat("#8A1F2B", 0.4), seg=16)
        self.smile = smile_arc(f"{key}_smile", R * 0.2, R * 0.035, (0, -R * 0.93, -R * 0.3), hd, mat("#8A1F2B", 0.4))
        if look.get("moustache"):
            ball(f"{key}_moustache", 1, (0, -R * 0.94, -R * 0.26), (R * 0.28, R * 0.08, R * 0.07), hd, hair, seg=12)
        if look.get("glasses"):
            gm = mat(look.get("glasses_color", "#333344"), 0.3, metal=0.6)
            for side in (-1, 1):
                torus(f"{key}_glass{side}", er * 1.25, er * 0.14, (side * R * 0.36, -R * 0.98, R * 0.08), hd, gm, rot=(math.pi / 2, 0, 0))
        # hair
        h = look.get("hair", "short")
        cap_r = R * 1.07
        if h == "hijab" or look.get("head_cover"):
            ball(f"{key}_cover", R * 1.14, (0, R * 0.42, R * 0.12), (1.04, 1, 1.06), hd, mat(look.get("dupatta", look.get("hijab", "#FFFFFF")), 0.85))
        else:
            ball(f"{key}_hair", R * 1.05, (0, R * 0.2, R * 0.22), (1.0, 1.0, 0.92), hd, hair)  # a cap of hair: forehead and face stay open
            if h == "spiky":
                for k in range(7):
                    a = -0.9 + k * 0.3
                    cone(f"{key}_spike{k}", R * 0.16, R * 0.45, (math.sin(a) * R * 0.75, R * 0.0, R * 0.9 + math.cos(a) * R * 0.1), hd, hair,
                         rot=(0.15, a * 0.8, 0))
            elif h == "ponytail":
                ball(f"{key}_tail", R * 0.32, (0, R * 1.05, R * 0.1), (0.9, 1.0, 1.6), hd, hair)
                ball(f"{key}_tie", R * 0.12, (0, R * 0.92, R * 0.45), (1, 1, 1), hd, mat(look.get("acc_color", "#FFD43B"), 0.4))
            elif h == "pigtails":
                for side in (-1, 1):
                    ball(f"{key}_pig{side}", R * 0.28, (side * R * 1.05, R * 0.25, -R * 0.1), (0.9, 0.9, 1.5), hd, hair)
            elif h == "long":
                ball(f"{key}_long", R * 1.02, (0, R * 0.35, -R * 0.55), (1.05, 0.7, 1.35), hd, hair)
            elif h == "bun":
                ball(f"{key}_bun", R * 0.36, (0, R * 0.55, R * 0.85), (1, 1, 1), hd, hair)
            elif h == "curly":
                for k in range(9):
                    a = k / 9 * math.tau
                    ball(f"{key}_curl{k}", R * 0.24, (math.cos(a) * R * 0.75, R * 0.15 + math.sin(a) * R * 0.3, R * 0.75), (1, 1, 1), hd, hair, seg=12)
        if look.get("hair") == "bun" and look.get("head_cover"):
            ball(f"{key}_bun2", R * 0.3, (0, R * 0.9, R * 0.75), (1, 1, 1), hd, mat(look.get("dupatta", "#FFFFFF"), 0.85))
        acc = look.get("acc")
        if acc in ("bow", "clip"):
            ball(f"{key}_clip", R * 0.12, (-R * 0.55, -R * 0.4, R * 0.75), (1.4, 0.6, 1), hd, mat(look.get("acc_color", "#FFD43B"), 0.3))
        elif acc == "cap":
            ball(f"{key}_capb", R * 1.1, (0, R * 0.05, R * 0.2), (1, 1, 0.75), hd, mat(look.get("acc_color", "#FFD43B"), 0.6))
            ball(f"{key}_peak", R * 0.6, (0, -R * 0.85, R * 0.45), (1, 0.8, 0.15), hd, mat(look.get("acc_color", "#FFD43B"), 0.6))
        if look.get("stick"):
            cyl(f"{key}_stick", H * 0.012, H * 0.5, (H * 0.2, -H * 0.05, H * 0.25), r, mat("#8A5A2B", 0.6))
        self.objs = [o for o in bpy.data.objects if o.name.startswith(key + "_")]

    _talk = False

    def pose(self, X, Y, st, T, facing, walking, mouth):
        """st: the 2D engine's pose dict (lift, tilt, step, arm_l, arm_r, squash, mood, blink)."""
        H = self.H
        k = H / KID_H
        lift = st.get("lift", 0.0) / max(1e-6, st.get("_s", 1.0)) * H * 0.2  # Dec 8: owner said they bounce too much; small hops only
        self.root.location = (X, Y, lift)
        # turn toward where they look/walk, but keep the face mostly to the camera
        turn = (1.1 if walking else 0.42) * facing
        if st.get("_spin"):
            turn = st["_spin"]
        self.root.rotation_euler = (0, 0, turn)
        sx, sy = st.get("squash", (1.0, 1.0))
        step = st.get("step", 0.0)
        moving = walking or abs(step) > 1e-6
        ph0 = (sum(map(ord, self.key)) % 17) * 0.37
        breathe = 0.0 if moving else 0.012 * math.sin(T * 2.3 + ph0)  # studio-v2: they breathe when standing
        self.body.scale = (1 + (sx - 1) * 0.3, 1 + (sx - 1) * 0.3, 1 + (sy - 1) * 0.3 + breathe)
        if moving:  # studio-v2: a real walk: the body rises on each step, leans forward and sways with the hips
            self.body.location = (0, 0, abs(math.cos(step)) * H * 0.022)
            self.body.rotation_euler = (-0.07, st.get("tilt", 0.0) * 0.3 + math.sin(step) * 0.045, 0)
        else:  # standing: a slow, small shift of weight from foot to foot
            self.body.location = (0, 0, 0)
            self.body.rotation_euler = (0, st.get("tilt", 0.0) * 0.3 + 0.018 * math.sin(T * 0.8 + ph0), 0)
        for i, (hp, kn) in enumerate(self.legs):
            ph = step + (0 if i == 0 else math.pi)
            if walking or abs(step) > 1e-6:
                hp.rotation_euler = (math.sin(ph) * 0.55, 0, 0)
                kn.rotation_euler = (-max(0.0, math.cos(ph)) * 0.8, 0, 0)
            else:
                hp.rotation_euler = (0, 0, 0); kn.rotation_euler = (0, 0, 0)
        for i, (spv, el) in enumerate(self.arms):
            side = -1 if i == 0 else 1
            ang = st.get("arm_l" if side < 0 else "arm_r", 0.35)
            raise_ = max(0.0, ang - 0.35)  # 0 relaxed .. ~1.5 up
            swing = math.sin(step + (math.pi if side < 0 else 0)) * 0.5 if moving else 0.04 * math.sin(T * 1.1 + ph0 + side)
            spv.rotation_euler = (swing, -side * (0.14 + raise_ * 1.6), 0)
            el.rotation_euler = (-0.25 - (0.6 if raise_ > 0.3 else 0.0), 0, 0)
        mood = st.get("mood", "happy")
        self.head.rotation_euler = (0.05 * math.sin(T * 1.7) - (0.12 if mood == "sad" else 0), 0, st.get("tilt", 0.0) * 0.6 + 0.08 * math.sin(T * 0.9))
        blink = st.get("blink", 0.0)
        for ep in self.eyes:
            closed = mood == "sleep" or blink > 0.5
            big = 1.15 if mood == "surprised" else 1.0
            ep.scale = (big, 1, 0.12 if closed else (0.7 if mood == "laugh" else big))
        R = self.head_r
        op = mouth
        if mood == "surprised":
            op = max(op, 0.7)
        if mood == "laugh":
            op = max(op, 0.45)
        w = {"surprised": 0.13, "laugh": 0.3}.get(mood, 0.2)
        talking = op > 0.08 or mood in ("surprised", "laugh")
        self._talk = talking
        self.mouth.hide_render = not talking
        self.smile.hide_render = talking
        self.smile.scale = (1, 1, -1 if mood == "sad" else 1)
        self.mouth.scale = (R * w * (1 - op * 0.2), R * 0.08, R * (0.035 + 0.17 * op))


def fur_mat(c1, c2=None, stripes=None, scale=55.0, pale=None):
    """Owner (11 Dec 2026): pets more realistic. Soft fur: colour varying in fine patches, a velvet sheen at the edges
    (light catching the hair), tiny bumps so it does not look like plastic; optional tabby stripes."""
    key = ("fur", c1, c2, stripes, scale, pale)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(f"f{len(_MATS)}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.78
    b.inputs["Sheen Weight"].default_value = 0.85
    b.inputs["Sheen Roughness"].default_value = 0.35
    b.inputs["Subsurface Weight"].default_value = 0.08
    b.inputs["Subsurface Radius"].default_value = (0.8, 0.4, 0.25)
    b.inputs["Subsurface Scale"].default_value = 0.03
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 7.0
    nz.inputs["Detail"].default_value = 4.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexc(c2 or c1)
    ramp.color_ramp.elements[1].color = hexc(c1)
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.3, 0.7
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    col = ramp.outputs["Color"]
    if stripes:  # tabby: soft darker bands across the back
        wv = nt.nodes.new("ShaderNodeTexWave")
        wv.inputs["Scale"].default_value = 2.2
        wv.inputs["Distortion"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
        sr = nt.nodes.new("ShaderNodeValToRGB")
        sr.color_ramp.elements[0].position, sr.color_ramp.elements[1].position = 0.55, 0.8
        nt.links.new(wv.outputs["Fac"], sr.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(sr.outputs["Color"], mix.inputs["Factor"])
        nt.links.new(col, _sock(mix.inputs, "A_Color"))
        _sock(mix.inputs, "B_Color").default_value = hexc(stripes)
        col = _sock(mix.outputs, "Result_Color")
    if pale:  # the light belly, chest and muzzle: painted softly into the same skin (fused)
        at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "pale"
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(at.outputs[0], mix.inputs["Factor"])
        nt.links.new(col, _sock(mix.inputs, "A_Color"))
        _sock(mix.inputs, "B_Color").default_value = hexc(pale)
        col = _sock(mix.outputs, "Result_Color")
    nt.links.new(col, b.inputs["Base Color"])
    hair = nt.nodes.new("ShaderNodeTexNoise")  # fine hair bumps
    hair.inputs["Scale"].default_value = scale
    hair.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], hair.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(hair.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    m.diffuse_color = hexc(c1)
    _MATS[key] = m
    return m


def _sock(socks, ident):
    """A Mix node socket by identifier (its float, vector and colour sockets share the names A, B, Result)."""
    return next(x for x in socks if x.identifier == ident)


def _shade(h, k):
    """A darker (k < 1) or lighter (k > 1) version of a hex colour."""
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    c = [max(0, min(255, int(v * k if k < 1 else v + (255 - v) * (k - 1)))) for v in c]
    return "#%02X%02X%02X" % tuple(c)


def tube(name, pts, radii, parent, material, res=3):
    """A smooth tapered tube along points (a tail, a trunk): a bezier curve with a round bevel."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = r
    o = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    cu.materials.append(material)
    return o


def fused(name, blobs, voxel, parent, material, loc=(0, 0, 0), smooth=14, pale=None):
    """16 Dec 2026: several round shapes melted into ONE smooth skin (the animals looked like strings of sausages).
    blobs: (centre, radii) or (centre, radii, ry); pale(x, y, z, nz) -> 0..1: how much of the second (belly) colour a point gets."""
    import bmesh
    from mathutils import Matrix, Vector
    bm = bmesh.new()
    for b in blobs:
        g = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        M = Matrix.Translation(Vector(b[0])) @ (Matrix.Rotation(b[2], 4, "Y") if len(b) > 2 else Matrix()) @ Matrix.Diagonal((*b[1], 1.0))
        bmesh.ops.transform(bm, matrix=M, verts=g["verts"])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m.use_smooth_shade = True
    m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.6; m.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = new
    bpy.data.meshes.remove(me)
    new.polygons.foreach_set("use_smooth", [True] * len(new.polygons))
    at = new.color_attributes.new("pale", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(new.vertices):
        k = pale(*v.co, v.normal.z) if pale else 0.0
        at.data[i].color = (k, k, k, 1.0)
    new.materials.clear(); new.materials.append(material)
    o.parent = parent
    o.location = loc
    return o


# ------------------------------------------------------------------ animals
ANIMAL_LOOK = {  # fur, belly, body length / height, leg thickness, head size, snout length, ears, tail (+ extras)
    "cat": dict(fur="#E39A4A", belly="#F7DDB6", L=0.55, Hh=0.42, legs=0.07, head=0.2, snout=0.06, ears="point", tail="long", stripes="#B8682A",
                whiskers=True, eye="#8BC34A", slit=True, inner="#F4A6A6"),
    "dog": dict(fur="#B97A45", belly="#F0D8B8", L=0.65, Hh=0.55, legs=0.085, head=0.22, snout=0.15, ears="floppy", tail="up", earc="#7A4A28",
                tongue=True),
    "lion": dict(fur="#D8A24F", belly="#EFD29C", L=0.85, Hh=0.7, legs=0.11, head=0.27, snout=0.13, ears="round", tail="tuft", mane="#9A4E16"),
    "cow": dict(fur="#FAFAF6", belly="#FAFAF6", L=0.95, Hh=0.75, legs=0.1, head=0.24, snout=0.18, ears="side", tail="tuft", spots="#2B2B2B", horns="#E9DDBF", muzzle="#F2B8B8"),
    "elephant": dict(fur="#9AA3AE", belly="#AEB6C0", L=1.05, Hh=0.85, legs=0.19, head=0.36, snout=0.0, ears="elephant", tail="thin", trunk=True),
    "pig": dict(fur="#F4B3BF", belly="#F9CCD4", L=0.65, Hh=0.4, legs=0.085, head=0.22, snout=0.08, ears="point", tail="curl", disc="#EC8FA1", inner="#E88FA0"),
    "bear": dict(fur="#7A5034", belly="#A77A55", L=0.85, Hh=0.62, legs=0.15, head=0.27, snout=0.12, ears="round", tail="stub", muzzle="#C9A17A"),
    "panda": dict(fur="#F6F6F2", belly="#F6F6F2", L=0.8, Hh=0.6, legs=0.15, head=0.28, snout=0.1, ears="round", tail="stub", dark="#262626"),
    # 27 Dec: a white goat with honey patches, a pink muzzle, little horn nubs (also on a kid) and a beard: the tan goat read as a puppy
    "goat": dict(fur="#F6F1E6", belly="#FFFFFF", L=0.6, Hh=0.55, legs=0.07, head=0.2, snout=0.24, ears="goat", tail="up", horns="#C9B48F",
                 muzzle="#F7C6C2", nose="#E58A9A", nubs=True, beard="#EDE6D6", earc="#E9B07A"),
}
PARTY_WALLS = ("#FFD6E8",)  # 27 Dec: these walls get the confetti-dot wallpaper (Sets.dots_wallpaper)
ALIASES = {"kitten": "cat", "puppy": "dog", "cub": "lion", "calf": "cow"}


class Animal:
    """A 3D animal on four legs (the head looks to +X when facing right, then turned toward the camera).
    Dec 11 (owner: pets more realistic): soft fur with sheen and hair bumps (tabby stripes on the cat), one smooth
    body with chest and haunches, tapered legs, a smooth tapered tail, a neck, eyes set toward the front with a wet
    shine (slit pupils for the cat), inner ears, whiskers, a mouth that opens with the animal's sound, and livelier
    life: breathing, a curious head tilt, ear twitches, a wagging tail, a bouncy trot and a happy hop when it speaks."""

    def __init__(self, key, kind, baby=False, scale=1.0):
        kind = ALIASES.get(kind, kind)
        A = ANIMAL_LOOK[kind]
        self.key, self.kind, self.baby = key, kind, baby
        s = scale * (0.62 if baby else 1.0)
        self.s = s
        # 16 Dec: one melted skin (body, neck; each leg; head with muzzle and cheeks), big head and eyes, short legs: the
        # soft cartoon look of the official picture
        fur = fur_mat(A["fur"], _shade(A["fur"], 0.85), A.get("stripes"))
        skin = fur_mat(A["fur"], _shade(A["fur"], 0.88), A.get("stripes"), pale=A["belly"])
        dark = A.get("dark", "#262626")
        darkm = fur_mat(dark, _shade(dark, 1.15)) if kind == "panda" else mat(dark, 0.7)
        self.root = empty(f"{key}_root")
        self.body = empty(f"{key}_body", (0, 0, 0), self.root)
        L, Hh, lw = A["L"] * s * 0.92, A["Hh"] * s, A["legs"] * s * 1.12
        legl = Hh * 0.52 * (0.85 if baby else 1.0)
        bz = legl + Hh * 0.2
        self.bz = bz
        big = {"elephant": 1.08, "cow": 1.28, "lion": 1.22}.get(kind, 1.36)
        R = A["head"] * s * big * (1.18 if baby else 1.0)
        hz = bz + Hh * (0.30 if kind != "elephant" else 0.15) + R * 0.5
        hx = L * 0.56

        def ease01(a_, b_, v):
            u = min(1.0, max(0.0, (v - a_) / (b_ - a_)))
            return u * u * (3 - 2 * u)
        fused(f"{key}_torso", [((0, 0, bz), (L * 0.52, Hh * 0.29, Hh * 0.28)), ((L * 0.30, 0, bz + Hh * 0.03), (L * 0.28, Hh * 0.31, Hh * 0.33)),
                               ((-L * 0.31, 0, bz + Hh * 0.02), (L * 0.27, Hh * 0.32, Hh * 0.31)), ((0.02 * L, 0, bz - Hh * 0.08), (L * 0.40, Hh * 0.25, Hh * 0.21)),
                               ((hx * 0.82, 0, (bz + hz) / 2), (R * 0.56, R * 0.58, (hz - bz) * 0.62 + R * 0.2))], s * 0.030, self.body, skin,
              pale=lambda x, y, z, nz: max(ease01(-0.25, -0.8, nz) * ease01(0.36 * Hh, 0.18 * Hh, abs(y)), 0.95 * ease01(L * 0.38, L * 0.56, x) * ease01(R * 0.55, R * 0.25, abs(y)) * ease01(bz + Hh * 0.45, bz + Hh * 0.15, z)))
        if A.get("spots"):
            for i, (dx, dz, rr) in enumerate(((-0.25, 0.12, 0.16), (0.10, 0.16, 0.12), (0.27, -0.05, 0.1), (-0.05, -0.08, 0.1))):
                for sd in (-1, 1):
                    ball(f"{key}_spot{i}{sd}", 1, (dx * L, sd * Hh * 0.25, bz + dz * Hh), (rr * L, 0.06 * s, rr * Hh * 1.2), self.body, mat(A["spots"], 0.7))
        if kind == "panda":
            ball(f"{key}_band", 1, (L * 0.24, 0, bz + Hh * 0.05), (L * 0.18, Hh * 0.33, Hh * 0.35), self.body, darkm)
        self.legs = []
        legm = darkm if kind == "panda" else skin
        for i, (dx, dy) in enumerate(((L * 0.34, -Hh * 0.16), (L * 0.34, Hh * 0.16), (-L * 0.34, -Hh * 0.16), (-L * 0.34, Hh * 0.16))):
            hp = empty(f"{key}_leg{i}", (dx, dy, legl), self.body)
            back = i > 1
            fused(f"{key}_legm{i}", [((0, 0, legl * 0.12), (lw * (1.55 if back else 1.25), lw * 1.05, lw * 1.7)), ((0, 0, -legl * 0.30), (lw * 1.02, lw * 0.98, legl * 0.42)),
                                     ((0, 0, -legl * 0.62), (lw * 0.92, lw * 0.92, legl * 0.36)), ((lw * 0.42, 0, -legl + lw * 0.55), (lw * 1.35, lw * 1.08, lw * 0.72))],
                  s * 0.021, hp, legm, smooth=6, pale=lambda x, y, z, nz: 0.9 * ease01(-legl + lw * 1.5, -legl + lw * 0.9, z) if kind in ("dog", "cat") else 0.0)
            self.legs.append(hp)
        # tail: one smooth tapered tube
        tail = A["tail"]
        self.tail = empty(f"{key}_tailp", (-L * 0.55, 0, bz + Hh * 0.08), self.body)
        tr = lw * 0.6
        if tail == "long":
            pts, rad = [(0, 0, 0), (-L * 0.15, 0, Hh * 0.15), (-L * 0.22, 0, Hh * 0.45), (-L * 0.15, 0, Hh * 0.7)], [1.0, 0.9, 0.8, 0.6]
        elif tail == "up":
            pts, rad = [(0, 0, 0), (-L * 0.1, 0, Hh * 0.18), (-L * 0.12, 0, Hh * 0.38)], [1.1, 0.9, 0.5]
        elif tail in ("tuft", "thin"):
            pts, rad = [(0, 0, 0), (-L * 0.1, 0, -Hh * 0.2), (-L * 0.12, 0, -Hh * 0.45)], [0.7, 0.55, 0.45]
        elif tail == "curl":
            pts, rad = [(0, 0, 0), (-L * 0.08, 0, Hh * 0.05), (-L * 0.08, 0, Hh * 0.13), (-L * 0.03, 0, Hh * 0.11)], [0.6, 0.55, 0.5, 0.4]
        else:
            pts, rad = [(0, 0, 0), (-L * 0.05, 0, Hh * 0.03)], [1.6, 1.3]
        tube(f"{key}_tail", pts, [r * tr for r in rad], self.tail, darkm if kind == "panda" else fur)
        if tail == "tuft":
            ball(f"{key}_tuft", lw * 0.9, pts[-1], (1, 1, 1.4), self.tail, mat(A.get("mane", "#3A2E28"), 0.9))
        # head
        self.head = empty(f"{key}_head", (hx, 0, hz), self.body)
        if A.get("mane") and not baby:
            mm = fur_mat(A["mane"], _shade(A["mane"], 0.8))
            ball(f"{key}_manebk", R * 1.45, (-R * 0.6, 0, 0), (0.45, 1, 1), self.head, mm)
            for j in range(16):
                a = j / 16 * math.tau
                cone(f"{key}_mane{j}", R * 0.42, R * 0.8, (-R * 0.45, math.cos(a) * R * 1.3, math.sin(a) * R * 1.3), self.head, mm, rot=(a - math.pi / 2, 0, 0))
        sn = A["snout"] * s * (1.0 if not baby else 0.8) * 0.85
        mw = R * (0.40 if kind not in ("cow", "pig") else 0.48)
        blobs = [((0, 0, 0), (R, R * 1.0, R * 0.93)), ((R * 0.30, 0, -R * 0.22), (R * 0.72, R * 0.86, R * 0.62))]  # skull, full cheeks
        if kind != "elephant" and not (kind == "pig"):
            blobs.append(((R * 0.66 + sn * 0.45, 0, -R * 0.30), (R * 0.38 + sn * 0.5, mw, R * 0.30)))
        light = {"dog", "cat", "goat", "lion", "bear", "panda", "cow"}
        hskin = fur_mat(A["fur"], _shade(A["fur"], 0.88), A.get("stripes"), pale=A.get("muzzle", A["belly"]))
        fused(f"{key}_skull", blobs, R * 0.09, self.head, hskin, smooth=8, pale=(lambda x, y, z, nz: max(
            ease01(R * 0.74, R * 1.0, x) * ease01(R * 0.02, -R * 0.16, z), 0.9 * ease01(R * 0.17, R * 0.05, abs(y)) * ease01(R * 0.5, R * 0.8, x) * (kind == "dog"))) if kind in light else None)
        if kind == "panda":
            for sd in (-1, 1):
                ball(f"{key}_patch{sd}", R * 0.40, (R * 0.74, sd * R * 0.41, R * 0.15), (0.50, 0.85, 1.08), self.head, darkm, seg=14)
        nose_x = R * 0.95
        if kind == "pig":
            cyl(f"{key}_disc", R * 0.32, R * 0.25, (R * 1.0, 0, -R * 0.12), self.head, mat(A["disc"], 0.6), rot=(0, math.pi / 2, 0))
            for sd in (-1, 1):
                ball(f"{key}_nost{sd}", R * 0.06, (R * 1.13, sd * R * 0.1, -R * 0.12), (0.4, 1, 1.3), self.head, mat("#8E4A57", 0.5), seg=8)
            nose_x = R * 1.1
        elif sn > 0:
            nose_x = R * 1.00 + sn * 0.92
            ball(f"{key}_nose", R * 0.15, (nose_x, 0, -R * 0.15), (0.75, 1.3, 0.85), self.head,
                 mat(A.get("nose", "#E58A8A" if kind == "cat" else "#1A1410"), 0.25, coat=0.8), seg=14)
        # mouth: hidden until the animal makes its sound
        self.mouth = ball(f"{key}_mouth", R * 0.16, (nose_x - R * 0.12, 0, -R * 0.48), (0.6, 1.0, 0.25), self.head, mat("#5A1E24", 0.4), seg=12)
        self.mouth.hide_render = True
        self.mouth_hidden = True
        self.tongue = None
        if A.get("tongue"):
            self.tongue = ball(f"{key}_tongue", R * 0.1, (nose_x - R * 0.1, 0, -R * 0.6), (0.8, 0.9, 1.3), self.head, mat("#E8707F", 0.35, coat=0.5), seg=10)
        if A.get("trunk"):
            self.trunk = empty(f"{key}_trunkp", (R * 0.8, 0, -R * 0.2), self.head)
            tube(f"{key}_trunk", [(0, 0, 0), (R * 0.35, 0, -R * 0.5), (R * 0.4, 0, -R * 1.1), (R * 0.6, 0, -R * 1.5)],
                 [R * 0.27, R * 0.22, R * 0.16, R * 0.13], self.trunk, fur)
            if not baby:
                for sd in (-1, 1):
                    cone(f"{key}_tusk{sd}", R * 0.07, R * 0.5, (R * 0.85, sd * R * 0.3, -R * 0.55), self.head, mat("#FFF8E6", 0.3), rot=(0, 2.3, 0))
        else:
            self.trunk = None
        # eyes toward the front (both read from a three-quarter view), glossy, with a catch light
        er = R * (0.29 if baby else 0.265)
        self.eyes = []
        iris = A.get("eye", "#4A2A14")
        for sd in (-1, 1):
            ep = empty(f"{key}_eye{sd}", (R * 0.745, sd * R * 0.40, R * 0.20), self.head)
            ep.rotation_euler = (0, 0, sd * 0.30)
            ball(f"{key}_ew{sd}", er, (0, 0, 0), (0.75, 1, 1.1), ep, mat("#FFFFFF", 0.2, coat=0.5), seg=16)
            ball(f"{key}_ei{sd}", er * 0.80, (er * 0.46, 0, 0), (0.45, 1, 1.05), ep, mat(iris, 0.15, coat=1.0), seg=14)
            ball(f"{key}_ep{sd}", er * 0.54, (er * 0.64, 0, 0), (0.45, 0.62 if A.get("slit") else 1, 1.1), ep, mat("#0A0604", 0.1, coat=1.0), seg=12)
            ball(f"{key}_es{sd}", er * 0.20, (er * 0.84, er * 0.24, er * 0.36), (1, 1, 1), ep, mat("#FFFFFF", 0.1, emit=4.0), seg=8)
            self.eyes.append(ep)
        # ears (on their own pivots so they can twitch)
        ears = A["ears"]
        self.ears = []
        inner = mat(A.get("inner", "#E9B8A8"), 0.6, sss=0.3)
        for sd in (-1, 1):
            ep = empty(f"{key}_earp{sd}", (-R * 0.1, sd * R * 0.5, R * 0.7), self.head)
            self.ears.append(ep)
            if ears == "point":
                cone(f"{key}_ear{sd}", R * 0.3, R * 0.55, (0, sd * R * 0.05, R * 0.15), ep, fur, rot=(-sd * 0.35, 0, 0))
                cone(f"{key}_eari{sd}", R * 0.19, R * 0.4, (R * 0.07, sd * R * 0.05, R * 0.1), ep, inner, rot=(-sd * 0.35, 0, 0))
            elif ears == "round":
                ball(f"{key}_ear{sd}", R * 0.3, (-R * 0.05, sd * R * 0.2, R * 0.05), (0.55, 1, 1), ep, darkm if kind == "panda" else fur, seg=14)
                if kind != "panda":
                    ball(f"{key}_eari{sd}", R * 0.18, (R * 0.06, sd * R * 0.2, R * 0.05), (0.3, 1, 1), ep, inner, seg=12)
            elif ears == "floppy":
                ball(f"{key}_ear{sd}", R * 0.3, (-R * 0.05, sd * R * 0.42, -R * 0.55), (0.45, 0.4, 1.45), ep, fur_mat(A.get("earc", "#8A5A35")), seg=14)
            elif ears == "side":
                ball(f"{key}_ear{sd}", R * 0.22, (-R * 0.1, sd * R * 0.55, -R * 0.35), (0.5, 1.6, 0.6), ep, fur, seg=12)
            elif ears == "goat":  # 27 Dec: long ears that stick out sideways, honey inside
                ball(f"{key}_ear{sd}", R * 0.24, (-R * 0.05, sd * R * 0.75, -R * 0.15), (0.45, 1.9, 0.62), ep, fur, seg=14)
                ball(f"{key}_eari{sd}", R * 0.15, (R * 0.03, sd * R * 0.80, -R * 0.15), (0.25, 1.6, 0.45), ep, mat(A.get("earc", "#E9B8A8"), 0.6), seg=12)
            elif ears == "elephant":
                ball(f"{key}_ear{sd}", R * 0.85, (-R * 0.25, sd * R * 0.45, -R * 0.6), (0.25, 0.9, 1.15), ep, fur)
        if A.get("whiskers"):
            wm = mat("#FFFFFF", 0.3)
            for sd in (-1, 1):
                for j, ang in enumerate((-0.18, 0.0, 0.18)):
                    cyl(f"{key}_wh{sd}{j}", R * 0.012, R * 0.75, (nose_x - R * 0.05, sd * R * 0.42, -R * 0.2 + ang * R * 0.6), self.head, wm,
                        rot=(math.pi / 2 + ang, 0, sd * 0.25), verts=6)
        if A.get("horns") and not baby:
            for sd in (-1, 1):
                cone(f"{key}_horn{sd}", R * 0.1, R * 0.45, (-R * 0.05, sd * R * 0.45, R * 1.0), self.head, mat(A["horns"], 0.4), rot=(-sd * 0.5, 0, 0))
        elif A.get("horns") and A.get("nubs"):  # 27 Dec: a kid's two little horn buds
            for sd in (-1, 1):
                cone(f"{key}_horn{sd}", R * 0.11, R * 0.24, (-R * 0.02, sd * R * 0.36, R * 0.92), self.head, mat(A["horns"], 0.4), rot=(-sd * 0.35, -0.3, 0))
        if A.get("beard") and not baby:
            cone(f"{key}_beard", R * 0.14, R * 0.42, (nose_x - R * 0.35, 0, -R * 0.62), self.head, mat(A["beard"], 0.8), rot=(math.pi, 0.25, 0))
        self.objs = [o for o in bpy.data.objects if o.name.startswith(key + "_")]
        self.height = hz + R
        self._ph = (sum(map(ord, key)) % 23) * 0.41

    def pose(self, X, Y, T, facing, walking, mood="happy", blink=0.0, lift=0.0, toward_cam=0.55, voice=0.0):
        ph0 = self._ph
        hop = 0.0
        if voice > 0.05:  # it makes its sound: a happy little hop, head up, mouth open
            hop = abs(math.sin(T * 7)) * self.s * 0.08
        trot = abs(math.sin(T * 9.0)) * self.s * 0.035 if walking else 0.0
        self.root.location = (X, Y, lift + hop + trot)
        # side view, turned a little toward the camera so we see the face
        self.root.rotation_euler = (0, 0, (0 if facing >= 0 else math.pi) - facing * toward_cam)
        ph = T * 9.0
        for i, hp in enumerate(self.legs):
            a = math.sin(ph + (0, math.pi, math.pi, 0)[i]) * 0.55 if walking else 0.0
            hp.rotation_euler = (0, a, 0)
        wag = 6.5 if self.kind == "dog" else (3.0 if voice > 0.05 else 1.6)
        self.tail.rotation_euler = (math.sin(T * wag + ph0) * (0.45 if self.kind == "dog" else 0.3), 0.08 * math.sin(T * 1.1), 0)
        # head: breathing nod, a curious tilt every few seconds, looks up when it speaks
        cur = math.sin(T * 0.45 + ph0)
        tilt = 0.28 * max(0.0, cur) ** 3
        bob = 0.06 * math.sin(ph) if walking else 0.05 * math.sin(T * 1.3 + ph0)
        up = -0.25 * min(1.0, voice * 2) if voice > 0.05 else 0.0
        self.head.rotation_euler = (tilt, bob + up + (0.25 if mood == "sad" else 0), 0.12 * math.sin(T * 0.7 + ph0))
        if self.trunk is not None:
            self.trunk.rotation_euler = (0, 0.25 * math.sin(T * 1.8), 0)
        for k, ep in enumerate(self.ears):  # ear twitches
            tw = math.sin(T * 0.9 + ph0 + k * 1.7)
            ep.rotation_euler = (0.35 * max(0.0, tw - 0.85) / 0.15 * (1 if k else -1), 0, 0)
        self.body.scale = (1, 1, 1 + 0.02 * math.sin(T * 2.4 + ph0))
        opened = voice > 0.05 or mood == "laugh"
        self.mouth.hide_render = not opened
        self.mouth_hidden = not opened
        if opened:
            self.mouth.scale = (0.6, 1.0, 0.25 + 0.9 * min(1.0, max(voice, 0.4)))
        if self.tongue is not None:
            self.tongue.hide_render = not (opened or walking)
        for ep in self.eyes:
            ep.scale = (1, 1, 0.12 if (blink > 0.5 or mood == "sleep") else 1)


# ------------------------------------------------------------------ sets (places)
OUTDOOR = ("meadow", "park", "night", "beach", "rain", "snow", "street", "garden", "jungle", "party_outdoor")


TILES = {"#7FD0E8": "#FFA6CA"}  # 23 Dec: bathroom floor: aqua and pink tiles (26 Dec: a deeper pink; the room was the palest set)
FLOOR2 = {"#C98E55": "#DDA66C", "#C79A6A": "#D9AE78", "#CDB79A": "#DCC6A8", "#C9A27A": "#D8B38A", "#D9A066": "#E8B87E", "#D6B48A": "#E2C29A"}


FAR_GLOW = float(os.environ.get("BUBU_FAR_GLOW", "1.5"))  # Dec 14: brightness of the unlit distant trees


class Sets:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.made = {}
        self.sky_top = {"night": "#1B1F5E"}  # each place's sky colour (also what the lens sees past the sky panel)
        self.tall = 1.0

    def get(self, kind):
        if kind not in self.made:
            before = set(bpy.data.objects.keys())
            getattr(self, "_" + kind, self._meadow)(kind)
            self.made[kind] = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
        return self.made[kind]

    # building blocks
    LEAF_TONES = {False: ("#1E5A2A", "#2F7A36", "#3E9140"), True: ("#1E5A2A", "#2F7A36", "#3E9140"),
                  "green": ("#2F8F34", "#4DB848", "#8ED957"), "lime": ("#4E9A2A", "#7CC63A", "#C2E86A"),
                  "blossom": ("#2F8F34", "#4DB848", "#8ED957")}

    @staticmethod
    def leaf_mat(dark=False, tone=None, far=False):
        """Dec 10: leafy canopies like the official picture (was flat green balls): clumps of leaves (Voronoi cells,
        bumped), light and dark greens mixed, the sunny top lighter than the shaded underside.
        Dec 14: tones: "lime" (sunny yellow-green) and "blossom" (green dotted with pink flowers) for colourful variety."""
        tone = tone or ("dark" if dark else "green")
        key = ("leaves", tone, far)
        if key in _MATS:
            return _MATS[key]
        if far:
            return Sets._far_leaf_mat(tone, key)
        m = bpy.data.materials.new("leaves_" + tone + ("_far" if far else ""))
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.75
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 5.5
        vo.feature = "SMOOTH_F1"  # rounded clumps (plain F1 made flat facets: a low-poly look)
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Object"], vo.inputs["Vector"]); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cols = Sets.LEAF_TONES[True if tone == "dark" else tone]
        ramp.color_ramp.elements[0].color = hexc(cols[0]); ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[1].color = hexc(cols[2]); ramp.color_ramp.elements[1].position = 0.95
        e = ramp.color_ramp.elements.new(0.55); e.color = hexc(cols[1])
        # cell colour (each clump its own shade) + soft large variation + sunlit top
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        mix1 = nt.nodes.new("ShaderNodeMath"); mix1.operation = "MULTIPLY_ADD"
        mix1.inputs[1].default_value = 0.45
        nt.links.new(vo.outputs["Color"], mix1.inputs[0])  # Color -> float (average) works as a per-cell value
        nt.links.new(nz.outputs["Fac"], mix1.inputs[2])
        top = nt.nodes.new("ShaderNodeMath"); top.operation = "MULTIPLY_ADD"; top.inputs[1].default_value = 0.22
        nt.links.new(sep.outputs["Z"], top.inputs[0]); nt.links.new(mix1.outputs[0], top.inputs[2])
        shift = nt.nodes.new("ShaderNodeMath"); shift.operation = "ADD"; shift.inputs[1].default_value = -0.12
        nt.links.new(top.outputs[0], shift.inputs[0])
        nt.links.new(shift.outputs[0], ramp.inputs["Fac"])
        leaf_col = ramp.outputs["Color"]
        if tone == "blossom":  # Dec 14: little pink-and-white flowers all over the crown (a blossom tree)
            bl = nt.nodes.new("ShaderNodeTexVoronoi"); bl.inputs["Scale"].default_value = 6.0 if far else 9.0
            nt.links.new(tc.outputs["Object"], bl.inputs["Vector"])
            br_ = nt.nodes.new("ShaderNodeValToRGB"); br_.color_ramp.interpolation = "EASE"
            br_.color_ramp.elements[0].color = (1, 1, 1, 1); br_.color_ramp.elements[0].position = 0.3
            br_.color_ramp.elements[1].color = (0, 0, 0, 1); br_.color_ramp.elements[1].position = 0.42  # about half the crown in bloom
            nt.links.new(bl.outputs["Distance"], br_.inputs["Fac"])
            pk = nt.nodes.new("ShaderNodeValToRGB")  # each flower its own pink (deep pink .. almost white)
            pk.color_ramp.elements[0].color = hexc("#FF4F9A"); pk.color_ramp.elements[1].color = hexc("#FFC6DF")
            nt.links.new(bl.outputs["Color"], pk.inputs["Fac"])
            mixb = nt.nodes.new("ShaderNodeMix"); mixb.data_type = "RGBA"
            nt.links.new(br_.outputs["Color"], mixb.inputs["Factor"])
            nt.links.new(ramp.outputs["Color"], _sock(mixb.inputs, "A_Color")); nt.links.new(pk.outputs["Color"], _sock(mixb.inputs, "B_Color"))
            leaf_col = _sock(mixb.outputs, "Result_Color")
        nt.links.new(leaf_col, b.inputs["Base Color"])
        # clumps: the cells' edges dip in, so the crown reads as many leaf bunches
        if not far:  # distant trees (soft in the lens blur anyway) skip the bump: it triples the shading cost
            bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.4; bump.inputs["Distance"].default_value = 0.15
            nt.links.new(vo.outputs["Distance"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Emission Color"].default_value = hexc(cols[1]); b.inputs["Emission Strength"].default_value = 0.06  # no black shade
        no_light(m)
        m.diffuse_color = hexc(cols[1])
        _MATS[key] = m
        return m

    @staticmethod
    def _far_leaf_mat(tone, key):
        """Dec 14: the distant trees' leaves, kept cheap for the render time: each tree its own shade (Object Info
        random), one soft noise for light and dark patches, the sunny top lighter; blossom trees are simply pinker."""
        cols = Sets.LEAF_TONES[True if tone == "dark" else tone]
        m = bpy.data.materials.new("leaves_far_" + tone); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 0.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
        a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = 0.25
        nt.links.new(sep.outputs["Z"], a.inputs[0]); nt.links.new(nz.outputs["Fac"], a.inputs[2])
        c = nt.nodes.new("ShaderNodeMath"); c.operation = "MULTIPLY_ADD"; c.inputs[1].default_value = 0.3
        nt.links.new(oi.outputs["Random"], c.inputs[0]); nt.links.new(a.outputs[0], c.inputs[2])
        d = nt.nodes.new("ShaderNodeMath"); d.operation = "ADD"; d.inputs[1].default_value = -0.3
        nt.links.new(c.outputs[0], d.inputs[0])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        if tone == "blossom":
            cols = ("#4DB848", "#FF7FB8", "#FFC6DF")
        ramp.color_ramp.elements[0].color = hexc(cols[0]); ramp.color_ramp.elements[0].position = 0.15
        ramp.color_ramp.elements[1].color = hexc(cols[2]); ramp.color_ramp.elements[1].position = 0.9
        e = ramp.color_ramp.elements.new(0.5); e.color = hexc(cols[1])
        nt.links.new(d.outputs[0], ramp.inputs["Fac"])
        # unlit: far away in the lens blur a glowing, self-shaded crown looks the same as a sunlit one and needs no
        # light or shadow rays (the lit version cost about +10% per outdoor frame)
        sh = nt.nodes.new("ShaderNodeMath"); sh.operation = "MULTIPLY_ADD"; sh.inputs[1].default_value = 0.3; sh.inputs[2].default_value = 0.75
        nt.links.new(sep.outputs["Z"], sh.inputs[0])
        lit = nt.nodes.new("ShaderNodeMix"); lit.data_type = "RGBA"; lit.blend_type = "MULTIPLY"; lit.inputs["Factor"].default_value = 1.0
        nt.links.new(ramp.outputs["Color"], _sock(lit.inputs, "A_Color"))
        cv = nt.nodes.new("ShaderNodeCombineXYZ")
        for k_ in ("X", "Y", "Z"):
            nt.links.new(sh.outputs[0], cv.inputs[k_])
        nt.links.new(cv.outputs[0], _sock(lit.inputs, "B_Color"))
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = FAR_GLOW
        nt.links.new(_sock(lit.outputs, "Result_Color"), em.inputs["Color"])
        out = nt.nodes["Material Output"]; nt.links.new(em.outputs[0], out.inputs["Surface"])
        nt.nodes.remove(b)
        no_light(m)
        m.diffuse_color = hexc(cols[1])
        _MATS[key] = m
        return m

    @staticmethod
    def leaf_card_mat(tone, far=False):
        """Dec 15: single leaves: every leaf its own shade of the tree's greens (Random Per Island), sunny top, deeper
        underside. far: only glows (distant, soft in the lens blur), so it needs no light or shadow rays."""
        key = ("leafcards", tone, far)
        if key in _MATS:
            return _MATS[key]
        cols = Sets.LEAF_TONES[True if tone == "dark" else tone]
        m = bpy.data.materials.new(f"leafcards_{tone}{'_far' if far else ''}"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = 0.42; a.inputs[2].default_value = 0.3
        nt.links.new(sep.outputs["Z"], a.inputs[0])  # crown space: about -0.6 (underside) .. 0.7 (top)
        c = nt.nodes.new("ShaderNodeMath"); c.operation = "MULTIPLY_ADD"; c.inputs[1].default_value = 0.55
        nt.links.new(geo.outputs["Random Per Island"], c.inputs[0]); nt.links.new(a.outputs[0], c.inputs[2])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexc(cols[0]); ramp.color_ramp.elements[0].position = 0.1
        ramp.color_ramp.elements[1].color = hexc(cols[2]); ramp.color_ramp.elements[1].position = 0.95
        e = ramp.color_ramp.elements.new(0.5); e.color = hexc(cols[1])
        nt.links.new(c.outputs[0], ramp.inputs["Fac"])
        if far:
            em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = FAR_GLOW * 0.8
            nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
            nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"]); nt.nodes.remove(b)
        else:
            b.inputs["Roughness"].default_value = 0.6
            nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
            nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.22
        no_light(m)
        m.diffuse_color = hexc(cols[1])
        _MATS[key] = m
        return m

    def leaf_crown(self, variant, tone, far=False):
        """Dec 15: a crown of real leaves like the tree in the official picture (the crowns were smooth green balls):
        the old clumps, darker and a little smaller, stay as the inside; leaves are strewn over their outer surface.
        Every leaf's shading normal points out of the crown, so the light falls softly over the whole tree."""
        if not hasattr(self, "_leafcrowns"):
            self._leafcrowns = {}
        k = (variant, tone, far)
        if k in self._leafcrowns:
            return self._leafcrowns[k]
        from mathutils import Vector
        base = self.crown_mesh(variant, tone="dark" if tone == "dark" else tone, far=far)
        r = random.Random(1311 + variant)
        verts, faces, mi, nrm = [], [], [], []
        for v in base.vertices:
            verts.append(tuple(v.co * 0.955)); nrm.append(tuple(v.normal))
        for f in base.polygons:
            faces.append(tuple(f.vertices)); mi.append(0)
        polys = [f for f in base.polygons if f.center.length > 0.42 and f.normal.dot(f.center.normalized()) > 0.25]
        for j in range(620 if far else 2100):
            f = r.choice(polys)
            blossom = tone == "blossom" and r.random() < 0.3
            out = (f.center.normalized() + f.normal * 0.6).normalized()
            p = f.center + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * 0.045 + f.normal * r.uniform(0.0, 0.035)
            up = (out + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * 0.5).normalized()  # the leaf's face
            tip = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1.3, 0.4)))  # leaves hang a little
            tip = (tip - up * tip.dot(up))
            if tip.length < 0.05:
                continue
            tip.normalize(); sd = tip.cross(up)  # wound so that the face looks out of the crown (the other way round it is black)
            L = (r.uniform(0.055, 0.085) if far else r.uniform(0.05, 0.08)) * (0.85 if blossom else 1.0)
            w = L * 0.5
            i0 = len(verts)
            if blossom:  # a little five-petalled flower
                n_ = tuple((out + up * 0.45).normalized()); col = 2 if r.random() < 0.4 else 3
                pp = p + out * 0.03
                for q in range(5):
                    a0 = q / 5 * math.tau
                    d0, d1, d2 = (tip * math.cos(a0 + d) + sd * math.sin(a0 + d) for d in (-0.42, 0.0, 0.42))
                    i0 = len(verts)
                    verts += [tuple(pp), tuple(pp + d0 * L * 0.75), tuple(pp + d1 * L + up * L * 0.2), tuple(pp + d2 * L * 0.75)]
                    nrm += [n_] * 4
                    faces.append((i0, i0 + 3, i0 + 2, i0 + 1)); mi.append(col)
                continue
            pts = (p - tip * L, p - tip * L * 0.1 + sd * w + up * L * 0.18, p + tip * L, p - tip * L * 0.1 - sd * w + up * L * 0.18)
            verts += [tuple(q) for q in pts]
            n_ = (out + up * 0.45).normalized()
            nrm += [tuple(n_)] * 4
            faces += [(i0, i0 + 1, i0 + 2), (i0, i0 + 2, i0 + 3)]
            mi += [1] * 2
        me = bpy.data.meshes.new(f"leafcrown{variant}{tone}{'f' if far else ''}")
        me.from_pydata(verts, [], faces)
        glow = 0.8 if far else 0.1
        for m_ in (self.leaf_mat(tone="dark" if tone == "dark" else ("green" if tone == "blossom" else tone), far=far), self.leaf_card_mat("green" if tone == "blossom" else tone, far),
                   mat("#FFD3E6", 0.6, emit=glow), mat("#FF7DB4", 0.6, emit=glow)):
            me.materials.append(no_light(m_))
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
        me.update()
        me.normals_split_custom_set_from_vertices(nrm)
        self._leafcrowns[k] = me
        return me

    def crown_mesh(self, variant, dark=False, tone=None, far=False):
        """A rounded, bumpy tree crown made of many leaf clumps (shared by all trees: instances are cheap).
        Dec 14: three layers of smaller clumps (was one ring of big balls: the trees looked like green clay blobs
        next to the leafy trees of the official picture)."""
        tone = tone or ("dark" if dark else "green")
        if not hasattr(self, "_crowns"):
            self._crowns = {}
        k = (variant, tone, far)
        if k not in self._crowns:
            r = random.Random(97 + variant)
            parts = [("ball", (0, 0, 0.02), (0.6, 0.52, 0.48), 0, 0.0)]
            for ring, (n_, el0, el1, rr0, s0, s1) in enumerate(((15, -0.35, 0.25, 0.6, 0.19, 0.26),
                                                                (12, 0.2, 0.75, 0.56, 0.18, 0.24),
                                                                (6, 0.8, 1.35, 0.5, 0.16, 0.22))):
                for j in range(n_):
                    a = j / n_ * math.tau + r.uniform(-0.2, 0.2) + ring * 0.4
                    el = r.uniform(el0, el1)
                    rr = rr0 + r.uniform(-0.05, 0.05)
                    p = (math.cos(a) * math.cos(el) * rr, math.sin(a) * math.cos(el) * rr * 0.82, math.sin(el) * rr * 0.78 + 0.03)
                    sz = r.uniform(s0, s1)
                    parts.append(("ball", p, (sz, sz * 0.92, sz * 0.82), 0, a))
            self._crowns[k] = parts_mesh(f"crown{variant}{tone}{'f' if far else ''}", parts, [self.leaf_mat(tone=tone, far=far)], seg=(10, 7) if far else (14, 9))
        return self._crowns[k]

    def tree(self, n, x, y, h=3.2, dark=False, tone=None):
        bark = tex_mat("#5E3E25", "#7E5634", 14.0, 0.9)
        cyl(f"{n}_trunk", 0.16 * h / 3, h * 0.6, (x, y, h * 0.3), None, bark, r2=0.09 * h / 3, verts=16)
        for j, (ang, lean) in enumerate(((0.6, 0.55), (-0.7, 0.5))):  # two branches reaching into the crown
            cyl(f"{n}_br{j}", 0.055 * h / 3, h * 0.28, (x + math.sin(ang) * 0.12 * h / 3, y, h * 0.56), None, bark,
                rot=(0, ang, 0), r2=0.03 * h / 3, verts=10)
        crown = inst(f"{n}_crown", self.leaf_crown(self.rng.randrange(3), tone or ("dark" if dark else "green")), (x, y, h * 0.74), self.rng.uniform(0, math.tau), h * 0.52)
        crown.scale = (h * 0.52 * self.rng.uniform(0.95, 1.12), h * 0.52, h * 0.52 * self.rng.uniform(0.92, 1.05))

    def treeline(self, n, rows=(20.0, 25.5), x0=-30.0, x1=30.0, step=5.2):
        """Dec 14: a deep, leafy background (the official picture has trees behind trees, soft in the distance):
        two loose rows of crowns of mixed greens with blossom trees here and there, in front of the hills, low enough
        that the blue sky stays open above them. Instances with a cheaper leaf material (no bump)."""
        if not hasattr(self, "_far_trunk"):
            self._far_trunk = parts_mesh("far_trunk", [("box", (0, 0, 0.5), (0.07, 0.07, 0.5), 0, 0.0)], [mat("#6B4A2E", 0.9)])
        tones = ("green", "blossom", "lime", "dark", "green", "lime", "blossom", "dark")
        k = 0
        for row, y in enumerate(rows):
            x = x0 + row * step * 0.5
            while x < x1:
                h = (self.rng.uniform(3.0, 4.6) + row * 0.8) * self.tall
                tone = tones[(k * 3 + row) % len(tones)]
                xx, yy = x + self.rng.uniform(-0.8, 0.8), y + self.rng.uniform(-1.5, 1.5)
                inst(f"{n}_ft{k}", self._far_trunk, (xx, yy, 0), 0.0, 1.0).scale = (h / 3, h / 3, h * 0.6)
                c = inst(f"{n}_fc{k}", self.leaf_crown(k % 2, tone, far=True), (xx, yy, h * 0.78), self.rng.uniform(0, math.tau), 1.0)
                c.scale = (h * 0.6 * self.rng.uniform(0.95, 1.25), h * 0.55, h * 0.5 * self.rng.uniform(0.9, 1.1))
                x += step * self.rng.uniform(0.8, 1.25)
                k += 1

    def bush(self, n, x, y, w=0.8, flower=None):
        for k in range(4):
            ball(f"{n}_b{k}", w * self.rng.uniform(0.3, 0.42), (x + (k - 1.5) * w * 0.3, y, w * 0.25), (1, 1, 0.8), None, mat(("#3E8440", "#4E9A4A", "#5FAF5A")[k % 3], 0.85), seg=14)
        if flower:
            for k in range(6):
                ball(f"{n}_f{k}", 0.06, (x + self.rng.uniform(-w * 0.5, w * 0.5), y - w * 0.3, w * self.rng.uniform(0.2, 0.5)), (1, 1, 1), None, mat(flower, 0.5), seg=8)

    def cloud(self, n, x, y, z, s=1.0):
        # Dec 15: big puffs in the middle, small ones at the sides, all on one flat base (it was a string of equal beads)
        for k, (dx, dz, r_) in enumerate(((-1.5, 0.0, 0.5), (-0.8, 0.22, 0.75), (0.05, 0.45, 1.0), (0.9, 0.2, 0.78), (1.6, 0.0, 0.5), (0.4, 0.0, 0.8), (-0.5, 0.0, 0.7))):
            ball(f"{n}_c{k}", s * r_ * self.rng.uniform(0.9, 1.1), (x + dx * s, y + (k % 2) * 0.3, z + dz * s), (1.05, 0.6, 0.8), None,
                 mat("#FFFFFF", 0.9, emit=0.35), seg=18)

    # 20 Dec: life in the open air: butterflies that really fly, seagulls, hot-air balloons that float, drifting clouds
    def wings(self, n, kind="butterfly", col="#FF7DB4", spot="#FFE36B", s=1.0):
        """A flying thing: an empty with a body and two wings that turn about it."""
        e = empty(n)
        key = ("wing", kind, col)
        if not hasattr(self, "_wings"):
            self._wings = {}
        if key not in self._wings:
            me = bpy.data.meshes.new("wing")
            if kind == "butterfly":  # two round lobes, a lighter spot on each; flat, to the side (x) and along the body (y)
                vs, fs, mi = [], [], []
                for k, (cx, cy, rx, ry, z, m_) in enumerate(((.62, .34, .60, .46, 0, 0), (.48, -.36, .46, .38, 0, 0), (.74, .40, .30, .22, .012, 1), (.56, -.40, .20, .16, .012, 1))):
                    i0 = len(vs)
                    vs += [(cx + rx * math.cos(a), cy + ry * math.sin(a), z) for a in (j / 20 * math.tau for j in range(20))]
                    fs.append(tuple(range(i0, i0 + 20))); mi.append(m_)
                    if m_:
                        vs += [(x, y, -z) for x, y, z in vs[i0:i0 + 20]]
                        fs.append(tuple(range(i0 + 20, i0 + 40))); mi.append(m_)
                me.from_pydata(vs, [], fs)
                for c, g in ((col, .35), (spot, .45)):
                    me.materials.append(mat(c, 0.7, emit=g))
                me.polygons.foreach_set("material_index", mi)
            else:  # a gull's long bent wing
                me.from_pydata([(0, .16, 0), (0, -.16, 0), (.75, .20, .16), (.75, -.10, .16), (1.6, -.10, .02), (1.35, .10, .06)], [], [(0, 1, 3, 2), (2, 3, 4, 5)])
                me.materials.append(mat("#FFFFFF", 0.8, emit=.25))
            self._wings[key] = me
        out = []
        for sd in (-1, 1):
            o = inst(f"{n}_w{sd}", self._wings[key], (0, 0, 0))
            o.parent = e; o.scale = (sd, 1, 1)
            out.append(o)
        body = mat("#4A2F27", 0.6) if kind == "butterfly" else mat("#FFFFFF", 0.7, emit=.2)
        ball(n + "_bd", .10, (0, 0, 0), (.8, 4.2 if kind == "butterfly" else 5.0, .9), e, body, seg=10)
        if kind == "butterfly":
            ball(n + "_hd", .13, (0, .48, .02), (1, 1, 1), e, body, seg=10)
        e.scale = (s,) * 3
        return e, out

    def life(self, n, butterflies=3, gulls=0, balloons=2, y=(1.5, 2.6), z=1.5):
        r = random.Random(sum(map(ord, n)))  # (its own dice: the rest of the place stays as it was)
        L = self.__dict__.setdefault("alive", {}).setdefault(n, [])
        cols = (("#FF7DB4", "#FFF0A6"), ("#FFB02E", "#FF5F6D"), ("#5CC8FF", "#FFFFFF"), ("#B48CFF", "#FFD9F0"))
        for k in range(butterflies + gulls):
            gull = k >= butterflies
            c = cols[k % 4]
            e, w = self.wings(f"{n}_fly{k}", "gull" if gull else "butterfly", c[0], c[1], .34 if gull else .155)
            x0 = (k + .5) / max(1, butterflies) * 8.4 - 4.2 if not gull else r.uniform(-6, 6)
            L.append(dict(kind="gull" if gull else "fly", o=e, w=w, x=x0, y=r.uniform(14, 20) if gull else r.uniform(*y), z=r.uniform(6, 8.5) if gull else z + (1.2, -.8)[k % 2] + r.uniform(-.1, .2),  # (by the flowers or above the heads: not in front of a face)
                         
                          ph=[r.uniform(0, math.tau) for _ in range(5)]))
        for k in range(balloons):  # striped hot-air balloons far away
            x, zz, sc = ((-11.5, 11.8, 1.0), (9.0, 15.0, .72))[k % 2]
            e = empty(f"{n}_hab{k}")
            two = ((("#FF5A6E", "#FFD23F")), (("#8E6BFF", "#7FE3D4")))[k % 2]
            N, M = 24, 14
            vs, fs, mi = [], [], []
            for i in range(M + 1):
                a = i / M * math.pi * .86
                rr, h = 1.55 * math.sin(a) * (1 - .10 * max(0, a - 1.6)), 1.75 * math.cos(a)
                vs += [(rr * math.cos(j / N * math.tau), rr * math.sin(j / N * math.tau), h) for j in range(N)]
                if i:
                    for j in range(N):
                        fs.append(((i - 1) * N + j, i * N + j, i * N + (j + 1) % N, (i - 1) * N + (j + 1) % N)); mi.append((j // 3) % 2)
            me = bpy.data.meshes.new(f"{n}_hab{k}_m"); me.from_pydata(vs, [], fs)
            for c in two:
                me.materials.append(mat(c, 0.75, emit=.22))
            me.polygons.foreach_set("material_index", mi); me.polygons.foreach_set("use_smooth", [True] * len(fs))
            o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); o.parent = e
            box(f"{n}_hab{k}_b", (.62, .62, .46), (0, 0, -2.55), e, mat("#B9773F", 0.8), bevel=0.05)
            for q in range(4):
                cyl(f"{n}_hab{k}_r{q}", .022, .85, ((q % 2 - .5) * .56, (q // 2 - .5) * .56, -1.95), e, mat("#8A5A2B", 0.8), verts=6)
            e.scale = (sc,) * 3
            L.append(dict(kind="hab", o=e, x=x, y=30.0, z=zz, ph=[r.uniform(0, math.tau) for _ in range(5)]))

    def move(self, n, T):
        """Where everything alive is at time T (a pure function of the time: all render machines agree)."""
        S = math.sin
        for a in self.__dict__.get("alive", {}).get(n, ()):
            p, o = a["ph"], a["o"]
            if a["kind"] == "hab":
                o.location = (a["x"] + 1.6 * S(T * .045 + p[0]), a["y"], a["z"] + .45 * S(T * .21 + p[1]))
                o.rotation_euler = (0, .03 * S(T * .33 + p[2]), T * .05 + p[3])
                continue
            g = a["kind"] == "gull"

            def at(t):
                if g:
                    return a["x"] + 9 * S(t * .13 + p[0]), a["y"] + 2.5 * S(t * .19 + p[1]), a["z"] + .7 * S(t * .31 + p[2])
                return (a["x"] + 1.25 * S(t * .47 + p[0]) + .30 * S(t * 1.31 + p[1]), a["y"] + .45 * S(t * .61 + p[2]),
                        a["z"] + .30 * S(t * .83 + p[3]) + .09 * S(t * 3.7 + p[4]))
            x, y, z = at(T)
            x2, y2, _ = at(T + .1)
            o.location = (x, y, z)
            o.rotation_euler = ((.12 if g else .75), 0, math.atan2(-(x2 - x), y2 - y))  # nose up a little: its wings are seen from the front
            beat = S(T * math.tau * (1.1 if g else 4.1) + p[4])
            f = (.10 + .42 * beat * max(.15, S(T * .5 + p[3]))) if g else (.45 + .85 * beat)
            for w, sd in zip(a["w"], (-1, 1)):
                w.rotation_euler = (0, -f * sd, 0)
        for k, (o, x) in enumerate(self.__dict__.get("drift", {}).get(n, ())):
            o.location.x = x + 2.2 * S(T * .035 + (k // 7) * 1.3)  # (seven puffs to a cloud)

    def ground(self, n, color, size=80, color2=None, planks=False):
        bpy.ops.mesh.primitive_plane_add(size=size, location=(0, size / 2 - 12, 0))
        if planks:  # Dec 13: a real wooden floor (planks with seams and grain), not one beige sheet
            m_ = self.plank_mat(color, color2 or color)
        elif color in TILES:  # 23 Dec: a tiled floor in two colours (the bathroom's lower half was one pale blue sheet)
            m_ = self.floor_tile_mat(color, TILES[color])
        else:
            m_ = self.grass_mat(color, color2) if color == self.GRASS else (tex_mat(color, color2, 0.35, 0.9) if color2 else mat(color, 0.9))
        _new(bpy.context.object, n, None, m_)

    @staticmethod
    def plank_mat(c1, c2):
        """Dec 13: warm wooden floor boards running away from the camera: two wood shades per board, thin dark seams,
        a soft long grain and a slight sheen (rooms looked like one flat beige plane in the 10 Dec test video)."""
        key = ("planks", c1, c2)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("planks"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.45
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.5; br.squash = 1.0
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = 3.2
        br.inputs["Row Height"].default_value = 0.42
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Mortar Smooth"].default_value = 0.3
        br.inputs["Bias"].default_value = 0.0
        br.inputs["Color1"].default_value = hexc(c1); br.inputs["Color2"].default_value = hexc(c2)
        br.inputs["Mortar"].default_value = hexc(_shade(c1, 0.62))
        nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
        # long grain along each board
        gm = nt.nodes.new("ShaderNodeMapping"); gm.inputs["Scale"].default_value = (0.25, 6.0, 1.0)
        nt.links.new(mp.outputs["Vector"], gm.inputs["Vector"])
        gr = nt.nodes.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 2.5; gr.inputs["Detail"].default_value = 3.0
        nt.links.new(gm.outputs["Vector"], gr.inputs["Vector"])
        dark = nt.nodes.new("ShaderNodeMix"); dark.data_type = "RGBA"; dark.blend_type = "MULTIPLY"
        nt.links.new(br.outputs["Color"], _sock(dark.inputs, "A_Color"))
        gramp = nt.nodes.new("ShaderNodeValToRGB")
        gramp.color_ramp.elements[0].color = (0.86, 0.82, 0.78, 1); gramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(gr.outputs["Fac"], gramp.inputs["Fac"]); nt.links.new(gramp.outputs["Color"], _sock(dark.inputs, "B_Color"))
        dark.inputs["Factor"].default_value = 1.0
        nt.links.new(_sock(dark.outputs, "Result_Color"), b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25; bump.inputs["Distance"].default_value = 0.01
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        m.diffuse_color = hexc(c1)
        _MATS[key] = m
        return m

    @staticmethod
    def floor_tile_mat(c1, c2, size=0.62):
        """23 Dec: square floor tiles in two colours, checkered, with thin white grout and a soft glaze."""
        key = ("floor_tiles", c1, c2)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("tiles"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.32
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 1.0 / size
        ck.inputs["Color1"].default_value = hexc(c1); ck.inputs["Color2"].default_value = hexc(c2)
        nt.links.new(tc.outputs["Object"], ck.inputs["Vector"])
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.0; br.squash = 1.0
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = size; br.inputs["Row Height"].default_value = size
        br.inputs["Mortar Size"].default_value = 0.018; br.inputs["Mortar Smooth"].default_value = 0.2
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        nt.links.new(br.outputs["Fac"], mix.inputs["Factor"])
        nt.links.new(ck.outputs["Color"], _sock(mix.inputs, "A_Color"))
        _sock(mix.inputs, "B_Color").default_value = hexc("#F4FBFF")  # (the brick's Fac is 1 in the grout)
        nt.links.new(_sock(mix.outputs, "Result_Color"), b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.2; bump.inputs["Distance"].default_value = 0.01
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        m.diffuse_color = hexc(c1)
        _MATS[key] = m
        return m

    @staticmethod
    def paving_mat(c1="#EFAE6E", c2="#E58A5E", grout="#FFF0D4"):
        """24 Dec: a warm brick-paved lane in two sunny colours with cream joints (the street's road was one pale beige sheet
        that filled the lower half of the picture: the palest frames of the 23 Dec test video)."""
        key = ("paving", c1, c2, grout)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("paving"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.8
        tc = nt.nodes.new("ShaderNodeTexCoord")
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.offset = 0.5; br.squash = 1.0
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = 0.6; br.inputs["Row Height"].default_value = 0.3
        br.inputs["Mortar Size"].default_value = 0.022; br.inputs["Mortar Smooth"].default_value = 0.35
        br.inputs["Bias"].default_value = -0.2
        br.inputs["Color1"].default_value = hexc(c1); br.inputs["Color2"].default_value = hexc(c2)
        br.inputs["Mortar"].default_value = hexc(grout)
        nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
        sp = nt.nodes.new("ShaderNodeTexNoise"); sp.inputs["Scale"].default_value = 3.0; sp.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], sp.inputs["Vector"])
        sr = nt.nodes.new("ShaderNodeValToRGB")  # soft lighter and darker patches, so it is not a printed pattern
        sr.color_ramp.elements[0].color = (0.9, 0.88, 0.86, 1); sr.color_ramp.elements[1].color = (1.06, 1.04, 1.0, 1)
        nt.links.new(sp.outputs["Fac"], sr.inputs["Fac"])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
        nt.links.new(br.outputs["Color"], _sock(mul.inputs, "A_Color")); nt.links.new(sr.outputs["Color"], _sock(mul.inputs, "B_Color"))
        nt.links.new(_sock(mul.outputs, "Result_Color"), b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3; bump.inputs["Distance"].default_value = 0.015
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        m.diffuse_color = hexc(c1)
        _MATS[key] = m
        return m

    @staticmethod
    def path_mat(c1="#E9A964", c2="#F7CF8F"):
        """Dec 13: a sunny earth path like the official picture: light sandy patches, darker damp spots, tiny pebbles
        and a little grain you can feel (it was one smooth orange strip)."""
        key = ("path", c1, c2)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("path"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.95
        tc = nt.nodes.new("ShaderNodeNewGeometry")  # world position: the path box is a stretched cube
        big = nt.nodes.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.9; big.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Position"], big.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexc(_shade(c1, 0.93)); ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].color = hexc(c2); ramp.color_ramp.elements[1].position = 0.68
        e = ramp.color_ramp.elements.new(0.5); e.color = hexc(c1)
        nt.links.new(big.outputs["Fac"], ramp.inputs["Fac"])
        peb = nt.nodes.new("ShaderNodeTexVoronoi"); peb.inputs["Scale"].default_value = 4.0
        nt.links.new(tc.outputs["Position"], peb.inputs["Vector"])
        pr = nt.nodes.new("ShaderNodeValToRGB")  # small rounded pebbles: light cores, the rest untouched
        pr.color_ramp.interpolation = "EASE"
        pr.color_ramp.elements[0].color = (1, 1, 1, 1); pr.color_ramp.elements[0].position = 0.0
        pr.color_ramp.elements[1].color = (0, 0, 0, 1); pr.color_ramp.elements[1].position = 0.16
        nt.links.new(peb.outputs["Distance"], pr.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        nt.links.new(pr.outputs["Color"], mix.inputs["Factor"])
        nt.links.new(ramp.outputs["Color"], _sock(mix.inputs, "A_Color")); _sock(mix.inputs, "B_Color").default_value = hexc("#FBEBD2")
        nt.links.new(_sock(mix.outputs, "Result_Color"), b.inputs["Base Color"])
        fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 60.0; fine.inputs["Detail"].default_value = 1.0
        nt.links.new(tc.outputs["Position"], fine.inputs["Vector"])
        hsum = nt.nodes.new("ShaderNodeMath"); hsum.operation = "ADD"
        nt.links.new(fine.outputs["Fac"], hsum.inputs[0]); nt.links.new(pr.outputs["Color"], hsum.inputs[1])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.02
        nt.links.new(hsum.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        m.diffuse_color = hexc(c1)
        _MATS[key] = m
        return m

    @staticmethod
    def grass_mat(c1, c2):
        """Dec 10: a lawn, not a green sheet: big soft patches of two greens plus a fine grassy grain (colour and bump)."""
        key = ("grass", c1, c2)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("grass")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.85
        tc = nt.nodes.new("ShaderNodeTexCoord")
        big = nt.nodes.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.35; big.inputs["Detail"].default_value = 3.0
        fine = nt.nodes.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 38.0; fine.inputs["Detail"].default_value = 1.0
        for nz in (big, fine):
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMath"); mix.operation = "MULTIPLY_ADD"; mix.inputs[1].default_value = 0.35
        nt.links.new(fine.outputs["Fac"], mix.inputs[0]); nt.links.new(big.outputs["Fac"], mix.inputs[2])
        off = nt.nodes.new("ShaderNodeMath"); off.operation = "ADD"; off.inputs[1].default_value = -0.17
        nt.links.new(mix.outputs[0], off.inputs[0])
        mid = nt.nodes.new("ShaderNodeTexNoise"); mid.inputs["Scale"].default_value = 2.6; mid.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], mid.inputs["Vector"])
        mix2 = nt.nodes.new("ShaderNodeMix"); mix2.data_type = "FLOAT"; mix2.inputs["Factor"].default_value = 0.4
        nt.links.new(off.outputs[0], mix2.inputs["A"]); nt.links.new(mid.outputs["Fac"], mix2.inputs["B"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")  # deeper shade, the lawn's green, sunny light green
        ramp.color_ramp.elements[0].color = hexc("#2F8727"); ramp.color_ramp.elements[0].position = 0.3
        ramp.color_ramp.elements[1].color = hexc(c2); ramp.color_ramp.elements[1].position = 0.7
        e = ramp.color_ramp.elements.new(0.5); e.color = hexc(c1)
        nt.links.new(mix2.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3; bump.inputs["Distance"].default_value = 0.02
        nt.links.new(fine.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
        m.diffuse_color = hexc(c1)
        _MATS[key] = m
        return m

    def sky(self, n, top="#45AEFF", sun=True, clouds=True, low=None):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 40, 120), rotation=(math.pi / 2, 0, 0))
        m_ = self.sky_mat(low or top, top)
        self.sky_top[n] = top  # Dec 9: deep blue above, light at the horizon
        o = _new(bpy.context.object, n + "_sky", None, m_)
        o.scale = (240, 400, 1)  # tall enough that low camera angles never see past its top edge
        if sun:
            ball(n + "_sun", 2.2, (16, 38, 17), (1, 1, 1), None, mat("#FFD23F", 0.5, emit=2.2))  # Dec 14: a yellow sun (emit 6 burnt to a pale disc)
        if clouds:
            r = random.Random(41)
            for i in range(9):
                if i < 5:
                    self.cloud(f"{n}_cl{i}", -24 + i * 12 + self.rng.uniform(-3, 3), 34, 11 + self.rng.uniform(-2, 4), 2.0)
                else:  # 20 Dec: high clouds too: in a low Short half the picture was one empty sheet of dark blue
                    keep, self.rng = self.rng, r
                    self.cloud(f"{n}_cl{i}", -17 + (i - 5) * 11.5 + r.uniform(-2, 2), 35, 22 + (i % 2) * 8 + r.uniform(-1, 1), 2.3)
                    self.rng = keep
                self.__dict__.setdefault("drift", {}).setdefault(n, []).extend((o_, o_.location.x) for o_ in (bpy.data.objects[f"{n}_cl{i}_c{k}"] for k in range(7)))

    @staticmethod
    def sky_mat(low, top, strength=1.2):
        """Dec 10: the sky panel only glows (horizon light -> deep blue above). It used to be lit by the sun as well,
        and with the few samples the daily render can afford the denoiser left dark blue blotches in the sky."""
        key = ("sky", low, top, strength)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("sky")
        m.use_nodes = True
        nt = m.node_tree
        for n_ in list(nt.nodes):
            nt.nodes.remove(n_)
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 30.0  # world height on the panel
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexc(low); ramp.color_ramp.elements[1].color = hexc(top)
        ramp.color_ramp.elements[1].position = 0.8
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = strength
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])  # (the old lit panel read Y, its depth: one flat colour)
        nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        m.diffuse_color = hexc(top)
        _MATS[key] = m
        return m

    def path(self, n, x, w, y0=-14.0, y1=26.0):
        """Dec 15: a garden path with soft, wavy edges that runs on past the camera (it was a plank-like box that
        stopped in a straight line in front of the children)."""
        N = 320
        vs, fs = [], []
        ph = self.rng.uniform(0, 6)
        for j in range(N + 1):
            y = y0 + (y1 - y0) * j / N
            for sd in (-1, 1):
                wob = 0.11 * math.sin(y * 1.7 + ph + sd * 2.1) + 0.06 * math.sin(y * 4.3 + ph * 2 + sd)
                vs.append((x + sd * (w / 2 + wob), y, 0.008))
        for j in range(N):
            a = 2 * j
            fs.append((a, a + 1, a + 3, a + 2))
        me = bpy.data.meshes.new(n); me.from_pydata(vs, [], fs); me.update()
        o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o)
        me.materials.append(self.path_mat())
        return o

    def grass_tufts(self, n, count, area, avoid=(), seed=0):
        """Dec 15: real blades of grass standing on the lawn (tufts, thicker along the paths' edges), like the official
        picture. One small mesh shared by every tuft. avoid: (x0, x1) strips left bare (paths)."""
        if not hasattr(self, "_tuft"):
            r = random.Random(41)
            vs, fs, nr = [], [], []
            for _ in range(34):
                a, d = r.uniform(0, math.tau), min(0.26, abs(r.gauss(0, 0.15)))
                bx, by = math.cos(a) * d * 1.5, math.sin(a) * d
                h = r.uniform(0.11, 0.2) * (1.15 - d)
                la = r.uniform(0, math.tau); lean = r.uniform(0.02, 0.09)
                wa = r.uniform(-0.7, 0.7); w = r.uniform(0.011, 0.019)
                dx, dy = math.cos(wa) * w, math.sin(wa) * w
                mx, my = bx + math.cos(la) * lean * 0.35, by + math.sin(la) * lean * 0.35
                i0 = len(vs)
                vs += [(bx - dx, by - dy, 0), (bx + dx, by + dy, 0), (mx + dx * 0.7, my + dy * 0.7, h * 0.6), (mx - dx * 0.7, my - dy * 0.7, h * 0.6),
                       (bx + math.cos(la) * lean, by + math.sin(la) * lean, h)]
                fs += [(i0, i0 + 1, i0 + 2, i0 + 3), (i0 + 3, i0 + 2, i0 + 4)]
                nr += [(0.0, -0.35, 0.94)] * 5  # lit like the lawn they stand on
            me = bpy.data.meshes.new("tuft"); me.from_pydata(vs, [], fs)
            me.polygons.foreach_set("use_smooth", [True] * len(fs)); me.update()
            me.normals_split_custom_set_from_vertices(nr)
            m = bpy.data.materials.new("tuft"); m.use_nodes = True
            nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
            geo = nt.nodes.new("ShaderNodeNewGeometry"); ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].color = hexc("#338426"); ramp.color_ramp.elements[1].color = hexc("#86BE40")
            nt.links.new(geo.outputs["Random Per Island"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
            nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.12
            no_light(m); me.materials.append(m)
            self._tuft = me
        r = random.Random(900 + seed)  # its own dice: the flowers and trees stay where they were
        for k in range(count):
            for _ in range(8):
                x, y = r.uniform(area[0], area[1]), r.uniform(area[2], area[3])
                if avoid and r.random() < 0.4:  # along the edge of a path
                    a = r.choice(avoid); x = r.choice((a[0] - r.uniform(0.18, 0.4), a[1] + r.uniform(0.18, 0.4)))
                if not any(a[0] < x < a[1] for a in avoid):
                    o = inst(f"{n}_{k}", self._tuft, (x, y, 0), r.uniform(-0.4, 0.4), r.uniform(0.7, 1.25))
                    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False  # thin blades: only seen, never in the light's way (render time)
                    break

    def stones(self, n, x, y0, y1, count=14):
        """Little rounded stones along the edge of a path (the official picture has them)."""
        if not hasattr(self, "_stone"):
            self._stone = parts_mesh("stone", [("ball", (0, 0, 0), (1.0, 0.8, 0.45), 0, 0.0)], [tex_mat("#B9AE9E", "#D8CFC2", 4.0, 0.85)], seg=(14, 9))
        for k in range(count):
            y = y0 + (y1 - y0) * (k + self.rng.uniform(0.0, 0.6)) / count
            inst(f"{n}_st{k}", self._stone, (x + self.rng.uniform(-0.15, 0.15), y, 0.02), self.rng.uniform(0, math.tau), self.rng.uniform(0.12, 0.24))

    def hills(self, n, c1="#8CCB4A", c2="#6DB83E"):
        for i in range(6):
            ball(f"{n}_hill{i}", 1, (-30 + i * 12, 28, -2), (11, 4, 4.2 + self.rng.uniform(0, 1.5)), None, mat(c1 if i % 2 else c2, 0.9), seg=24)

    FLOWER_COLS = ("#FF4F9A", "#FFD21F", "#FFFFFF", "#A86BFF", "#FF7A2E", "#FF3B4E", "#5FA8FF")

    def flower_mesh(self, col):
        """A real little flower (5 petals around a yellow centre, on a stem with two leaves), shared by all flowers of
        that colour. It faces the camera a little (it is tilted when placed)."""
        if not hasattr(self, "_fm"):
            self._fm = {}
        if col not in self._fm:
            centre = "#FFB400" if col != "#FFD21F" else "#E8590C"
            parts = [("ball", (0, 0, 0), (0.045, 0.045, 0.03), 1, 0.0)]
            for k in range(5):
                a = k / 5 * math.tau
                parts.append(("ball", (math.cos(a) * 0.065, math.sin(a) * 0.065, -0.005), (0.06, 0.036, 0.016), 0, a))
            parts += [("box", (0, 0.06, -0.16), (0.008, 0.008, 0.16), 2, 0.0),
                      ("ball", (0.05, 0.08, -0.22), (0.06, 0.02, 0.016), 2, (0.0, -0.5, 0.0)),
                      ("ball", (-0.05, 0.08, -0.17), (0.06, 0.02, 0.016), 2, (0.0, 0.5, 0.0))]
            self._fm[col] = parts_mesh("flower_" + col, parts, [mat(col, 0.55, sheen=0.3), mat(centre, 0.6), mat("#3E9B35", 0.7)])
        return self._fm[col]

    def flowers(self, n, count=110, area=(-9, 9, -2.5, 3), path=True):  # owner: colourful
        """Dec 9: real flowers in little clumps (the reference picture is full of them), not coloured pebbles."""
        cols = self.FLOWER_COLS
        i = 0
        for c in range(count // 5):
            x, y = self.rng.uniform(area[0], area[1]), self.rng.uniform(area[2], area[3])
            if (abs(x) < 5.5 and -1.5 < y < 1.2) or (path and abs(x) < 1.8):  # not where the kids stand, not on the path
                continue
            col = cols[c % len(cols)]
            if not hasattr(self, "_clump"):  # Dec 15: a little cushion of leaves: the flowers used to hover over the grass
                self._clump = parts_mesh("clump", [("ball", (dx, dy, 0.0), (0.2, 0.16, 0.15), 0, 0.0) for dx, dy in ((-0.2, 0), (0.2, 0.04), (0, -0.08), (0, 0.1))],
                                         [tex_mat("#2F8F35", "#5BBF45", 5.0, 0.8)], seg=(10, 7))
            inst(f"{n}_cl{c}", self._clump, (x, y + 0.08, 0.05), (c * 1.7) % 3.0, 1.15)
            for k in range(self.rng.randint(3, 6)):
                inst(f"{n}_fl{i}", self.flower_mesh(col), (x + self.rng.uniform(-0.35, 0.35), y + self.rng.uniform(-0.25, 0.25), 0.3 + self.rng.uniform(-0.06, 0.08)),
                     self.rng.uniform(-0.5, 0.5), self.rng.uniform(1.1, 1.6), rx=1.0)
                i += 1

    def flower_bed(self, n, x0, x1, y, depth=0.8, density=9.0):
        """A bed of leafy mounds covered in flowers of many colours (along a fence or a house)."""
        if not hasattr(self, "_mound"):
            self._mound = parts_mesh("mound", [("ball", (dx, dy, 0.0), (0.42, 0.34, 0.3), 0, 0.0) for dx, dy in ((-0.3, 0), (0.3, 0.05), (0, -0.12), (0, 0.15))],
                                     [tex_mat("#2F8F35", "#5BBF45", 3.0, 0.8)])
        k = 0
        x = x0
        while x < x1:
            inst(f"{n}_md{k}", self._mound, (x, y + self.rng.uniform(-0.1, 0.1), 0.12), self.rng.uniform(0, 3), self.rng.uniform(0.8, 1.15))
            x += self.rng.uniform(0.6, 0.85)
            k += 1
        for j in range(int((x1 - x0) * density)):
            col = self.rng.choice(self.FLOWER_COLS)
            inst(f"{n}_bf{j}", self.flower_mesh(col), (self.rng.uniform(x0, x1), y + self.rng.uniform(-depth / 2, depth / 2) - 0.15, self.rng.uniform(0.42, 0.62)),
                 self.rng.uniform(-0.6, 0.6), self.rng.uniform(1.2, 1.7), rx=self.rng.uniform(0.8, 1.2))

    def fence(self, n, x0, x1, y, h=1.1, gap=None):
        """A warm wooden picket fence like the one in the official picture (gap: (a, b) left open for a path)."""
        if not hasattr(self, "_picket"):
            wood = tex_mat("#C98A4B", "#E0A764", 9.0, 0.75)
            self._picket = parts_mesh("picket", [("box", (0, 0, 0.5), (0.075, 0.035, 0.5), 0, 0.0),
                                                 ("box", (0, 0, 1.0), (0.053, 0.035, 0.053), 0, (0.0, math.pi / 4, 0.0))], [wood])
            self._rail = parts_mesh("rail", [("box", (0.5, 0, 0), (0.5, 0.03, 0.05), 0, 0.0)], [wood])
        x, k = x0, 0
        while x <= x1:
            if not (gap and gap[0] < x < gap[1]):
                inst(f"{n}_pk{k}", self._picket, (x, y, 0), 0.0, h)
            x += 0.26
            k += 1
        segs = [(x0, x1)] if not gap else [(x0, gap[0]), (gap[1], x1)]
        for j, (a, b) in enumerate(segs):
            for zz in (0.35, 0.78):
                o = inst(f"{n}_rl{j}_{zz}", self._rail, (a - 0.05, y + 0.05, zz * h))
                o.scale = (b - a + 0.1, 1, 1)

    def cottage(self, n, x, y, w=8.0, h=3.6):
        """A small cottage (peach walls, terracotta tiled roof, wooden window and door, a hanging basket of flowers)."""
        box(n + "_wall", (w, 3.0, h), (x, y + 1.5, h / 2), None, tex_mat("#F7C796", "#F2B882", 1.2, 0.9), bevel=0.05)
        tiles = bpy.data.materials.new(n + "_tiles"); tiles.use_nodes = True
        nt = tiles.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.7
        tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexBrick")  # Dec 15: rows of single tiles
        wv.offset = 0.5; wv.inputs["Scale"].default_value = 1.0; wv.inputs["Brick Width"].default_value = 0.42; wv.inputs["Row Height"].default_value = 0.27
        wv.inputs["Mortar Size"].default_value = 0.022; wv.inputs["Mortar Smooth"].default_value = 0.6; wv.inputs["Bias"].default_value = 0.0
        wv.inputs["Color1"].default_value = (0.35,) * 3 + (1,); wv.inputs["Color2"].default_value = (1, 1, 1, 1); wv.inputs["Mortar"].default_value = (0, 0, 0, 1)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexc("#8E3420"); ramp.color_ramp.elements[1].color = hexc("#E0683E")
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.15  # no dark underside from low angles
        no_light(tiles)
        box(n + "_roof", (w + 0.9, 2.4, 0.18), (x, y + 0.6, h + 0.6), None, tiles, bevel=0.03, rot=(0.55, 0, 0))
        box(n + "_beam", (w + 0.9, 0.25, 0.22), (x, y - 0.75, h + 0.05), None, mat("#8A5530", 0.7), bevel=0.03)
        wood = mat("#9A6234", 0.6)
        for wx in (x - w * 0.28, x + w * 0.22):
            box(n + f"_win{wx:.1f}", (1.5, 0.12, 1.4), (wx, y - 0.02, h * 0.55), None, wood, bevel=0.03)
            box(n + f"_glass{wx:.1f}", (1.24, 0.1, 1.16), (wx, y - 0.06, h * 0.55), None, mat("#5FA8E8", 0.1, emit=0.25, coat=1.0), bevel=0)
            box(n + f"_bar{wx:.1f}", (0.06, 0.13, 1.2), (wx, y - 0.08, h * 0.55), None, wood, bevel=0)
            box(n + f"_sill{wx:.1f}", (1.7, 0.3, 0.1), (wx, y - 0.15, h * 0.55 - 0.75), None, wood, bevel=0.02)
            # 20 Dec: shutters and a box of flowers at every window (it was a bare wall, and it stands in nearly every video)
            for sd in (-1, 1):
                box(n + f"_shut{wx:.1f}{sd}", (0.40, 0.08, 1.42), (wx + sd * 0.98, y - 0.05, h * 0.55), None, mat("#2FBFB0", 0.6), bevel=0.03)
                for k in range(5):
                    box(n + f"_slat{wx:.1f}{sd}{k}", (0.28, 0.04, 0.08), (wx + sd * 0.98, y - 0.10, h * 0.55 - 0.48 + k * 0.24), None, mat("#7FE5D8", 0.6), bevel=0.01)
            box(n + f"_fbox{wx:.1f}", (1.5, 0.34, 0.28), (wx, y - 0.26, h * 0.55 - 0.94), None, mat("#FFFFFF", 0.6), bevel=0.04)
            for k in range(9):
                inst(n + f"_fbf{wx:.1f}{k}", self.flower_mesh(self.FLOWER_COLS[k % len(self.FLOWER_COLS)]), (wx - 0.62 + k * 0.155, y - 0.34 - 0.08 * (k % 2), h * 0.55 - 0.62 + 0.09 * (k % 2)), 0.3 * ((k % 3) - 1), 1.45, rx=1.1)
        # an arched pink door in a white frame with a little heart, roses climbing round it
        dx, white, pink = x - 0.1, mat("#FFFDF5", 0.6), mat("#FF6B9E", 0.5, coat=0.3)
        cyl(n + "_arch", 0.74, 0.1, (dx, y + 0.02, 1.72), None, white, rot=(math.pi / 2, 0, 0), verts=36)
        box(n + "_dframe", (1.48, 0.1, 1.72), (dx, y + 0.014, 0.86), None, white, bevel=0)
        cyl(n + "_archd", 0.60, 0.12, (dx, y, 1.72), None, pink, rot=(math.pi / 2, 0, 0), verts=36)
        box(n + "_door", (1.2, 0.12, 1.72), (dx, y - 0.006, 0.86), None, pink, bevel=0)
        for k in (-1, 0, 1):
            box(f"{n}_dline{k}", (0.025, 0.02, 1.9), (dx + k * 0.3, y - 0.07, 0.95), None, mat("#E04E84", 0.6), bevel=0)
        for q in (-1, 1):
            ball(f"{n}_heart{q}", 0.13, (dx + q * 0.085, y - 0.08, 1.72), (1, 0.3, 1), None, white, seg=14)
        cone(n + "_heartc", 0.185, 0.27, (dx, y - 0.085, 1.545), None, white, rot=(math.pi, 0, 0))
        ball(n + "_knob", 0.06, (dx + 0.45, y - 0.12, 1.0), (1, 1, 1), None, mat("#FFD43B", 0.3, metal=0.6), seg=10)
        leaf = tex_mat("#2F8F35", "#5BBF45", 5.0, 0.8)
        r = random.Random(9)
        vine = [(-0.86, z_) for z_ in (0.5, 0.8, 1.1, 1.4, 1.7)] + [(-0.86 * math.cos(a), 1.74 + 0.88 * math.sin(a)) for a in (j / 11 * math.pi for j in range(12))] + [(0.86, z_) for z_ in (1.4, 1.1, 0.8, 0.5)]
        for k, (vx, vz) in enumerate(vine):
            ball(f"{n}_vl{k}", r.uniform(0.13, 0.19), (dx + vx + r.uniform(-.04, .04), y - 0.08, vz), (1, 0.6, 0.9), None, leaf, seg=10)
            inst(f"{n}_vf{k}", self.flower_mesh(("#FF4F9A", "#FFFFFF", "#FF8FC0")[k % 3]), (dx + vx + r.uniform(-.08, .08), y - 0.22, vz + r.uniform(-.05, .05)), r.uniform(-.5, .5), 1.35, rx=1.3)
        # a dormer with a round window over the door, a chimney
        gx, gy, gz = dx, y - 0.35, h + 0.18
        wall = tex_mat("#FFD9A8", "#FBCB92", 1.2, 0.9)
        me = bpy.data.meshes.new(n + "_dormer")
        a_, rh = 0.95, 0.85
        me.from_pydata([(gx - a_, gy, gz), (gx + a_, gy, gz), (gx + a_, gy, gz + .62), (gx, gy, gz + .62 + rh), (gx - a_, gy, gz + .62),
                        (gx - a_, gy + 2.2, gz), (gx + a_, gy + 2.2, gz), (gx + a_, gy + 2.2, gz + .62), (gx, gy + 2.2, gz + .62 + rh), (gx - a_, gy + 2.2, gz + .62)], [],
                       [(0, 1, 2, 3, 4), (1, 6, 7, 2), (0, 4, 9, 5)])
        me.materials.append(wall)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new(me.name, me))
        sl, an = math.hypot(a_, rh) + 0.28, math.atan2(rh, a_)
        for sd in (-1, 1):
            cx, cz = sd * (a_ / 2 + .07), gz + .62 + rh / 2 + .02
            box(f"{n}_droof{sd}", (sl, 2.6, 0.12), (gx + cx, gy + 1.0, cz), None, tiles, bevel=0.03, rot=(0, sd * an, 0))
            box(f"{n}_dedge{sd}", (sl, 0.10, 0.17), (gx + cx, gy - .30, cz), None, white, bevel=0.03, rot=(0, sd * an, 0))
        cyl(n + "_dwf", 0.34, 0.1, (gx, gy - 0.02, gz + .66), None, white, rot=(math.pi / 2, 0, 0), verts=28)
        cyl(n + "_dwg", 0.26, 0.12, (gx, gy - 0.03, gz + .66), None, mat("#5FA8E8", 0.1, emit=0.25, coat=1.0), rot=(math.pi / 2, 0, 0), verts=28)
        box(n + "_dwb", (0.04, 0.14, 0.54), (gx, gy - 0.04, gz + .66), None, white, bevel=0)
        box(n + "_dwc", (0.54, 0.14, 0.04), (gx, gy - 0.036, gz + .66), None, white, bevel=0)
        box(n + "_chim", (0.62, 0.62, 1.5), (x + w * 0.30, y + 1.1, h + 1.25), None, tex_mat("#E58A63", "#D9734C", 3.0, 0.9), bevel=0.03)
        box(n + "_chimt", (0.78, 0.78, 0.16), (x + w * 0.30, y + 1.1, h + 2.0), None, white, bevel=0.03)
        # hanging basket
        bx = x + w * 0.5 - 0.6
        cyl(n + "_rope", 0.015, 0.7, (bx, y - 0.6, h - 0.1), None, mat("#6B4A2E", 0.8))
        cyl(n + "_basket", 0.32, 0.3, (bx, y - 0.6, h - 0.6), None, mat("#F3E7D3", 0.7), r2=0.2)
        for j in range(9):
            a = j / 9 * math.tau
            inst(f"{n}_hb{j}", self.flower_mesh(("#FF4F9A", "#A86BFF", "#FFFFFF")[j % 3]), (bx + math.cos(a) * 0.25, y - 0.65 + math.sin(a) * 0.15, h - 0.35),
                 a, 1.4, rx=1.1)
        box(n + "_step", (1.6, 0.5, 0.18), (x - 0.1, y - 0.3, 0.09), None, mat("#C9C2B8", 0.9), bevel=0.03)

    def signboard(self, n, x, y, w=2.6, h=1.5, z=1.25, text=("Bubu", "Toons")):
        """Dec 14: a wooden name board on two posts, like the "Munna & Mama" board in the official picture: warm planks,
        the channel's name in big pink and blue letters with white edges, little red hearts, a vine of flowers on top."""
        import tempfile
        W_, H_ = 640, int(640 * h / w)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
        ctx = cairo.Context(surf)
        r = random.Random(5)
        rows = 4
        for k in range(rows):  # planks: two shades of honey wood, dark seams, a little grain
            c = (0.86, 0.62, 0.36) if k % 2 else (0.92, 0.7, 0.42)
            ctx.set_source_rgb(*c); ctx.rectangle(0, k * H_ / rows, W_, H_ / rows); ctx.fill()
            for _ in range(14):
                yy = k * H_ / rows + r.uniform(4, H_ / rows - 4)
                ctx.set_source_rgba(0.55, 0.35, 0.18, 0.18); ctx.set_line_width(r.uniform(1, 2.5))
                ctx.move_to(r.uniform(0, W_ * 0.3), yy); ctx.curve_to(W_ * 0.4, yy + r.uniform(-4, 4), W_ * 0.6, yy + r.uniform(-4, 4), r.uniform(W_ * 0.7, W_), yy); ctx.stroke()
            ctx.set_source_rgb(0.5, 0.31, 0.15); ctx.rectangle(0, (k + 1) * H_ / rows - 2, W_, 4); ctx.fill()
        ctx.set_source_rgb(0.45, 0.27, 0.12); ctx.set_line_width(14); ctx.rectangle(0, 0, W_, H_); ctx.stroke()
        cols = ((1.0, 0.31, 0.6), (0.16, 0.5, 1.0))
        for k, word in enumerate(text):
            size = H_ * 0.34
            ctx.select_font_face("Archivo Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
            e = ctx.text_extents(word)
            ctx.move_to(W_ / 2 - e.width / 2 - e.x_bearing, H_ * (0.42 + k * 0.4))
            ctx.text_path(word); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(size * 0.2); ctx.stroke_preserve()
            ctx.set_source_rgb(*cols[k % 2]); ctx.fill()

        def heart(cx, cy, sz):
            ctx.move_to(cx, cy + sz * 0.35)
            ctx.curve_to(cx - sz * 1.1, cy - sz * 0.4, cx - sz * 0.4, cy - sz * 1.1, cx, cy - sz * 0.45)
            ctx.curve_to(cx + sz * 0.4, cy - sz * 1.1, cx + sz * 1.1, cy - sz * 0.4, cx, cy + sz * 0.35)
            ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(sz * 0.25); ctx.stroke_preserve()
            ctx.set_source_rgb(0.93, 0.15, 0.25); ctx.fill()
        heart(W_ * 0.1, H_ * 0.62, H_ * 0.08); heart(W_ * 0.9, H_ * 0.3, H_ * 0.08)
        path = os.path.join(tempfile.mkdtemp(prefix="sign_"), "sign.png")
        surf.write_to_png(path)
        m = bpy.data.materials.new(n + "_sign"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path)
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.12  # readable in the shade
        no_light(m)
        wood = tex_mat("#8A5530", "#A86B3C", 9.0, 0.8)
        for side in (-1, 1):
            box(f"{n}_post{side}", (0.16, 0.16, z + h + 0.1), (x + side * (w / 2 - 0.25), y + 0.06, (z + h + 0.1) / 2), None, wood, bevel=0.02)
        box(n + "_back", (w + 0.1, 0.1, h + 0.1), (x, y + 0.02, z + h / 2), None, wood, bevel=0.02)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y - 0.035, z + h / 2), rotation=(math.pi / 2, 0, 0))
        o = _new(bpy.context.object, n + "_face", None, m); o.scale = (w, h, 1)
        for j in range(9):  # a little vine of flowers along the top
            inst(f"{n}_vf{j}", self.flower_mesh(self.FLOWER_COLS[j % len(self.FLOWER_COLS)]),
                 (x - w / 2 + 0.15 + j * (w - 0.3) / 8, y - 0.08, z + h + 0.06 + (j % 2) * 0.05), 0.0, 1.3, rx=1.2)

    @staticmethod
    def wallpaper(base, stripe, key):
        """studio-v2: soft vertical wallpaper stripes instead of a flat painted wall."""
        name = f"wp_{key}_{base}_{stripe}"
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = bpy.data.materials.new(name); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.85
        tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
        wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 3.0
        wv.inputs["Distortion"].default_value = 0.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hexc(base); ramp.color_ramp.elements[1].color = hexc(stripe)
        ramp.color_ramp.elements[0].position = 0.55; ramp.color_ramp.elements[1].position = 0.6
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
        m.diffuse_color = hexc(base)
        return m

    @staticmethod
    def dots_wallpaper(base, cols, key, size=(30.0, 16.0), per_m=0.62, r=0.19):
        """27 Dec: a party wallpaper of round confetti dots in many colours on the wall's own colour (the party room was pink
        stripes on pink: close shots showed one bare pink wall). Voronoi cells: one dot in each, its colour from the palette."""
        name = f"wpd_{key}_{base}"
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = bpy.data.materials.new(name); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        b.inputs["Roughness"].default_value = 0.85
        N, K = nt.nodes.new, nt.links.new
        tc, mp = N("ShaderNodeTexCoord"), N("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (size[0] * per_m, size[1] * per_m, 1.0)  # (the plane is scaled: metres, round dots)
        vo = N("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.inputs["Randomness"].default_value = 0.55
        K(tc.outputs["Object"], mp.inputs["Vector"]); K(mp.outputs["Vector"], vo.inputs["Vector"])
        pal = N("ShaderNodeValToRGB"); pal.color_ramp.interpolation = "CONSTANT"
        els = pal.color_ramp.elements
        while len(els) < len(cols):
            els.new(0.5)
        for i, c in enumerate(cols):
            els[i].position = i / len(cols); els[i].color = hexc(c)
        sep = N("ShaderNodeSeparateColor"); K(vo.outputs["Color"], sep.inputs[0]); K(sep.outputs[0], pal.inputs["Fac"])
        dot = N("ShaderNodeMath"); dot.operation = "LESS_THAN"; dot.inputs[1].default_value = r * per_m * 1.25
        K(vo.outputs["Distance"], dot.inputs[0])
        mix = N("ShaderNodeMix"); mix.data_type = "RGBA"
        K(dot.outputs[0], mix.inputs["Factor"]); mix.inputs["A"].default_value = hexc(base); K(pal.outputs["Color"], mix.inputs["B"])
        K(mix.outputs["Result"], b.inputs["Base Color"])
        m.diffuse_color = hexc(base)
        return m

    def room(self, n, wall, floor, window=True, sky="#8FD3FF", shelf=True):
        self.ground(n + "_floor", floor, 40, color2=FLOOR2.get(floor), planks=floor in FLOOR2)  # Dec 13: wooden planks
        WALLS = {"#F3E2C7": ("#B9E98A", "#CDF2A2", "#FF7A59"), "#FFF3DC": ("#FFD95E", "#FFCB3D", "#FF8A3D"),  # living (26 Dec: fresh leaf green and a coral lower wall; it was peach like the kitchen, one warm orange room after another), kitchen (25 Dec: sunny yellow; the pale mint was the least colourful room)
                 "#E7F0D9": ("#FFE9A8", "#FFDF8A", "#4FB3A5"),  # school (16 Dec: sunny yellow and teal)
                 "#D8F3FF": ("#86E2EE", "#6FD8E8", "#1E98C6"),  # bathroom (21 Dec: aqua; it was a pale grey-blue. 26 Dec: a deeper aqua, the palest set of all)
                 "#FFD6E8": ("#FFB2D3", "#FFA9CB", "#E0569A"), "#DCEBFF": ("#C7AEFF", "#B596FF", "#7B52D6")}  # party (27 Dec: a little deeper pink under the confetti dots), bedroom (Dec 10: richer still; Dec 14: bedroom lilac, the pale blue looked grey in the warm room light)
        base, stripe, dado = WALLS.get(wall, (wall, wall, "#C98B52"))
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.2, 8), rotation=(math.pi / 2, 0, 0))
        paper = self.dots_wallpaper(base, ("#FFFFFF", "#FFD43B", "#4AA3FF", "#3EC98A", "#B98CFF", "#FF7A59"), n) if wall in PARTY_WALLS else self.wallpaper(base, stripe, n)
        o = _new(bpy.context.object, n + "_wall", None, paper); o.scale = (30, 16, 1)  # Dec 9: taller, low angles never see over it
        # a coloured lower wall with a wooden rail, a ceiling lamp glow and a shelf of colourful books: a lived-in home
        box(n + "_dado", (30, 0.04, 1.3), (0, 3.17, 0.65), None, mat(dado, 0.8), bevel=0)
        box(n + "_rail", (30, 0.1, 0.08), (0, 3.13, 1.32), None, mat("#FFFFFF", 0.5), bevel=0.02)
        if shelf:
            box(n + "_shelf", (2.2, 0.35, 0.08), (-1.2, 3.0, 3.0), None, mat("#8A5A2B", 0.6), bevel=0.02)
            for k, c in enumerate(("#E63946", "#F4A261", "#2A9D8F", "#457B9D", "#FFB703", "#9B5DE5")):
                box(f"{n}_book{k}", (0.16, 0.26, 0.42 + (k % 3) * 0.06), (-2.0 + k * 0.22, 3.0, 3.25 + (k % 3) * 0.03), None, mat(c, 0.6), bevel=0.01)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.18, 0.25), rotation=(math.pi / 2, 0, 0))
        o = _new(bpy.context.object, n + "_skirt", None, mat("#FFFFFF", 0.6)); o.scale = (30, 0.5, 1)
        for side in (-1, 1):  # side walls
            bpy.ops.mesh.primitive_plane_add(size=1, location=(side * 9.5, -3, 8), rotation=(math.pi / 2, 0, math.pi / 2))
            o = _new(bpy.context.object, f"{n}_side{side}", None, mat(base, 0.9)); o.scale = (14, 16, 1)
        self.rug(n + "_rug", 0.0, 0.6)
        if not n.startswith(("school", "party")):
            self.garland(n)
        # two little framed pictures on the wall (a sun, a flower): colour at the kids' head height
        for k, (fx, c1, c2) in enumerate(((-4.6, "#FFD23F", "#7FD3FF"), (5.6, "#FF5FA2", "#9EE29A"))):
            if k == 0 and n.startswith("school"):  # (the blackboard hangs there)
                continue
            box(f"{n}_frame{k}", (1.0, 0.08, 0.8), (fx, 3.12, 2.6), None, mat("#FFFFFF", 0.4), bevel=0.02)
            box(f"{n}_pic{k}", (0.82, 0.06, 0.62), (fx, 3.08, 2.6), None, mat(c2, 0.6, emit=0.15), bevel=0)
            ball(f"{n}_picdot{k}", 0.17, (fx, 3.04, 2.62), (1, 0.25, 1), None, mat(c1, 0.5, emit=0.25), seg=16)
        if window:
            box(n + "_winframe", (2.4, 0.12, 1.9), (2.6, 3.15, 3.4), None, mat("#FFFFFF", 0.4), bevel=0.03)
            box(n + "_winglass", (2.1, 0.1, 1.6), (2.6, 3.1, 3.4), None, self.window_view(sky), bevel=0)  # Dec 14: a garden outside
            box(n + "_winbar", (0.08, 0.14, 1.7), (2.6, 3.07, 3.4), None, mat("#FFFFFF", 0.4), bevel=0)
            box(n + "_winbar2", (2.2, 0.14, 0.08), (2.6, 3.076, 3.4), None, mat("#FFFFFF", 0.4), bevel=0)
            for side in (-1, 1):  # curtains
                box(f"{n}_curtain{side}", (0.55, 0.1, 2.5), (2.6 + side * 1.45, 3.02, 3.2), None, mat("#F25C8A", 0.9, sheen=0.6), bevel=0.08)
            # Dec 14: a window sill with three little pots of flowers (colour at the window, like a real home)
            box(n + "_sill", (2.7, 0.35, 0.08), (2.6, 2.98, 2.42), None, mat("#FFFFFF", 0.5), bevel=0.02)
            for k, (px, col) in enumerate(((1.95, "#FF4F9A"), (2.6, "#FFD21F"), (3.25, "#A86BFF"))):
                self.flower_pot(f"{n}_wp{k}", px, 2.95, 2.46, col, 0.55)

    @staticmethod
    def window_view(sky="#8FD3FF"):
        """Dec 14: what you see through a window: a bright sky over a bumpy line of green treetops (the glass used to
        be one flat pale-blue light). Only glows, so it costs nothing to light."""
        key = ("winview", sky)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("winview"); m.use_nodes = True
        nt = m.node_tree
        for n_ in list(nt.nodes):
            nt.nodes.remove(n_)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        skr = nt.nodes.new("ShaderNodeValToRGB")
        skr.color_ramp.elements[0].color = hexc("#D9F1FF"); skr.color_ramp.elements[0].position = 0.35
        skr.color_ramp.elements[1].color = hexc(_shade(sky, 0.78))
        nt.links.new(sep.outputs["Z"], skr.inputs["Fac"])
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (6.0, 0.0, 0.0)
        nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0; nz.inputs["Detail"].default_value = 2.0
        nt.links.new(mp.outputs["Vector"], nz.inputs["Vector"])
        line = nt.nodes.new("ShaderNodeMath"); line.operation = "MULTIPLY_ADD"; line.inputs[1].default_value = 0.3; line.inputs[2].default_value = 0.22
        nt.links.new(nz.outputs["Fac"], line.inputs[0])
        diff = nt.nodes.new("ShaderNodeMath"); diff.operation = "SUBTRACT"
        nt.links.new(line.outputs[0], diff.inputs[0]); nt.links.new(sep.outputs["Z"], diff.inputs[1])
        mask = nt.nodes.new("ShaderNodeMapRange"); mask.inputs["From Min"].default_value = -0.01; mask.inputs["From Max"].default_value = 0.01
        nt.links.new(diff.outputs[0], mask.inputs["Value"])
        lf = nt.nodes.new("ShaderNodeTexNoise"); lf.inputs["Scale"].default_value = 9.0; lf.inputs["Detail"].default_value = 2.0
        nt.links.new(tc.outputs["Generated"], lf.inputs["Vector"])
        gr = nt.nodes.new("ShaderNodeValToRGB")
        gr.color_ramp.elements[0].color = hexc("#2F8F34"); gr.color_ramp.elements[0].position = 0.35
        gr.color_ramp.elements[1].color = hexc("#8ED957"); gr.color_ramp.elements[1].position = 0.65
        nt.links.new(lf.outputs["Fac"], gr.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
        nt.links.new(mask.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(skr.outputs["Color"], _sock(mix.inputs, "A_Color")); nt.links.new(gr.outputs["Color"], _sock(mix.inputs, "B_Color"))
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.1
        nt.links.new(_sock(mix.outputs, "Result_Color"), em.inputs["Color"])
        out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs["Surface"])
        m.diffuse_color = hexc(sky)
        _MATS[key] = m
        return m

    def flower_pot(self, n, x, y, z, col, s=1.0):
        """Dec 14: a little terracotta pot with a bunch of flowers (window sills, shelves, the living room)."""
        cyl(n + "_pot", 0.2 * s, 0.32 * s, (x, y, z + 0.16 * s), None, mat("#D9673B", 0.7), r2=0.14 * s, verts=16)
        ball(n + "_soil", 0.17 * s, (x, y, z + 0.32 * s), (1, 1, 0.35), None, mat("#4E9A4A", 0.8), seg=10)
        for k in range(5):
            a = k / 5 * math.tau
            inst(f"{n}_f{k}", self.flower_mesh(col if k % 2 == 0 else "#FFFFFF"),
                 (x + math.cos(a) * 0.1 * s, y - 0.02 + math.sin(a) * 0.05 * s, z + (0.52 + (k % 2) * 0.08) * s), a * 0.3, 1.5 * s, rx=1.15)

    def rug(self, n, x, y, r=2.3):
        """Dec 10: a round, striped, colourful rug (the floor filled half of every room shot with one plain colour)."""
        key = ("rug",)
        if key not in _MATS:
            m = bpy.data.materials.new("rug"); m.use_nodes = True
            nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.95
            tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave")
            wv.wave_type = "RINGS"; wv.rings_direction = "Z"; wv.wave_profile = "SAW"; wv.inputs["Scale"].default_value = 0.5; wv.inputs["Distortion"].default_value = 0.0
            ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
            cols = ("#FF6FAE", "#FFD23F", "#7FD3FF", "#9EE29A", "#B48CFF")
            ramp.color_ramp.elements[0].color = hexc(cols[0]); ramp.color_ramp.elements[1].position = 0.8; ramp.color_ramp.elements[1].color = hexc(cols[4])
            for j, c in enumerate(cols[1:4]):
                e = ramp.color_ramp.elements.new(0.2 * (j + 1)); e.color = hexc(c)
            nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
            m.diffuse_color = hexc(cols[0]); _MATS[key] = m
        cyl(n, r, 0.02, (x, y, 0.01), None, _MATS[key], verts=48)
        o = bpy.context.object
        o.scale = (1.0, 0.62, 1.0)

    def plant(self, n, x, y):
        cyl(n + "_pot", 0.28, 0.5, (x, y, 0.25), None, mat("#C0643A", 0.7), r2=0.2)
        for k in range(7):
            a = k / 7 * math.tau
            ball(f"{n}_leaf{k}", 0.12, (x + math.cos(a) * 0.22, y + math.sin(a) * 0.22, 0.75 + (k % 2) * 0.15), (1, 1, 2.6), None, mat("#3E8440" if k % 2 else "#55A04E", 0.7), seg=10)

    # places
    # Dec 9: sunny, colourful outdoor places like the owner's official picture (gradient sky, textured grass,
    # wooden fences, flower beds, a cottage)
    SKY_TOP, SKY_LOW = "#2387F7", "#86CFFF"  # Dec 10: a clear blue sky (the glowing panel looked pale with the old pair)
    GRASS, GRASS2 = "#4C9F2C", "#88C243"  # Dec 15: sunny yellow-green like the official picture (was a minty green)
    TREE_TONES = ("green", "blossom", "lime", "green", "dark", "blossom")  # Dec 14: not every tree the same green

    def _meadow(self, n):
        self.ground(n + "_g", self.GRASS, color2=self.GRASS2); self.sky(n, self.SKY_TOP, low=self.SKY_LOW); self.hills(n)
        for i, (x, y) in enumerate(((-6.2, 3.5), (6.5, 4.0), (-10, 9), (11, 10), (-2.5, 14), (3.5, 16))):
            self.tree(f"{n}_t{i}", x, y, 3.6 + (0.8 if y > 8 else 0), tone=self.TREE_TONES[i])
        self.treeline(n + "_tl")
        self.flowers(n, 160); self.grass_tufts(n + "_gt", 260, (-9, 9, -3.2, 6.5), seed=3)
        self.flower_bed(n + "_fb", -12, -4.5, 2.4); self.flower_bed(n + "_fb2", 4.5, 12, 2.6)
        # Dec 13: the middle of the meadow was an empty green sheet behind the kids (every vertical Short): a band of
        # flower mounds and flower clumps behind them, a few bushes, like the flowery garden in the official picture
        self.flower_bed(n + "_fb3", -4.4, 4.4, 4.6, depth=1.0, density=8)
        self.flowers(n + "_mid", 90, (-5, 5, 2.2, 6.5), path=False)
        for i, (x, y, w) in enumerate(((-3.2, 6.6, 1.1), (2.6, 7.0, 1.2), (5.5, 5.4, 0.9))):
            self.bush(f"{n}_bu{i}", x, y, w, flower=self.FLOWER_COLS[i])
        self.life(n, 4, balloons=2)

    def _park(self, n):
        self.ground(n + "_g", self.GRASS, color2=self.GRASS2); self.sky(n, self.SKY_TOP, low=self.SKY_LOW); self.hills(n)
        for i, (x, y) in enumerate(((-6.2, 4.2), (6.5, 4.6), (-10, 9), (11, 10), (-2.5, 14), (3.5, 16))):
            self.tree(f"{n}_t{i}", x, y, 3.6 + (0.8 if y > 8 else 0), tone=self.TREE_TONES[(i + 2) % 6])
        self.treeline(n + "_tl")
        self.flowers(n, 120)
        for side in (-1, 1):
            box(f"{n}_bench{side}", (1.6, 0.5, 0.12), (side * 6.5, 3.2, 0.55), None, mat("#C9803F", 0.7))
            box(f"{n}_bback{side}", (1.6, 0.1, 0.5), (side * 6.5, 3.45, 0.9), None, mat("#C9803F", 0.7))
            for lx in (-0.65, 0.65):
                box(f"{n}_bleg{side}{lx}", (0.08, 0.4, 0.5), (side * 6.5 + lx, 3.2, 0.25), None, mat("#5A3E2B", 0.6), bevel=0.01)
        self.path(n + "_path", 0, 3.0); self.grass_tufts(n + "_gt", 260, (-9, 9, -3.2, 6), avoid=((-1.62, 1.62),), seed=1)
        self.fence(n + "_fn", -14, 14, 2.7, gap=(-1.7, 1.7))
        self.stones(n + "_sl", -1.55, 2.9, 14, 10); self.stones(n + "_sr", 1.55, 2.9, 14, 10)
        self.flower_bed(n + "_fb", -12, -2.2, 2.3, density=7); self.flower_bed(n + "_fb2", 2.2, 12, 2.3, density=7)
        self.signboard(n + "_sign", -6.4, 2.45)
        self.playground(n + "_pg")
        self.life(n, 3, balloons=2)

    def playground(self, n):
        """17 Dec: a slide, a swing and a seesaw in gay colours behind the fence: the park is where most stories happen."""
        red, yel, blu, grn, wht = (mat(c, 0.35, coat=0.4) for c in ("#FF4F5E", "#FFC92E", "#2F9BFF", "#45C463", "#FFFFFF"))
        # slide (left of the path): ladder, platform with a little roof, a wavy chute toward the path
        x, y = -4.3, 5.2
        for sx in (-0.45, 0.45):
            for sy in (-0.45, 0.45):
                cyl(f"{n}_sp{sx}{sy}", 0.06, 3.0, (x + sx, y + sy, 1.5), None, yel, verts=12)
        box(n + "_plat", (1.05, 1.05, 0.1), (x, y, 1.55), None, blu, bevel=0.03)
        cone(n + "_roof", 0.95, 0.75, (x, y, 3.3), None, red)
        for k in range(5):
            cyl(f"{n}_rung{k}", 0.035, 0.9, (x - 0.5, y, 0.3 + k * 0.28), None, wht, rot=(math.pi / 2, 0, 0), verts=10)
        pts = [(x + 0.45 + 2.15 * u, 1.58 - 1.42 * (u * u * (3 - 2 * u)) - 0.04 * math.sin(u * math.pi * 2)) for u in np.linspace(0, 1, 16)]
        for k, (yy0, yy1, dz, m_) in enumerate(((-0.34, 0.34, 0.0, red), (-0.40, -0.32, 0.16, yel), (0.32, 0.40, 0.16, yel))):
            vs, fs = [], []
            for i, (px, pz) in enumerate(pts):
                vs += [(px, y + yy0, pz + dz), (px, y + yy1, pz + dz), (px, y + yy1, pz - 0.07), (px, y + yy0, pz - 0.07)]
                if i:
                    b_ = 4 * (i - 1)
                    fs += [(b_ + q, b_ + (q + 1) % 4, b_ + 4 + (q + 1) % 4, b_ + 4 + q) for q in range(4)]
            fs += [(3, 2, 1, 0), tuple(4 * (len(pts) - 1) + q for q in range(4))]
            me = bpy.data.meshes.new(f"{n}_ch{k}"); me.from_pydata(vs, [], fs); me.materials.append(m_)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(me.name, me))
        # swing (right of the path)
        x = 4.4
        for sx in (-1.25, 1.25):
            for q in (-1, 1):
                cyl(f"{n}_sw{sx}{q}", 0.065, 2.75, (x + sx, y + q * 0.42, 1.3), None, grn, rot=(q * 0.32, 0, 0), verts=12)
        cyl(n + "_bar", 0.07, 2.9, (x, y, 2.6), None, yel, rot=(0, math.pi / 2, 0), verts=14)
        for k, sx in enumerate((-0.6, 0.6)):
            for q in (-0.2, 0.2):
                cyl(f"{n}_rope{k}{q}", 0.018, 1.85, (x + sx + q, y, 1.67), None, wht, verts=8)
            box(f"{n}_seat{k}", (0.52, 0.26, 0.07), (x + sx, y, 0.74), None, (red, blu)[k], bevel=0.03)

    def _garden(self, n):
        self.ground(n + "_g", self.GRASS, color2=self.GRASS2); self.sky(n, self.SKY_TOP, low=self.SKY_LOW, clouds=True); self.hills(n)
        self.cottage(n + "_house", -6.0, 4.2)
        self.path(n + "_path", 1.5, 2.6); self.grass_tufts(n + "_gt", 260, (-9, 9, -3.2, 6), avoid=((0.08, 2.92),), seed=2)
        self.fence(n + "_fn", -1.0, 14, 3.2, gap=(0.2, 2.8))
        self.stones(n + "_sl", 0.15, 3.4, 14, 10); self.stones(n + "_sr", 2.85, 3.4, 14, 10)
        self.flower_bed(n + "_fb", -10.5, -1.5, 3.3, density=8)
        self.flower_bed(n + "_fb2", 3.2, 13, 2.9, density=8)
        self.tree(n + "_t1", 8.5, 4.5, 4.2); self.tree(n + "_t2", 4.5, 9, 4.0, tone="blossom"); self.tree(n + "_t3", 12, 10, 4.4, tone="lime")
        self.tree(n + "_t4", -12, 8, 4.4, tone="blossom"); self.tree(n + "_t5", -3, 12, 4.0, tone="lime")
        self.treeline(n + "_tl")
        self.flowers(n, 90, (-9, 9, -2.5, 2.2))
        self.plant(n + "_p1", -2.2, 2.6)
        self.signboard(n + "_sign", 6.2, 2.9)  # Dec 14: the name board of the official picture
        self.life(n, 4, balloons=1, y=(1.4, 2.3))

    def _jungle(self, n):
        self.ground(n + "_g", "#5E9E48"); self.sky(n, top="#9ED6F5")
        for i in range(14):
            self.tree(f"{n}_t{i}", -20 + i * 3.1 + self.rng.uniform(-0.8, 0.8), 5 + self.rng.uniform(0, 7), self.rng.uniform(3.8, 5.5), dark=i % 2 == 0)
        for i, x in enumerate((-8.5, 8.5)):
            self.tree(f"{n}_n{i}", x, 1.0, 4.5)
        cyl(n + "_pond", 2.2, 0.02, (5.5, 3.5, 0.01), None, mat("#5DA9D6", 0.05, coat=1.0))
        self.bush(n + "_b1", -6, -1.5, 1.3); self.bush(n + "_b2", 6.5, -1.8, 1.2)
        box(n + "_path", (2.6, 30, 0.01), (0, 10, 0.005), None, mat("#B5946A", 0.9), bevel=0)

    def _street(self, n):
        # Dec 9: a sunny, colourful lane (was grey). 16 Dec: real little houses (gable roofs, framed windows with flower boxes,
        # arched doors, striped shop awnings, lamps, street trees, strings of flags) instead of plain coloured boxes
        self.ground(n + "_road", "#D9B98E", color2="#E9CDA4"); self.sky(n, self.SKY_TOP, low=self.SKY_LOW)
        rd = bpy.data.objects[n + "_road"].data  # 24 Dec: a warm brick-paved lane (it was one pale beige sheet)
        rd.materials.clear(); rd.materials.append(self.paving_mat())
        box(n + "_footpath", (40, 2.0, 0.15), (0, 3.2, 0.075), None, tex_mat("#D98B6A", "#E8A07E", 2.0, 0.9), bevel=0.02)
        for j in range(34):  # kerb stones, two colours in turn
            box(f"{n}_kerb{j}", (1.14, 0.2, 0.2), (-19.5 + j * 1.18, 2.12, 0.1), None, mat("#FFF3DA" if j % 2 else "#F2A65A", 0.8), bevel=0.04)
        cols = ("#FFD27A", "#FF9E80", "#8EDDA0", "#FFC2D6", "#C9A8F5", "#7FCBFF")
        white, wood = mat("#FFFDF5", 0.6), mat("#9A6234", 0.6)
        glass = mat("#7CC4F5", 0.1, emit=0.25, coat=1.0)
        front = 4.3
        x, i = -20.0, 0
        while x < 20:
            w, h = self.rng.uniform(3.2, 4.2), self.rng.uniform(3.6, 4.8)
            c, roof = x + w / 2, mat(("#D9653B", "#C94F6A", "#3E7CC9")[i % 3], 0.7)
            box(f"{n}_house{i}", (w, 3.0, h), (c, 5.8, h / 2), None, tex_mat(cols[i % len(cols)], _shade(cols[i % len(cols)], 0.93), 1.2, 0.9), bevel=0.05)
            rh = w * 0.34  # the gable: a three-sided prism seen from the front, with white edges
            me = bpy.data.meshes.new(f"{n}_gable{i}")
            me.from_pydata([(c - w / 2, front, h), (c + w / 2, front, h), (c, front, h + rh), (c - w / 2, 7.3, h), (c + w / 2, 7.3, h), (c, 7.3, h + rh)], [],
                           [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2)])
            o = bpy.data.objects.new(f"{n}_gable{i}", me); bpy.context.scene.collection.objects.link(o)
            me.materials.append(mat(cols[i % len(cols)], 0.9))
            sl, an = math.hypot(w / 2, rh) + 0.35, math.atan2(rh, w / 2)
            for sd in (-1, 1):
                box(f"{n}_roof{i}{sd}", (sl, 3.7, 0.16), (c + sd * w * 0.265, 5.7, h + rh * 0.5 + 0.06), None, roof, bevel=0.04, rot=(0, sd * an, 0))
            cyl(f"{n}_round{i}", 0.3, 0.1, (c, front - 0.02, h + rh * 0.36), None, white, rot=(math.pi / 2, 0, 0), verts=24)
            cyl(f"{n}_roundg{i}", 0.22, 0.12, (c, front - 0.03, h + rh * 0.36), None, glass, rot=(math.pi / 2, 0, 0), verts=24)

            def window(k, wx, wz, ww=0.95, wh=1.1):
                box(f"{n}_wf{i}{k}", (ww, 0.12, wh), (wx, front, wz), None, white, bevel=0.03)
                box(f"{n}_wg{i}{k}", (ww - 0.2, 0.12, wh - 0.2), (wx, front - 0.03, wz), None, glass, bevel=0)
                box(f"{n}_wb{i}{k}", (0.05, 0.14, wh), (wx, front - 0.04, wz), None, white, bevel=0)
                box(f"{n}_wc{i}{k}", (ww, 0.14, 0.05), (wx, front - 0.034, wz), None, white, bevel=0)
                box(f"{n}_wp{i}{k}", (ww + 0.1, 0.26, 0.2), (wx, front - 0.14, wz - wh / 2 - 0.08), None, wood, bevel=0.03)
                for j in range(5):
                    inst(f"{n}_wl{i}{k}{j}", self.flower_mesh(self.FLOWER_COLS[(i + j) % len(self.FLOWER_COLS)]),
                         (wx + (j - 2) * 0.2, front - 0.25, wz - wh / 2 + 0.12 + (j % 2) * 0.06), 0.0, 1.35, rx=1.1)
            for k, f in enumerate((0.27, 0.73)):
                window(k, x + w * f, h * 0.74)
            if i % 2 == 0:  # a fruit shop with a striped awning
                box(f"{n}_shop{i}", (w * 0.78, 0.1, 1.5), (c, front - 0.01, 0.95), None, mat("#8A5A3A", 0.8), bevel=0)
                m_ = 8
                for j in range(m_):
                    box(f"{n}_awn{i}_{j}", (w * 0.88 / m_, 0.95, 0.07), (c + (j - (m_ - 1) / 2) * w * 0.88 / m_, front - 0.42, 1.86), None,
                        white if j % 2 else mat(("#F0476B", "#FF8A3C", "#2FA6E0")[i // 2 % 3], 0.6), bevel=0.015, rot=(0.42, 0, 0))
                box(f"{n}_stall{i}", (w * 0.74, 0.5, 0.5), (c, front - 0.3, 0.42), None, wood, bevel=0.03)
                for j in range(12):
                    ball(f"{n}_fruit{i}_{j}", 0.13, (c + ((j % 6) - 2.5) * w * 0.115, front - 0.42 + (j // 6) * 0.2, 0.75 + (j // 6) * 0.08), (1, 1, 1), None,
                         mat(("#FF9F1C", "#E5263F", "#6BBF3A", "#FFD93D", "#A14FC9", "#FF6F91")[j % 6], 0.4, coat=0.4), seg=12)
            else:  # a front door with an arch, a step and two flower pots
                cyl(f"{n}_arch{i}", 0.558, 0.1, (c, front + 0.008, 1.75), None, white, rot=(math.pi / 2, 0, 0), verts=28)
                box(f"{n}_frame{i}", (1.12, 0.1, 1.75), (c, front, 0.875), None, white, bevel=0)
                dm = mat(("#D94F70", "#2F86C9", "#3F9E5A")[i // 2 % 3], 0.5)
                cyl(f"{n}_archd{i}", 0.448, 0.12, (c, front - 0.012, 1.75), None, dm, rot=(math.pi / 2, 0, 0), verts=28)
                box(f"{n}_door{i}", (0.9, 0.12, 1.75), (c, front - 0.02, 0.875), None, dm, bevel=0)
                ball(f"{n}_knob{i}", 0.05, (c + 0.3, front - 0.11, 1.05), (1, 1, 1), None, mat("#FFD43B", 0.3, metal=0.6), seg=10)
                for sd in (-1, 1):
                    self.flower_pot(f"{n}_pot{i}{sd}", c + sd * 0.95, front - 0.4, 0.15, self.FLOWER_COLS[(i + sd) % len(self.FLOWER_COLS)], 1.35)
            x += w + 0.05
            i += 1
        for j, tx in enumerate((-9.2, -3.1, 3.4, 9.6)):  # street trees and lamps in turn
            self.tree(f"{n}_t{j}", tx, 2.95, 3.0, tone=("blossom", "lime", "blossom", "green")[j])
        for j, tx in enumerate((-6.2, 0.4, 6.6)):
            cyl(f"{n}_lamp{j}", 0.05, 2.6, (tx, 2.5, 1.3), None, mat("#2E6F73", 0.5, metal=0.3), r2=0.035)
            ball(f"{n}_lampg{j}", 0.2, (tx, 2.5, 2.72), (1, 1, 1.1), None, mat("#FFF3C4", 0.3, emit=0.8), seg=14)
        flag = [mat(c_, 0.7) for c_ in ("#FF4F7B", "#FFD43B", "#37B6FF", "#6BCB4A", "#B07CFF")]
        for j in range(44):  # little flags on strings from lamp to lamp
            fx = -6.2 + 12.8 * j / 43
            sag = 0.5 * math.sin(math.pi * ((fx + 6.2) / 6.4 % 1.0))
            me = bpy.data.meshes.new(f"{n}_flag{j}")
            me.from_pydata([(-0.12, 0, 0), (0.12, 0, 0), (0, 0, -0.28)], [], [(0, 1, 2)])
            me.materials.append(flag[j % 5])
            o = bpy.data.objects.new(f"{n}_flag{j}", me); bpy.context.scene.collection.objects.link(o)
            o.location = (fx, 2.48, 3.0 - sag)
        # (24 Dec: no white road markings on the paved lane)

    def palm(self, n, x, y, h=4.2, lean=0.5):
        """17 Dec: a palm tree: a curved ringed trunk, long drooping leaves, coconuts."""
        top = (x + lean, y, h)
        tube(n + "_tr", [(x, y, -0.1), (x + lean * 0.15, y, h * 0.35), (x + lean * 0.5, y, h * 0.7), top], [0.2, 0.16, 0.13, 0.12], None, tex_mat("#A8713E", "#C9935A", 9.0, 0.9))
        for k in range(9):
            a = k / 9 * math.tau + 0.2
            L, dz = 1.75, 0.35 + 0.15 * (k % 3)
            dx, dy = math.cos(a), math.sin(a)
            px, py = -dy, dx  # across the leaf
            vs, fs = [], []
            for i in range(9):
                u = i / 8
                r_, z_ = L * u, dz * math.sin(u * math.pi * 0.62) * 1.3 - 1.25 * u ** 2.2
                w = 0.30 * math.sin(math.pi * min(1, u * 0.92 + 0.08)) ** 0.7 + 0.01
                for q, dr in ((-1, -0.10), (0, 0.0), (1, -0.10)):
                    vs.append((top[0] + dx * r_ + px * w * q, top[1] + dy * r_ + py * w * q, top[2] + z_ + dr * w * 4 * abs(q)))
                if i:
                    b_ = 3 * (i - 1)
                    fs += [(b_, b_ + 1, b_ + 4, b_ + 3), (b_ + 1, b_ + 2, b_ + 5, b_ + 4)]
            me = bpy.data.meshes.new(f"{n}_lf{k}"); me.from_pydata(vs, [], fs)
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            me.materials.append(mat(("#3FA63A", "#5CC247", "#2F8F3A")[k % 3], 0.7))
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(me.name, me))
        for k in range(3):
            ball(f"{n}_co{k}", 0.15, (top[0] + 0.15 * math.cos(k * 2.1), top[1] - 0.12, top[2] - 0.16 - 0.04 * k), (1, 1, 1.1), None, mat("#7A4A26", 0.7), seg=12)

    def _beach(self, n):
        # 17 Dec: a real seaside (it was one yellow and one blue sheet): rippled sand, a turquoise sea with white foam,
        # islands, palms, a striped umbrella, towel, shells, a sailing boat
        # 21 Dec: warmer sand, a deeper turquoise sea and a bluer horizon (the beach close-ups were the palest frames of the day)
        self.ground(n + "_sand", "#F7CC76", color2="#FADC9C"); self.sky(n, self.SKY_TOP, low="#74CCFF")
        for k, (y0, c) in enumerate(((5.4, "#4FDCD6"), (7.2, "#14BDD6"), (11.0, "#0B8CDA"))):
            me = bpy.data.meshes.new(f"{n}_sea{k}")
            xs = np.linspace(-60, 60, 161)
            edge = [(x, y0 + 0.35 * math.sin(x * 0.9 + k) + 0.2 * math.sin(x * 2.1 + 2 * k), 0.02 + 0.015 * k) for x in xs]
            far = [(x, 60.0, 0.02 + 0.015 * k) for x in xs]
            N = len(xs)
            me.from_pydata(edge + far, [], [(i, i + 1, N + i + 1, N + i) for i in range(N - 1)])
            me.materials.append(mat(c, 0.30, coat=0.25))  # 21 Dec: less of a mirror (it showed the pale sky low down instead of its own blue)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(me.name, me))
            foam = bpy.data.meshes.new(f"{n}_foam{k}")
            w = 0.26 - 0.07 * k
            foam.from_pydata([(x, y - w * 1.2 - 0.1, z + 0.03) for x, y, z in edge] + [(x, y + w * (0.7 + 0.4 * math.sin(x * 3.3 + k)), z + 0.03) for x, y, z in edge], [],
                             [(i, i + 1, N + i + 1, N + i) for i in range(N - 1)])
            foam.materials.append(mat("#FFFFFF", 0.8, emit=0.35))
            o_ = bpy.data.objects.new(foam.name, foam); bpy.context.scene.collection.objects.link(o_)
            o_.visible_shadow = False  # (20 Dec: its shadow drew a black line along every wave)
        for k, (x, y, r_) in enumerate(((-15, 36, 5.0), (17, 38, 6.5), (25, 37, 4.0))):  # green islands far away
            ball(f"{n}_isl{k}", r_, (x, y, -0.3), (1.5, 0.5, 0.45), None, mat(("#4DB848", "#3FA844")[k % 2], 0.9), seg=28)
            # 25 Dec: a sandy shore and leafy bumps with palms on every island (each was one flat lime blob, the
            # cheapest-looking thing in the seaside close-ups)
            ball(f"{n}_isls{k}", r_ * 1.08, (x, y - 0.4, -0.55), (1.5, 0.5, 0.2), None, mat("#F5D27E", 0.9), seg=28)
            for j in range(5):
                u = (j - 2) / 2.6
                ball(f"{n}_islb{k}{j}", r_ * (0.36 - 0.05 * abs(j - 2)), (x + u * r_ * 1.05, y - 0.8, r_ * 0.2 + r_ * 0.16 * (1 - abs(u))), (1.3, 0.8, 0.75), None,
                     mat(("#2F9A3C", "#5CC24E", "#3FAE43", "#7AD05A", "#2F9A3C")[(j + k) % 5], 0.85), seg=16)
            for j, (u, h_, le) in enumerate(((-0.45, 0.62, 0.35), (0.1, 0.78, -0.3), (0.5, 0.55, 0.25))[: 2 + k % 2]):
                self.palm(f"{n}_ip{k}{j}", x + u * r_, y - 1.2, r_ * (0.42 + h_ * 0.8), le * r_ * 0.25)
        self.palm(n + "_p1", -5.6, 3.2, 4.4, 0.8); self.palm(n + "_p2", 6.2, 3.6, 4.0, -0.7); self.palm(n + "_p3", -9.0, 4.6, 5.0, 0.4)
        # the umbrella in coloured wedges, a towel, a pail
        cyl(n + "_umb", 0.05, 2.7, (4.1, 3.0, 1.35), None, mat("#FFFFFF", 0.5), verts=12)
        cols = ("#FF4F6A", "#FFF4D6", "#FFC629", "#FFF4D6", "#2FA8FF", "#FFF4D6", "#4FCB5F", "#FFF4D6")
        for k in range(16):
            a0, a1 = k / 16 * math.tau, (k + 1) / 16 * math.tau
            me = bpy.data.meshes.new(f"{n}_um{k}")
            R = 1.55
            mid = [(4.1 + R * 0.62 * math.cos(a), 3.0 + R * 0.62 * math.sin(a), 2.95) for a in (a0, a1)]
            rim = [(4.1 + R * math.cos(a), 3.0 + R * math.sin(a), 2.45) for a in (a0, a1)]
            me.from_pydata([(4.1, 3.0, 3.2)] + mid + rim, [], [(0, 1, 2), (1, 3, 4, 2)])
            me.materials.append(mat(cols[k // 2], 0.7, emit=0.3))  # 25 Dec: a little glow, like sunlight through the cloth (the shaded underside was grey and olive)
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(me.name, me))
        ball(n + "_umk", 0.08, (4.1, 3.0, 3.24), (1, 1, 1), None, mat("#FF5A6E", 0.5), seg=10)
        for k in range(7):
            box(f"{n}_tw{k}", (0.28, 1.1, 0.03), (3.2 + k * 0.28, 2.5, 0.025), None, mat(("#FF7DB4", "#FFF4C2")[k % 2], 0.9), bevel=0.01)
        self.thing(n + "_bb", "ball", -3.2, 3.4, 0.0, 1.9, "#FF5A6E")
        self.thing(n + "_bo", "boat", 2.6, 13.0, -0.95, 7.0, "#FF5A6E")  # (20 Dec: in the water; it hovered over it)
        cyl(n + "_pail", 0.17, 0.34, (-2.2, 2.6, 0.17), None, mat("#4AB8FF", 0.4), r2=0.24, verts=20)
        self.life(n, 0, gulls=3, balloons=1)
        for k in range(12):  # shells and starfish on the sand
            x, y = self.rng.uniform(-6, 6), self.rng.uniform(1.4, 4.6)
            ball(f"{n}_sh{k}", 0.085, (x, y, 0.03), (1.2, 1, 0.5), None, mat(("#FF9DB8", "#FFFFFF", "#FFB36B", "#C9A6FF")[k % 4], 0.5), seg=10)

    def _night(self, n):
        # 16 Dec: a magical moonlit garden (it was two empty dark planes): glowing sky, big moon, the cottage with warm lit
        # windows, fence, flowers, a lamp by the path, fireflies
        self.ground(n + "_g", "#1F6A55", color2="#2F8A68"); self.hills(n, "#3A4FA8", "#2E4290")
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 40, 120), rotation=(math.pi / 2, 0, 0))
        o = _new(bpy.context.object, n + "_sky", None, self.sky_mat("#7A6BE0", "#1B2478", 1.0)); o.scale = (240, 400, 1)  # tall enough that low camera angles never see past its top edge
        ball(n + "_moon", 2.3, (9, 38, 13), (1, 1, 1), None, mat("#FFF1B8", 0.5, emit=1.6))
        for i in range(90):
            ball(f"{n}_star{i}", self.rng.uniform(0.06, 0.17), (self.rng.uniform(-34, 34), 39, self.rng.uniform(6, 34)), (1, 1, 1), None, mat("#FFFDE0", 0.5, emit=5.0), seg=6)
        self.cottage(n + "_house", -6.0, 4.2)
        for wx in (-6.0 - 8.0 * 0.28, -6.0 + 8.0 * 0.22):  # someone is home
            for qx in (-0.31, 0.31):
                box(f"{n}_lit{wx:.1f}{qx}", (0.54, 0.02, 1.1), (wx + qx, 4.2 - 0.125, 3.6 * 0.55), None, mat("#FFC85A", 0.5, emit=1.5), bevel=0)
        self.path(n + "_path", 1.5, 2.6)
        self.grass_tufts(n + "_gt", 150, (-9, 9, -3.2, 6), avoid=((0.08, 2.92),), seed=3)
        self.fence(n + "_fn", -1.0, 14, 3.2, gap=(0.2, 2.8))
        self.flower_bed(n + "_fb", -10.5, -1.5, 3.3, density=6); self.flower_bed(n + "_fb2", 3.2, 13, 2.9, density=6)
        for j, (x, y, h) in enumerate(((8.5, 5.5, 4.2), (4.2, 9, 4.0), (-12, 8, 4.4), (12.5, 10, 4.4), (-2.5, 12, 4.0))):
            self.tree(f"{n}_t{j}", x, y, h, dark=True)
        cyl(n + "_post", 0.06, 2.5, (3.5, 2.5, 1.25), None, mat("#F2E3C6", 0.5), r2=0.045)
        ball(n + "_globe", 0.24, (3.5, 2.5, 2.65), (1, 1, 1.1), None, mat("#FFD98A", 0.3, emit=3.0), seg=16)
        bpy.ops.object.light_add(type="POINT", location=(3.5, 2.0, 2.6))
        lamp = _new(bpy.context.object, n + "_lamp", None); lamp.data.energy = 110; lamp.data.color = (1.0, 0.78, 0.45); lamp.data.shadow_soft_size = 0.4
        for i in range(26):  # fireflies
            ball(f"{n}_fly{i}", 0.032, (self.rng.uniform(-8, 8), self.rng.uniform(-0.6, 4.5), self.rng.uniform(0.4, 3.2)), (1, 1, 1), None, mat("#E8FF7A", 0.5, emit=6.0), seg=6)

    RAIN_H = 7.0

    def _rain(self, n):
        # 16 Dec: a fresh, colourful rainy garden (it was a grey sky over a bare plane): soft blue sky with a rainbow, trees,
        # flowers, little puddles, and rain that really falls (Stage3D.frame moves it)
        self.ground(n + "_g", "#3F9A35", color2="#79BE45"); self.sky(n, top="#4F8FD0", low="#B9DDF2", sun=False); self.hills(n, "#79C05A", "#5BAA4A")
        for k, c in enumerate(("#FF6B6B", "#FFA94D", "#FFE066", "#69DB7C", "#4DABF7", "#9775FA")):
            torus(f"{n}_bow{k}", 13.5 - k * 0.62, 0.32, (3.0, 38.5, 0.0), None, mat(c, 0.6, emit=0.75), rot=(math.pi / 2, 0, 0))
        self.treeline(n + "_tl")
        for i, (x, y) in enumerate(((-7.4, 3.8), (7.6, 4.4), (-3.2, 11), (4.4, 12), (12, 9), (-12, 9))):
            self.tree(f"{n}_t{i}", x, y, 3.7, tone=self.TREE_TONES[(i + 1) % 6])
        self.grass_tufts(n + "_gt", 220, (-9, 9, -3.0, 6), seed=4)
        self.fence(n + "_fn", -14, 14, 3.1)
        self.flower_bed(n + "_fb", -12, 12, 2.7, density=6)
        self.flowers(n, 50)
        water = mat("#8CC8F5", 0.06, coat=1.0)
        # 24 Dec: a bigger puddle in the middle, where the paper boats of the rainy-day story sail (they sat on the grass)
        for i, (x, y, r_) in enumerate(((-3.4, 0.9, 0.75), (3.3, 1.2, 0.85), (0.4, -1.5, 0.6), (-5.8, -0.9, 0.7), (6.0, -0.8, 0.7), (0.1, -0.4, 1.3))):
            ball(f"{n}_puddle{i}", r_, (x, y, 0.0), (1.25, 0.72, 0.022), None, water, seg=28)
        r = random.Random(77)
        vs, fs = [], []
        for _ in range(700):
            x, y, z = r.uniform(-9, 9), r.uniform(-1.3, 8), r.uniform(0, self.RAIN_H)
            w, ln = 0.0075, r.uniform(0.16, 0.3)
            for up in (0.0, self.RAIN_H):  # two storeys: while one falls out below, the next comes in above
                i0 = len(vs)
                vs += [(x - w, y, z + up), (x + w, y, z + up), (x + w + 0.02, y, z + up + ln), (x - w + 0.02, y, z + up + ln)]
                fs.append((i0, i0 + 1, i0 + 2, i0 + 3))
        me = bpy.data.meshes.new(n + "_drops"); me.from_pydata(vs, [], fs)
        me.materials.append(mat("#EAF6FF", 0.3, emit=0.9, alpha=0.55))
        self.drops = bpy.data.objects.new(n + "_drops", me); bpy.context.scene.collection.objects.link(self.drops)
        self.drops.visible_shadow = self.drops.visible_diffuse = self.drops.visible_glossy = False

    def _snow(self, n):
        self.ground(n + "_g", "#F4F9FF"); self.sky(n, top="#9FCBFF"); self.hills(n, "#FFFFFF", "#EEF4FF")
        for i in range(8):
            x = -16 + i * 4.5
            for lv in range(3):
                cone(f"{n}_pine{i}_{lv}", 1.2 - lv * 0.3, 1.4, (x, 6 + (i % 2) * 2, 1.2 + lv * 0.8), None, mat("#2F8F5B", 0.8))

    # 17 Dec: the rooms as full and colourful as the garden of the official picture
    GAY = ("#FF5FA2", "#FFD23F", "#4AB8FF", "#62D26F", "#B48CFF", "#FF9447")

    def garland(self, n, z=5.3):
        """Bunting along the wall, stars and clouds on threads above it: the tall Shorts frame showed half a bare wall."""
        pts = [(x, 3.02, z - 0.55 * math.sin((x + 9.5) / 4.75 * math.pi) ** 2) for x in np.linspace(-9.5, 9.5, 33)]
        tube(n + "_gline", pts, [0.02] * len(pts), None, mat("#FFFFFF", 0.6), res=1)
        me = bpy.data.meshes.new("flagtri")
        me.from_pydata([(-0.24, 0, 0), (0.24, 0, 0), (0, 0, -0.5)], [], [(0, 1, 2)])
        for i, c in enumerate(self.GAY):
            me2 = me.copy(); me2.materials.append(mat(c, 0.8))
            for k in range(i, 31, len(self.GAY)):
                x0, _, z0 = pts[k + 1]
                inst(f"{n}_gf{k}", me2, (x0, 2.99, z0), 0.0, 1.0)
        import props3d
        for k, (x, dz) in enumerate(((-6.4, 1.5), (-3.9, 1.0), (-1.6, 1.7), (0.9, 1.1), (3.4, 1.6), (6.0, 1.0))):
            zz = z + dz
            cyl(f"{n}_thr{k}", 0.012, 11.0, (x, 2.75, zz + 5.5), None, mat("#FFFFFF", 0.6), verts=6)
            if k % 2:
                o = props3d.build("star", self.GAY[(k + 1) % 6], mat)
                o.location = (x, 2.75, zz - 0.4); o.scale = (1.5,) * 3; o.rotation_euler = (math.pi / 2, 0, 0)
            else:
                for j, (dx, r_) in enumerate(((-0.26, 0.2), (0.0, 0.28), (0.28, 0.2))):
                    ball(f"{n}_cl{k}_{j}", r_, (x + dx, 2.75, zz + (0.05 if j == 1 else 0)), (1, 0.6, 0.85), None, mat("#FFFFFF", 0.9), seg=14)

    def thing(self, n, kind, x, y, z=0.0, size=1.0, col="#FF5FA2", rz=0.0):
        """One of the stories' own 3D things as a part of the room."""
        import props3d
        o = props3d.build(kind, col, mat)
        o.name = n; o.location = (x, y, z); o.scale = (size,) * 3; o.rotation_euler = (math.pi / 2, 0, rz)  # (they are built lying: y up)
        return o

    def teddy(self, n, x, y, z=0.0, s=1.0, fur="#D9944F", pale="#F6D7A8", bow="#FF4F9A"):
        """A sitting teddy bear."""
        e = empty(n, (x, y, z)); e.scale = (s,) * 3
        f, p = mat(fur, 0.95, sheen=0.4), mat(pale, 0.95)
        for k, (c, r) in enumerate((((0, 0, .30), (.27, .24, .30)), ((0, -.02, .74), (.25, .23, .23)), ((-.19, 0, .93), (.09, .06, .09)), ((.19, 0, .93), (.09, .06, .09)),
                                    ((-.28, -.10, .40), (.09, .11, .17)), ((.28, -.10, .40), (.09, .11, .17)), ((-.18, -.26, .10), (.12, .17, .12)), ((.18, -.26, .10), (.12, .17, .12)))):
            ball(f"{n}_b{k}", 1.0, c, r, e, f, seg=16)
        ball(n + "_tum", 1.0, (0, -.12, .30), (.18, .15, .20), e, p, seg=14)
        ball(n + "_muz", 1.0, (0, -.20, .69), (.11, .08, .085), e, p, seg=12)
        ball(n + "_nose", .032, (0, -.285, .715), (1.3, .7, .9), e, mat("#3A2418", .3), seg=10)
        for q in (-1, 1):
            ball(f"{n}_eye{q}", .03, (q * .095, -.222, .79), (1, .6, 1), e, mat("#2B1A12", .15, coat=1.0), seg=10)
            ball(f"{n}_paw{q}", 1.0, (q * .18, -.425, .10), (.07, .02, .07), e, p, seg=10)
            ball(f"{n}_bow{q}", 1.0, (q * .09, -.215, .535), (.09, .04, .06), e, mat(bow, .7), seg=10)

    def _living(self, n):
        self.room(n, "#F3E2C7", "#C79A6A")
        # Dec 13: no second rug here: it lay in the same plane as room()'s striped rug and the overlap rendered black
        sofa, soft = mat("#19A7A0", 0.85, sheen=0.4), mat("#2CC0B4", 0.85, sheen=0.4)  # 17 Dec: turquoise (was a grey blue)
        box(n + "_sofa_base", (4.2, 1.2, 0.6), (-0.3, 2.4, 0.4), None, sofa, bevel=0.15)
        box(n + "_sofa_back", (4.2, 0.4, 1.0), (-0.3, 2.9, 1.0), None, sofa, bevel=0.15)
        for side in (-1, 1):
            box(f"{n}_sofa_arm{side}", (0.45, 1.2, 0.8), (-0.3 + side * 2.2, 2.4, 0.6), None, soft, bevel=0.2)
            for q in (-1, 1):
                cyl(f"{n}_sofaleg{side}{q}", 0.07, 0.2, (-0.3 + side * 2.0, 2.4 + q * 0.45, 0.06), None, mat("#B97A45", 0.5), verts=12)
        for k in range(3):
            box(f"{n}_cush{k}", (1.25, 1.0, 0.25), (-1.65 + k * 1.35, 2.3, 0.8), None, soft, bevel=0.1)
        for k, (x, c, r) in enumerate(((-1.95, "#FF5FA2", 0.25), (-1.25, "#FFD23F", -0.2), (1.35, "#FF9447", -0.25))):
            box(f"{n}_pillow{k}", (0.62, 0.22, 0.62), (x, 2.42, 1.18), None, mat(c, 0.9, sheen=0.4), bevel=0.1, rot=(-0.25, r, 0))
        self.teddy(n + "_teddy", 0.35, 2.25, 0.90, 0.85)
        # a low cupboard with toys where a black television stood
        box(n + "_low", (2.6, 0.7, 0.85), (5.6, 2.6, 0.45), None, mat("#FFFFFF", 0.5), bevel=0.05)
        for k in range(3):
            box(f"{n}_lowd{k}", (0.76, 0.06, 0.62), (4.75 + k * 0.85, 2.24, 0.45), None, mat(self.GAY[k], 0.6), bevel=0.03)
            ball(f"{n}_lowk{k}", 0.045, (4.75 + k * 0.85, 2.19, 0.45), (1, 1, 1), None, mat("#FFFFFF", 0.3), seg=8)
        self.thing(n + "_t1", "train", 5.0, 2.55, 0.88, 1.5, "#FF4D4D")
        self.flower_pot(n + "_fp2", 6.3, 2.6, 0.88, "#FFD21F", 1.1)
        # a floor lamp, the picture, plants
        cyl(n + "_lst", 0.045, 2.3, (-3.4, 2.75, 1.15), None, mat("#FFFFFF", 0.4), verts=12)
        cyl(n + "_lft", 0.32, 0.07, (-3.4, 2.75, 0.04), None, mat("#FFFFFF", 0.4), verts=24)
        cyl(n + "_lsh", 0.48, 0.55, (-3.4, 2.75, 2.45), None, mat("#FFD76B", 0.7, emit=0.55), r2=0.3, verts=32)
        box(n + "_frame", (1.6, 0.08, 1.1), (-4.9, 3.12, 3.9), None, mat("#FFFFFF", 0.5), bevel=0.02)
        box(n + "_pic", (1.4, 0.02, 0.9), (-4.9, 3.07, 3.9), None, self.window_view(), bevel=0)
        self.plant(n + "_plant", -5.2, 2.6)
        self.flower_pot(n + "_fp", -0.4, 2.95, 3.04, "#FF4F9A", 0.8)  # Dec 14: flowers on the bookshelf

    def _room(self, n):
        self._living(n)

    @staticmethod
    def tile_mat(c1, c2, grout="#FFFFFF", scale=3.1, size=(16.0, 0.98)):
        """Glazed wall tiles in two colours."""
        key = ("tiles", c1, c2, scale)
        if key in _MATS:
            return _MATS[key]
        m = bpy.data.materials.new("tiles"); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.35
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (math.pi / 2, 0, 0); mp.inputs["Scale"].default_value = (size[0], 1.0, size[1])  # (the box is a scaled cube)
        br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0
        br.inputs["Color1"].default_value = hexc(c1); br.inputs["Color2"].default_value = hexc(c2); br.inputs["Mortar"].default_value = hexc(grout)
        for k_, v_ in (("Scale", scale), ("Mortar Size", 0.018), ("Brick Width", 1.0), ("Row Height", 1.0), ("Bias", 0.0)):
            br.inputs[k_].default_value = v_
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
        m.diffuse_color = hexc(c1); _MATS[key] = m
        return m

    def _kitchen(self, n):
        self.room(n, "#FFF3DC", "#C98E55", window=True)  # Dec 14: honey wood (the pale floor looked grey)
        # 17 Dec: a painted, cheerful kitchen (it was brown on brown with a black stove)
        door, body = mat("#FF8FB0", 0.5), mat("#FFF6EA", 0.6)
        box(n + "_counter", (16, 1.2, 1.3), (-1.5, 2.55, 0.65), None, body, bevel=0.05)
        box(n + "_top", (16.2, 1.35, 0.1), (-1.5, 2.5, 1.33), None, tex_mat("#F3EADF", "#E2D5C4", 3.0, 0.3), bevel=0.02)  # Dec 14: cream stone (was grey)
        box(n + "_tiles", (16, 0.05, 0.98), (-1.5, 3.10, 1.87), None, self.tile_mat("#36C3EC", "#FF8FC0"), bevel=0)  # 25 Dec: aqua and pink tiles (pastel blue and cream looked washed out)
        for k in range(8):
            box(f"{n}_cab{k}", (1.6, 0.05, 1.0), (-8.5 + k * 2.0, 1.92, 0.65), None, door if k % 2 else mat("#6FD6C4", 0.5), bevel=0.04)
            ball(f"{n}_knob{k}", 0.06, (-7.9 + k * 2.0, 1.87, 0.9), (1, 1, 1), None, mat("#FFFFFF", 0.3), seg=10)
        for k in range(3):
            box(f"{n}_upper{k}", (1.8, 0.6, 1.2), (-8 + k * 2.05, 2.9, 4.0), None, door if k % 2 else mat("#6FD6C4", 0.5), bevel=0.06)
            ball(f"{n}_uknob{k}", 0.06, (-7.35 + k * 2.05, 2.57, 3.65), (1, 1, 1), None, mat("#FFFFFF", 0.3), seg=10)
        box(n + "_stove", (1.6, 0.9, 0.1), (-3.5, 2.5, 1.42), None, mat("#FFFFFF", 0.25), bevel=0.03)
        for k, (x, c, r_, h_) in enumerate(((-3.9, "#FF5A4E", 0.35, 0.42), (-3.1, "#FFC531", 0.28, 0.34))):  # enamel pots with lids
            cyl(f"{n}_ring{k}", r_ * 0.9, 0.03, (x, 2.5, 1.48), None, mat("#5B5560", 0.5), verts=24)
            cyl(f"{n}_pot{k}", r_, h_, (x, 2.5, 1.49 + h_ / 2), None, mat(c, 0.2, coat=0.8), verts=32)
            ball(f"{n}_lid{k}", r_, (x, 2.5, 1.49 + h_), (1, 1, 0.3), None, mat(c, 0.2, coat=0.8), seg=20)
            ball(f"{n}_lidk{k}", 0.06, (x, 2.5, 1.52 + h_ + r_ * 0.3), (1, 1, 1), None, mat("#FFFFFF", 0.3), seg=10)
            for q in (-1, 1):
                ball(f"{n}_pe{k}{q}", 0.07, (x + q * (r_ + 0.04), 2.5, 1.42 + h_), (1, 0.8, 0.5), None, mat(c, 0.2), seg=10)
        # the fridge with magnets
        box(n + "_fridge", (1.5, 1.1, 3.4), (7.0, 2.4, 1.7), None, mat("#FF7A6B", 0.3, coat=0.5), bevel=0.22)
        box(n + "_fline", (1.46, 0.02, 0.05), (7.0, 1.845, 2.2), None, mat("#D9564A", 0.5), bevel=0)
        for z_, h_ in ((2.65, 0.6), (1.6, 0.8)):
            box(f"{n}_fh{z_}", (0.07, 0.08, h_), (6.45, 1.82, z_), None, mat("#FFFFFF", 0.2, metal=0.2), bevel=0.03)
        for k, (x, z_) in enumerate(((6.9, 2.75), (7.3, 2.95), (7.2, 2.5), (7.0, 1.75), (7.35, 1.5))):
            ball(f"{n}_mag{k}", 0.09, (x, 1.84, z_), (1, 0.3, 1), None, mat(self.GAY[k], 0.5), seg=10)
        # fruit, jars and flowers on the worktop
        cyl(n + "_bowl", 0.26, 0.24, (0.4, 2.35, 1.50), None, mat("#4AB8FF", 0.3, coat=0.6), r2=0.46, verts=28)
        for k, (kind, dx, dy, c) in enumerate((("apple", -0.18, 0.0, "#E8332E"), ("orange_fruit", 0.16, 0.08, "#FF9B21"), ("apple", 0.04, -0.16, "#7CC93B"), ("banana", 0.0, 0.1, "#FFD83A"))):
            self.thing(f"{n}_fr{k}", kind, 0.4 + dx, 2.35 + dy, 1.52 + (0.16 if k == 3 else 0), 0.95, c)
        for k, c in enumerate(("#FFB03A", "#FF6F9C", "#8BD450")):
            cyl(f"{n}_jar{k}", 0.17, 0.4, (-1.6 + k * 0.42, 2.6, 1.58), None, mat(c, 0.25, coat=0.8), verts=20)
            cyl(f"{n}_jarl{k}", 0.18, 0.08, (-1.6 + k * 0.42, 2.6, 1.82), None, mat("#FFFFFF", 0.5), verts=20)
        self.flower_pot(n + "_kf", 4.6, 2.5, 1.38, "#FF4F9A", 1.1)

    def _bedroom(self, n):
        self.room(n, "#DCEBFF", "#C98E55", sky="#8FD3FF")
        box(n + "_bed", (3.4, 2.0, 0.6), (-4.6, 2.0, 0.45), None, mat("#FFFFFF", 0.5), bevel=0.1)
        box(n + "_head", (0.2, 2.1, 1.7), (-6.35, 2.0, 0.95), None, mat("#FFFFFF", 0.5), bevel=0.18)
        box(n + "_mattress", (3.3, 1.9, 0.35), (-4.6, 2.0, 0.9), None, mat("#FFF3F8", 0.8), bevel=0.12)
        box(n + "_blanket", (2.4, 2.02, 0.34), (-4.12, 2.0, 0.98), None, mat("#FF7DB4", 0.85, sheen=0.4), bevel=0.14)
        for k in range(11):  # daisies on the blanket
            inst(f"{n}_bd{k}", self.flower_mesh("#FFFFFF" if k % 2 else "#FFE36B"), (-5.1 + (k % 4) * 0.62 + (k // 4) * 0.2, 1.25 + (k // 4) * 0.55, 1.155), k * 0.7, 1.5)
        for k in range(4):
            inst(f"{n}_bf{k}", self.flower_mesh("#FFFFFF" if k % 2 else "#FFE36B"), (-5.0 + k * 0.6, 0.985, 0.95), 0.0, 1.4, rx=1.5)
        box(n + "_pillow", (0.9, 1.3, 0.3), (-5.75, 2.0, 1.18), None, mat("#FFF0A6", 0.8), bevel=0.14, rot=(0, -0.25, 0))
        self.teddy(n + "_teddy", -2.35, 2.45, 0.0, 1.15)
        # a chest of drawers with a night lamp, a toy box
        box(n + "_chest", (1.9, 0.8, 1.35), (5.6, 2.6, 0.68), None, mat("#FFFFFF", 0.5), bevel=0.06)
        for k in range(3):
            box(f"{n}_drw{k}", (1.7, 0.06, 0.36), (5.6, 2.19, 0.28 + k * 0.42), None, mat(self.GAY[(k + 2) % 6], 0.6), bevel=0.03)
            for q in (-1, 1):
                ball(f"{n}_dk{k}{q}", 0.05, (5.6 + q * 0.45, 2.13, 0.28 + k * 0.42), (1, 1, 1), None, mat("#FFFFFF", 0.3), seg=8)
        cyl(n + "_lampbase", 0.13, 0.34, (6.1, 2.6, 1.52), None, mat("#4AB8FF", 0.4), r2=0.09, verts=16)
        cyl(n + "_shade", 0.36, 0.4, (6.1, 2.6, 1.86), None, mat("#FFE08A", 0.6, emit=1.1), r2=0.22, verts=24)
        bpy.ops.object.light_add(type="POINT", location=(6.1, 2.1, 1.9))
        _new(bpy.context.object, n + "_lamp", None).data.energy = 60
        self.thing(n + "_tb", "toybox", 0.2, 2.4, 0.0, 2.6, "#FF9447")
        self.thing(n + "_bl", "ball", 1.75, 2.25, 0.0, 1.7, "#4AB8FF")
        for k, (x, z) in enumerate(((-3.6, 2.3), (-2.7, 3.1), (-5.6, 3.6), (0.9, 2.5), (4.75, 3.7), (6.9, 3.5))):  # stars on the wall
            o = self.thing(f"{n}_ws{k}", "star", x, 3.12, z, 1.3, ("#FFE36B", "#FFFFFF")[k % 2])
            o.scale = (1.3, 1.3, 0.3)

    def _party(self, n):
        self.room(n, "#FFD6E8", "#D9A066", window=False)  # Dec 9: honey wood floor (was pale pink)
        cols = ("#FF4D4D", "#FFD43B", "#4AA3FF", "#3EC98A", "#B98CFF", "#FF9F1C")
        for i in range(24):
            x = -11 + i * 0.95
            z = 4.8 - math.sin(i / 23 * math.pi) * 0.6
            cone(f"{n}_flag{i}", 0.3, 0.55, (x, 3.1, z), None, mat(cols[i % len(cols)], 0.7), rot=(math.pi, 0, 0))
        for i in range(8):
            x = -8 + i * 2.3
            ball(f"{n}_bal{i}", 0.4, (x, 2.9, 2.8 + (i % 3) * 0.5), (1, 1, 1.2), None, mat(cols[i % len(cols)], 0.15, coat=1.0))
        # Dec 15: a table with a cloth and a real birthday cake (it was a pink lump on a floating white board)
        box(n + "_table", (3.0, 1.2, 0.1), (5.0, 2.4, 1.1), None, mat("#FFFFFF", 0.6))
        box(n + "_cloth", (3.06, 1.26, 0.5), (5.0, 2.4, 0.88), None, mat("#7FD3FF", 0.85), bevel=0.04)
        for lx in (-1.35, 1.35):
            box(f"{n}_tleg{lx}", (0.12, 0.9, 0.8), (5.0 + lx, 2.4, 0.4), None, mat("#B97A45", 0.6), bevel=0.02)
        cyl(n + "_plate", 0.68, 0.05, (5.0, 2.4, 1.18), None, mat("#FFFFFF", 0.2, coat=0.6))
        for k, (r_, z_, c) in enumerate(((0.55, 1.38, "#FF7DB4"), (0.38, 1.72, "#FFE08A"))):
            cyl(f"{n}_cake{k}", r_, 0.36, (5.0, 2.4, z_), None, mat(c, 0.6))
            for j in range(12 - 3 * k):  # dabs of cream round the rim
                a = j / (12 - 3 * k) * math.tau
                ball(f"{n}_cr{k}_{j}", 0.085, (5.0 + math.cos(a) * r_ * 0.95, 2.4 + math.sin(a) * r_ * 0.95, z_ + 0.18), (1, 1, 0.8), None, mat("#FFFFFF", 0.5), seg=10)
        for j in range(5):
            a = j / 5 * math.tau + 0.3
            cx, cy = 5.0 + math.cos(a) * 0.22, 2.4 + math.sin(a) * 0.2
            cyl(f"{n}_cd{j}", 0.025, 0.26, (cx, cy, 2.03), None, mat(cols[j], 0.5), verts=10)
            ball(f"{n}_fl{j}", 0.04, (cx, cy, 2.21), (1, 1, 1.7), None, mat("#FFC83D", 0.5, emit=3.0), seg=8)
        # 25 Dec: the wide party shots showed a big bare floor: gifts in the corners, balloon bunches tied to them,
        # confetti on the floor
        for k, (x, y, sz, c, rz) in enumerate(((-5.3, 2.4, 1.5, "#4AA3FF", 0.3), (-4.4, 2.6, 1.1, "#FFD43B", -0.4), (-4.9, 1.8, 0.9, "#3EC98A", 0.8),
                                               (7.0, 2.3, 1.3, "#B98CFF", -0.2), (7.6, 1.6, 0.95, "#FF4D4D", 0.5))):
            self.thing(f"{n}_gift{k}", "gift", x, y, 0.0, sz, c, rz)
        for g, (gx, gy) in enumerate(((-6.2, 2.6), (8.0, 2.5))):
            for k in range(5):
                a = k / 5 * math.tau + g
                bx, by, bz = gx + 0.42 * math.cos(a), gy + 0.25 * math.sin(a), 2.55 + 0.35 * ((k * 3) % 5) / 4
                ball(f"{n}_bb{g}{k}", 0.34, (bx, by, bz), (1, 1, 1.22), None, mat(cols[(k + 2 * g) % len(cols)], 0.15, coat=1.0), seg=20)
                tube(f"{n}_bs{g}{k}", [(gx, gy, 0.05), ((gx + bx) / 2, (gy + by) / 2, bz * 0.45), (bx, by, bz - 0.4)], [0.008, 0.008, 0.008], None, mat("#FFFFFF", 0.6))
        dots = [bpy.data.meshes.new(f"{n}_cf{c}") for c in range(len(cols))]
        for c, me in enumerate(dots):
            vs = [(0.06 * math.cos(a / 8 * math.tau), 0.06 * math.sin(a / 8 * math.tau), 0) for a in range(8)]
            me.from_pydata(vs, [], [tuple(range(8))]); me.materials.append(mat(cols[c], 0.6))
        for k in range(160):
            x, y = self.rng.uniform(-9, 9), self.rng.uniform(-2.5, 2.9)
            if (x / 2.45) ** 2 + ((y - 0.6) / 1.55) ** 2 < 1:  # (not on the rug: same height)
                continue
            o = inst(f"{n}_cfi{k}", dots[k % len(dots)], (x, y, 0.004), self.rng.uniform(0, 3), self.rng.uniform(0.6, 1.2))
            o.scale = (o.scale[0] * 1.6, o.scale[1] * 0.8, 1)  # (little paper strips)
            o.visible_shadow = False

    def _bathroom(self, n):
        # 21 Dec: a cheerful bathroom for the tooth-brushing Short (it was a pale blue room with one white box): aqua tiled walls,
        # a sink with a round mirror, two toothbrushes in a cup, a tub with bubbles and rubber ducks, striped towels
        self.room(n, "#D8F3FF", "#7FD0E8", window=False, shelf=False)
        white, chrome = mat("#FFFFFF", 0.2, coat=0.4), mat("#E8EEF5", 0.15, metal=0.8)
        for i in range(-14, 15):  # a row of coloured tiles along the wall
            box(f"{n}_tile{i}", (0.46, 0.03, 0.46), (i * 0.5, 3.14, 1.62), None, mat(("#FF8FB8", "#FFE066", "#7FD8F0", "#A8F08F")[i % 4], 0.3, coat=0.3), bevel=0.02)
        box(n + "_tub", (3.2, 1.4, 0.9), (-4.4, 2.3, 0.45), None, white, bevel=0.25)
        rng = self.rng
        for k in range(14):  # foam over the tub
            ball(f"{n}_foam{k}", rng.uniform(0.18, 0.32), (-4.4 + rng.uniform(-1.3, 1.3), 2.3 + rng.uniform(-0.45, 0.45), 0.92 + rng.uniform(0, 0.12)), (1, 1, 0.8), None, mat("#FFFFFF", 0.6), seg=12)
        for k, x in enumerate((-5.3, -3.8)):  # rubber ducks
            ball(f"{n}_duck{k}", 0.2, (x, 1.75, 1.08), (1.1, 1, 0.85), None, mat("#FFD21F", 0.35, coat=0.5), seg=16)
            ball(f"{n}_duckh{k}", 0.12, (x + 0.12, 1.72, 1.3), (1, 1, 1), None, mat("#FFD21F", 0.35, coat=0.5), seg=14)
            ball(f"{n}_duckb{k}", 0.06, (x + 0.24, 1.70, 1.28), (1.4, 0.8, 0.5), None, mat("#FF8A2B", 0.4), seg=10)
        # the sink on a pedestal, the tap, a round mirror with a pink frame, the cup with two brushes
        cyl(n + "_ped", 0.22, 0.9, (3.6, 2.75, 0.45), None, white, r2=0.16, verts=24)
        ball(n + "_basin", 0.62, (3.6, 2.65, 1.0), (1, 0.75, 0.32), None, white, seg=28)
        cyl(n + "_tap", 0.05, 0.3, (3.6, 2.95, 1.25), None, chrome, verts=12)
        box(n + "_spout", (0.08, 0.28, 0.06), (3.6, 2.84, 1.38), None, chrome, bevel=0.02)
        cyl(n + "_mirf", 0.78, 0.06, (3.6, 3.12, 2.65), None, mat("#FF6FA8", 0.4), rot=(math.pi / 2, 0, 0), verts=40)
        cyl(n + "_mir", 0.68, 0.05, (3.6, 3.08, 2.65), None, mat("#CFEFFF", 0.05, metal=0.6), rot=(math.pi / 2, 0, 0), verts=40)
        cyl(n + "_cup", 0.11, 0.24, (3.05, 2.62, 1.38), None, mat("#7FD8F0", 0.3, coat=0.4), verts=16)
        for k, (c, a) in enumerate((("#FF5FA2", 0.18), ("#3D8BFF", -0.18))):
            cyl(f"{n}_brush{k}", 0.025, 0.42, (3.05 + a * 0.3, 2.62, 1.58), None, mat(c, 0.4), rot=(0, a, 0), verts=8)
            box(f"{n}_bristle{k}", (0.05, 0.05, 0.1), (3.05 + a * 0.3 + 0.2 * math.sin(a), 2.6, 1.8), None, mat("#FFFFFF", 0.7), bevel=0.01)
        for k, (x, c1, c2) in enumerate(((-1.9, "#FF8FB8", "#FFFFFF"), (-1.1, "#FFE066", "#FFFFFF"))):  # towels on a rail
            for j in range(4):
                box(f"{n}_tw{k}{j}", (0.6, 0.06, 0.2), (x, 3.08, 2.8 - j * 0.2), None, mat((c1, c2)[j % 2], 0.9, sheen=0.5), bevel=0.02)
        box(n + "_twrail", (2.0, 0.08, 0.06), (-1.5, 3.06, 2.92), None, chrome, bevel=0.02)
        self.flower_pot(n + "_fp", 4.6, 2.8, 0.0, "#B07CFF", 0.8)

    def _school(self, n):
        self.room(n, "#E7F0D9", "#D6B48A", shelf=False)
        box(n + "_board", (5.2, 0.1, 2.6), (-1.95, 3.12, 3.2), None, mat("#8A5A2B", 0.6))
        box(n + "_chalk", (4.9, 0.05, 2.3), (-1.95, 3.06, 3.2), None, mat("#2E6B4A", 0.8), bevel=0)
        for k, (ch, c) in enumerate((("A", "#FF8FB8"), ("B", "#FFE066"), ("C", "#8FD3FF"), ("1", "#FFB366"), ("2", "#A8F08F"), ("3", "#D9B8FF"))):
            cu = bpy.data.curves.new(f"{n}_ch{k}", "FONT"); cu.body = ch; cu.size = 0.95; cu.align_x = "CENTER"; cu.offset = 0.012
            cu.materials.append(mat(c, 0.9, emit=0.2))
            o = bpy.data.objects.new(f"{n}_ch{k}", cu); bpy.context.scene.collection.objects.link(o)
            o.location = (-3.75 + (k % 3) * 1.8 * 1.0, 3.025, 3.40 if k < 3 else 2.35); o.rotation_euler = (math.pi / 2, 0, 0)
        # 20 Dec: painted desks with books and pencils, stools, a toy shelf, a globe, flags (four bare brown tables stood there)
        wht = mat("#FFFFFF", 0.5)
        for i in range(4):
            x, c, c2 = -6 + i * 4, self.GAY[i], self.GAY[(i + 2) % 6]
            box(f"{n}_desk{i}", (1.8, 0.9, 0.12), (x, 2.2, 1.0), None, mat(c, 0.5), bevel=0.05)
            box(f"{n}_dfront{i}", (1.6, 0.06, 0.4), (x, 1.82, 0.76), None, mat("#FFF3DC", 0.6), bevel=0.03)
            for sd in (-1, 1):
                box(f"{n}_dleg{i}{sd}", (0.1, 0.1, 1.0), (x + sd * 0.78, 2.2, 0.5), None, wht, bevel=0.02)
            cyl(f"{n}_stool{i}", 0.3, 0.12, (x, 1.35, 0.56), None, mat(c2, 0.5), verts=24)
            cyl(f"{n}_stooll{i}", 0.07, 0.5, (x, 1.35, 0.25), None, wht, r2=0.16, verts=12)
            for k in range(2):  # two books and a pot of pencils
                box(f"{n}_bk{i}{k}", (0.5, 0.36, 0.08), (x - 0.45 + 0.03 * k, 2.15, 1.10 + 0.085 * k), None, mat(self.GAY[(i + k + 3) % 6], 0.6), bevel=0.01, rot=(0, 0, 0.2 * k))
            cyl(f"{n}_pp{i}", 0.1, 0.2, (x + 0.5, 2.2, 1.16), None, mat(c2, 0.4), verts=16)
            for k in range(3):
                cyl(f"{n}_pc{i}{k}", 0.02, 0.3, (x + 0.45 + 0.05 * k, 2.2, 1.34), None, mat(self.GAY[(i + k) % 6], 0.5), verts=8, rot=(0, 0.25 * (k - 1), 0))
        self.garland(n, z=5.7)
        box(n + "_tshelf", (1.9, 0.45, 0.1), (-6.4, 2.95, 2.5), None, wht, bevel=0.03)
        self.thing(n + "_t1", "train", -6.9, 2.9, 2.56, 1.3, "#FF4D4D")
        self.flower_pot(n + "_tp", -5.9, 2.9, 2.55, "#FFD21F", 0.9)
        cyl(n + "_gs", 0.05, 0.4, (6.0 - 0.05, 2.35, 1.22), None, mat("#FFC92E", 0.4), verts=12)
        ball(n + "_globe", 0.3, (5.95, 2.35, 1.62), (1, 1, 1), None, mat("#3FA9F5", 0.35, coat=0.5), seg=22)
        for k, (ax, az, r_) in enumerate(((-0.12, 0.10, 0.13), (0.10, -0.05, 0.15), (0.02, 0.2, 0.08))):
            ball(f"{n}_land{k}", r_, (5.95 + ax, 2.35 - 0.2, 1.62 + az), (1, 0.75, 0.8), None, mat("#62D26F", 0.6), seg=12)


# ------------------------------------------------------------------ props as image cards
class PropCards:
    """Every other prop (cake, ball, balloon, kite, car, toys...) is drawn by the 2D engine onto a transparent
    picture and shown on a card standing in the 3D world (always facing the camera)."""

    def __init__(self, tmp):
        self.tmp, self.cards = tmp, {}

    def get(self, kind, color, baby=False):
        key = (kind, color)
        if key in self.cards:
            return self.cards[key]
        if not baby:  # Dec 15: a real 3D model where there is one (studio/props3d.py)
            try:
                import props3d
                o = props3d.build(kind, color, mat)
            except Exception as e:  # never lose a video over a prop: the drawn card below
                print("3d prop skipped:", kind, repr(e)[:120])
                o = None
            if o is not None:
                o.hide_render = True
                self.cards[key] = o
                return o
        S = 512

        def drawn(y, h):
            sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, h)
            draw.draw_prop(cairo.Context(sf), kind, S / 2, y, S * 0.5, 0.5, color or "red", {"baby": baby, "facing": 1})
            return sf
        # Dec 15: things drawn around their middle (a butterfly, a bubble, a heart) were cut in half by the card's edge:
        # find the lowest drawn row and lift the drawing until it stands on the card
        probe = drawn(S * 0.98, S * 2); probe.flush()
        rows = np.where(np.ndarray((S * 2, probe.get_stride()), np.uint8, probe.get_data()).max(axis=1) > 20)[0]
        low = int(rows.max()) if len(rows) else S
        surf = drawn(S * 0.98 - max(0, low - int(S * 0.985)), S)
        path = os.path.join(self.tmp, f"card_{len(self.cards)}.png")
        surf.write_to_png(path)
        img = bpy.data.images.load(path)
        m = bpy.data.materials.new(f"card{len(self.cards)}")
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img
        nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
        nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
        b.inputs["Roughness"].default_value = 0.7
        try:
            m.blend_method = "HASHED"
        except Exception:
            pass
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0), rotation=(math.pi / 2, 0, 0))
        o = bpy.context.object
        o.name = f"card_{kind}_{len(self.cards)}"
        o.data.materials.append(m)
        # the card's bottom-centre is the prop's ground point
        for v in o.data.vertices:
            v.co.z += 0.5 if False else 0
            v.co.y += 0.5
        o.hide_render = True
        self.cards[key] = o
        return o


# ------------------------------------------------------------------ the renderer
class Stage3D:
    def __init__(self, story, fmt, scene_range, size, tmp):
        self.r2d = engine.Renderer(story, fmt, scene_range, size)
        self.story = story
        self.vertical = self.r2d.vertical
        self.tmp = tmp
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _MATS.clear()  # materials of an earlier scene are gone after the reset
        sc = bpy.context.scene
        self.sc = sc
        W, H = self.r2d.W, self.r2d.H
        k = float(os.environ.get("BUBU_3D_SCALE", "0.66"))  # studio-v2: 3D rendered at 66% (1268x712 for the main video, was 52%), then upscaled to 1080p  # Dec 8: sharper picture (was 0.42; higher would not finish on free GitHub machines)
        sc.render.resolution_x, sc.render.resolution_y = int(W * k) // 2 * 2, int(H * k) // 2 * 2
        sc.render.engine = "CYCLES"
        sc.cycles.samples = SAMPLES
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.use_denoising = True
        try:
            sc.cycles.denoising_prefilter = "FAST"  # 16 Dec: a quarter less time per frame, no visible difference (measured against 96 samples)
            sc.cycles.denoising_quality = "BALANCED"  # studio-v2: same look, a bit faster on the free machines
        except (AttributeError, TypeError):
            pass
        sc.cycles.max_bounces = 2
        sc.cycles.diffuse_bounces = 1
        sc.cycles.glossy_bounces = 1
        sc.cycles.transmission_bounces = 0
        sc.cycles.volume_bounces = 0
        sc.cycles.transparent_max_bounces = 8  # stacked prop cards (a block tower) need more than 2
        sc.cycles.use_light_tree = False  # Dec 15: four lamps need no light tree (measured: 12% less time, same picture)
        sc.cycles.use_fast_gi = True  # ambient-occlusion style bounce light: about 2x faster, looks the same here
        sc.cycles.fast_gi_method = "REPLACE"
        sc.cycles.ao_bounces_render = 1
        sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
        sc.render.use_persistent_data = True
        # Dec 15: "Khronos PBR Neutral" keeps every colour as it was painted (only the very brightest lights are rolled
        # off): the children look exactly like the owner's pictures, white is white. AgX (studio-v2) greyed the whites
        # and turned their fair skin orange once the saturation was pulled back up.
        for vt, look, ex in (("Khronos PBR Neutral", "None", 0.0), ("AgX", "AgX - Punchy", 0.15)):
            try:
                sc.view_settings.view_transform = vt
                sc.view_settings.look = look
            except TypeError:
                continue
            sc.view_settings.exposure = float(os.environ.get("BUBU_3D_EXPOSURE", ex))
            break
        sc.render.image_settings.file_format = "JPEG"  # 5x smaller than PNG: the frames travel between GitHub jobs
        sc.render.image_settings.quality = 93
        world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
        world.light_settings.ao_factor = 1.0
        world.light_settings.distance = 3.0
        self.bgnode = world.node_tree.nodes["Background"]
        # Dec 9: what the lens sees past the sky panel (steep low angles in Shorts) is the sky's own blue, not the dim
        # grey of the light-only world colour
        wnt = world.node_tree
        self.bgcam = wnt.nodes.new("ShaderNodeBackground")
        lp = wnt.nodes.new("ShaderNodeLightPath")
        mix = wnt.nodes.new("ShaderNodeMixShader")
        out = wnt.nodes["World Output"]
        wnt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
        wnt.links.new(self.bgnode.outputs[0], mix.inputs[1])
        wnt.links.new(self.bgcam.outputs[0], mix.inputs[2])
        wnt.links.new(mix.outputs[0], out.inputs["Surface"])
        self.bgcam.inputs[1].default_value = 1.45  # the sky panel also reflects the sun: match its brightness
        self.bgnode.inputs[1].default_value = 0.9
        bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), math.radians(10), math.radians(-35)))
        self.sun = bpy.context.object; self.sun.data.energy = 4.0; self.sun.data.angle = math.radians(8)
        bpy.ops.object.light_add(type="AREA", location=(0, -9, 6), rotation=(math.radians(60), 0, 0))
        self.fill = bpy.context.object; self.fill.data.energy = 600; self.fill.data.size = 10
        # studio-v2: a warm key light from the front-left and a cool rim light from behind (three-point lighting)
        bpy.ops.object.light_add(type="AREA", location=(-5.5, -6.5, 5.5))
        self.key = bpy.context.object; self.key.data.energy = 900; self.key.data.size = 4; self.key.data.color = (1.0, 0.9, 0.78)
        self._aim(self.key, (0, -0.6, 1.4))
        bpy.ops.object.light_add(type="AREA", location=(3.5, 3.0, 4.5))
        self.rim = bpy.context.object; self.rim.data.energy = 700; self.rim.data.size = 3; self.rim.data.color = (0.78, 0.88, 1.0)
        self._aim(self.rim, (0, -0.6, 1.6))
        bpy.ops.object.camera_add(location=(0, -12, 2.4))
        self.cam = bpy.context.object
        sc.camera = self.cam
        self.cam.data.sensor_fit = "HORIZONTAL"
        self.cam.data.sensor_width = 36
        self.cam.data.dof.use_dof = True  # studio-v2: soft background, sharp characters (cinema lens)
        self.cam.data.dof.aperture_fstop = float(os.environ.get("BUBU_3D_FSTOP", "3.2"))
        self.yaw = math.radians(10)
        self.cinema = any((lk or {}).get("cast3d") for lk in (story.get("cast") or {}).values())  # Munna & Mama: real shots
        self._plans, self._last_bg_planned = {}, None
        self._smooth = None
        self.sets = Sets(int(story.get("seed", 7)))
        self.sets.tall = 1.45 if self.vertical else 1.0  # Dec 14: Shorts see more sky: taller distant trees fill it
        self.cards = PropCards(tmp)
        self.actors = {}
        cast = story.get("cast") or {}
        names = set()
        for s in self.r2d.scenes:
            names |= set((s.get("characters") or {}).keys())
        for nm in sorted(names):
            look = cast.get(nm)
            if look is None:
                look = {"dudi": dict(kid=1, skin="#E8B48A", hair="spiky", shirt="#FF4D4D", pants="#2E4C9E", shoes="#FFD43B"),
                        "damdam": dict(kid=1, skin="#F2C9A0", hair="ponytail", shirt="#B98CFF", dress=True, shoes="#FF6FAE")}.get(nm)
            if look is None:
                continue
            if look.get("cast3d"):  # Munna & Mama: the permanent Bubu Toons characters (studio/cast3d)
                from cast3d import card_actor, scan_actor
                if card_actor.available(look["cast3d"]) and os.environ.get("BUBU_CARD", "1") != "0":
                    # 9 Dec 2026 (owner: "need best videos"): the owner's own pictures as actors in the 3D sets
                    from cast3d import puppet  # Dec 15: the same pictures with joints (shoulders, elbows, hips, knees)
                    from cast3d import solid_actor  # 15 Dec, the owner's model sheet (front, side, back): solid 3D figures with bones
                    if solid_actor.available(look["cast3d"]):
                        self.actors[nm] = solid_actor.SolidActor(look["cast3d"], tmp)
                    else:
                        self.actors[nm] = (puppet.PuppetActor if puppet.available(look["cast3d"]) else card_actor.CardActor)(look["cast3d"], tmp)
                elif scan_actor.available(look["cast3d"]) and os.environ.get("BUBU_SCAN", "1") != "0":
                    self.actors[nm] = scan_actor.ScanActor(look["cast3d"])  # made from the owner's own pictures
                else:
                    from cast3d.actor import CastActor
                    self.actors[nm] = CastActor(look["cast3d"])
            elif look.get("animal") and look["animal"] in ANIMAL_LOOK:
                self.actors[nm] = Animal(nm, look["animal"], scale=float(look.get("scale", 0.62)) * 1.6)
            elif look.get("animal"):
                continue
            elif look.get("kid") or look.get("grown"):
                self.actors[nm] = Person(nm, look)
        for a in self.actors.values():
            set_hidden(a.objs, True)
        self.animals = {}  # prop animals (the lion, the cow...)
        self.cur_bg = None
        self.vis = set()

    # mapping 2D -> 3D
    def X(self, x):
        return self.world_x(x, self.vertical)

    @staticmethod
    def world_x(x, vertical):
        if vertical:  # Shorts: the tall frame is narrow, so the story's x is squeezed like the 2D engine does
            v = 0.5 + (x - 0.5) * 1.4
            if 0.0 <= x <= 1.0:
                v = min(0.97, max(0.03, v))
            return (v - 0.5) * 3.9
        return (x - 0.5) * 2 * HALF

    @staticmethod
    def _aim(obj, target):
        from mathutils import Vector
        d = Vector(target) - obj.location
        obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    @staticmethod
    def speaker_at(scn, t):
        """studio-v2: who is talking at time t of the scene (None between lines)."""
        for e in scn.get("say", []):
            t0, who, x = e[0], e[1], e[2]
            if isinstance(x, dict) and x.get("actor"):  # the narrator tells it, this character acts it
                who = x["actor"]
            dur = x.get("dur", 1.5) if isinstance(x, dict) else 0.35 + 0.28 * len(str(x).split())
            if t0 - 0.1 <= t <= t0 + dur + 0.1:
                return who
        return None

    def speaker_weight(self, scn, t):
        """0..1, eased: how much the camera leans toward the current speaker (smooth, never a jump)."""
        best = (None, 0.0)
        for e in scn.get("say", []):
            t0, who, x = e[0], e[1], e[2]
            if isinstance(x, dict) and x.get("actor"):
                who = x["actor"]
            if who not in self.actors or who in ("narrator", "N"):
                continue
            dur = x.get("dur", 1.5) if isinstance(x, dict) else 0.35 + 0.28 * len(str(x).split())
            a = min(1.0, max(0.0, (t - t0 + 0.2) / 0.9), max(0.0, (t0 + dur + 0.7 - t) / 0.9))
            a = a * a * (3 - 2 * a)
            if a > best[1]:
                best = (who, a)
        return best

    def warm_up(self, frames):
        """Poses the children through all the frames this machine will draw, without drawing: every face they need is made
        before the first picture (made in between, the renderer now and then loses another material)."""
        if not any(hasattr(a, "face_mat") for a in self.actors.values()):
            return
        self.dry = True
        try:
            for i in frames:
                self.frame(i / FPS3D, "")
        finally:
            self.dry = False
        for a in self.actors.values():
            if hasattr(a, "faces"):
                a.keep_faces()

    def lips(self, scn, t, name):
        """The mouth of a child who is speaking right now (its own voice, not the narrator's): studio/cast3d/lipsync.py."""
        for e in scn.get("say", []):
            x = e[2]
            if e[1] != name or not isinstance(x, dict) or not x.get("wav") or not e[0] <= t <= e[0] + float(x.get("dur", 0)):
                continue
            from cast3d import lipsync
            cache = self.__dict__.setdefault("_lips", {})
            if x["wav"] not in cache:
                try:
                    cache[x["wav"]] = lipsync.track(x.get("hi") or "", x["wav"])
                except Exception as err:  # no lips is no reason to lose the video
                    print("lip-sync skipped:", repr(err)[:120])
                    cache[x["wav"]] = None
            return lipsync.at(cache[x["wav"]], t - e[0])
        return None

    def tell_of(self, scn, t, name):
        """0..1, eased: how much the line being told at time t is this child's. Worked out per child, so two lines that
        follow each other cross-fade (speaker_weight switches from one to the other on a single frame)."""
        best = 0.0
        for e in scn.get("say", []):
            t0, who, dur, _ = self._line(e)
            if who == name:
                best = max(best, min(1.0, max(0.0, (t - t0 + 0.2) / 0.7), max(0.0, (t0 + dur + 0.5 - t) / 0.7)))
        return best * best * (3 - 2 * best)

    # ------------------------------------------------------------------ the cinematographer (Munna & Mama stories)
    # 9 Dec 2026 (owner: "camera like a real film camera"): every value below is a pure function of (story, scene, time):
    # the 20 render machines each draw every 20th frame, so nothing may be carried from one frame to the next.
    SHOT_LENS = {"wide": 28.0, "two": 35.0, "single": 50.0, "angle": 45.0, "low": 24.0, "insert": 55.0}
    # how much each action shakes the "handheld" camera (0 calm .. 1 wild)
    ACTION_ENERGY = {"jump": 1.0, "spin": 1.0, "run": 1.0, "dance": 0.85, "hop": 0.8, "roll": 0.8, "surprised": 0.6,
                     "shake": 0.55, "laugh": 0.5, "walk": 0.45, "shiver": 0.4, "clap": 0.35, "wave": 0.25, "nod": 0.15}
    EMOTIONAL = ("sad", "surprised", "shake", "shiver", "scared", "cry")
    LIFT = {"jump": 0.55, "spin": 0.3, "hop": 0.3, "dance": 0.15}  # how far above the head a jump reaches (headroom)
    MAX_SIDE = math.radians(34)  # picture-card actors turn to the lens: past ~35-40 degrees off the front they look like paper

    @staticmethod
    def _ease(u):
        """smootherstep: a move starts and stops with zero speed and zero acceleration (no jerk)."""
        u = min(1.0, max(0.0, u))
        return u * u * u * (u * (6 * u - 15) + 10)

    @staticmethod
    def _line(e):
        """(start, who acts it, duration, text) of one say entry."""
        t0, who, x = float(e[0]), e[1], e[2]
        if isinstance(x, dict):
            who = x.get("actor") or who
            return t0, who, float(x.get("dur", 1.5)), " ".join(str(x.get(k) or "") for k in ("hi", "ur", "en", "text"))
        return t0, who, 0.35 + 0.28 * len(str(x).split()), str(x)

    @staticmethod
    def _seed(scn):
        return int(round(float(scn.get("_t0", 0)) * 1000)) * 7 + sum(map(ord, str(scn.get("background", ""))))

    def _dims(self, name):
        """(height of the top of the head, width) of a character in world units."""
        a = self.actors.get(name)
        top = getattr(a, "ch", None) or getattr(a, "H", 2.15) * 1.05
        return float(top), float(getattr(a, "cw", None) or 0.9)

    def _cast_at(self, scn, t, stage=False):
        """Where every character of the scene stands at time t (world X, Y), from the story's keyframes.
        stage=True: a child still walking in from outside the picture counts as standing at the edge (the camera
        frames the place they walk into instead of chasing them off-stage)."""
        d = scn["duration"]
        out = {}
        for name, ch in (scn.get("characters") or {}).items():
            if name not in self.actors:
                continue
            if ("enter" in ch and t < ch["enter"]) or ("exit" in ch and t > ch["exit"]):
                continue
            x = keyframes(ch.get("x", 0.5), t, d, 0.5)
            if stage:
                x = min(0.97, max(0.03, x))
            out[name] = (self.X(x), -0.35 * ch.get("depth", 0) + self.lane(scn, t, name))
        return out

    def lane(self, scn, t, name):
        """20 Dec: side by side the two children walk in two lanes, the girl a step in front (they went through each other when
        they ran together). Eased with the distance between them; 0 as soon as there is room."""
        ch = scn.get("characters") or {}
        pair = [n for n in ch if hasattr(self.actors.get(n), "parts3")]
        if len(pair) != 2 or name not in pair:
            return 0.0
        for n in pair:
            if ("enter" in ch[n] and t < ch[n]["enter"]) or ("exit" in ch[n] and t > ch[n]["exit"]):
                return 0.0
        a, b = (self.X(keyframes(ch[n].get("x", 0.5), t, scn["duration"], 0.5)) for n in pair)
        u = max(0.0, min(1.0, (1.45 - abs(a - b)) / 0.75))
        u = u * u * (3 - 2 * u)
        return (-0.28 if name == min(pair, key=lambda n: n != "munna") else 0.36) * u

    def shot_plan(self, scn):
        """A list of shots (start time, kind, subject) for a scene, the way an animation director cuts it:
        an establishing wide shot in a new place, singles on whoever speaks (alternating straight and angled),
        a two-shot for the narrator and for reactions, a low hero angle for jumps, a close single for a sad or
        surprised line (the camera then pushes in), an insert on the story's object. Cuts never come closer than
        1.5 s apart, never in the last second of a scene, and never to the same framing (no jump cuts)."""
        key = id(scn)
        if key in self._plans:
            return self._plans[key]
        if scn.get("shot") in self.SHOT_LENS:  # the story asks for one framing (the ghost between the two must be seen)
            self._plans[key] = [(0.0, scn["shot"], scn.get("shot_subj"))]  # Dec 13: and on whom (the Shorts' hook)
            return self._plans[key]
        r = random.Random(int(scn.get("_t0", 0) * 1000) + len(scn.get("say", [])))
        d = scn["duration"]
        acts = {n: ch.get("actions") or [] for n, ch in (scn.get("characters") or {}).items()}
        n_chars = len([n for n in acts if n in self.actors])
        shots = []

        def add(st, kind, subj):
            if shots and shots[-1][1] == kind and (kind in ("two", "wide") or shots[-1][2] == subj):
                return False  # the same framing again would be a jump cut: the shot simply goes on
            shots.append((st, kind, subj))
            return True

        sc_list = self.r2d.scenes  # decided from the story alone, so all 20 render machines cut the same way
        idx = next((k for k, x in enumerate(sc_list) if x is scn), 0)
        new_place = idx == 0 or sc_list[idx - 1].get("background") != scn.get("background")
        if new_place:  # Shorts (tall frame): open on the two of them, close enough to see their faces (the hook)
            add(0.0, "two" if self.vertical else "wide", None)
        last_speaker, flip = None, r.random() < 0.5
        for e in sorted(scn.get("say", []), key=lambda e: e[0]):
            t0, who = float(e[0]), e[1]
            if isinstance(e[2], dict) and e[2].get("actor"):  # narrated line: the camera goes to who acts it
                who = e[2]["actor"]
            st = max(0.0, t0 - 0.15)
            if shots and st - shots[-1][0] < 1.5:
                continue
            if st > 0.01 and d - st < 1.0:  # a cut in the last second would flash by
                continue
            busy = [a[1] for a in acts.get(who, []) if abs(a[0] - t0) < 0.6]
            if who in self.actors:
                if any(a in ("jump", "dance", "spin") for a in busy):
                    kind = "low"
                elif any(a in self.EMOTIONAL for a in busy):
                    kind = "single"  # sad / surprised: close on the face, the camera pushes in slowly
                elif n_chars < 2:
                    kind = "single" if (len(shots) % 2) else "angle"
                elif who == last_speaker:
                    kind = "two"
                else:
                    flip = not flip
                    kind = "angle" if flip else "single"
                add(st, kind, who)
                last_speaker = who
            else:  # the narrator: show the situation
                props = scn.get("props") or []
                if props and r.random() < 0.45:
                    add(st, "insert", 0)
                else:
                    add(st, "two" if n_chars > 1 else "single", None)
        if shots and 0.01 < shots[0][0] < 0.7:  # the first line comes right away: no flash of another shot before it
            shots[0] = (0.0,) + tuple(shots[0][1:])
        if not shots or shots[0][0] > 0.01:
            shots.insert(0, (0.0, "two" if n_chars > 1 else "single", None))
        # a reaction two-shot near the end of long scenes
        if d - shots[-1][0] > 4.5:
            add(d - 2.2, "two", None)
        self._plans[key] = shots
        return shots

    def _shot_at(self, scn, t):
        shots = self.shot_plan(scn)
        i = max([k for k, sh in enumerate(shots) if sh[0] <= t + 1e-6] or [0])
        return i, shots

    def _shot_info(self, scn, i):
        """Everything about shot i that does not change while it runs: the framing kind, which side the camera
        stands, the motivated move (push-in, arc, pull-out, pan), how high the children may jump, the f-stop.
        Worked out from the story alone (cached only to save time; every machine gets the same answer)."""
        ck = (id(scn), i)
        cache = self.__dict__.setdefault("_shot_infos", {})
        if ck in cache:
            return cache[ck]
        shots = self.shot_plan(scn)
        d = scn["duration"]
        s0, kind, subj = shots[i]
        s1 = shots[i + 1][0] if i + 1 < len(shots) else d
        L = max(0.05, s1 - s0)
        r = random.Random(self._seed(scn) * 31 + i)
        side = 1 if (sum(map(ord, scn.get("background", "meadow"))) % 2) else -1  # one side of the line per place
        P = [self._cast_at(scn, s0 + L * f, stage=True) for f in (0.0, 0.5, 0.999)]
        present = set().union(*[set(p) for p in P])
        toward, near = side, False
        if kind in ("single", "angle", "low") and subj in present:
            pm = next(p for p in (P[1], P[0], P[2]) if subj in p)
            others = [p[0] for n, p in pm.items() if n != subj]
            if others:
                toward = 1 if others[0] > pm[subj][0] else -1
            near = any(abs(p[subj][0] - q[0]) < 1.7 for p in P if subj in p for n, q in p.items() if n != subj)
            if kind == "angle" and near:  # the friend stands too close: they would block the view
                kind = "single"
        elif kind in ("single", "angle", "low"):
            kind = "two" if len(present) > 1 else ("single" if present else "wide")
            subj = None if kind != "single" else next(iter(present))
        if not present and kind != "insert":
            kind = "wide"
        wth = None
        if kind == "insert":  # the child standing by the story's object for the whole shot (frames them together)
            pr = (scn.get("props") or [{}])[0]
            gone = min(float(pr.get("end", 1e9)), float(pr.get("pop_at") if pr.get("pop_at") is not None else 1e9))
            px0 = self.X(keyframes(pr.get("x", 0.5), s0, d, 0.5))
            for nme in sorted(present, key=lambda n_: min(abs(p[n_][0] - px0) for p in P if n_ in p)):
                top, cw = self._dims(nme)
                ok = True
                for f, p in zip((0.0, 0.5, 0.999), P):
                    tt = s0 + L * f
                    px = self.X(keyframes(pr.get("x", 0.5), tt, d, 0.5))
                    yv = pr.get("y")
                    pz = 0.0 if yv is None else (1 - keyframes(yv, tt, d, 0.5)) * 5.4 - 0.7
                    ok = ok and nme in p and (pr.get("held_by") == nme or (abs(p[nme][0] - px) < 1.6 + cw * 0.5 and pz < top + 0.6))
                if ok:
                    wth = nme
                    break
            if gone < s0 + 0.5 * L or float(pr.get("start", 0)) > s0 + 0.5 * L:  # the object is not there for most of it
                kind, wth = ("two" if len(present) > 1 else ("single" if present else "wide")), None
                subj = next(iter(sorted(present)), None) if kind == "single" else None
        # the beat that motivates the move: the line that opens the shot (or the one playing when it starts)
        lines = [self._line(e) for e in sorted(scn.get("say", []), key=lambda e: e[0])]
        beat = next((ln for ln in lines if s0 - 0.35 <= ln[0] <= s0 + 0.6), None)
        beat = beat or next((ln for ln in lines if ln[0] <= s0 + 0.6 <= ln[0] + ln[2]), None)
        emo = False
        if beat:
            emo = ("?" in beat[3] or "؟" in beat[3]) and beat[1] not in self.actors  # the narrator asks: suspense
            ch = (scn.get("characters") or {}).get(beat[1]) or {}
            for tt in (beat[0] + 0.2, beat[0] + beat[2] * 0.6):
                act, _ = active_item(ch.get("actions"), tt, "idle")
                mood, _ = active_item(ch.get("mood"), tt, ACTION_MOOD.get(act, "happy"))
                emo = emo or act in self.EMOTIONAL or mood in self.EMOTIONAL
            emo = emo or ("?" in beat[3] and kind in ("single", "angle"))
        push = {"wide": 0.07, "two": 0.04, "single": 0.05, "angle": 0.05, "low": 0.03, "insert": 0.12}[kind]
        if emo:
            push = 0.17 if kind in ("single", "angle", "insert") else 0.13
        last = i == len(shots) - 1
        pull = min(1.7, L * 0.45) if (last and L >= 2.2 and not emo) else 0.0  # a gentle pull-out ends the scene
        arc = 0.0
        if kind == "two":
            arc = r.choice((-1, 1)) * math.radians(3.0)  # a slight orbit around the pair (6 degrees over the shot)
        elif kind == "wide":
            arc = side * math.radians(3.0)
        elif kind in ("single", "angle"):
            arc = r.choice((-1, 1)) * math.radians(1.2)
        follow = [subj] if kind in ("single", "angle", "low") else sorted(present)
        moving = any(n in P[0] and n in P[2] and abs(P[0][n][0] - P[2][n][0]) > 0.35 for n in follow)
        lift = {}
        for n, ch in (scn.get("characters") or {}).items():
            acts = sorted(ch.get("actions") or [], key=lambda a: a[0])
            mx = 0.0
            for k, (a, nm) in enumerate(acts):
                b = acts[k + 1][0] if k + 1 < len(acts) else d + 1
                if a < s1 and b > s0:
                    mx = max(mx, self.LIFT.get(nm, 0.0))
            mx = max(mx, 0.12 if any(a[1] == "surprised" for a in acts) else 0.0)
            lift[n] = mx + max(0.0, keyframes(ch.get("y"), s0 + L / 2, d, 0.0) * 5.4)
        fstop = {"single": 1.1, "angle": 1.1, "insert": 1.4, "low": 1.8, "two": 1.5, "wide": 3.0}[kind]  # Dec 15: a soft background, like a film
        info = dict(s0=s0, s1=s1, L=L, kind=kind, subj=subj, side=side, toward=toward, near=near, push=push, emo=emo,
                    pull=pull, arc=arc, moving=moving, partner=wth, lift=lift, fstop=fstop, lens=self.SHOT_LENS[kind],
                    ph=[r.uniform(0, math.tau) for _ in range(24)])
        cache[ck] = info
        return info

    def _frame_raw(self, scn, t, info):
        """The operator's framing at time t, before any smoothing: (target x, y, z, frame width, yaw, camera height)."""
        V = self.vertical
        kind, subj, side, toward = info["kind"], info["subj"], info["side"], info["toward"]
        pos = self._cast_at(scn, t, stage=True)
        xs = [p[0] for p in pos.values()] or [0.0]
        mid, spread = (min(xs) + max(xs)) / 2, max(xs) - min(xs)
        cards = any(hasattr(x, "eye_parts") for x in self.actors.values())
        if kind == "insert":  # the story's object (where frame() puts its card: bottom-centre on its ground point)
            pr = (scn.get("props") or [{}])[0]
            d = scn["duration"]
            px = self.X(keyframes(pr.get("x", 0.5), t, d, 0.5))
            yv = pr.get("y")
            pz = 0.0 if yv is None else (1 - keyframes(yv, t, d, 0.5)) * 5.4 - 0.7
            sz = keyframes(pr.get("size"), t, d, 0.15) * 5.4 * 2.0
            hb = pr.get("held_by")
            if hb in pos:
                px, pz = pos[hb][0] + pr.get("hand", 1) * 0.45, self._dims(hb)[0] / 1.05 * 0.45 + (1.4 if pr.get("type") == "balloon" else 0)
            pz += 0.3 if pr.get("motion") == "bounce" else 0.0
            lo_z, hi_z = pz, pz + 0.75 * sz
            w = max(1.6 if V else 2.2, sz * 1.6)
            tx = px
            wi = info.get("partner")
            if wi in pos:  # a child right by the object all through the shot: their face comes into the shot too
                top, cw = self._dims(wi)
                lo_z, hi_z = min(lo_z, top * 0.45), max(hi_z, top + 0.15)
                tx = (px + pos[wi][0]) / 2
                w = max(w, abs(px - pos[wi][0]) + cw + 0.8)
            elif pz > 1.2:  # an object up high: frame it clear of the heads below (never a cut-off head)
                lo_z = max(lo_z, max([self._dims(n_)[0] for n_ in pos] or [0.0]) + 0.35)
            aspect = self.sc.render.resolution_y / max(1, self.sc.render.resolution_x)
            w = max(w, (hi_z - lo_z) * 1.3 / aspect)
            return tx, -0.9, max(0.25, (lo_z + hi_z) / 2), w, side * math.radians(12), 0.15
        if kind in ("single", "angle", "low") and subj in pos:
            sx, sy = pos[subj]
            near = info["near"]
            if kind == "single":  # a close friend must stay behind, not in front of the lens
                tx, ty, tz, w, yaw, cz = sx, sy, 1.6, (1.45 if V else 2.9), (-toward if near else side) * math.radians(14), 0.15
            elif kind == "angle":  # from the listener's side: the speaker in a 3/4 view, the friend just out of frame
                tx, ty, tz, w, yaw, cz = sx, sy, 1.6, (1.6 if V else 3.1), toward * math.radians(26), 0.12
            else:  # low hero angle: up at the child, sky behind
                tx, ty, tz, w, yaw, cz = sx, sy, 1.4, (2.3 if V else 3.8), (-toward if near else side) * math.radians(16), -0.7
            if cards:
                w *= 1.3 if V else 1.45  # characters made from pictures: medium shots (Shorts a little tighter)
            return tx + (0.0 if V else 0.25 * toward), ty, tz, w, yaw, cz  # look room on the side they face
        if kind in ("two", "single", "angle", "low"):  # (a single whose child is not on stage yet: hold the pair)
            return mid, -0.2, 1.3, max(2.1 if V else 4.2, spread + (1.0 if V else 2.6)), side * math.radians(14), 0.2
        return mid, 0.0, 1.2, max(4.2 if V else 8.5, spread + (2.4 if V else 5.0)), side * math.radians(10), 1.4

    def sliver(self, scn, t, pr):
        """16 Dec: an animal that stands still mostly outside a close shot of a child showed as a strip (one eye, a tail) at
        the picture's edge: it is left out of that shot. Decided once per shot from the story, so all machines agree."""
        if not self.cinema or isinstance(pr.get("x"), list):
            return False
        i, _ = self._shot_at(scn, t)
        info = self._shot_info(scn, i)
        if info["kind"] not in ("single", "angle"):
            return False
        ck = (id(scn), i, id(pr))
        cache = self.__dict__.setdefault("_slivers", {})
        if ck not in cache:
            tx, _y, _z, w, *_ = self._frame_raw(scn, info["s0"] + info["L"] / 2, info)
            cache[ck] = abs(self.X(pr.get("x", 0.5)) - tx) > w * 0.46
        return cache[ck]

    def _frame_smooth(self, scn, t, info, half=0.55, n=4):
        """The framing averaged over a short window (a raised-cosine filter) kept inside the shot: whatever the
        children do, the camera follows with weight and never jumps; cuts stay clean at shot boundaries."""
        s0, s1 = info["s0"], info["s1"] - 1e-3
        acc, wsum = [0.0] * 6, 0.0
        for k in range(-n, n + 1):
            w = math.cos(math.pi * k / (2 * n + 2)) ** 2
            f = self._frame_raw(scn, min(s1, max(s0, t + half * k / n)), info)
            for j in range(6):
                acc[j] += w * f[j]
            wsum += w
        return [a / wsum for a in acc]

    def _ndc(self, C, T, p, lens):
        """Where world point p lands in the picture (-1..1 across, -1..1 up) for a camera at C aimed at T."""
        f = [T[k] - C[k] for k in range(3)]
        fl = math.sqrt(sum(v * v for v in f)) or 1.0
        f = [v / fl for v in f]
        rt = [f[1], -f[0], 0.0]
        rl = math.hypot(rt[0], rt[1]) or 1.0
        rt = [v / rl for v in rt]
        up = [rt[1] * f[2] - rt[2] * f[1], rt[2] * f[0] - rt[0] * f[2], rt[0] * f[1] - rt[1] * f[0]]
        dv = [p[k] - C[k] for k in range(3)]
        z = max(0.05, sum(dv[k] * f[k] for k in range(3)))
        k = lens / 18.0
        aspect = self.sc.render.resolution_y / max(1, self.sc.render.resolution_x)
        return sum(dv[j] * rt[j] for j in range(3)) / z * k, sum(dv[j] * up[j] for j in range(3)) / z * k / aspect

    def _rig(self, scn, t, info, pan=True):
        """Camera position and aim point at time t (no handheld float yet)."""
        tx, ty, tz, width, yaw, cz = self._frame_smooth(scn, t, info, half=0.9 if info["kind"] in ("two", "wide") else 0.6)
        s0, s1, L, kind = info["s0"], info["s1"], info["L"], info["kind"]
        V = self.vertical
        # the motivated move: an eased push-in (dolly) over the shot, a slight arc, a pull-out to end the scene
        end = s1 - info["pull"]
        u = self._ease((t - s0) / max(0.6, end - s0))
        width *= 1 - info["push"] * u
        if info["pull"]:
            width *= 1 + 0.12 * self._ease((t - end) / info["pull"])
        yaw += info["arc"] * (2 * self._ease((t - s0) / max(0.6, L)) - 1)
        if kind == "low":
            cz += 0.2 * u  # a slow crane up
        lens = info["lens"]
        aspect = self.sc.render.resolution_y / max(1, self.sc.render.resolution_x)
        pos = self._cast_at(scn, t, stage=True)
        keep = [info["subj"]] if kind in ("single", "angle", "low") else ([] if kind == "insert" else list(pos))
        keep = [n for n in keep if n in pos]
        lo = {"single": 0.6, "angle": 0.6, "low": 0.5}.get(kind)
        hi = 0.76 if V else 0.78

        def place():
            dist = width * lens / 36.0
            return (tx + dist * math.sin(yaw), ty - dist * math.cos(yaw), tz + cz)

        if kind == "insert":  # Dec 15: a child half outside the picture of the story's thing (cut down the middle): widen to
            # take them in; one who stands well outside stays outside. Decided once per shot, so nothing jumps.
            mid = self._cast_at(scn, (s0 + s1) / 2, stage=True)
            C0 = place()
            keep = [n for n in pos if n in mid and abs(self._ndc(C0, (tx, ty, tz), (mid[n][0], mid[n][1], 1.2), lens)[0]) < 1.12]

        # keep the framing safe: both children inside a two-shot, the head under the top of the frame (headroom);
        # in a close shot the face sits in the upper third, like a real operator would frame it
        for _ in range(3):
            C = place()
            if not keep:
                break
            if kind in ("two", "wide", "insert"):
                mx = 0.0
                for nme in keep:
                    top, cw = self._dims(nme)
                    x, y = pos[nme]
                    for dx in (-0.42 * cw, 0.42 * cw):
                        mx = max(mx, abs(self._ndc(C, (tx, ty, tz), (x + dx, y, top * 0.6), lens)[0]))
                edge = 0.95 if V else 0.86  # Shorts: closer, the tall frame is mostly sky and ground otherwise
                if mx > edge:
                    width *= min(mx / edge, 1.5)
                    C = place()
            hy = -9.0
            for nme in keep:
                top, cw = self._dims(nme)
                x, y = pos[nme]
                hy = max(hy, self._ndc(C, (tx, ty, tz), (x, y, top + info["lift"].get(nme, 0.0)), lens)[1])
            halfH = width / 2 * aspect
            if hy > hi:
                tz += (hy - hi) * halfH
            elif lo is not None and hy < lo:
                tz -= min(lo - hy, 0.5) * halfH
        tz = max(0.45, tz)
        C = place()
        if pan and info["moving"]:
            # a child walks: the camera stays planted and pans with them (moving only half as far itself)
            Cm, _ = self._rig(scn, (s0 + s1) / 2, info, pan=False)
            C = (0.45 * C[0] + 0.55 * Cm[0], C[1], C[2])
        # never too far to the side of anyone in the picture: a card seen from past ~35 degrees looks like paper.
        # The child the shot is about comes first; a child well outside the frame does not count (eased, no jump).
        lo_x, hi_x = -1e9, 1e9
        for nme in sorted(pos, key=lambda n: n not in keep):
            x, y = pos[nme]
            D = max(0.5, y - C[1])
            vis = min(1.0, max(0.0, (1.35 - abs(self._ndc(C, (tx, ty, tz), (x, y, 1.2), lens)[0])) / 0.35))
            lim = self.MAX_SIDE + (1 - self._ease(vis)) * math.radians(50)
            a, b = max(lo_x, x - D * math.tan(lim)), min(hi_x, x + D * math.tan(lim))
            lo_x, hi_x = (a, b) if a <= b else ((a + b) / 2,) * 2  # no room for both: meet halfway (no jump)
        cx = min(hi_x, max(lo_x, C[0]))
        C = (cx, C[1], max(0.3, C[2]))
        return C, (tx, ty, tz)

    def _energy(self, scn, t):
        """0 (calm) .. 1 (jumping, dancing): how lively the moment is, eased in and out (no sudden change)."""
        e = 0.0
        d = scn["duration"]
        for name, ch in (scn.get("characters") or {}).items():
            if name not in self.actors:
                continue
            acts = sorted(ch.get("actions") or [], key=lambda a: a[0])
            for k, (a, nm) in enumerate(acts):
                lvl = self.ACTION_ENERGY.get(nm, 0.0)
                b = acts[k + 1][0] if k + 1 < len(acts) else d + 1
                if lvl and b > a:
                    e = max(e, lvl * min(self._ease((t - a + 0.35) / 0.7), self._ease((b + 0.35 - t) / 0.7)))
        return e

    def _float(self, info, t, j, e):
        """Low-frequency handheld/steadicam noise in -1..1 on channel j: a sum of slow sines with the shot's own
        phases (same on every machine); a quicker component joins in only on lively beats."""
        ph = info["ph"]
        f0 = 0.11 + 0.035 * j
        v = 0.52 * math.sin(math.tau * f0 * t + ph[j]) + 0.3 * math.sin(math.tau * f0 * 2.37 * t + ph[j + 6]) \
            + 0.18 * math.sin(math.tau * f0 * 4.71 * t + ph[j + 12])
        return v * (1 - 0.35 * e) + 0.35 * e * math.sin(math.tau * (1.1 + 0.13 * j) * t + ph[j + 18])

    def _focus_on(self, scn, t, info, pos):
        """Whom the lens should be sharp on at time t: the child the shot is about, or in a two-shot the child
        acting the current (or last) line."""
        if info["kind"] in ("single", "angle", "low") and info["subj"] in pos:
            return info["subj"]
        who = None
        for ln in sorted((self._line(e) for e in scn.get("say", [])), key=lambda x: x[0]):
            if ln[0] - 0.15 <= t and ln[1] in pos:
                who = ln[1]
        if who is None and pos:
            who = info["subj"] if info["subj"] in pos else min(pos, key=lambda n: abs(pos[n][0]))
        return who

    def cine_camera(self, scn, t):
        if not getattr(self, "_lights_hidden", False):
            # a soft fill light that travels with the camera: faces are never left in shadow, whatever the angle
            bpy.ops.object.light_add(type="AREA", location=(0, 0.35, 0))
            fl = bpy.context.object; fl.data.energy = 140; fl.data.size = 2.5; fl.data.color = (1.0, 0.95, 0.9)
            fl.parent = self.cam; fl.location = (0, 0.35, 0); fl.rotation_euler = (0, 0, 0)
            self._camfill = fl
            self.hide_lights_from_lens(); self._lights_hidden = True
        i, shots = self._shot_at(scn, t)
        info = self._shot_info(scn, i)
        C, T = self._rig(scn, t, info)
        # handheld / steadicam float: a few millimetres and a fraction of a degree, livelier on action beats
        e = self._energy(scn, t)
        ap = 0.004 + 0.018 * e
        ar = math.radians(0.05 + 0.3 * e)
        C = (C[0] + ap * self._float(info, t, 0, e), C[1] + 0.6 * ap * self._float(info, t, 1, e),
             C[2] + 0.8 * ap * self._float(info, t, 2, e))
        self.cam.location = C
        self._aim(self.cam, T)
        # Dec 15: that light is softer the closer the camera comes (a held apple or ball in a close shot burnt out)
        self._camfill.data.energy = 140 * min(1.0, max(0.12, (math.dist(C, T) / 7.5) ** 2))
        rx, ry, rz = self.cam.rotation_euler
        self.cam.rotation_euler = (rx + ar * self._float(info, t, 3, e), ry + 0.5 * ar * self._float(info, t, 4, e),
                                   rz + ar * self._float(info, t, 5, e))
        lens = info["lens"]
        self.cam.data.lens = lens
        # focus: on the active child, with a smooth focus pull (about half a second) when the subject changes
        if info["kind"] == "insert" or not self._cast_at(scn, t):
            fd = math.dist(C, T)
        else:
            num = den = 0.0
            for k in range(-3, 4):
                ts = min(info["s1"] - 1e-3, max(info["s0"], t + 0.3 * k / 3))
                w = math.cos(math.pi * k / 8) ** 2
                ps = self._cast_at(scn, ts)
                who = self._focus_on(scn, ts, info, ps)
                if who is None or who not in ps:
                    continue
                top, _ = self._dims(who)
                x, y = ps[who]
                num += w * math.dist(C, (x, y - 0.05, top * 0.76))
                den += w
            fd = num / den if den else math.dist(C, T)
        self.cam.data.dof.focus_distance = max(0.5, fd)
        self.cam.data.dof.aperture_fstop = info["fstop"]

    def hide_lights_from_lens(self):
        """Area lights are big panels: from a low or angled camera their dark back side showed up in the sky."""
        for o in bpy.data.objects:
            if o.type == "LIGHT":
                try:
                    o.visible_camera = False
                except AttributeError:
                    pass

    def camera(self, scn, t):
        if self.cinema:
            return self.cine_camera(scn, t)
        """studio-v2 cinema camera: a little from the side (3/4 view, not flat from the front), at a child's eye level,
        a slow lean and push-in toward whoever is talking, and a shallow-focus lens."""
        cam = scn.get("camera", {})
        d = scn["duration"]
        z = keyframes(cam.get("zoom"), t, d, 1.0)
        fx, fy = cam.get("focus", [0.5, 0.65])
        if cam.get("focus_x"):
            fx = keyframes(cam["focus_x"], t, d, fx)
        tx = self.X(fx) * (1 - 1 / max(z, 1e-3))
        who, w = self.speaker_weight(scn, t)
        if who is not None and w > 0:
            ch = (scn.get("characters") or {}).get(who) or {}
            sx = self.X(keyframes(ch.get("x", 0.5), t, d, 0.5))
            tx = tx + (sx - tx) * 0.45 * w
            z = z * (1 + 0.14 * w)
        xs = [self.X(keyframes(c.get("x", 0.5), t, d, 0.5)) for c in (scn.get("characters") or {}).values()]
        spread = (max(xs) - min(xs)) if xs else 0.0
        if self.vertical:
            width = max(3.3, spread + 2.0)  # everybody in the scene stays in the picture
        else:
            width = max(7.2, spread + 3.0)
        width /= max(z, 0.3)
        if xs:  # keep everybody inside the frame, however the camera leans
            half = width / 2 - 0.55
            if max(xs) - min(xs) > 2 * half:
                width = max(xs) - min(xs) + 1.1; half = width / 2 - 0.55
            tx = min(max(tx, max(xs) - half), min(xs) + half)
        dist = 11.0
        # the side of the 3/4 view stays the same for a whole place (the 180-degree rule: no jumping across the line)
        bg = scn.get("background", "meadow")
        yaw = self.yaw * (1 if (sum(map(ord, bg)) % 2) else -1)
        tz = 1.45 if self.vertical else 1.6
        target = (tx, -0.6, tz)
        self.cam.location = (tx + dist * math.sin(yaw), -0.6 - dist * math.cos(yaw), tz + 0.55)
        self._aim(self.cam, target)
        self.cam.data.lens = 36 * dist / width
        self.cam.data.dof.focus_distance = dist

    def show_bg(self, kind):
        if kind == self.cur_bg:
            return
        for k, objs in self.sets.made.items():
            set_hidden(objs, True)
        objs = self.sets.get(kind)
        set_hidden(objs, False)
        night = kind == "night"
        # Dec 9: warmer daylight like the owner's official picture (the blue sky light made skin look grey in the shade)
        self.bgnode.inputs[0].default_value = hexc("#22265E") if night else (hexc("#A8D8FF") if kind in OUTDOOR else hexc("#FFF4E0"))  # sky-blue above the sky panel (low camera angles)
        self.bgnode.inputs[1].default_value = 0.6 if night else 0.9
        self.sun.data.energy = 1.6 if night else (3.4 if kind in OUTDOOR else 3.0)
        self.sun.data.color = (0.7, 0.78, 1.0) if night else (1.0, 0.92, 0.78)
        self.fill.data.energy = 650 if night else (450 if kind in OUTDOOR else 320)  # studio-v2: less flat front light
        self.bgnode.inputs[1].default_value *= 0.7
        self.bgcam.inputs[0].default_value = hexc("#1B1F5E") if night else (hexc(self.sets.sky_top.get(kind, Sets.SKY_TOP)) if kind in OUTDOOR else self.bgnode.inputs[0].default_value[:])
        self.bgcam.inputs[1].default_value = 1.2 if kind in OUTDOOR else 1.45  # 20 Dec: as bright as the sky panel (a pale corner showed past its edge)
        self.cur_bg = kind

    def scene_trees(self, scn):
        """A story can ask for a real 3D tree in a scene ("trees": [x, ...]): a ball stuck in it, a clue on a branch."""
        want = {round(float(x), 3) for x in scn.get("trees", [])}
        if not hasattr(self, "_trees"):
            self._trees = {}
        for x in want - set(self._trees):
            before = set(bpy.data.objects.keys())
            self.sets.tree(f"st_tree{len(self._trees)}", self.X(x), 0.8, 4.0)
            self._trees[x] = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
        for x, objs in self._trees.items():
            set_hidden(objs, x not in want)

    def frame(self, T, path):
        r = self.r2d
        scn = r.scenes[-1]
        for s in r.scenes:
            if s["_t0"] <= T < s["_t0"] + s["duration"]:
                scn = s
                break
        t = T - scn["_t0"]
        d = scn["duration"]
        self.show_bg(scn.get("background", "meadow"))
        self.sets.move(self.cur_bg, T)
        self.scene_trees(scn)
        self.camera(scn, t)
        if self.cur_bg == "rain" and getattr(self.sets, "drops", None) is not None:
            self.sets.drops.location.z = -((T * 8.5) % Sets.RAIN_H)
        chars = scn.get("characters", {})
        visible = set()
        names = list(chars.keys())
        for name, ch in chars.items():
            a = self.actors.get(name)
            if a is None:
                continue
            if ("enter" in ch and t < ch["enter"]) or ("exit" in ch and t > ch["exit"]):
                continue
            visible.add(name)
            x = keyframes(ch.get("x", 0.5), t, d, 0.5)
            x2 = keyframes(ch.get("x", 0.5), min(d, t + 0.08), d, 0.5)
            walking = abs(x2 - x) > 0.002
            action, tl = active_item(ch.get("actions"), t, "idle")
            ph = (sum(map(ord, name)) % 100) / 10
            st = animate(action, tl, T, 1.0, ph)
            st["_s"] = 1.0
            mood, _ = active_item(ch.get("mood"), t, ACTION_MOOD.get(action, "happy"))
            if action in ACTION_MOOD and not ch.get("mood"):
                mood = ACTION_MOOD[action]
            st["mood"] = mood
            st["_act"], st["_tl"] = action, tl
            st["_acts"], st["_t"] = ch.get("actions"), t
            xa, xb = keyframes(ch.get("x", 0.5), max(0.0, t - 0.04), d, 0.5), keyframes(ch.get("x", 0.5), min(d, t + 0.04), d, 0.5)
            st["_vx"] = (self.X(xb) - self.X(xa)) / max(1e-3, min(d, t + 0.04) - max(0.0, t - 0.04))

            def moving(s):  # signed 0..1 at scene time s
                v_ = (self.X(keyframes(ch.get("x", 0.5), min(d, max(0.0, s + 0.02)), d, 0.5)) - self.X(keyframes(ch.get("x", 0.5), min(d, max(0.0, s - 0.02)), d, 0.5))) / 0.04
                return max(-1.0, min(1.0, v_ / 0.45))
            st["_go"] = sum(moving(t + k * 0.05) * (1 - abs(k) / 6.0) for k in range(-5, 6)) / 6.0  # starts and stops take a third of a second
            st["_vis"] = self.lips(scn, t, name)
            st["_hold"] = next(((pr.get("hand", 1), pr.get("type") == "balloon") for pr in scn.get("props", []) if pr.get("held_by") == name
                                and pr.get("start", 0) - .2 <= t <= pr.get("end", d)), None)
            st["_tell"] = self.tell_of(scn, t, name)  # eased 0..1: this line is about / by this child (the hands talk along)
            if hasattr(a, "rig"):  # Dec 14: Munna & Mama ease from one action / mood into the next (no popping)
                blend_pose(st, ch, t, T, ph)
            facing = ch.get("facing", 1)
            if isinstance(facing, list):
                facing, _ = active_item(facing, t, 1)
            if walking:
                facing = 1 if x2 > x else -1
            bp = (T + ph * 0.37) % 3.4
            st["blink"] = 1.0 if bp < 0.12 else 0.0
            if action == "spin":
                st["_spin"] = tl * 9
            depth = ch.get("depth", 0)
            Y = -0.35 * depth + self.lane(scn, t, name)
            yoff = keyframes(ch.get("y"), t, d, 0.0) * 5.4
            if isinstance(a, Person) or hasattr(a, "rig"):
                a.pose(self.X(x), Y, st, T, facing, walking, r.mouth_at(name, T))
                if yoff:
                    a.root.location.z += yoff
            else:
                a.pose(self.X(x), Y - 0.3, T, facing, walking, mood, st["blink"], st.get("lift", 0) * 1.2)
        tells = {n: self.tell_of(scn, t, n) for n in visible if n in self.actors}
        if any(tells.values()):  # Dec 15: eased: the heads used to snap round when a line began or ended
            for name in visible:
                a = self.actors.get(name)
                if a is None or not (isinstance(a, Person) or hasattr(a, "rig")):
                    continue
                look = 0.0
                for spk, w_ in tells.items():
                    if spk != name and w_ > 0.0:
                        look += max(-0.32, min(0.32, (self.actors[spk].root.location.x - a.root.location.x) * 0.25)) * w_ * (1 - tells.get(name, 0.0))
                look = max(-0.32, min(0.32, look))
                if hasattr(a, "look"):  # Munna & Mama turn the head on its own axis (studio/cast3d/actor.py)
                    a.look(look)
                else:
                    a.head.rotation_euler.z += look
                a.root.rotation_euler.z += look * 0.35
        for name, a in self.actors.items():
            show = name in visible
            if show != (name in self.vis):
                set_hidden(a.objs, not show)
            if show and hasattr(a, "mouth_parts"):  # Munna & Mama: the talking mouth stays as pose() left it
                for o, h in zip(a.mouth_parts, a.mouth_hidden):
                    o.hide_render = h
            if isinstance(a, Person) and show and not hasattr(a, "rig"):  # open mouth or smile, as decided in pose()
                a.mouth.hide_render = not a._talk
                a.smile.hide_render = a._talk
        self.vis = visible
        if getattr(self, "dry", False):
            return
        # props
        for o in list(self.cards.cards.values()):
            o.hide_render = True
        for an in self.animals.values():
            set_hidden(an.objs, True)
        for i, pr in enumerate(scn.get("props", [])):
            if t < pr.get("start", 0) or t > pr.get("end", d):
                continue
            if pr.get("pop_at") is not None and t >= pr["pop_at"]:
                continue
            kind = pr.get("type", "ball")
            size = keyframes(pr.get("size"), t, d, 0.15)
            x = keyframes(pr.get("x", 0.5), t, d, 0.5)
            x2 = keyframes(pr.get("x", 0.5), min(d, t + 0.08), d, 0.5)
            yv = pr.get("y")
            z = 0.0 if yv is None else (1 - keyframes(yv, t, d, 0.5)) * 5.4 - 0.7
            tl = t - pr.get("start", 0)
            m = pr.get("motion")
            if m == "bounce":
                z += abs(math.sin(tl * 4)) * 0.6
            elif m == "float":
                z += math.sin(tl * 2) * 0.1
            X, Y = self.X(x), -0.9
            hb = pr.get("held_by")
            if hb and hb in self.actors and hb in visible:
                a = self.actors[hb]
                X = a.root.location.x + pr.get("hand", 1) * 0.45
                Y = a.root.location.y - 0.3
                z = (a.H * 0.45 if (isinstance(a, Person) or hasattr(a, "rig")) else 0.5) + (1.4 if kind == "balloon" else 0)
                if hasattr(a, "hand_world"):  # Dec 15: really in the hand (the balloon by the end of its string)
                    X, Y, z = a.hand_world(pr.get("hand", 1))
                    Y -= .05
                    z += size * 5.4 * 2.0 * (.40 if kind == "balloon" else -.10)
            k2 = ALIASES.get(kind, kind)
            if k2 in ANIMAL_LOOK:
                if self.sliver(scn, t, pr):
                    continue
                key = f"prop{k2}{'b' if pr.get('baby') else 'm'}"
                if key not in self.animals:
                    self.animals[key] = Animal(key, k2, baby=bool(pr.get("baby")), scale=size / 0.15 * 1.5 * (1 / 0.62 if pr.get("baby") else 1) * 0.62 / 0.62)
                an = self.animals[key]
                set_hidden(an.objs, False)
                walking = abs(x2 - x) > 0.002
                facing = (1 if x2 > x else -1) if walking else (1 if x < 0.5 else -1)
                try:  # its own sound ("meow!") opens its mouth and gives a happy hop
                    voice = max(r.mouth_at(k2, T), r.mouth_at(kind, T))
                except Exception:
                    voice = 0.0
                an.pose(X, 0.2, T, facing, walking, "happy", 1.0 if (T % 3.7) < 0.12 else 0.0, voice=voice)
                continue
            card = self.cards.get(kind, pr.get("color"), bool(pr.get("baby")))
            card.hide_render = False
            sz = size * 5.4 * 2.0
            card.scale = (sz, sz, sz)
            card.location = (X, Y, z - (sz * 0.02))
            appear = max(0.02, min(1.0, tl / 0.2)) if pr.get("pop_in", True) else 1.0
            card.scale = (sz * appear,) * 3
            # 20 Dec: a spinning thing turns like a top, standing on the ground (it turned about its lowest point like the hand of a
            # clock: half of the time it was under the lawn); a flat drawing only rocks
            solid_ = card.data.name.startswith("prop3d_")
            turn = (0, tl * 2.6) if solid_ else (.28 * math.sin(tl * 4), 0)
            card.rotation_euler = (math.pi / 2 - math.radians(4), turn[0], turn[1]) if m == "spin" else (math.pi / 2 - math.radians(4), 0, 0)
        if getattr(self, "frame_props_only", False):  # (tests: everything is placed, nothing drawn)
            return
        # Dec 15: the first picture of a new place ends with a fresh render engine. In the 14 Dec test two of the 20
        # machines lost a material when the park came back (black lawn, black sky) and kept it black to the end of the
        # video: a black flash 1-2 times a second. The engine no longer lives across places, and every picture is checked.
        r_ = self.sc.render
        n_mats = len(bpy.data.materials)  # a material made since the last picture (a new face): a fresh engine as well
        r_.use_persistent_data = self.cur_bg == getattr(self, "_bg_done", None) and n_mats == getattr(self, "_mats_done", n_mats)
        self._mats_done = n_mats
        self._bg_done = self.cur_bg
        r_.filepath = path
        bpy.ops.render.render(write_still=True)
        for again in range(2 if getattr(self, "_holes", 0) < 5 else 0):
            if not path.endswith(".jpg") or not black_hole(path):
                break
            print(f"3d: black hole in {os.path.basename(path)}, rendering it again with a fresh engine", flush=True)
            r_.use_persistent_data = False  # the first of these renders frees the damaged engine, the second has a new one
            bpy.ops.render.render(write_still=True)
        else:  # still black after both: it is really meant to be that dark; after five of those stop asking (time)
            if path.endswith(".jpg") and black_hole(path):
                self._holes = getattr(self, "_holes", 0) + 1


def black_hole(path, share=0.004):
    """True when part of a 3D picture is completely black (a material the renderer lost). Dark hair or a night sky never
    makes whole blocks of exact black; the scan is a few milliseconds."""
    from PIL import Image
    try:
        with Image.open(path) as im:
            a = np.asarray(im.convert("RGB")).max(axis=2)
    except OSError:
        return True  # a broken file is made again too
    G = 54  # the 14 Dec damaged frames scored 0.7-19% black blocks, 280 sound ones at most 0.07%
    h, w = a.shape[0] // G * G, a.shape[1] // G * G
    if not h or not w:
        return False
    blocks = a[:h, :w].reshape(G, h // G, G, w // G).max(axis=(1, 3))
    if float((blocks <= 4).mean()) > share:
        return True
    # Dec 15: a small thing can go black too (one trouser leg, two frames of 676): one solid patch of pure black
    # (0-1 of 255: a lost leg has 0.2% and more of the picture at that level, Bobo's dark hair parting at most 0.04%;
    # at 0-3 the hair counted as well and his close shots were rendered three times for nothing)
    from scipy import ndimage
    k = max(1, round(min(a.shape) / 200))
    m = ndimage.binary_erosion(a <= 1, iterations=k)
    lab, n = ndimage.label(m)
    return n > 0 and float(ndimage.sum(m, lab, range(1, n + 1)).max()) > 0.001 * a.size


BLEND = 0.28  # seconds an action or mood change takes to ease in


def _mood_of(ch, t):
    action, _ = active_item(ch.get("actions"), t, "idle")
    mood, _ = active_item(ch.get("mood"), t, ACTION_MOOD.get(action, "happy"))
    if action in ACTION_MOOD and not ch.get("mood"):
        mood = ACTION_MOOD[action]
    return mood


def blend_pose(st, ch, t, T, ph):
    """Dec 14: the pose eases out of the previous action over BLEND seconds instead of switching on one frame (a
    sad slump, a nod ending, a jump starting used to pop), and the mood's own look (slump, surprise stretch, laugh
    bounce) fades between the old and the new mood: st["mood_prev"], st["mood_w"] (0 old .. 1 new). Worked out
    from the story and the time alone, so all the render machines agree."""
    starts = sorted({float(a[0]) for a in (ch.get("actions") or []) if float(a[0]) <= t} |
                    {float(m[0]) for m in (ch.get("mood") or []) if float(m[0]) <= t})
    if not starts or starts[-1] <= 0.0:
        return
    tc = starts[-1]
    u = (t - tc) / BLEND
    if u >= 1.0:
        return
    w = u * u * (3 - 2 * u)
    prev_action, prev_tl = active_item(ch.get("actions"), tc - 1e-4, "idle")
    action, _ = active_item(ch.get("actions"), t, "idle")
    if prev_action != action:  # the old action carried on for a moment, blended into the new one
        old = animate(prev_action, prev_tl + (t - tc), T, 1.0, ph)
        for k in ("lift", "tilt", "arm_l", "arm_r", "antenna"):
            if k in st and k in old:
                st[k] = old[k] + (st[k] - old[k]) * w
        if "squash" in st and "squash" in old:
            st["squash"] = tuple(o + (n - o) * w for o, n in zip(old["squash"], st["squash"]))
    st["mood_prev"], st["mood_w"] = _mood_of(ch, tc - 1e-4), w


STEP_PLACES = {"garden": "earth", "park": "earth", "beach": "earth", "street": "floor", "living": "floor", "room": "floor", "kitchen": "floor", "bedroom": "floor",
               "party": "floor", "bathroom": "floor", "school": "floor", "rain": "earth"}


def footsteps(r):
    """16 Dec: a soft step in the sound each time a shoe of Munna or Mama touches the ground while they walk (the moment
    comes from the same walk cycle as the picture: cast3d/solid_actor.py). Adds to the 2D engine's list of sounds."""
    from cast3d import card_actor, solid_actor
    cast = r.story.get("cast") or {}
    out = []
    for scn in r.scenes:
        d = scn["duration"]
        for name, ch in (scn.get("characters") or {}).items():
            key = (cast.get(name) or {}).get("cast3d")
            if not key or not isinstance(ch.get("x"), list) or not solid_actor.available(key):
                continue
            step = 2 * solid_actor.STRIDE * card_actor.WORLD_H * card_actor.FACE[key]["height"]
            ts = np.arange(0, d, 1 / 120)
            X = np.array([Stage3D.world_x(keyframes(ch["x"], t, d, 0.5), r.vertical) for t in ts])
            v = np.abs(np.gradient(X, 1 / 120))
            sg = np.sign(X[-1] - X[0]) or 1
            n = np.floor(X * sg / step)
            for i in np.nonzero(np.diff(n))[0]:
                t = ts[i]
                if v[i] < 0.30 or t < ch.get("enter", 0) or t > ch.get("exit", d):
                    continue
                kind = f"step_{STEP_PLACES.get(scn.get('background', 'meadow'), 'grass')}_{int(n[i + 1]) % 4}"
                out.append((scn["_t0"] + t, kind, 0.34 + 0.10 * min(1.0, v[i] / 3)))
    r.sfx += out
    return out


def _overlay_frame(r2d, ctx, T):
    ctx.save(); ctx.set_operator(cairo.OPERATOR_CLEAR); ctx.paint(); ctx.restore()
    r2d.frame(ctx, T, overlay=True)


def n_frames(story, fmt, scene_range=None):
    _, total = engine.compile_story(story, fmt, scene_range)
    return int(round(total * FPS3D))


def render_frames(story, fmt, frames_dir, first=0, last=None, scene_range=None, budget_s=None, frames=None):
    """Renders 3D frames first..last-1 of a video as PNGs f_00000.png ... into frames_dir."""
    os.makedirs(frames_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="b3d_")
    st = Stage3D(story, fmt, scene_range, None, tmp)
    r = st.r2d
    r.soundtrack(os.path.join(tmp, "a.wav"))  # also gives the voices' loudness for lip-sync
    n = int(round(r.total * FPS3D))
    last = n if last is None else min(last, n)
    todo = [i for i in frames if i < n] if frames is not None else list(range(first, last))
    first, last = 0, len(todo)
    st.warm_up(todo)
    t0 = time.time()
    for k, i in enumerate(todo):
        st.frame(i / FPS3D, os.path.join(frames_dir, f"f_{i:05d}.jpg"))
        if k == 24 and budget_s:
            per = (time.time() - t0) / 25
            if per * (last - first) > budget_s:  # running late: fewer samples, smaller picture (still 3D)
                st.sc.cycles.samples = max(3, SAMPLES // 2)
                st.sc.render.resolution_percentage = 75
                print(f"3d: {per:.2f}s/frame is too slow for {last - first} frames, using fewer samples", flush=True)
        if k % 100 == 0:
            print(f"3d frame {i} ({k}/{last - first}) {time.time() - t0:.0f}s", flush=True)
    return n


# Dec 15: the Neutral view already keeps the painted colours: only a touch of lift (it was saturation 1.32 to repair AgX)
GRADE = "eq=saturation=1.05,vibrance=intensity=0.05"


def assemble(story, out_path, fmt, frames_dir, scene_range=None, crf=21):
    """Joins the 3D frames with the soundtrack and the full-size 2D overlay (words, sparkles, logo, transitions)."""
    r = engine.Renderer(story, fmt, scene_range, None)
    tmp = tempfile.mkdtemp(prefix="b3a_")
    wav = os.path.join(tmp, "a.wav")
    try:
        footsteps(r)
    except Exception as e:  # a missing footstep is no reason to lose the video
        print("footsteps skipped:", repr(e)[:160])
    r.soundtrack(wav)
    mastered = audio.master_loudness(wav) is not None  # Dec 10: two-pass loudness (YouTube level)
    n = int(round(r.total * FPS3D))
    W, H = r.W, r.H
    # Dec 15: cairo's colours are already multiplied by their alpha; without undoing that a fading heart turned grey-black
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS3D), "-i", os.path.join(frames_dir, "f_%05d.jpg"),
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS3D), "-i", "-", "-i", wav,
           "-filter_complex", f"[0]scale={W}:{H}:flags=lanczos,{GRADE}[b];[1]format=gbrap,unpremultiply=inplace=1[o];[b][o]overlay=format=auto[v]",
           "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-af", audio.MASTER_AF if mastered else "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.8:level=disabled", "-shortest", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    for i in range(n):
        _overlay_frame(r, ctx, i / FPS3D)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait():
        raise RuntimeError("ffmpeg failed while joining the 3D frames")
    return r.total


def sheet(frames_dir, n, out_png, count=12, cols=4):
    """The review picture: 12 frames of the 3D video in a grid."""
    picks = [int((k + 0.5) * n / count) for k in range(count)]
    ins = []
    for i in picks:
        ins += ["-i", os.path.join(frames_dir, f"f_{i:05d}.jpg")]
    fc = "".join(f"[{k}]scale=480:-2[s{k}];" for k in range(count)) + "".join(f"[s{k}]" for k in range(count)) + \
        f"xstack=inputs={count}:layout=" + "|".join(f"{(k % cols) * 480}_{(k // cols) * 270}" for k in range(count)) + "[v]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", fc, "-map", "[v]", "-frames:v", "1", out_png], check=True)


def missing_frames(frames_dir, n):
    """Frames that are not there, or (Dec 15) that have a black hole: the finish job makes both again."""
    ps = [os.path.join(frames_dir, f"f_{i:05d}.jpg") for i in range(n)]
    gone = [i for i, p in enumerate(ps) if not os.path.exists(p)]
    holes = [i for i, p in enumerate(ps) if os.path.exists(p) and black_hole(p)]
    if len(gone) + len(holes) > n * 0.08:  # too many to make again here (or a story that is meant to be dark)
        print(f"3d: {len(holes)} frames with black areas left as they are", flush=True)
        holes = []
    return sorted(gone + holes)


def render(story, out_path, fmt="long", scene_range=None, size=None, crf=21, budget_s=None):
    """Same arguments as engine.render (all on this machine). Returns the video's length in seconds."""
    frames = tempfile.mkdtemp(prefix="b3f_")
    t0 = time.time()
    render_frames(story, fmt, frames, scene_range=scene_range, budget_s=budget_s)
    d = assemble(story, out_path, fmt, frames, scene_range, crf)
    print(f"3d render done in {time.time() - t0:.0f}s -> {out_path}")
    return d


VIDEOS = (("main", "long"), ("short1", "short"), ("short2", "short"))


def chunk_main(plan_path, k, N, frames_root):
    """GitHub matrix job k of N: renders its share of all the day's frames (main + Shorts)."""
    import json
    P = json.load(open(plan_path))
    jobs = []
    vids = [((k, f), sp) for k, f, sp in P["videos"]] if P.get("videos") else zip(VIDEOS, P["stories"])
    for (key, fmt), sp in vids:
        story = json.load(open(sp))
        n = n_frames(story, fmt)
        jobs += [(key, fmt, sp, i) for i in range(n)]
    L = len(jobs)
    mine = jobs[k::N]  # studio-v2: every N-th frame, so every machine gets the same mix of easy and heavy scenes
    print(f"chunk {k}/{N}: {len(mine)} of {L} frames (every {N}th)", flush=True)
    t0 = time.time()
    for key in dict.fromkeys(j[0] for j in mine):
        idx = [j[3] for j in mine if j[0] == key]
        fmt, sp = next((j[1], j[2]) for j in mine if j[0] == key)
        render_frames(json.load(open(sp)), fmt, os.path.join(frames_root, key), frames=idx)
    print(f"chunk {k} done in {time.time() - t0:.0f}s", flush=True)


def still(story, T, path, fmt="long", size=None, scene_range=None, title=None, samples=96):
    """One 3D picture (thumbnails), at full size and more samples, with the 2D title on top."""
    tmp = tempfile.mkdtemp(prefix="b3s_")
    st = Stage3D(story, fmt, scene_range, size, tmp)
    st.r2d.envs = {}
    st.sc.render.resolution_x, st.sc.render.resolution_y = st.r2d.W, st.r2d.H
    st.sc.cycles.samples = samples
    raw = os.path.join(tmp, "s.png")
    st.sc.render.image_settings.file_format = "PNG"
    st.frame(T, raw)
    base = cairo.ImageSurface.create_from_png(raw)
    W, H = st.r2d.W, st.r2d.H
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_source_surface(base, 0, 0); ctx.paint()
    st.r2d.frame(ctx, T, overlay=True)
    if title:
        engine.bubble_text(ctx, title, W * 0.5, H * 0.16, st.r2d.u * 0.16, "#FF4D4D", 1.0, max_w=W * 0.9)
    surf.write_to_png(path)


def backdrop(story, T, path, size=(1280, 720), samples=24):
    """Dec 13 (thumbnails): the place of the story's big moment as a clean, wide 3D picture, without the children or
    props (the thumbnail puts the owner's own pictures of them and the story's thing on top; a blurred video frame
    left ghost copies of the children behind). T: seconds into the story (without the long video's intro)."""
    import copy
    st_ = copy.deepcopy(story)
    for sc in st_["scenes"]:
        sc["characters"] = {}
        sc["say"] = [e for e in sc.get("say", []) if e[1] == "narrator"]
        sc["props"] = []  # the thumbnail draws the story's thing itself, big and sharp
    tmp = tempfile.mkdtemp(prefix="b3b_")
    st = Stage3D(st_, "long", None, size, tmp)
    st.r2d.envs = {}
    st.sc.render.resolution_x, st.sc.render.resolution_y = size
    st.sc.cycles.samples = samples
    st.sc.render.image_settings.file_format = "PNG"
    st.frame(T, path)
    return path


def thing_picture(kind, color, path, size=800, baby=False, samples=48):
    """Dec 15 (thumbnails): the story's thing (a 3D prop or animal) alone on a transparent picture, or None when there is
    no 3D model of it. Uses a small scene of its own."""
    import props3d
    from mathutils import Vector
    k2 = ALIASES.get(kind, kind)
    if kind not in props3d.MODELS and k2 not in ANIMAL_LOOK:
        return None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
    try:
        sc.view_settings.view_transform = "Khronos PBR Neutral"
    except TypeError:
        pass
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.85, 0.93, 1.0, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    for loc, e, sz, col in (((-3, -5, 5), 520, 3, (1.0, 0.94, 0.85)), ((4, -3, 2), 160, 4, (0.9, 0.95, 1.0)), ((2, 4, 4), 320, 2, (1, 1, 1))):
        bpy.ops.object.light_add(type="AREA", location=loc)
        o = bpy.context.object; o.data.energy = e; o.data.size = sz; o.data.color = col
        Stage3D._aim(o, (0, 0, 0.5))
    bpy.ops.object.camera_add(location=(0, -10, 0))
    cam = bpy.context.object; sc.camera = cam; cam.data.type = "ORTHO"
    if k2 in ANIMAL_LOOK:
        an = Animal("thing", k2, baby=baby, scale=1.0)
        an.pose(0, 0, 0.4, 1, False, "happy", 0.0, voice=0.5)
        objs = an.objs
    else:
        o = props3d.build(kind, color, mat)
        o.scale = (2, 2, 2); o.rotation_euler = (math.pi / 2 + math.radians(6), 0, 0)
        objs = [o]
    bpy.context.view_layer.update()
    pts = [ob.matrix_world @ Vector(c) for ob in objs if ob.type == "MESH" and not ob.hide_render for c in ob.bound_box]
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts); z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    cam.data.ortho_scale = max(x1 - x0, z1 - z0) * 1.12
    c = Vector(((x0 + x1) / 2, 0, (z0 + z1) / 2))
    cam.location = c + Vector((0, -10, 1.6)); Stage3D._aim(cam, c)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 5 and sys.argv[1] == "chunk":  # python studio/render3d.py chunk out/plan.json K N
        chunk_main(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else "frames")
