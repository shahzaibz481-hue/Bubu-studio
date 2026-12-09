"""Munna & Mama made from the owner's own pictures (9 Dec 2026).

The free open-source TripoSR model (MIT licence) turned docs/cast/munna_pose.jpg and mama_pose.jpg into textured
3D meshes on a free GitHub machine (.github/workflows/ref3d-test.yml). tools/prepare_scans.py cleaned them into
studio/cast3d/assets/<key>.blend (upright, 1.15 tall, feet on the ground, fewer triangles, vertex-colour material).

Here each mesh gets a skeleton built from the character's proportions (measured on the pictures) and skin weights
computed in code (head, arms, legs, body by region and distance to the bones), so the same pose numbers that drive
the other characters (walk, arms, jump, dance, nod, look at the speaker) move these models too.
Limits: the face is painted on the scan, so eyes and mouth do not move; talking is shown with the head and body.
"""
import math
import os

import bpy
from mathutils import Vector

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
WORLD_H = 2.15  # render3d's kid height in world units

# proportions measured on the owner's pictures (fractions of the height; x = distance from the centre line)
# eyes measured on the pictures: centre height, distance from the centre line, radius (fractions of the height)
EYES = {"munna": dict(z=0.762, x=0.063, r=0.036, iris="#4A2A14"), "mama": dict(z=0.78, x=0.055, r=0.026, iris="#4A2A14")}
RIGS = {
    "munna": dict(chin=0.66, shoulder=0.615, shoulder_x=0.12, elbow=(0.18, 0.47), hand=(0.26, 0.33), hip=0.44, hip_x=0.06,
                  knee=0.2, ankle=0.06, hem=0.19),
    "mama": dict(chin=0.69, shoulder=0.64, shoulder_x=0.13, elbow=(0.16, 0.47), hand=(0.17, 0.31), hip=0.35, hip_x=0.065,
                 knee=0.19, ankle=0.06, hem=None),
}


def available(key):
    return os.path.exists(os.path.join(ASSETS, key + ".blend"))


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared)))
    return (p - (a + ab * t)).length


class ScanActor:
    def __init__(self, key):
        self.key = key
        R = RIGS[key]
        with bpy.data.libraries.load(os.path.join(ASSETS, key + ".blend"), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n == key + "_scan"]
        body = dst.objects[0]
        bpy.context.scene.collection.objects.link(body)
        self.body = body
        H = max(v.co.z for v in body.data.vertices) * body.matrix_world.to_scale().z  # 1.15 by preparation
        self.Hm = H
        P = lambda x, z: Vector((x * H, 0.0, z * H))
        # skeleton
        arm = bpy.data.armatures.new(key + "_rig")
        rig = bpy.data.objects.new(key + "_rig", arm)
        bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.edit_bones

        def B(n, h, t, parent=None):
            b = eb.new(n); b.head = h; b.tail = t
            if parent:
                b.parent = eb[parent]
            return b
        B("root", P(0, 0), P(0, 0.08))
        B("hips", P(0, R["hip"] - 0.04), P(0, R["hip"] + 0.06), "root")
        B("spine", P(0, R["hip"] + 0.06), P(0, R["shoulder"] - 0.04), "hips")
        B("chest", P(0, R["shoulder"] - 0.04), P(0, R["chin"] - 0.01), "spine")
        B("head", P(0, R["chin"] - 0.01), P(0, 1.0), "chest")
        for s, side in ((-1, "R"), (1, "L")):
            sh, el, ha = P(s * R["shoulder_x"], R["shoulder"] - 0.01), P(s * R["elbow"][0], R["elbow"][1]), P(s * R["hand"][0], R["hand"][1])
            B("upper_arm." + side, sh, el, "chest"); B("forearm." + side, el, ha, "upper_arm." + side)
            hp, kn, an = P(s * R["hip_x"], R["hip"]), P(s * R["hip_x"], R["knee"]), P(s * R["hip_x"], R["ankle"])
            B("thigh." + side, hp, kn, "hips"); B("shin." + side, kn, an, "thigh." + side)
        bpy.ops.object.mode_set(mode="OBJECT")
        self.rig = rig
        # skin weights, by region and by distance to the bones (deterministic, robust on a scanned mesh)
        bones = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in arm.bones}
        groups = {n: body.vertex_groups.new(name=n) for n in bones}
        mw = body.matrix_world
        lum = [0.5] * len(body.data.vertices)  # brightness of each vertex's colour (the hair is dark)
        ca = body.data.color_attributes[0] if body.data.color_attributes else None
        if ca is not None and ca.domain == "POINT":
            for i, c in enumerate(ca.data):
                r, g, b = c.color[:3]
                lum[i] = 0.2126 * r + 0.7152 * g + 0.0722 * b
        for v in body.data.vertices:
            p = mw @ v.co
            z = p.z / H
            ax = abs(p.x) / H
            side = "L" if p.x > 0 else "R"
            w = {}
            if z > R["chin"] + 0.02:
                w["head"] = 1.0
            elif z > R["chin"] - 0.03:
                t = (z - (R["chin"] - 0.03)) / 0.05
                w["head"], w["chest"] = t, 1 - t
            elif ax > R["shoulder_x"] * 0.95 and R["hand"][1] - 0.08 < z < R["shoulder"] + 0.02 and lum[v.index] > 0.13 and \
                    min(_seg_dist(p, *bones["upper_arm." + side]), _seg_dist(p, *bones["forearm." + side])) < 0.11 * H:  # dark = hair, not arm
                du = _seg_dist(p, *bones["upper_arm." + side]); df = _seg_dist(p, *bones["forearm." + side])
                a, b = 1 / (du + 1e-3) ** 2, 1 / (df + 1e-3) ** 2
                w["upper_arm." + side], w["forearm." + side] = a / (a + b), b / (a + b)
                if p.z > bones["upper_arm." + side][0].z - 0.04 * H:  # the shoulder blends into the chest
                    w = {k: x * 0.6 for k, x in w.items()}; w["chest"] = 0.4
            elif R["hem"] is not None and z > R["hem"] - 0.01 and z < R["hip"] + 0.08:  # the skirt follows the hips
                w["hips"] = 1.0
            elif z < R["hip"] + 0.02 and (R["hem"] is None or z < R["hem"]):
                dt = _seg_dist(p, *bones["thigh." + side]); ds = _seg_dist(p, *bones["shin." + side])
                a, b = 1 / (dt + 1e-3) ** 2, 1 / (ds + 1e-3) ** 2
                w["thigh." + side], w["shin." + side] = a / (a + b), b / (a + b)
                if z > R["hip"] - 0.05:
                    w = {k: x * 0.5 for k, x in w.items()}; w["hips"] = 0.5
            elif z < R["shoulder"] - 0.06:
                w["spine"] = 1.0
            else:
                w["chest"] = 1.0
            for n, x in w.items():
                if x > 0.01:
                    groups[n].add([v.index], x, "REPLACE")
        self.eye_parts = self._eyes(body, H)
        mod = body.modifiers.new("rig", "ARMATURE"); mod.object = rig
        body.parent = rig
        bpy.context.view_layer.update()
        hb = rig.pose.bones["head"]
        inv = (rig.matrix_world @ hb.matrix @ __import__("mathutils").Matrix.Translation((0, hb.length, 0))).inverted()
        for o in self.eye_parts:  # the eyes ride on the head bone
            o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "head"; o.matrix_parent_inverse = inv
        k = WORLD_H / H
        rig.scale = (k, k, k)
        self.H = WORLD_H
        self.root = rig
        self.objs = [body, rig] + self.eye_parts
        self.mouth = self.smile = body  # render3d toggles these on people; the scan has a painted face
        self._talk = False
        self.pb = rig.pose.bones
        for pb in self.pb:
            pb.rotation_mode = "XYZ"
        self.sign = {}
        for side, sx in (("L", 1), ("R", -1)):
            # arms hang down in the pictures: lifting them means swinging them OUT to the side (around the bone's Z)
            self.sign["upper_arm." + side] = self._probe("upper_arm." + side, "x", sx, rot_axis=2)
            self.sign["forearm." + side] = self._probe("forearm." + side, "x", sx, rot_axis=2)
            self.sign["thigh." + side] = self._probe("thigh." + side, "y", -1)
            self.sign["shin." + side] = self._probe("shin." + side, "y", +1)
        self.sign["head"] = self._probe("head", "y", -1)

    def _eyes(self, body, H):
        """Crisp glossy eyes on the scan's face (the scanned eyes are soft): they blink, and stay sharp in close-ups."""
        from . import build_cast as BC
        for m_ in list(BC._M.values()):  # Blender is reset between videos: forget materials that are gone
            try:
                m_.name
            except ReferenceError:
                BC._M.clear()
                break
        E = EYES[self.key]
        er = E["r"] * H
        white = BC.mat("scan_eye_white", "#FFFFFF", 0.35, coat=0.3, emit=0.35)
        iris = BC.mat(self.key + "_scan_iris", E["iris"], 0.25, coat=0.25)
        dark = BC.mat("scan_pupil", "#120A06", 0.35, coat=0.15)
        shine = BC.mat("scan_shine", "#FFFFFF", 0.1, emit=4.0)
        liner = BC.mat("scan_liner", "#2A160E", 0.4)
        parts = []
        for s_ in (-1, 1):
            at, n = BC._surface(body, s_ * E["x"] * H, E["z"] * H, -0.2 * H)
            rot = n.to_track_quat("-Y", "Z")
            n = (n + Vector((0, -1, 0))).normalized()  # face the front: the scan surface can tilt
            rot = n.to_track_quat("-Y", "Z")
            C = at + n * (er * 0.3)
            parts += [BC._place(f"{self.key}_seW{s_}", C, rot, (0, 0, 0), (er, er * 0.6, er * 1.1), white, 32),
                      BC._place(f"{self.key}_seI{s_}", C, rot, (0, -er * 0.62, -er * 0.04), (er * 0.76, er * 0.1, er * 0.86), iris, 32),
                      BC._place(f"{self.key}_seP{s_}", C, rot, (0, -er * 0.69, -er * 0.04), (er * 0.4, er * 0.06, er * 0.46), dark, 24),
                      BC._place(f"{self.key}_seS{s_}", C, rot, (-er * 0.26, -er * 0.75, er * 0.3), (er * 0.2, er * 0.04, er * 0.2), shine, 16),
                      BC._arc(f"{self.key}_seL{s_}", C + rot @ Vector((0, -er * 0.5, -er * 0.05)), rot, er * 1.0, er * 0.06, er * 0.35, liner)]
        self.eye_scale = [tuple(o.scale) for o in parts]
        return parts

    def _probe(self, bone, coord, want, rot_axis=0):
        pb = self.pb[bone]
        best = None
        for sgn in (1, -1):
            e = [0.0, 0.0, 0.0]; e[rot_axis] = 0.5 * sgn
            pb.rotation_euler = e
            bpy.context.view_layer.update()
            v = getattr(self.rig.matrix_world @ pb.tail, coord) * want
            if best is None or v > best[1]:
                best = (sgn, v)
        pb.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        return best[0]

    def _rot(self, bone, deg, extra=(0.0, 0.0)):
        self.pb[bone].rotation_euler = (math.radians(deg) * self.sign.get(bone, 1), extra[0], extra[1])

    def look(self, v):
        self.pb["head"].rotation_euler.y += v

    def pose(self, X, Y, st, T, facing, walking, mouth):
        H = self.H
        lift = st.get("lift", 0.0) / max(1e-6, st.get("_s", 1.0)) * H * 0.2
        self.rig.location = (X, Y, lift)
        turn = (1.1 if walking else 0.35) * facing
        if st.get("_spin"):
            turn = st["_spin"]
        self.rig.rotation_euler = (0, 0, turn)
        ph0 = (sum(map(ord, self.key)) % 17) * 0.37
        step = st.get("step", 0.0)
        moving = walking or abs(step) > 1e-6
        tilt = st.get("tilt", 0.0)
        talk = min(1.0, mouth * 2.5)  # no moving mouth on a scan: the voice shows in the head and shoulders
        self.pb["spine"].rotation_euler = (0.03 * talk * math.sin(T * 9), 0.05 * math.sin(step) if moving else 0.02 * math.sin(T * 0.8 + ph0), tilt * 0.5)
        self.pb["chest"].scale = (1, 1, 1 + (0 if moving else 0.01 * math.sin(T * 2.3 + ph0)))
        for i, side in enumerate(("L", "R")):
            ph = step + (0 if i == 0 else math.pi)
            if moving:
                self._rot("thigh." + side, 24 * math.sin(ph)); self._rot("shin." + side, 32 * max(0.0, -math.cos(ph)))
            else:
                self._rot("thigh." + side, 0); self._rot("shin." + side, 0)
        for side, key in (("L", "arm_r"), ("R", "arm_l")):
            a = st.get(key, 0.35)
            swing = 5 * math.sin(step + (0 if side == "L" else math.pi)) if moving else 1.0 * math.sin(T * 1.1 + ph0 + (side == "L"))
            up = 0.0  # the scan fuses arm and body: lifting an arm tears the mesh, so arms stay at the sides (for now)
            sg = self.sign["upper_arm." + side]
            self.pb["upper_arm." + side].rotation_euler = (math.radians(swing), 0, math.radians(up + 3 * talk * math.sin(T * 6 + (side == "L"))) * sg)
            self.pb["forearm." + side].rotation_euler = (0, 0, 0.0)
        mood = st.get("mood", "happy")
        nod = (10 if mood == "sad" else 0) + 3 * math.sin(T * 1.7 + ph0) + 4 * talk * math.sin(T * 7.5)
        self.pb["head"].rotation_euler = (math.radians(nod) * self.sign["head"], 0.08 * math.sin(T * 0.9 + ph0), tilt * 0.6)
        self._talk = talk > 0.05
        closed = mood == "sleep" or st.get("blink", 0.0) > 0.5
        sz = 0.1 if closed else (0.6 if mood == "laugh" else (1.1 if mood == "surprised" else 1.0))
        for o, s0 in zip(self.eye_parts, self.eye_scale):
            o.scale = (s0[0], s0[1], s0[2] * sz)
