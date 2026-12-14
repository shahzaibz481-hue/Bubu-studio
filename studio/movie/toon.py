"""Mishi and Bobo as real rigged 3D characters (Phase 22, owner 14 Dec 2026: "real animated characters, not a painting").

Built in code from the character bible (studio/cast3d/CHARACTERS.md), so every episode builds the same two characters:
  * a skeleton (hips, spine, chest, neck, head, shoulders, upper arms, forearms, hands, thighs, shins, feet) that the
    acting library (studio/movie/acting.py) poses: walking, running, jumping, sitting, gestures, reactions;
  * a face that acts: eyeballs that look around, upper eyelids (blinks, squints, wide-eyed fear), eyebrows that rise,
    knit and tilt, cheeks, and a mouth mesh with shape keys (open, wide, round, smile, frown) driven by the lip-sync
    (studio/movie/lipsync.py) and by the emotion of each line;
  * clothes and hair from the bible: Mishi's pink floral dress with lace hem, leggings, headband with a bow and long
    dark-brown hair; Bobo's blue hoodie with white stripes over a white T-shirt, jeans, sneakers and tousled hair.
Each body part is a smooth mesh carried by its bone (a "toy" rig: joints are hidden by rounded ends and sleeves).
Front of the character = -Y. Units: world units, the kids are about 2.15 tall like the sets of studio/render3d.py.
"""
import math

import bpy
from mathutils import Matrix, Vector

H = 2.15  # kid height in the sets of render3d.py
LID_OPEN = -28  # degrees: upper lid rotation when the eye is normally open (90 = shut)


# ------------------------------------------------------------------ materials
_M = {}


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)


def mat(name, color, rough=0.5, sss=0.0, sheen=0.0, emit=0.0, coat=0.0, spec=0.5):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(color)
    b.inputs["Roughness"].default_value = rough
    for k, v in (("Subsurface Weight", sss), ("Sheen Weight", sheen), ("Coat Weight", coat), ("Specular IOR Level", spec)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    if sss and "Subsurface Radius" in b.inputs:
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        if "Subsurface Scale" in b.inputs:
            b.inputs["Subsurface Scale"].default_value = 0.04
    if emit:
        b.inputs["Emission Color"].default_value = hexc(color)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = hexc(color)
    _M[name] = m
    return m


def floral(name, base, dot, dot2="#FFFFFF", scale=26.0):
    """Pink dress print: soft white flowers (Voronoi cells) on the pink, like the official picture."""
    if name in _M:
        return _M[name]
    m = mat(name, base, rough=0.62, sheen=0.4)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.10
    ramp.color_ramp.elements[0].color = hexc(dot2)
    ramp.color_ramp.elements[1].position = 0.16
    ramp.color_ramp.elements[1].color = hexc(base)
    nt.links.new(vo.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def denim(name, col):
    if name in _M:
        return _M[name]
    m = mat(name, col, rough=0.85)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 160.0
    wave.inputs["Distortion"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.18
    mix.inputs["A"].default_value = hexc(col)
    mix.inputs["B"].default_value = hexc("#9DB6D8")
    nt.links.new(wave.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def hair_mat(name, col, hi):
    """Hair with soft strands: anisotropic-looking stripes + a sheen highlight."""
    if name in _M:
        return _M[name]
    m = mat(name, col, rough=0.45, sheen=0.6, coat=0.25)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 55.0
    wave.inputs["Distortion"].default_value = 1.2
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = hexc(col)
    ramp.color_ramp.elements[1].color = hexc(hi)
    ramp.color_ramp.elements[1].position = 0.9
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


# ------------------------------------------------------------------ meshes
def _link(o, coll):
    coll.objects.link(o)
    return o


def ball(name, r, loc, scale=(1, 1, 1), m=None, coll=None, seg=32, rings=18, rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=r)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    o.location, o.scale, o.rotation_euler = loc, scale, rot
    if m:
        me.materials.append(m)
    return _link(o, coll)


def capsule(name, a, b, r1, r2=None, m=None, coll=None, seg=24):
    """A rounded limb from point a to point b (radius r1 at a, r2 at b): a body segment."""
    import bmesh
    r2 = r1 if r2 is None else r2
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    n = 10
    for i in range(n + 1):  # a body of revolution: a hemisphere at each end, a tapered middle
        t = i / n
        z = t * L
        r = r1 + (r2 - r1) * t
        rings.append((z, r))
    caps = 6
    prof = [(-r1 * math.cos(math.pi / 2 * k / caps) + 0, r1 * math.sin(math.pi / 2 * k / caps)) for k in range(caps)]
    prof = [(z, rr) for z, rr in [(-r1 * math.cos(math.pi / 2 * k / caps), r1 * math.sin(math.pi / 2 * k / caps)) for k in range(caps)]]
    prof += rings
    prof += [(L + r2 * math.sin(math.pi / 2 * k / caps), r2 * math.cos(math.pi / 2 * k / caps)) for k in range(1, caps + 1)]
    verts = []
    for z, rr in prof:
        ring = []
        for j in range(seg):
            ang = 2 * math.pi * j / seg
            ring.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), z)))
        verts.append(ring)
    for i in range(len(verts) - 1):
        for j in range(seg):
            bm.faces.new((verts[i][j], verts[i][(j + 1) % seg], verts[i + 1][(j + 1) % seg], verts[i + 1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    d = (b - a).normalized()
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    o.location = a
    if m:
        me.materials.append(m)
    return _link(o, coll)


def ring(name, R, r, loc, m, coll, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=40, minor_segments=10)
    o = bpy.context.active_object
    o.name = name
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o)
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def skirt(name, z_top, z_bot, r_top, r_bot, m, coll, flare=0.06, seg=48, waves=10):
    """A flared dress skirt with a soft wavy hem."""
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rows = 10
    rings_ = []
    for i in range(rows + 1):
        t = i / rows
        z = z_top + (z_bot - z_top) * t
        r = r_top + (r_bot - r_top) * (t ** 0.8)
        row = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            rr = r * (1 + flare * t * t * math.sin(waves * a))
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a) * 0.92, z)))
        rings_.append(row)
    for i in range(rows):
        for j in range(seg):
            bm.faces.new((rings_[i][j], rings_[i][(j + 1) % seg], rings_[i + 1][(j + 1) % seg], rings_[i + 1][j]))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    me.materials.append(m)
    sol = o.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.02
    return _link(o, coll)


def mouth_mesh(name, W, m_lip, m_in, m_teeth, m_tongue, coll):
    """The mouth: a soft shape on the face whose shape keys make every viseme and emotion:
    Basis = a closed little smile (a line); open (jaw down), wide (corners out), round (O), smile, frown."""
    import bmesh
    nu, nv = 24, 8

    def shape(open_=0.0, wide=0.0, round_=0.0, smile=0.0, frown=0.0):
        pts = []
        w = W * (1 + 0.45 * wide - 0.42 * round_)
        h_open = 0.012 * W + W * (0.62 * open_ + 0.5 * round_)
        for j in range(nv + 1):
            v = j / nv  # 0 top lip line .. 1 bottom lip line
            row = []
            for i in range(nu + 1):
                u = -1 + 2 * i / nu
                x = 0.5 * w * u * (1 - 0.22 * round_ * (1 - abs(2 * v - 1)))
                curve = (0.16 + 0.35 * smile - 0.45 * frown) * W * (u * u)  # smile lifts the corners
                top = curve + 0.03 * W * (1 - u * u) * round_
                depth = h_open * (1 - u * u) ** (0.55 + 0.4 * round_)
                y = top - v * depth
                row.append((x, 0.0, y))
            pts.append(row)
        return pts

    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    base = shape()
    vs = [[bm.verts.new(p) for p in row] for row in base]
    for j in range(nv):
        for i in range(nu):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            v = (j + 0.5) / nv
            f.material_index = 2 if v < 0.2 else (3 if v > 0.72 else 1)
    bm.to_mesh(me)
    bm.free()
    for mm in (m_lip, m_in, m_teeth, m_tongue):
        me.materials.append(mm)
    o = bpy.data.objects.new(name, me)
    _link(o, coll)
    o.shape_key_add(name="Basis")
    flat = [p for row in base for p in row]
    for key, kw in (("open", dict(open_=1)), ("wide", dict(wide=1)), ("round", dict(round_=1)),
                    ("smile", dict(smile=1)), ("frown", dict(frown=1))):
        sk = o.shape_key_add(name=key)
        pts = [p for row in shape(**kw) for p in row]
        for k, p in enumerate(pts):
            sk.data[k].co = p
        sk.slider_max = 1.5
        sk.value = 0.0  # Blender 5 switches a new shape key fully on
    # a thin dark outline so a closed mouth still reads as a smile line
    sol = o.modifiers.new("lip", "SOLIDIFY")
    sol.thickness = 0.004
    sol.offset = -1
    for p in me.polygons:
        p.use_smooth = True
    return o


# ------------------------------------------------------------------ the character
BIBLE = {
    "mishi": dict(skin="#FFD2BE", blush="#FF9FAE", hair="#3B2418", hair_hi="#6B4632", iris="#5A3417", girl=True,
                  head_r=0.43, height=2.12),
    "bobo": dict(skin="#F1BC9C", blush="#F2A28E", hair="#2A1A12", hair_hi="#4E3424", iris="#4A2A14", girl=False,
                 head_r=0.42, height=2.18),
}


class Toon:
    """One character: .arm (armature object), .face parts, and helpers to place it."""

    def __init__(self, key, loc=(0, 0, 0), coll=None):
        self.key = key
        d = BIBLE[key]
        self.d = d
        s = d["height"] / H
        self.s = s
        self.coll = coll or bpy.context.scene.collection
        self.parts = []
        self._bone_kids, self._obj_kids = [], []
        self._build_armature((0, 0, 0))
        self._build_body()
        self._build_face()
        self._build_hair()
        self._parent_all()
        self.arm.location = loc
        for side in ("L", "R"):  # eyes open at rest (the lid shell sits back over the eye)
            self.lids[side].rotation_euler = (math.radians(LID_OPEN), 0, 0)
        bpy.context.view_layer.update()

    def _parent_all(self):
        """Parts were made in place (rest pose); now each follows its bone, and eye / hair parts their pivot."""
        arm = self.arm
        bpy.context.view_layer.update()
        for o, bone in self._bone_kids:
            b = arm.data.bones[bone]
            tail = b.matrix_local @ Matrix.Translation((0, b.length, 0))
            o.parent = arm
            o.parent_type = "BONE"
            o.parent_bone = bone
            o.matrix_parent_inverse = tail.inverted()
        bpy.context.view_layer.update()
        for o, piv in self._obj_kids:
            o.parent = piv
            o.matrix_parent_inverse = piv.matrix_world.inverted()
        bpy.context.view_layer.update()

    # -------------------------------------------------- skeleton
    def _build_armature(self, loc):
        s = self.s
        arm_data = bpy.data.armatures.new(self.key + "_rig")
        arm = bpy.data.objects.new(self.key, arm_data)
        self.coll.objects.link(arm)
        arm.location = loc
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm_data.edit_bones

        def bone(name, head, tail, parent=None, roll=0.0):
            b = eb.new(name)
            b.head = Vector(head) * s
            b.tail = Vector(tail) * s
            b.roll = roll
            if parent:
                b.parent = eb[parent]
                b.use_connect = False
            return b

        hz = 0.74
        bone("hips", (0, 0, hz), (0, 0, hz + 0.16))
        bone("spine", (0, 0, hz + 0.16), (0, 0, hz + 0.36), "hips")
        bone("chest", (0, 0, hz + 0.36), (0, 0, hz + 0.54), "spine")
        bone("neck", (0, 0, hz + 0.54), (0, 0, hz + 0.62), "chest")
        bone("head", (0, 0, hz + 0.62), (0, 0, hz + 1.25), "neck")
        sh = hz + 0.5
        for side, sx in (("L", 1), ("R", -1)):
            bone(f"shoulder.{side}", (0.05 * sx, 0, sh), (0.19 * sx, 0, sh), "chest")
            bone(f"upper_arm.{side}", (0.19 * sx, 0, sh), (0.23 * sx, 0, sh - 0.27), f"shoulder.{side}")
            bone(f"forearm.{side}", (0.23 * sx, 0, sh - 0.27), (0.25 * sx, -0.01, sh - 0.5), f"upper_arm.{side}")
            bone(f"hand.{side}", (0.25 * sx, -0.01, sh - 0.5), (0.255 * sx, -0.015, sh - 0.62), f"forearm.{side}")
            bone(f"thigh.{side}", (0.105 * sx, 0, hz), (0.105 * sx, 0, hz - 0.35), "hips")
            bone(f"shin.{side}", (0.105 * sx, 0, hz - 0.35), (0.105 * sx, 0, 0.09), f"thigh.{side}")
            bone(f"foot.{side}", (0.105 * sx, 0, 0.09), (0.105 * sx, -0.16, 0.04), f"shin.{side}")
        bpy.ops.object.mode_set(mode="OBJECT")
        for pb in arm.pose.bones:
            pb.rotation_mode = "XYZ"
        self.arm = arm
        self.hz = hz

    def _attach(self, o, bone):
        """o will follow a bone (done in _parent_all, once everything is in place)."""
        self._bone_kids.append((o, bone))
        self.parts.append(o)
        return o

    def _child(self, o, piv):
        self._obj_kids.append((o, piv))
        self.parts.append(o)
        return o

    # -------------------------------------------------- body + clothes
    def _build_body(self):
        s, d, hz, c, k = self.s, self.d, self.hz, self.coll, self.key
        X = lambda *p: tuple(v * s for v in p)  # noqa: E731
        skin = mat(k + "_skin", d["skin"], rough=0.45, sss=0.25)
        sh = hz + 0.5
        if d["girl"]:
            dress = floral("mishi_dress", "#FF6FAF", "#FFFFFF", scale=30)
            lace = mat("mishi_lace", "#FFF5F8", rough=0.7, sheen=0.5)
            legging = mat("mishi_leggings", "#FF79B0", rough=0.6, sheen=0.3)
            shoe = mat("mishi_shoe", "#FF5C9E", rough=0.35, coat=0.4)
            sole = mat("mishi_sole", "#FFF1F5", rough=0.5)
            torso = capsule(k + "_torso", X(0, 0, hz + 0.08), X(0, 0, hz + 0.52), 0.17 * s, 0.155 * s, dress, c)
            torso.scale = (1.15, 0.85, 1)
            self._attach(torso, "chest")
            sk = skirt(k + "_skirt", (hz + 0.2) * s, (hz - 0.3) * s, 0.17 * s, 0.36 * s, dress, c)
            self._attach(sk, "hips")
            hem = ring(k + "_lace", 0.36 * s, 0.025 * s, X(0, 0, hz - 0.3), lace, c, scale=(1, 0.92, 1))
            self._attach(hem, "hips")
            collar = ring(k + "_collar", 0.085 * s, 0.022 * s, X(0, -0.01, hz + 0.53), lace, c, rot=(0.25, 0, 0))
            self._attach(collar, "chest")
            sleeve_m, cuff_m, hand_m = dress, lace, skin
            leg_m, foot_m = legging, shoe
        else:
            hoodie = mat("bobo_hoodie", "#2D6BDB", rough=0.7, sheen=0.4)
            white = mat("bobo_white", "#F7F8FA", rough=0.75)
            jeans = denim("bobo_jeans", "#4A6FA5")
            shoe = mat("bobo_shoe", "#2E5FCC", rough=0.45)
            sole = mat("bobo_sole", "#FFFFFF", rough=0.5)
            torso = capsule(k + "_torso", X(0, 0, hz + 0.04), X(0, 0, hz + 0.52), 0.18 * s, 0.16 * s, hoodie, c)
            torso.scale = (1.15, 0.86, 1)
            self._attach(torso, "chest")
            shirt = capsule(k + "_shirt", X(0, -0.115, hz + 0.08), X(0, -0.115, hz + 0.5), 0.075 * s, 0.07 * s, white, c)
            shirt.scale = (1.2, 0.5, 1)
            self._attach(shirt, "chest")
            hem = ring(k + "_hem", 0.19 * s, 0.03 * s, X(0, 0, hz + 0.05), white, c, scale=(1.12, 0.86, 1))
            self._attach(hem, "spine")
            hood = ring(k + "_hood", 0.13 * s, 0.05 * s, X(0, 0.04, hz + 0.56), hoodie, c, rot=(-0.35, 0, 0))
            self._attach(hood, "chest")
            pants = capsule(k + "_pants", X(0, 0, hz - 0.06), X(0, 0, hz + 0.08), 0.165 * s, 0.17 * s, jeans, c)
            pants.scale = (1.15, 0.85, 1)
            self._attach(pants, "hips")
            sleeve_m, cuff_m, hand_m = hoodie, white, skin
            leg_m, foot_m = jeans, shoe
        neck = capsule(k + "_neck", X(0, 0, hz + 0.5), X(0, 0, hz + 0.66), 0.055 * s, 0.05 * s, skin, c)
        self._attach(neck, "neck")
        for side, sx in (("L", 1), ("R", -1)):
            if d["girl"]:
                puff = ball(f"{k}_puff.{side}", 0.085 * s, X(0.2 * sx, 0, sh - 0.02), (1, 1, 0.9), dress, c)
                self._attach(puff, f"upper_arm.{side}")
            ua = capsule(f"{k}_uarm.{side}", X(0.19 * sx, 0, sh), X(0.23 * sx, 0, sh - 0.27), 0.062 * s, 0.055 * s, sleeve_m, c)
            self._attach(ua, f"upper_arm.{side}")
            fa_m = skin if d["girl"] else sleeve_m
            fa = capsule(f"{k}_farm.{side}", X(0.23 * sx, 0, sh - 0.27), X(0.25 * sx, -0.01, sh - 0.47), 0.052 * s, 0.045 * s, fa_m, c)
            self._attach(fa, f"forearm.{side}")
            cuff = ring(f"{k}_cuff.{side}", 0.047 * s, 0.016 * s, X(0.248 * sx, -0.01, sh - (0.3 if d["girl"] else 0.47)), cuff_m, c)
            self._attach(cuff, f"forearm.{side}" if not d["girl"] else f"upper_arm.{side}")
            # a mitten hand with a thumb (reads as a hand at this size; fingers spread with the gesture poses)
            hand = ball(f"{k}_hand.{side}", 0.058 * s, X(0.255 * sx, -0.015, sh - 0.55), (0.85, 0.62, 1.05), hand_m, c)
            self._attach(hand, f"hand.{side}")
            hp = Vector(X(0.255 * sx, -0.015, sh - 0.52))
            thumb = capsule(f"{k}_thumb.{side}", hp + Vector((-0.03 * sx * s, -0.03 * s, 0)), hp + Vector((-0.05 * sx * s, -0.06 * s, -0.04 * s)),
                            0.019 * s, 0.017 * s, hand_m, c)
            self._attach(thumb, f"hand.{side}")
            th = capsule(f"{k}_thigh.{side}", X(0.105 * sx, 0, hz), X(0.105 * sx, 0, hz - 0.35), 0.082 * s, 0.07 * s, leg_m, c)
            self._attach(th, f"thigh.{side}")
            sn = capsule(f"{k}_shin.{side}", X(0.105 * sx, 0, hz - 0.35), X(0.105 * sx, 0, 0.12), 0.068 * s, 0.06 * s, leg_m, c)
            self._attach(sn, f"shin.{side}")
            ft = ball(f"{k}_shoe.{side}", 0.085 * s, X(0.105 * sx, -0.06, 0.07), (0.85, 1.35, 0.62), foot_m, c)
            self._attach(ft, f"foot.{side}")
            so = ball(f"{k}_sole.{side}", 0.086 * s, X(0.105 * sx, -0.06, 0.035), (0.88, 1.38, 0.25), sole, c)
            self._attach(so, f"foot.{side}")
            if not d["girl"]:
                cuff2 = ring(f"{k}_jcuff.{side}", 0.07 * s, 0.018 * s, X(0.105 * sx, 0, 0.16), mat("bobo_jcuff", "#3F5F92", 0.85), c)
                self._attach(cuff2, f"shin.{side}")

    # -------------------------------------------------- face (the acting part)
    def _build_face(self):
        s, d, hz, c, k = self.s, self.d, self.hz, self.coll, self.key
        R = d["head_r"] * s
        hc = Vector((0, 0, (hz + 0.98) * s))  # head centre
        self.head_c, self.head_R = hc, R
        skin = mat(k + "_skin", d["skin"])
        head = ball(k + "_head", R, hc, (1.0, 0.96, 0.98), skin, c, seg=48, rings=32)
        self._attach(head, "head")
        # cheeks (soft and round like the reference) and a little chin
        for sx in (1, -1):
            ch = ball(f"{k}_cheek{sx}", 0.15 * s, hc + Vector((0.15 * sx * s, -0.235 * s, -0.17 * s)), (1, 0.75, 0.8), skin, c)
            self._attach(ch, "head")
            bl = ball(f"{k}_blush{sx}", 0.06 * s, hc + Vector((0.21 * sx * s, -0.38 * s, -0.1 * s)), (1.1, 0.3, 0.7),
                      mat(k + "_blush", d["blush"], rough=0.6, emit=0.05), c)
            self._attach(bl, "head")
            if not d["girl"]:  # Mishi's long hair covers her ears (they poked through it as white bumps)
                ear = ball(f"{k}_ear{sx}", 0.075 * s, hc + Vector((0.42 * sx * s, 0.0, -0.03 * s)), (0.5, 0.75, 1), skin, c)
                self._attach(ear, "head")
        nose = ball(k + "_nose", 0.035 * s, hc + Vector((0, -0.425 * s, -0.08 * s)), (1.1, 0.8, 0.8), skin, c)
        self._attach(nose, "head")
        # eyes: white, brown iris, pupil, two catch lights, on a pivot that looks around
        white = mat("eye_white", "#FBFBFB", rough=0.15, coat=0.6)
        iris = mat(k + "_iris", d["iris"], rough=0.2, coat=0.6)
        pupil = mat("eye_pupil", "#120A06", rough=0.15, coat=0.8)
        shine = mat("eye_shine", "#FFFFFF", emit=3.0)
        lid_m = mat(k + "_skin", d["skin"])
        lash = mat("lash", "#1A0F0A", rough=0.5)
        brow_m = mat(k + "_brow", d["hair"], rough=0.6)
        self.eyes, self.lids, self.brows = {}, {}, {}
        ex, ez, er = 0.168 * s, -0.03 * s, 0.124 * s  # bigger, glossier eyes (reference sheet)
        for side, sx in (("L", 1), ("R", -1)):
            ctr = hc + Vector((ex * sx, -0.335 * s, ez))
            piv = bpy.data.objects.new(f"{k}_eye.{side}", None)
            c.objects.link(piv)
            piv.location = ctr
            self._attach(piv, "head")
            piv.rotation_mode = "XYZ"
            sc = ball(f"{k}_sclera.{side}", er, ctr, (1.0, 0.6, 1.18), white, c)
            rim = ball(f"{k}_irisrim.{side}", er * 0.72, ctr + Vector((0, -er * 0.45, -er * 0.02)), (1, 0.3, 1.12), pupil, c)
            ir = ball(f"{k}_iris.{side}", er * 0.66, ctr + Vector((0, -er * 0.47, -er * 0.02)), (1, 0.3, 1.12), iris, c)
            pu = ball(f"{k}_pupil.{side}", er * 0.36, ctr + Vector((0, -er * 0.6, -er * 0.02)), (1, 0.25, 1.12), pupil, c)
            s1 = ball(f"{k}_shine1.{side}", er * 0.21, ctr + Vector((er * 0.25 * sx, -er * 0.66, er * 0.32)), (1, 0.3, 1), shine, c, seg=16, rings=8)
            s2 = ball(f"{k}_shine2.{side}", er * 0.10, ctr + Vector((-er * 0.2 * sx, -er * 0.66, -er * 0.25)), (1, 0.3, 1), shine, c, seg=12, rings=6)
            self._attach(sc, "head")
            for o in (rim, ir, pu, s1, s2):  # these turn with the gaze
                self._child(o, piv)
            self.eyes[side] = piv
            # upper lid: a skin shell over the eye that rotates down (blink, squint, sleepy, angry)
            lp = bpy.data.objects.new(f"{k}_lidpivot.{side}", None)
            c.objects.link(lp)
            lp.location = ctr
            self._attach(lp, "head")
            lp.rotation_mode = "XYZ"
            import bmesh
            me = bpy.data.meshes.new(f"{k}_lid.{side}")
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=er * 1.07)
            for v in [v for v in bm.verts if v.co.z < -er * 0.02]:
                bm.verts.remove(v)
            bm.to_mesh(me)
            bm.free()
            for p in me.polygons:
                p.use_smooth = True
            lid = bpy.data.objects.new(f"{k}_lid.{side}", me)
            c.objects.link(lid)
            me.materials.append(lid_m)
            lid.location = ctr
            lid.scale = (1.04, 0.66, 1.22)
            self._child(lid, lp)
            # lash line on the lid edge (Mishi: thicker lashes with a flick)
            ln = ring(f"{k}_lash.{side}", er * 1.06, er * (0.075 if d["girl"] else 0.045), ctr, lash, c, scale=(1.04, 0.66, 1.0))
            self._child(ln, lp)
            if d["girl"]:  # three lash flicks at the outer corner
                for j, ang in enumerate((10, 28, 46)):
                    a = math.radians(ang)
                    base = ctr + Vector((er * 1.0 * sx * math.cos(a), -er * 0.3, er * 1.15 * math.sin(a)))
                    tip = base + Vector((er * 0.32 * sx * math.cos(a + 0.5), -er * 0.05, er * 0.32 * math.sin(a + 0.5)))
                    fl = capsule(f"{k}_flick{j}.{side}", base, tip, er * 0.06, er * 0.02, lash, c, seg=8)
                    self._child(fl, lp)
            self.lids[side] = lp
            # brow: a soft arc that rises, knits and tilts
            bp = bpy.data.objects.new(f"{k}_browpivot.{side}", None)
            c.objects.link(bp)
            bp.location = ctr + Vector((0, -0.05 * s, er * 1.75))
            self._attach(bp, "head")
            bp.rotation_mode = "XYZ"
            bc = bp.location
            br = capsule(f"{k}_brow.{side}", bc + Vector((-er * 0.72, 0, -er * 0.08 * sx)), bc + Vector((er * 0.72, 0, er * 0.08 * sx)),
                         0.02 * s, 0.02 * s, brow_m, c, seg=12)
            br.scale = (1, 1, 1)
            self._child(br, bp)
            self.brows[side] = bp
        # mouth (lip-sync + emotion)
        lip = mat(k + "_lip", "#C65B5B", rough=0.5)
        inner = mat("mouth_inner", "#5A1414", rough=0.6)
        teeth = mat("teeth", "#FFFDF8", rough=0.3)
        tongue = mat("tongue", "#E06A72", rough=0.5)
        mo = mouth_mesh(k + "_mouth", 0.19 * s, lip, inner, teeth, tongue, c)
        mo.location = hc + Vector((0, -0.415 * s, -0.19 * s))
        mo.rotation_euler = (math.radians(-12), 0, 0)
        self._attach(mo, "head")
        self.mouth = mo
        self.keys = mo.data.shape_keys.key_blocks

    # -------------------------------------------------- hair
    def _build_hair(self):
        s, d, c, k = self.s, self.d, self.coll, self.key
        hc, R = self.head_c, self.head_R
        hm = hair_mat(k + "_hair", d["hair"], d["hair_hi"])
        self.hair_swing = []
        cap = ball(k + "_haircap", R * 1.06, hc + Vector((0, 0.06 * s, 0.05 * s)), (1.02, 0.98, 1.0), hm, c, seg=48, rings=32)
        self._attach(cap, "head")
        if d["girl"]:
            # soft fringe across the forehead, long hair on both sides and the back that sways
            for i, x in enumerate((-0.2, -0.1, 0.0, 0.1, 0.2)):
                f = ball(f"{k}_fringe{i}", 0.12 * s, hc + Vector((x * s, -0.33 * s, 0.24 * s - abs(x) * 0.25 * s)), (1.05, 0.55, 0.75), hm, c)
                self._attach(f, "head")
            for side, sx in (("L", 1), ("R", -1)):  # long hair falling over the shoulders: smooth, tapering
                piv = bpy.data.objects.new(f"{k}_lock.{side}", None)
                c.objects.link(piv)
                piv.location = hc + Vector((0.36 * sx * s, 0.0, 0.05 * s))
                self._attach(piv, "head")
                piv.rotation_mode = "XYZ"
                lock = capsule(f"{k}_lock.{side}m", hc + Vector((0.33 * sx * s, 0.12 * s, 0.1 * s)), hc + Vector((0.4 * sx * s, 0.2 * s, -0.78 * s)),
                               0.15 * s, 0.1 * s, hm, c, seg=28)
                lock.scale = (0.9, 0.7, 1.0)
                self._child(lock, piv)
                self.hair_swing.append(piv)
            back = bpy.data.objects.new(f"{k}_back", None)
            c.objects.link(back)
            back.location = hc + Vector((0, 0.25 * s, 0.0))
            self._attach(back, "head")
            back.rotation_mode = "XYZ"
            bk = capsule(f"{k}_backhair", hc + Vector((0, 0.2 * s, 0.05 * s)), hc + Vector((0, 0.3 * s, -0.8 * s)), 0.36 * s, 0.24 * s, hm, c, seg=36)
            bk.scale = (1.15, 0.55, 1.0)
            self._child(bk, back)
            self.hair_swing.append(back)
            band = ring(k + "_band", R * 1.04, 0.028 * s, hc + Vector((0, 0.02 * s, 0.14 * s)), mat("mishi_band", "#FF4F9A", 0.35, coat=0.3), c,
                        rot=(math.radians(-62), 0, 0), scale=(1.0, 1.0, 1.0))
            self._attach(band, "head")
            bowm = floral("mishi_bow", "#FF6FAF", "#FFFFFF", scale=60)
            for sx in (1, -1):
                lobe = ball(f"{k}_bow{sx}", 0.1 * s, hc + Vector(((-0.2 + 0.1 * sx) * s, -0.12 * s, 0.47 * s)), (1.2, 0.45, 0.75), bowm, c,
                            rot=(0, math.radians(20 * sx), 0))
                self._attach(lobe, "head")
            knot = ball(k + "_bowknot", 0.045 * s, hc + Vector((-0.2 * s, -0.16 * s, 0.47 * s)), (1, 0.8, 1), bowm, c)
            self._attach(knot, "head")
        else:
            import random
            r = random.Random(7)
            for i in range(26):  # tousled: many soft tufts over the cap and a fringe
                a = r.uniform(-2.4, 2.4)
                up = r.uniform(0.15, 1.0)
                pos = hc + Vector((math.sin(a) * R * 0.9 * (1 - 0.25 * up), (math.cos(a) * 0.55 + 0.1) * R * (1 - 0.3 * up) + 0.02 * s,
                                   R * (0.15 + 0.75 * up)))
                t = ball(f"{k}_tuft{i}", r.uniform(0.11, 0.16) * s, pos, (1.0, 0.85, 0.7), hm, c, rot=(r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(-1, 1)))
                self._attach(t, "head")
            for i, x in enumerate((-0.18, -0.06, 0.06, 0.18)):
                f = ball(f"{k}_fringe{i}", 0.12 * s, hc + Vector((x * s, -0.34 * s, 0.26 * s - abs(x) * 0.2 * s)), (1.1, 0.55, 0.7), hm, c,
                         rot=(0, 0, 0.3 * x))
                self._attach(f, "head")
            piv = bpy.data.objects.new(f"{k}_tufts", None)
            c.objects.link(piv)
            piv.location = hc
            self._attach(piv, "head")
            self.hair_swing.append(piv)
