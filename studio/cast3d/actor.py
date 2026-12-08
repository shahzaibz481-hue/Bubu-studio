"""Munna & Mama as actors for studio/render3d.py.

Builds the character with build_cast.py (one smooth body, a skeleton, face parts on the head bone) and drives it
with the same pose numbers the old Person class used (engine.animate: lift, tilt, step, arm_l, arm_r, mood, blink,
mouth), so every story, camera and timing feature of render3d keeps working.
"""
import math

import bpy

from . import build_cast as B

SHEETS = {"munna": B.MUNNA, "mama": B.MAMA}
WORLD_H = 2.15  # render3d's kid height in world units (KID_H)


class CastActor:
    def __init__(self, key):
        d = SHEETS[key]
        self.key = key
        before = set(bpy.data.objects.keys())
        self.c = B.build(key, d)
        self.objs = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
        self.rig = self.c.rig
        k = WORLD_H / d["H"]
        self.rig.scale = (k, k, k)
        self.H = WORLD_H
        self.root = self.rig  # render3d reads root.location (props held in hand)
        self._talk = False
        self.mouth = self.c.mouth
        self.smile = self.c.mouth  # render3d toggles these two; both are the one mouth here
        self.pb = self.rig.pose.bones
        for pb in self.pb:
            pb.rotation_mode = "XYZ"
        # which sign of a local-X turn lifts / swings each bone (the skeleton is made in code, so measure once)
        self.sign = {}
        for side in ("L", "R"):
            self.sign["upper_arm." + side] = self._probe("upper_arm." + side, "z", +1)
            self.sign["forearm." + side] = self._probe("forearm." + side, "z", +1)
            self.sign["thigh." + side] = self._probe("thigh." + side, "y", -1)   # leg forward = toward the camera (-Y)
            self.sign["shin." + side] = self._probe("shin." + side, "y", +1)    # knee bends backward
        self.sign["head"] = self._probe("head", "y", -1)  # nod forward
        self.eye_parts = []
        for e in self.c.eyes:
            self.eye_parts += [e["white"], e["iris"], e["pupil"], *e["shine"]]
        self.brows = [e["brow"] for e in self.c.eyes]
        self.brow_z = [b.location.z for b in self.brows]
        self.eye_scale = [tuple(o.scale) for o in self.eye_parts]
        self.mouth_scale = tuple(self.mouth.scale)

    def look(self, v):
        """Turn the head toward someone (v in radians, + = to the character's left on screen)."""
        self.pb["head"].rotation_euler.y += v

    def _probe(self, bone, axis, want):
        pb = self.pb[bone]
        best = None
        for sgn in (1, -1):
            pb.rotation_euler = (0.5 * sgn, 0, 0)
            bpy.context.view_layer.update()
            v = getattr(self.rig.matrix_world @ pb.tail, axis) * want
            if best is None or v > best[1]:
                best = (sgn, v)
        pb.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        return best[0]

    def _rot(self, bone, deg, extra=(0.0, 0.0)):
        self.pb[bone].rotation_euler = (math.radians(deg) * self.sign.get(bone, 1), extra[0], extra[1])

    def pose(self, X, Y, st, T, facing, walking, mouth):
        H = self.H
        lift = st.get("lift", 0.0) / max(1e-6, st.get("_s", 1.0)) * H * 0.2
        self.rig.location = (X, Y, lift)
        turn = (1.1 if walking else 0.42) * facing
        if st.get("_spin"):
            turn = st["_spin"]
        self.rig.rotation_euler = (0, 0, turn)
        ph0 = (sum(map(ord, self.key)) % 17) * 0.37
        step = st.get("step", 0.0)
        moving = walking or abs(step) > 1e-6
        tilt = st.get("tilt", 0.0)
        # spine: a little sway and breathing
        self.pb["spine"].rotation_euler = (0, 0.04 * math.sin(step) if moving else 0.015 * math.sin(T * 0.8 + ph0), tilt * 0.5)
        self.pb["chest"].scale = (1, 1, 1 + (0 if moving else 0.012 * math.sin(T * 2.3 + ph0)))
        # legs: a real walk cycle (thigh swing, knee bend on the passing leg)
        for i, side in enumerate(("L", "R")):
            ph = step + (0 if i == 0 else math.pi)
            if moving:
                self._rot("thigh." + side, 28 * math.sin(ph))
                self._rot("shin." + side, 40 * max(0.0, -math.cos(ph)))
            else:
                self._rot("thigh." + side, 0); self._rot("shin." + side, 0)
        # arms: arm value 0.35 = relaxed at the sides, ~1.5 = up high (engine.animate scale)
        for side, key in (("L", "arm_r"), ("R", "arm_l")):  # the character's left is the viewer's right
            a = st.get(key, 0.35)
            swing = 14 * math.sin(step + (0 if side == "L" else math.pi)) if moving else 2.5 * math.sin(T * 1.1 + ph0 + (side == "L"))
            up = -44 + max(0.0, a - 0.35) * 105
            self._rot("upper_arm." + side, up, (math.radians(swing), 0))
            self._rot("forearm." + side, 18 + (35 if a > 1.0 else 0))
        # head: alive, tilts with the body, nods down when sad
        mood = st.get("mood", "happy")
        nod = (12 if mood == "sad" else 0) + 3 * math.sin(T * 1.7 + ph0)
        # bone axes: X = nod, Y = the bone's own axis (turning the head), Z = leaning it to a side
        self.pb["head"].rotation_euler = (math.radians(nod) * self.sign["head"], 0.08 * math.sin(T * 0.9 + ph0), tilt * 0.6)
        # eyes: blink, sleep, surprise, laugh squint
        closed = mood == "sleep" or st.get("blink", 0.0) > 0.5
        sz = 0.1 if closed else (0.55 if mood == "laugh" else (1.12 if mood == "surprised" else 1.0))
        for o, s0 in zip(self.eye_parts, self.eye_scale):
            o.scale = (s0[0], s0[1], s0[2] * sz)
        lift_b = {"surprised": 0.06, "sad": -0.02, "laugh": 0.02}.get(mood, 0.0) * self.c.hr
        for b, z0 in zip(self.brows, self.brow_z):
            b.location.z = z0 + lift_b
        # mouth: opens with the voice, a big open smile when laughing or surprised
        op = mouth
        if mood == "surprised":
            op = max(op, 0.7)
        if mood == "laugh":
            op = max(op, 0.5)
        self._talk = op > 0.08
        m0 = self.mouth_scale
        # the mouth disc stands up: its local Y is the face's up-down
        self.mouth.scale = (m0[0] * (1 - 0.15 * op), m0[1] * (1 + 0.9 * op) * (-1 if mood == "sad" and op < 0.1 else 1), m0[2])
        self.mouth.hide_render = False
