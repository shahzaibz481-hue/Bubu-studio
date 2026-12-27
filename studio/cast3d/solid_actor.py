"""The solid 3D children (solid.py) with a skeleton: they turn, walk with bending knees, reach, clap, hug, crouch, sit.

Bones are moved by simple goals ("the right hand goes there", "this foot stands here"); two-bone chains work out the elbow
and the knee. Everything is a pure function of the story and the time (all render machines agree). Units: the figure is 1 high,
x to the picture's right, y away from the viewer, z up."""
import math
import os

import numpy as np

from . import card_actor as C
from . import faces3d, hair, puppet, solid
from .puppet import TAU, _rnd, ease, hold, pulse

STRIDE = .135  # half a step, in figure heights (render3d.footsteps uses it too)
LIGHT = float(os.environ.get("BUBU_LIGHT", "0.42"))  # how much of the scene's own light and shade falls on the pictures
UNDER = float(os.environ.get("BUBU_UNDER", "0.85"))  # 22 Dec: how much less of it falls on surfaces facing the ground


def rot(axis, a):
    x, y, z = np.asarray(axis, float) / (np.linalg.norm(axis) + 1e-12)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def swing(a, b):
    """The smallest turn that carries direction a onto direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if c < -0.9999:
        return rot((0, 1, 0), math.pi)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def chain(p0, goal, l1, l2, pole):
    """Two bones from p0 to goal: where the middle joint goes (bent toward pole) and where the end really lands."""
    d = goal - p0
    D = np.linalg.norm(d)
    u = d / max(D, 1e-9)
    D = min(max(D, abs(l1 - l2) * 1.02 + 1e-4), (l1 + l2) * 0.9985)
    q = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
    h = math.sqrt(max(0.0, l1 * l1 - q * q))
    n = pole - u * np.dot(pole, u)
    n = n / max(np.linalg.norm(n), 1e-9)
    return p0 + u * q + n * h, p0 + u * D


# where the hands go, relative to the body: (out to the side, forward, height); R = the girl's / boy's hand on the picture's right
# 23 Dec: at rest the arms hang closer to the body, elbows soft (.195 out held them out stiffly, like a doll in an A-pose)
REST_POSE = dict(hL=(.160, .045, .402), hR=(.160, .045, .402), eL=0.0, eR=0.0, turn=0.0, lean=0.0, side=0.0, twist=0.0, hipx=0.0, down=0.0, up=0.0,
                 nod=0.0, yaw=0.0, tip=0.0, palm=0.0, fold=0.0, footL=(0.0, 0.0, 0.0), footR=(0.0, 0.0, 0.0), face="smile")
TALK = (dict(hL=(.27, .16, .55)), dict(hR=(.28, .15, .56)), dict(hL=(.25, .18, .52), hR=(.25, .18, .52)), dict(hR=(.03, .15, .52)), dict(hL=(.20, .20, .62)),
        dict(hR=(.31, .10, .63), hL=(.22, .10, .46)))


def blend(a, b, w):
    out = {}
    for k in a:
        if k == "face":
            out[k] = b[k] if w > 0.35 else a[k]
        elif isinstance(a[k], tuple):
            out[k] = tuple(x + (y - x) * w for x, y in zip(a[k], b[k]))
        else:
            out[k] = a[k] + (b[k] - a[k]) * w
    return out


def action(act, tl, T, seed, tell):
    p = dict(REST_POSE)
    w = hold(T, seed, 3.6, 0.9)
    p["hipx"], p["side"] = .012 * w, -1.5 * w
    p["yaw"] = 13 * hold(T, seed + 3, 2.9, .45)
    p["nod"] = 3 * hold(T, seed + 5, 3.7, .5)
    p["tip"] = 3 * hold(T, seed + 7, 2.7, .6)
    br = .004 * math.sin(T * 2 + seed)
    p["hL"] = (.160 + br, .045 + .02 * hold(T, seed + 11, 3.1), .402 + br)
    p["hR"] = (.160 + br, .045 + .02 * hold(T, seed + 13, 2.7), .402 + br)
    if tell > 0:
        u = T / 1.7 + _rnd(seed, 3.3)
        k = math.floor(u)

        def g(j):
            i = int(_rnd(seed, j) * len(TALK))
            return TALK[(i + (1 if i == int(_rnd(seed, j - 1) * len(TALK)) else 0)) % len(TALK)]
        e = ease((u - k) * 1.7 / .6)
        for h in ("hL", "hR"):
            a, b = g(k - 1).get(h, REST_POSE[h]), g(k).get(h, REST_POSE[h])
            v = [x + (y - x) * e for x, y in zip(a, b)]
            v[2] += .012 * math.sin(T * 5) * e
            p[h] = tuple(x + (y - x) * tell for x, y in zip(p[h], v))
        p["nod"] += 3 * tell * math.sin(T * 4.1)
        p["turn"] += 6 * tell * math.sin(T * .9 + seed)
    S = math.sin
    if act == "wave":
        on = ease(tl / .38)
        s = S((tl - .25) * TAU * 1.9) * ease((tl - .2) / .3)
        p["hR"] = tuple(a + (b - a) * on for a, b in zip(REST_POSE["hR"], (.29 + .055 * s, .06, .80)))
        p["side"], p["tip"], p["hipx"] = 3 * on, -6 * on + 2 * s, -.014 * on
        p["yaw"] = 0
    elif act == "clap":
        on = ease(tl / .28)
        c = .5 - .5 * math.cos(tl * TAU * 2.5)
        for h in ("hL", "hR"):
            p[h] = tuple(a + (b - a) * on for a, b in zip(REST_POSE[h], (.030 + .10 * c, .18, .545 + .012 * c)))
        p["palm"] = on  # the palms meet
        p["tip"], p["up"] = 5 * S(tl * TAU * .62), .008 * (1 - c) * on
        p["turn"] = 7 * S(tl * TAU * .31) * on
        p["nod"] = 3 * (1 - c)
    elif act == "jump":
        dn, ld = pulse(tl, 0, .2, .21, .33), pulse(tl, .88, 1.02, 1.04, 1.45)
        a = min(1, max(0, (tl - .22) / .7))
        air = 4 * a * (1 - a)
        up = pulse(tl, .16, .44, .62, 1.05)
        p["down"], p["up"] = .085 * dn + .09 * ld, .24 * air
        p["lean"] = 13 * dn - 5 * up + 14 * ld
        back, high = (.25, -.14, .46), (.25, .05, .93)
        for h in ("hL", "hR"):
            v = np.array(REST_POSE[h]); v = v + (np.array(back) - v) * dn; v = v + (np.array(high) - v) * up; v = v + (np.array((.27, .14, .50)) - v) * ld
            p[h] = tuple(v)
        t = .07 * pulse(tl, .26, .46, .62, .88)
        p["footL"], p["footR"] = (.01, -.10 * t / .07, t), (.01, -.04 * t / .07, t * 1.25)
        p["nod"] = -8 * up + 8 * (dn + ld)
        p["face"] = "wide" if .2 < tl < 1.2 else "smile"
    elif act in ("dance", "hop"):
        b = tl * TAU * .95
        s = S(b)
        on = ease(tl / .3)
        p["hipx"], p["side"], p["twist"] = .035 * s * on, -5 * s * on, 14 * S(b - .3) * on
        p["turn"] = 16 * S(b * .5) * on
        p["down"] = (.022 + .02 * math.cos(2 * b)) * on
        for h, q in (("hL", 1), ("hR", -1)):
            p[h] = tuple(a + (c - a) * on for a, c in zip(REST_POSE[h], (.25 + .03 * q * S(b - .5), .12 + .05 * S(2 * b), .66 + .13 * q * S(b - .5))))
        p["footL"], p["footR"] = (0, .03 * max(0, s), .05 * max(0, s) ** 1.4 * on), (0, .03 * max(0, -s), .05 * max(0, -s) ** 1.4 * on)
        p["tip"], p["yaw"], p["nod"] = 7 * S(b - .6) * on, 0, 2
        p["face"] = "laugh"
    elif act == "spin":
        p["turn"] = 360 * ease(tl / 1.15)
        on = pulse(tl, 0, .25, .9, 1.3)
        for h in ("hL", "hR"):
            p[h] = tuple(a + (c - a) * on for a, c in zip(REST_POSE[h], (.34, .02, .62)))
        st = S(tl * TAU * 1.7)
        p["footL"], p["footR"] = (0, 0, .035 * max(0, st) * on), (0, 0, .035 * max(0, -st) * on)
        p["yaw"] = 0
        p["face"] = "laugh"
    elif act == "surprised":
        h_ = ease(tl / .2)
        rel = 1 - .6 * ease((tl - 1.3) / .6)
        pop = pulse(tl, .03, .13, .2, .42)
        p["up"], p["lean"], p["down"] = .035 * pop, -7 * h_ * rel, .02 * pulse(tl, .3, .45, .45, .8)
        for h in ("hL", "hR"):  # hands to the cheeks
            p[h] = tuple(a + (c - a) * h_ * rel for a, c in zip(REST_POSE[h], (.150, .150, .610)))
        p["nod"], p["face"], p["yaw"] = -4 * h_, "oh", 0
    elif act == "sad":
        h_ = ease(tl / .6)
        p["lean"], p["nod"], p["tip"], p["down"] = 7 * h_, 12 * h_, (6 + 2 * S(tl * 1.7)) * h_, .012 * h_
        for h in ("hL", "hR"):
            p[h] = tuple(a + (c - a) * h_ for a, c in zip(REST_POSE[h], (.045, .135, .40)))
        p["turn"], p["yaw"], p["face"] = -8 * h_, 4 * S(tl * .8), "sad"
    elif act == "laugh":
        h_ = ease(tl / .3)
        sh = S(tl * TAU * 4.1) * (.6 + .4 * S(tl * TAU * .7))
        p["lean"], p["nod"] = (-5 + 9 * S(tl * TAU * .38)) * h_, (-6 + 5 * S(tl * TAU * .38) + 1.2 * sh) * h_
        p["down"] = (.012 + .005 * sh) * h_
        p["hL"] = tuple(a + (c - a) * h_ for a, c in zip(REST_POSE["hL"], (.05, .155, .50)))
        p["hR"] = tuple(a + (c - a) * h_ for a, c in zip(REST_POSE["hR"], (.07, .150, .46)))
        p["tip"], p["face"] = 5 * S(tl * TAU * .33) * h_, "laugh"
    elif act == "nod":
        p["nod"] = 5 + 9 * S(tl * TAU * 1.3) * (1 - .6 * ease((tl - 1.6) / .6))
        p["yaw"] *= .3
    elif act == "shake":
        p["yaw"] = 24 * S(tl * TAU * 1.35) * (1 - .6 * ease((tl - 1.9) / .6))
        p["face"] = "closed"
    elif act == "shiver":
        p["down"], p["lean"], p["hipx"] = .03, 8, .004 * S(tl * 38)
        p["hL"], p["hR"] = (.04, .15, .56), (.04, .15, .53)
        p["nod"], p["face"] = 6, "oh"
    elif act == "eat":
        c = .5 - .5 * math.cos(tl * TAU * .8)
        p["hR"] = (.05 + .04 * (1 - c), .19, .60 + .07 * c)
        p["hL"] = (.06, .17, .55)
        p["nod"], p["face"] = 6 * c, "smile" if c < .6 else "closed"
    elif act == "sleep":
        p["nod"], p["tip"], p["lean"], p["face"] = 16, 12, 4 + 1.5 * S(tl * 1.5), "closed_b"
        p["yaw"] = 0
    elif act == "float":
        p["up"] = .12 + .02 * S(tl * 2.2)
        p["hL"] = p["hR"] = (.33, .02, .62 + .03 * S(tl * 2.2))
    elif act == "hug":
        on = ease(tl / .5)
        for h in ("hL", "hR"):
            p[h] = tuple(a + (c - a) * on for a, c in zip(REST_POSE[h], (.09, .24, .60)))
        p["palm"] = on
        p["lean"], p["tip"], p["face"] = 7 * on, 8 * on, "closed"
    elif act == "proud":  # 22 Dec: arms folded over the chest, chin up, a big smile: the pose of the official picture
        on = ease(tl / .55) * (1 - .15 * ease((tl - 2.6) / .8))
        sw = S(tl * TAU * .45)
        p["hL"] = tuple(a + (c - a) * on for a, c in zip(REST_POSE["hL"], (-.030, .170, .524 + .004 * sw)))  # the left forearm in front
        p["hR"] = tuple(a + (c - a) * on for a, c in zip(REST_POSE["hR"], (-.040, .128, .548 + .004 * sw)))  # the right one tucked under it
        p["lean"], p["nod"] = -4 * on, (-5 + 1.5 * sw) * on
        p["tip"], p["hipx"], p["side"] = 5 * on * (1 + .3 * sw), .010 * on, -2 * on
        p["yaw"] *= 1 - .5 * on
        p["face"], p["fold"] = "smile", on
    elif act == "sit":
        on = ease(tl / .7)
        p["down"] = .27 * on
        p["lean"] = 5 * on
        p["footL"], p["footR"] = (.05 * on, .22 * on, 0.0), (.05 * on, .22 * on, 0.0)
        p["hL"] = p["hR"] = tuple(a + (c - a) * on for a, c in zip(REST_POSE["hL"], (.12, .20, .42)))
    return p


def v_silent(vis):
    """No words on the lips right now."""
    return faces3d.viseme(vis) is None


def available(key):
    return os.environ.get("BUBU_SOLID", "1") != "0" and puppet.available(key) and all(
        os.path.exists(os.path.join(solid.SHEET, f"{key}_{n}.png")) for n in ("side", "back", "apose"))


class SolidActor(C.CardActor):
    def __init__(self, key, tmp="/tmp"):
        from PIL import Image
        bpy = C.bpy
        self.key, self.seed = key, 3.7 if key == "munna" else 8.2
        self.H = C.WORLD_H
        self.ch = C.WORLD_H * C.FACE[key]["height"]
        V, parts = solid.build(key)
        self.cw = self.ch * V.aspect
        self.root = C._empty(f"solid_{key}_root")
        self.rig = self.root

        def picture(a, n):
            p = os.path.join(tmp, f"solid_{key}_{n}.png")
            if not n.startswith(("face_", "locks", "lace", "pearl")) and os.environ.get("BUBU_RICH", "1") != "0":
                a = solid.richer(a, key)
            if not n.startswith(("locks", "lace", "pearl", "band")):
                a = solid.skin_glow(a, key)  # 27 Dec: Mama's skin warm and fair like the official picture (faces too)
            Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).save(p)
            return bpy.data.images.load(p)
        side = picture(solid.bleed(solid.no_eye(key, V.side), solid.hands(V.side, .4) | (solid.gaps(V.side) if key == "mama" else False)), "side")
        back = picture(solid.bleed(V.back, solid.hands(V.back, .4) | (solid.gaps(V.back) if key == "mama" else False)), "back")
        back2 = picture(solid.bleed(solid.same_blue(V.back, V.card) if key == "mama" else V.back, solid.hands(V.back, .4) | solid.cloth(key, V.back)), "back2")
        jeans = picture(solid.bleed(V.back, solid.hands(V.back, .4) | solid.not_jeans(V.back)), "jeans") if key == "mama" else back
        jside = picture(solid.bleed(V.side, solid.hands(V.side, .4) | solid.not_jeans(V.side)), "jside") if key == "mama" else side
        gap = solid.gaps(V.card) if key == "mama" else None
        front = {None: picture(solid.bleed(V.card, gap), "front"), "cloth": picture(solid.bleed(V.card, solid.cloth(key, V.card), rim=5 if key == "munna" else 2), "cloth"),
                 "apose": picture(solid.bleed(solid.arm_picture(key, V), rim=6), "apose")}
        import json
        rig = json.load(open(os.path.join(C.ASSETS, "card_rig.json")))[key]
        arms = json.load(open(os.path.join(C.ASSETS, "card_arms.json")))[key]
        for i in (0, 1):
            bx, L = rig["legs"][i]["box"], np.zeros_like(V.card)
            im = solid.load(os.path.join(C.ASSETS, f"card_{key}_leg{i}.png"))
            oy, ox = round(bx[1] * V.ch), round(bx[0] * V.cw)
            L[oy:oy + im.shape[0], ox:ox + im.shape[1]] = im[:V.ch - oy, :V.cw - ox]
            front[f"leg{i}"] = picture(solid.bleed(L, solid.not_jeans(L) if key == "mama" else solid.lace_rim(L)), f"leg{i}")
        front["hips"] = front[None]
        if key == "mama":
            front["jeansfront"] = picture(solid.jeans_front(V), "jeansfront")
            front["hood"] = picture(solid.hood_picture(V.card), "hood")
        else:
            front["lace"] = picture(solid.lace(), "lace")
        front["locks"] = picture(hair.strands(key), "locks")
        if key == "munna":
            front["band"] = picture(hair.ribbon(), "band")
            pearl = np.ones((8, 32, 4), np.float32); pearl[:, 16:, :3] = (1.0, .78, .25)
            front["pearl"] = picture(pearl, "pearl")
        self.mats = {k: self._material(f"solid_{key}_{k}", (im, jside if k in ("leg0", "leg1") else side, back2 if k == "cloth" else jeans if k in ("leg0", "leg1", "hips") else back)) for k, im in front.items()}
        self._side, self._back, self._gap, self._picture = side, back, gap, picture
        self.face, self.faces = self._face_of(key), {}
        # joints
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(solid.HERE)), "tools"))
        import apose
        up, fo = apose.UP[key]
        J = {}
        for i, sd in ((0, -1), (1, 1)):
            part = next(p for p in parts if p["name"] == f"arm{i}")
            s = np.array([part["shoulder"][0], 0.0, part["shoulder"][1]])
            (px, py), (ex, ey) = rig["sleeves"][i]["pivot"], arms[i]["elbow"]
            e = np.array([(ex - px) * V.aspect, 0.0, py - ey])
            a = math.radians(up) * (1 if i == 0 else -1)
            e = s + rot((0, 1, 0), a) @ e  # the A-pose picture has the whole arm turned up about the shoulder
            v = part["v"]
            far = v[np.argsort(-np.linalg.norm(v - s, axis=1))[:40]].mean(0)
            J[f"sh{i}"], J[f"el{i}"] = s, e
            J[f"ha{i}"] = e + (far - e) * .62
        hip, knee, ank = ((.672, .80, .925) if key == "mama" else (.755, .842, .918))
        for i in (0, 1):
            leg = next(p for p in parts if p["name"] == f"leg{i}")["v"]
            x = float(np.median(leg[:, 0])); y = float(np.median(leg[:, 1]))
            J[f"hip{i}"], J[f"knee{i}"], J[f"ank{i}"] = np.array([x, y, 1 - hip]), np.array([x, y, 1 - knee]), np.array([x, y, 1 - ank])
        self.waist = np.array([0, 0, 1 - (.60 if key == "mama" else .57)])
        self.neck = np.array([0, .012, 1 - (.345 if key == "mama" else .360)])
        self.J = J
        # every part: vertices, bone weights
        self.parts3, self.objs = [], []
        st = solid._step
        for p in parts:
            v, n = p["v"], p["name"]
            W = {}
            if n in ("head", "bow", "band", "earrings") or n.startswith("ear") or (n == "locks" and key == "mama"):
                W["head"] = np.ones(len(v))
            elif n in ("hair", "locks"):  # the top goes with the head, the ends hang down the back
                k = st(.30, .50, 1 - v[:, 2])
                W["head"], W["hair"] = 1 - k, k
            elif n == "neck":
                k = st(.33, .39, 1 - v[:, 2])
                W["head"], W["chest"] = 1 - k, k
            elif n == "hood":  # (26 Dec) it lies on the shoulders
                W["chest"] = np.ones(len(v))
            elif n == "trunk":
                k = st(.50, .66, 1 - v[:, 2]) if key == "mama" else st(.50, .57, 1 - v[:, 2])
                W["chest"], W["hips"] = 1 - k, k
            elif n == "hips":
                W["hips"] = np.ones(len(v))
            elif n.startswith("skirt"):
                k = st(.60, .86, 1 - v[:, 2]) * .55
                q = np.clip(v[:, 0] / .12, -1, 1) * .5 + .5
                W["skirt"], W["th0"], W["th1"] = 1 - k, k * (1 - q), k * q
            elif n.startswith("leg"):
                i = n[-1]
                a = st(1 - J["hip" + i][2] - .03, 1 - J["hip" + i][2] + .045, 1 - v[:, 2])
                b = st(1 - J["knee" + i][2] - .03, 1 - J["knee" + i][2] + .03, 1 - v[:, 2])
                W["hips"], W["th" + i], W["sh_" + i] = 1 - a, a * (1 - b), a * b
            elif n.startswith("shoe"):
                i = n[-1]
                a = st(1 - J["ank" + i][2] - .01, 1 - J["ank" + i][2] + .014, 1 - v[:, 2])
                W["sh_" + i], W["foot" + i] = 1 - a, a
            elif n.startswith("arm"):
                i = n[-1]
                d = J["el" + i] - J["sh" + i]
                u = d / np.linalg.norm(d)
                t = (v - J["el" + i]) @ u
                k = st(-.022, .022, t)
                L = np.linalg.norm(J["ha" + i] - J["el" + i])
                a, b = st(.30 * L, .62 * L, t), st(.58 * L, .95 * L, t)  # the wrist turns over the length of the forearm
                W["up" + i], W["fo" + i], W["wr" + i], W["hd" + i] = 1 - k, k * (1 - a), k * a * (1 - b), k * a * b
            me = bpy.data.meshes.new(f"solid_{key}_{n}")
            me.from_pydata((v * self.ch).tolist(), [], p["f"])
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
            li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li)
            for i in range(3):
                uv = me.uv_layers.new(name=f"uv{i}")
                uv.data.foreach_set("uv", p["uv"][i][li].astype(np.float32).ravel())
            c = me.color_attributes.new("W", "FLOAT_COLOR", "POINT")
            c.data.foreach_set("color", np.concatenate([p["w"], np.ones((len(v), 1))], 1).astype(np.float32).ravel())
            me.materials.append(self.mats[p["tex"]])
            o = bpy.data.objects.new(f"solid_{key}_{n}", me)
            bpy.context.scene.collection.objects.link(o)
            o.parent = self.root
            self.parts3.append((o, v, W, n))
            self.objs.append(o)
        self.shadow = C._quad(f"solid_{key}_shadow", self.cw * 1.0, self.cw * .62, cx=0.0, bottom=-self.cw * .31)
        self.shadow.rotation_euler = (math.radians(90), 0, 0)
        self.shadow.parent = self.root
        self.shadow.data.materials.append(self._shadow_mat())
        self.shadow.visible_shadow = False
        self.objs.append(self.shadow)
        self.mouth_parts, self.mouth_hidden = [], []
        self._talk = False
        self._state = None

    FACES = {"smile": ("smile", ""), "closed": ("rest", "happy"), "sad": ("pout", "sad"), "oh": ("aa", "up"), "cross": ("pout", "cross"), "laugh": ("laugh", "happy"),
             "wide": ("laugh", "up")}

    def face_mat(self, mouth, brows, gaze, shut):
        """The face for this moment; made once, when it is first needed."""
        k = (mouth, brows, 0 if shut else gaze, shut)
        if k not in self.faces:
            n = "_".join(str(x) for x in k).replace("-", "m")
            self.faces[k] = self._material(f"solid_{self.key}_face_{n}", (self._picture(self._face_picture(k), "face_" + n), self._side, self._back))
        return self.faces[k]

    _FACE, _PICS = {}, {}  # kept for the next video of this run

    @classmethod
    def _face_of(cls, key):
        if key not in cls._FACE:
            cls._FACE[key] = faces3d.Face(key)
        return cls._FACE[key]

    def _face_picture(self, k):
        if (self.key,) + k not in self._PICS:
            a = solid.cheeks(self.key, solid.bleed(self.face.make(*k), self._gap))
            self._PICS[(self.key,) + k] = (np.clip(a, 0, 1) * 255).astype(np.uint8)
        return self._PICS[(self.key,) + k].astype(np.float32) / 255

    def keep_faces(self):
        """A tiny triangle inside the head for every face, so the renderer holds all of them from the first picture on."""
        me = C.bpy.data.meshes.new(f"solid_{self.key}_faces")
        n = len(self.faces)
        e = 1e-4 * self.ch
        me.from_pydata([p for _ in range(n) for p in ((0, 0, 0), (e, 0, 0), (0, 0, e))], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(n)])
        for m in self.faces.values():
            me.materials.append(m)
        me.polygons.foreach_set("material_index", list(range(n)))
        o = C.bpy.data.objects.new(me.name, me)
        C.bpy.context.scene.collection.objects.link(o)
        o.parent = self.root
        o.location = (0, 0, .75 * self.ch)
        self.objs.append(o)

    @staticmethod
    def _material(name, imgs):
        m = C.bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        N, K = nt.nodes.new, nt.links.new
        at = N("ShaderNodeVertexColor"); at.layer_name = "W"
        sp = N("ShaderNodeSeparateColor"); K(at.outputs[0], sp.inputs[0])
        acc = None
        for i, im in enumerate(imgs):
            uv = N("ShaderNodeUVMap"); uv.uv_map = f"uv{i}"
            t = N("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"
            K(uv.outputs[0], t.inputs[0])
            s = N("ShaderNodeVectorMath"); s.operation = "SCALE"
            K(t.outputs[0], s.inputs[0]); K(sp.outputs[i], s.inputs["Scale"])
            if acc is None:
                acc = s
            else:
                a = N("ShaderNodeVectorMath"); a.operation = "ADD"
                K(acc.outputs[0], a.inputs[0]); K(s.outputs[0], a.inputs[1]); acc = a
        em, di, mx, out = N("ShaderNodeEmission"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial")
        K(acc.outputs[0], em.inputs[0]); K(acc.outputs[0], di.inputs[0])
        mx.inputs[0].default_value = LIGHT
        if UNDER > 0:  # 22 Dec: surfaces that face the ground (under the chin when the head is up, under the arms) keep their
            # own warm colour: the scene's light there is only the green-grey bounce, which made a grey band under Munna's chin
            ge, sz = N("ShaderNodeNewGeometry"), N("ShaderNodeSeparateXYZ")
            K(ge.outputs["Normal"], sz.inputs[0])
            dn = N("ShaderNodeMath"); dn.operation = "MULTIPLY"; dn.use_clamp = True
            K(sz.outputs[2], dn.inputs[0]); dn.inputs[1].default_value = -1.0
            fac = N("ShaderNodeMapRange")
            K(dn.outputs[0], fac.inputs["Value"])
            fac.inputs["From Min"].default_value, fac.inputs["From Max"].default_value = 0.0, 0.6
            fac.inputs["To Min"].default_value, fac.inputs["To Max"].default_value = LIGHT, LIGHT * (1 - UNDER)
            K(fac.outputs["Result"], mx.inputs[0])
        K(em.outputs[0], mx.inputs[1]); K(di.outputs[0], mx.inputs[2]); K(mx.outputs[0], out.inputs[0])
        try:
            m.cycles.emission_sampling = "NONE"
        except (AttributeError, TypeError):
            pass
        return m

    # ------------------------------------------------------------------ the pose at one moment
    def _pose(self, acts, t, T, tell):
        acts = sorted(((float(a[0]), a[1]) for a in acts or []), key=lambda a: a[0])
        past = [a for a in acts if a[0] <= t]
        seq = (([(-99.0, "idle")] if not past or past[0][0] > 0 else []) + past)[-5:]
        cur = None
        for t0, nm in seq:
            p = action(nm, max(0.0, t - max(0.0, t0)), T, self.seed, tell)
            cur = p if cur is None else blend(cur, p, ease((t - t0) / .42))
        return cur or action("idle", t, T, self.seed, tell)

    def pose(self, X, Y, st, T, facing, walking, mouth):
        acts, t, tell = st.get("_acts"), st.get("_t", T), st.get("_tell", 0.0)
        p, late = self._pose(acts, t, T, tell), self._pose(acts, t - .07, T - .07, tell)
        v, go = st.get("_vx", 0.0), st.get("_go", 0.0)
        dr = 1 if go >= 0 else -1
        go = ease(abs(go))
        L = STRIDE
        ph = (X * dr / (4 * L * self.ch)) % 1.0
        run = ease((abs(v) / self.ch - .75) / .5)
        cam = C.bpy.context.scene.camera  # like actors, they play to the camera: mostly turned to it, never quite
        az = math.atan2(cam.location.x - X, -(cam.location.y - Y)) if cam is not None else 0.0
        az = max(-1.2, min(1.2, az)) * .8
        turn = (math.radians(p["turn"]) + az) * (1 - go) + (math.radians(60) * dr + az * .25) * go  # they face where they walk
        feet = []
        for i in (0, 1):
            u = (ph + .5 * i) % 1.0
            if u < .5:
                y, z, roll = L * (1 - 4 * u), 0.0, 0.0
                roll = -.45 * ease((u - .36) / .14)  # the heel comes up before the foot leaves
            else:
                q = (u - .5) * 2
                y, z = L * (-1 + 2 * ease(q)), (.055 + .05 * run) * math.sin(math.pi * q) ** 1.1
                roll = -.45 * (1 - ease(q / .6)) + .30 * ease((q - .6) / .4)
            base = p["footL"] if i == 0 else p["footR"]
            feet.append((base[0] * (1 - go), base[1] * (1 - go) + y * go, base[2] * (1 - go) + z * go, roll * go))
        bob = .012 * go * math.cos(2 * TAU * ph)
        sw = math.sin(TAU * ph)
        st_ = dict(p=p, late=late, go=go, turn=turn, feet=feet, bob=bob, sw=sw, ph=ph, run=run, X=X, Y=Y, T=T, look=0.0, mood=st.get("mood", "happy"),
                   mw=st.get("mood_w", 1.0), mouth=mouth, vis=st.get("_vis"))
        for q in (p, late):  # something in the hand: that arm holds it
            hd = st.get("_hold")
            if hd:
                q["hR" if hd[0] > 0 else "hL"] = (.245, .10, .60 + .006 * math.sin(T * 2.2)) if hd[1] else (.14, .20, .56 + .006 * math.sin(T * 2.2))
        self._state = st_
        self._solve()

    def hand_world(self, side):
        """Where the hand on the picture's right (side > 0) or left is, in the world."""
        x, y, z = self.hands[1 if side > 0 else 0] * self.ch
        a = self.root.rotation_euler.z
        L = self.root.location
        return L.x + x * math.cos(a) - y * math.sin(a), L.y + x * math.sin(a) + y * math.cos(a), L.z + z

    def look(self, v):
        """Turns toward whoever is talking: the eyes of the story (render3d calls this after pose)."""
        if self._state is not None and abs(v) > 1e-3:
            self._state["look"] = v
            self._solve()

    @staticmethod
    def _wrist(Rf, axis, palm, sd):
        """17 Dec: how far the hand turns about the forearm so that its open side is seen (it was often edge-on: a fist without
        fingers). palm 0: toward the viewer, 1: the two palms toward each other."""
        u = axis / np.linalg.norm(axis)
        n = Rf @ np.array([0, 1.0, 0])
        g = np.array([palm * sd, 1 - .8 * palm, 0])
        g = g - u * (g @ u)
        n = n - u * (n @ u)
        ln, lg = np.linalg.norm(n), np.linalg.norm(g)
        if ln < 1e-3 or lg < 1e-3:
            return 0.0
        a = math.atan2(float(np.cross(n, g) @ u), float(n @ g))
        fade = (1 - ease((abs(a) - 2.5) / .6)) * ease((lg - .12) / .35)  # no jump where the turn has no clear direction
        return max(-1.9, min(1.9, a)) * fade

    def _solve(self):
        s = self._state
        p, late, go, J = s["p"], s["late"], s["go"], self.J
        lk = s["look"] / .32  # -1..1
        still = 1 - go
        turn = s["turn"] + math.radians(20) * lk * still
        self.root.location = (s["X"], s["Y"], 0.0)
        self.root.rotation_euler = (0, 0, turn)
        up = p["up"]
        down = p["down"] + .016 * go + s["bob"]
        B = {}
        hips = np.array([p["hipx"], 0.0, up - down])
        Rh = rot((0, 0, 1), math.radians(p["twist"]) + .16 * go * s["sw"])
        B["hips"] = (Rh, self.waist, self.waist + hips)
        Rc = rot((0, 0, 1), -.22 * go * s["sw"] - math.radians(p["twist"]) * .4) @ rot((1, 0, 0), math.radians(p["lean"] + 5 * go + 6 * s["run"] * go)) @ rot((0, 1, 0), math.radians(p["side"]))
        B["chest"] = (Rc, self.waist, self.waist + hips)

        def at(b, q):
            R, o, n = B[b]
            return R @ (q - o) + n
        # the head keeps looking where the child looks while the body turns under it
        yaw = late["yaw"] * still * (1 - min(1, abs(lk))) + 26 * lk * still - math.degrees(s["turn"]) * .45 * go
        nod = late["nod"] + (6 * s["mw"] if s["mood"] == "sad" else 0)
        cam = C.bpy.context.scene.camera
        if cam is not None:  # 17 Dec: they look at the camera in low and high shots too (from below only the chin was seen)
            h = cam.location.z - .80 * self.ch
            el = math.degrees(math.atan2(h, max(.5, math.hypot(cam.location.x - s["X"], cam.location.y - s["Y"]))))
            nod -= .62 * max(-30.0, min(18.0, el))
        Rhd = rot((0, 0, 1), math.radians(yaw)) @ rot((1, 0, 0), math.radians(nod)) @ rot((0, 1, 0), math.radians(late["tip"] + 1.5 * go * s["sw"]))
        nk = at("chest", self.neck)
        B["head"] = (Rhd, self.neck, nk)
        lagT = s["T"]
        sway = .05 * math.sin(lagT * 1.6 + self.seed) + .16 * go * math.sin(2 * TAU * s["ph"] - 1.2)
        Rhair = rot((0, 0, 1), math.radians(yaw) * .45) @ rot((0, 1, 0), sway * .35 + math.radians(late["tip"]) * .3) @ rot((1, 0, 0), math.radians(nod) * .1 - .10 * go)
        B["hair"] = (Rhair, self.neck, nk)
        B["skirt"] = (rot((0, 1, 0), .035 * math.sin(lagT * 1.7 + self.seed) + .07 * go * math.sin(2 * TAU * s["ph"] - .8)) @ Rh, self.waist, self.waist + hips)
        # arms
        for i, h, sd in ((0, "hL", -1), (1, "hR", 1)):
            sh = at("chest", J[f"sh{i}"])
            g = np.array([late[h][0] * sd, -late[h][1], late[h][2]])
            g = np.array([g[0], g[1], g[2]]) + np.array([hips[0], 0, hips[2]]) * .9
            if go > 0:  # arms swing against the legs, elbows bent
                w = np.array([.150 * sd, .10 * s["sw"] * (1 if i == 0 else -1) * (1 + .6 * s["run"]) - .05 - .05 * s["run"],
                              (.435 + .09 * s["run"]) + .03 * abs(s["sw"])]) + np.array([0, 0, hips[2]])
                g = g + (w - g) * go
            l1, l2 = np.linalg.norm(J[f"el{i}"] - J[f"sh{i}"]), np.linalg.norm(J[f"ha{i}"] - J[f"el{i}"])
            po = np.array([.75 * sd, .55, -.75])
            if late.get("fold", 0) > 0:  # 22 Dec: folded arms: the elbows go out to the sides, level with the hands
                po = po + (np.array([1.0 * sd, -.15, -.12]) - po) * late["fold"]
            e, f = chain(sh, g, l1, l2, po)
            B[f"up{i}"] = (swing(J[f"el{i}"] - J[f"sh{i}"], e - sh), J[f"sh{i}"], sh)
            Rf = swing(J[f"ha{i}"] - J[f"el{i}"], f - e)
            B[f"fo{i}"] = (Rf, J[f"el{i}"], e)
            # 17 Dec: the hand bends up at the wrist when the forearm points at the viewer (it was seen end-on, as a fist)
            u = (f - e) / np.linalg.norm(f - e)
            fw = ease((-u[1] - .30) / .45) * .85 * (1 - go) * (1 - late["fold"])  # (folded arms: the hand lies along the arm)
            d = u * (1 - fw) + np.array([0.0, -.10, 2 * ease((u[2] + .55) / .40) - 1]) * fw  # up, or hanging down when the arm is low
            d = d / np.linalg.norm(d)
            for b, k in (("wr", .5), ("hd", 1.0)):
                d_ = u * (1 - k) + d * k
                d_ = d_ / np.linalg.norm(d_)
                Rh_ = swing(u, d_) @ Rf
                B[f"{b}{i}"] = (rot(d_, self._wrist(Rh_, d_, p["palm"], sd) * k) @ Rh_, J[f"ha{i}"], f)
        # legs
        for i in (0, 1):
            sd = -1 if i == 0 else 1
            hp = at("hips", J[f"hip{i}"])
            fx, fy, fz, roll = s["feet"][i]
            a = J[f"ank{i}"] + np.array([fx * sd - .012 * sd * go, -fy, fz + up])
            l1, l2 = np.linalg.norm(J[f"knee{i}"] - J[f"hip{i}"]), np.linalg.norm(J[f"ank{i}"] - J[f"knee{i}"])
            k, f = chain(hp, a, l1, l2, np.array([.10 * sd, -1.0, 0.15]))
            B[f"th{i}"] = (swing(J[f"knee{i}"] - J[f"hip{i}"], k - hp), J[f"hip{i}"], hp)
            B[f"sh_{i}"] = (swing(J[f"ank{i}"] - J[f"knee{i}"], f - k), J[f"knee{i}"], k)
            B[f"foot{i}"] = (rot((1, 0, 0), -roll), J[f"ank{i}"], f)
        self.hands = [B[f"fo{i}"][0] @ (J[f"ha{i}"] - J[f"el{i}"]) + B[f"fo{i}"][2] for i in (0, 1)]
        for o, v, W, n in self.parts3:
            q = np.zeros_like(v)
            for b, w in W.items():
                R, p0, p1 = B[b]
                q += w[:, None] * ((v - p0) @ R.T + p1)
            o.data.vertices.foreach_set("co", (q * self.ch).astype(np.float32).ravel())
            o.data.update()
        # the face
        f = p["face"]
        mood = s["mood"]
        if mood == "sad" and s["mw"] > .5 and f == "smile":
            f = "sad"
        elif mood == "surprised" and s["mw"] > .5 and f == "smile":
            f = "oh"
        shut = f.endswith("_b") or mood == "sleep" or puppet.PuppetActor._blink(self, s["T"]) > .5
        if f == "laugh" and v_silent(s["vis"]) and hold(s["T"], self.seed + 31, 1.7, .05) > -.1:
            shut = True  # laughing eyes: squeezed shut now and then, as on the model sheet
        mth, brw = self.FACES[f.replace("_b", "")]
        if f.endswith("_b") or mood == "sleep":
            brw = ""  # 20 Dec: asleep: resting lids, not laughing eyes
        v = faces3d.viseme(s["vis"])
        if v is not None:  # this child is speaking: the lips say the words, the brows keep the feeling
            mth = v
            brw = brw or ("up" if v != "ee" and math.sin(s["T"] * 2.1 + self.seed) > .55 else "")
        # the eyes: to whoever is spoken to, otherwise now and then aside; they move before the head does
        e = lk * 1.6 + .9 * hold(s["T"] + .12, self.seed + 21, 2.3, .12) * (0.35 if v is not None else .8)
        g = int(max(-2, min(2, round(e))))
        m = self.face_mat(mth, brw, g, bool(shut))
        for o, _, _, n in self.parts3:
            if n == "head":
                o.data.materials[0] = m
        k = 1 / (1 + up * 2.2)
        self.shadow.scale = (k, k, k)
        self.shadow.location = (hips[0] * self.ch, 0, .012)
