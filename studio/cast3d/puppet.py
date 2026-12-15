"""The two children as jointed picture puppets (Dec 15, owner: "the animations are not realistic yet, the rest is fine").

The same pictures of the owner as card_actor.py, cut into parts by tools/make_rig.py: head and body, whole arms that turn
at the shoulder and the elbow, legs with hips, knees and ankles. What makes the movement look alive:
  * steps: the legs walk with the ground (the phase follows the distance covered, so a planted foot never slides), the
    knees lift, the body bobs and leans into the walk, the arms swing against the legs;
  * a face that turns and looks up and down (the features slide over the head, the hair's outline stays);
  * real gestures: waving with a raised arm, clapping hands that meet, hands to the cheeks, to the belly, to the chest,
    open hands that talk along with the story;
  * weight: crouch before a jump, tucked legs in the air, soft knees on landing, the hip that shifts from leg to leg;
  * overlap: the forearm follows the upper arm, the head follows the body, hair and skirt come last;
  * holds: a child moves, then rests a moment; nothing swings like a pendulum all the time.
Every value is a pure function of the story and the time, so all render machines agree. BUBU_PUPPET=0: the plain cards."""
import json
import math
import os

from . import card_actor as C

TAU = math.tau
FACE_AT = {"munna": (0.49, 0.235, 0.27, 0.135), "mama": (0.495, 0.222, 0.39, 0.135)}  # centre x, y and reach of the face
WAIST = {"munna": 0.56, "mama": 0.655}
REST = dict(uL=0.0, fL=0.0, uR=0.0, fR=0.0, yaw=0.0, pitch=0.0, head=0.0, lean=0.0, bend=0.0, hip=0.0, crouch=0.0, lift=0.0,
            tuck=0.0, stretch=0.0, legL=0.0, legR=0.0)
MOVE = 0.42  # seconds from one action into the next


def available(key):
    need = [f"card_{key}_{n}.png" for n in ("torso", "sleeve0", "sleeve1", "leg0", "leg1", "arm0", "arm1")] + ["card_rig.json", "card_arms.json"]
    return os.environ.get("BUBU_PUPPET", "1") != "0" and all(os.path.exists(os.path.join(C.ASSETS, f)) for f in need)


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


def pulse(t, a, b, c, d):
    """0 before a, 1 from b to c, 0 after d, eased."""
    return ease((t - a) / max(1e-6, b - a)) * (1.0 - ease((t - c) / max(1e-6, d - c)))


def _rnd(seed, k):
    x = math.sin(seed * 12.9898 + k * 78.233) * 43758.5453
    return x - math.floor(x)


def hold(T, seed, period, move=0.7, lo=-1.0, hi=1.0):
    """Moves to a new random value, rests there, moves on (instead of swinging for ever)."""
    u = T / period + _rnd(seed, 0.5)
    k = math.floor(u)
    a, b = _rnd(seed, k - 1), _rnd(seed, k)
    return lo + (hi - lo) * (a + (b - a) * ease((u - k) * period / move))


# open-handed gestures while the story tells about this child (degrees: upper arm out, forearm up / inward = minus)
TALK = {  # (the forearm never bends more than about 60 degrees upward: past that the cuff no longer covers the elbow)
    "munna": ((20, 42, 0, 8), (0, 6, 24, 46), (18, 34, 18, 34), (0, -120, 8, 16), (36, 50, 2, 4), (6, 12, 0, -120), (8, 24, 30, 48)),
    "mama": ((32, 48, 2, 6), (2, 8, 36, 50), (26, 42, 26, 42), (3, -114, 10, 22), (56, 54, 2, 4), (8, 18, 3, -114), (12, 30, 44, 54)),
}


def gesture(key, T, seed, period=1.75):
    u = T / period + _rnd(seed, 3.3)
    k = math.floor(u)
    G = TALK[key]
    n = len(G)

    def pick(j):
        i = int(_rnd(seed, j) * n) % n
        if i == int(_rnd(seed, j - 1) * n) % n:
            i = (i + 1) % n
        return G[i]
    a, b = pick(k - 1), pick(k)
    e = ease((u - k) * period / 0.75)
    beat = 4.0 * math.sin(T * 5.0) * pulse((u - k) * period, 0.5, 0.7, 1.2, 1.5)  # a small beat with the words
    return [x + (y - x) * e + (beat if i % 2 else 0.0) for i, (x, y) in enumerate(zip(a, b))]


def action_pose(key, act, tl, T, seed, tell):
    """The pose of one action, tl seconds after it began (degrees; lengths in picture heights)."""
    p = dict(REST)
    M = key == "munna"
    arm = (lambda m, b: m if M else b)
    # the quiet base: weight from leg to leg, a head that looks about, breathing comes later
    w = hold(T, seed, 3.4, 0.9)
    p["hip"] = 0.011 * w
    p["bend"] = -1.5 * w
    p["head"] = 1.2 * w + 2.6 * hold(T, seed + 7, 2.7, 0.6)
    p["yaw"] = 0.42 * hold(T, seed + 3, 2.9, 0.45)
    p["pitch"] = 0.25 * hold(T, seed + 5, 3.7, 0.5)
    br = 1.6 * math.sin(T * 1.9 + seed)
    p["uL"], p["uR"] = 2.0 + br * 0.5, 2.0 + br * 0.5
    p["fL"], p["fR"] = 5.0 + br + 4 * hold(T, seed + 11, 3.1), 5.0 + br + 4 * hold(T, seed + 13, 2.6)
    if tell > 0.0:
        g = gesture(key, T, seed)
        for k, v in zip(("uL", "fL", "uR", "fR"), g):
            p[k] += (v - p[k]) * tell
        p["pitch"] += 0.12 * tell * math.sin(T * 4.1)
        p["head"] += 1.6 * tell * math.sin(T * 2.7 + seed)
    if act == "wave":
        up = ease(tl / 0.35)
        s = math.sin((tl - 0.25) * TAU * 2.0) * ease((tl - 0.2) / 0.3)
        p["uR"] = arm(76, 112) * up - 4 * pulse(tl, 0, 0.1, 0.1, 0.2)
        p["fR"] = arm(46, 42) * up + 19 * s
        p["bend"], p["head"], p["yaw"] = 2.5 * up, -4.0 * up + 1.5 * s, 0.1
        p["hip"] = -0.012 * up
    elif act == "clap":
        c = 0.5 - 0.5 * math.cos(tl * TAU * 2.6)  # 0 = hands together
        on = ease(tl / 0.28)
        p["uL"] = p["uR"] = on * (arm(-9, 8) + 6 * c)
        p["fL"] = p["fR"] = on * (arm(-129, -106) + 32 * c)
        p["lift"] = 0.006 * (1 - c) * on
        p["crouch"] = 0.010 * c * on
        p["head"] = 3.0 * math.sin(tl * TAU * 0.65)
        p["pitch"] = 0.1
    elif act == "jump":
        # anticipation, take-off, hang, landing, settle
        down = pulse(tl, 0.0, 0.19, 0.2, 0.34)
        land = pulse(tl, 0.86, 1.01, 1.03, 1.42)
        a = min(1.0, max(0.0, (tl - 0.2) / 0.7))
        air = 4 * a * (1 - a)
        p["crouch"] = 0.062 * down + 0.07 * land
        p["lift"] = 0.2 * air
        p["tuck"] = 0.055 * pulse(tl, 0.24, 0.45, 0.6, 0.86)
        p["stretch"] = 0.03 * pulse(tl, 0.2, 0.3, 0.36, 0.5)
        up = pulse(tl, 0.14, 0.46, 0.6, 1.06)
        p["uL"] = p["uR"] = -6 * down + arm(80, 122) * up + 8 * land
        p["fL"] = p["fR"] = -22 * down + arm(34, 28) * up + 26 * land
        p["pitch"] = 0.45 * up - 0.4 * (down + land)
        p["legL"] = p["legR"] = 0.35 * p["tuck"] / 0.055
    elif act == "hop":
        a = (tl * 1.9) % 1.0
        air = 4 * a * (1 - a)
        p["lift"], p["crouch"] = 0.07 * air, 0.035 * (1 - ease(a / 0.22)) + 0.035 * ease((a - 0.8) / 0.2)
        p["uL"] = p["uR"] = 14 + 26 * air
        p["fL"] = p["fR"] = 30 + 30 * air
    elif act == "dance":
        b = tl * TAU * 0.95
        s, c = math.sin(b), math.cos(b)
        on = ease(tl / 0.3)
        p["hip"] = 0.03 * s * on
        p["bend"] = -5.0 * s * on
        p["head"] = 6.0 * math.sin(b - 0.5) * on
        p["crouch"] = (0.018 + 0.016 * math.cos(2 * b)) * on
        p["uL"] = on * (arm(30, 46) + arm(22, 30) * s)
        p["uR"] = on * (arm(30, 46) - arm(22, 30) * s)
        p["fL"] = on * (arm(40, 56) + 26 * math.sin(b - 0.6))
        p["fR"] = on * (arm(40, 56) - 26 * math.sin(b - 0.6))
        p["legL"], p["legR"] = on * max(0.0, s) ** 1.5 * 0.6, on * max(0.0, -s) ** 1.5 * 0.6
        p["yaw"] = 0.45 * s * on
        p["pitch"] = 0.1 * c
    elif act == "spin":  # a twirl on the spot: the face goes round, arms out, two little steps
        b = tl * TAU * 0.9
        on = ease(tl / 0.25)
        p["yaw"] = 0.95 * math.sin(b) * on
        p["bend"] = 4 * math.sin(b - 0.4) * on
        p["hip"] = 0.02 * math.sin(b) * on
        p["uL"] = p["uR"] = arm(38, 66) * on
        p["fL"] = p["fR"] = (arm(30, 30) + 8 * math.sin(b * 2)) * on
        p["legL"], p["legR"] = max(0.0, math.sin(b)) * 0.7 * on, max(0.0, -math.sin(b)) * 0.7 * on
        p["crouch"] = 0.012 * on
    elif act == "surprised":
        pop = pulse(tl, 0.03, 0.14, 0.2, 0.45)
        h = ease(tl / 0.22) * (1 - 0.55 * ease((tl - 1.2) / 0.6))
        p["lift"], p["stretch"] = 0.035 * pop, 0.028 * pop
        p["crouch"] = 0.03 * pulse(tl, 0.0, 0.05, 0.05, 0.12) + 0.02 * pulse(tl, 0.3, 0.45, 0.45, 0.8)
        p["uL"] = p["uR"] = arm(46, 72) * h
        p["fL"] = p["fR"] = arm(66, 62) * h + 1.5 * math.sin(tl * 22) * h * (1 - ease(tl / 1.2))
        p["bend"] = 0.0
        p["head"] = -3.0 * h
        p["pitch"] = 0.3 * h
    elif act == "sad":
        h = ease(tl / 0.6)
        p["crouch"] = 0.016 * h
        p["pitch"] = -0.85 * h
        p["head"] = (7.0 + 1.6 * math.sin(tl * 1.7)) * h
        p["yaw"] = -0.25 * h
        p["bend"] = 2.0 * h
        p["uL"] = p["uR"] = -3.0 * h
        p["fL"] = arm(-112, -96) * h
        p["fR"] = arm(-116, -100) * h
    elif act == "laugh":
        h = ease(tl / 0.3)
        sh = math.sin(tl * TAU * 4.2) * (0.55 + 0.45 * math.sin(tl * TAU * 0.7))
        p["crouch"] = (0.014 + 0.006 * sh) * h
        p["bend"] = (3.5 * math.sin(tl * TAU * 0.45)) * h
        p["head"] = (5.0 * math.sin(tl * TAU * 0.45 + 0.5) + 1.0 * sh) * h
        p["pitch"] = (0.35 + 0.2 * sh) * h
        p["uL"], p["fL"] = 5 * h, arm(-122, -110) * h + 2 * sh * h  # a hand on the belly
        p["uR"], p["fR"] = arm(14, 20) * h, (arm(38, 46) + 4 * sh) * h
    elif act == "nod":
        n = math.sin(tl * TAU * 1.35) * (1 - 0.6 * ease((tl - 1.6) / 0.6))
        p["pitch"] = -0.25 - 0.45 * n
        p["crouch"] = 0.004 * n
    elif act == "shake":
        n = math.sin(tl * TAU * 1.5) * (1 - 0.6 * ease((tl - 1.8) / 0.6))
        p["yaw"] = 0.75 * n
        p["head"] = 2.0 * math.sin(tl * TAU * 1.5 - 0.5)
        if tell <= 0.2:
            p["uL"] = p["uR"] = 4
            p["fL"] = p["fR"] = 18 * ease(tl / 0.3)
    elif act == "shiver":
        p["crouch"] = 0.03 * ease(tl / 0.3)
        p["hip"] = 0.004 * math.sin(tl * 38)
        p["head"] = 1.2 * math.sin(tl * 33)
        p["uL"] = p["uR"] = 2
        p["fL"], p["fR"] = arm(-126, -110), arm(-120, -106)
        p["pitch"] = -0.3
    elif act == "eat":
        c = 0.5 - 0.5 * math.cos(tl * TAU * 0.8)
        p["uR"], p["fR"] = arm(30, 34), arm(-176, -160) * (0.75 + 0.25 * c)
        p["pitch"] = -0.2 * c
        p["head"] = -3 * c
    elif act == "sleep":
        p["head"], p["pitch"], p["crouch"] = 8.0, -0.7, 0.012 + 0.004 * math.sin(tl * 1.5)
        p["uL"] = p["uR"] = 0
        p["fL"] = p["fR"] = 0
        p["yaw"] = 0.0
    elif act == "float":
        p["lift"] = 0.12 + 0.02 * math.sin(tl * 2.2)
        p["uL"] = p["uR"] = arm(34, 56) + 5 * math.sin(tl * 2.2)
        p["fL"] = p["fR"] = 24 + 8 * math.sin(tl * 2.2 - 0.6)
        p["tuck"] = 0.02
    return p


def mixed(key, acts, t, T, seed, tell):
    """The pose at time t: every action eases out of the one before it, however quickly they follow each other."""
    acts = sorted(((float(a[0]), a[1]) for a in acts or []), key=lambda a: a[0])
    cur = None
    past = [a for a in acts if a[0] <= t]
    seq = ([(-99.0, "idle")] if not past or past[0][0] > 0 else []) + past
    seq = seq[-5:]
    for k, (t0, nm) in enumerate(seq):
        p = action_pose(key, nm, max(0.0, t - max(0.0, t0)), T, seed, tell)
        if cur is None:
            cur = p
            continue
        w = ease((t - t0) / MOVE)
        cur = {n: cur[n] + (p[n] - cur[n]) * w for n in p}
    return cur or action_pose(key, "idle", t, T, seed, tell)


class PuppetActor(C.CardActor):
    def __init__(self, key, tmp="/tmp"):
        self.key = key
        f = C.FACE[key]
        sprites, (W, H) = C._sprites(key, tmp)
        self.H = C.WORLD_H
        ch = C.WORLD_H * f["height"]
        cw = ch * W / H
        self.cw, self.ch = cw, ch
        self.seed = 3.7 if key == "munna" else 8.2
        rig = json.load(open(os.path.join(C.ASSETS, "card_rig.json")))[key]
        arms = json.load(open(os.path.join(C.ASSETS, "card_arms.json")))[key]
        bpy = C.bpy
        self.root = C._empty(f"card_{key}_root")
        self.rig = self.root
        self.pivot = C._empty(f"card_{key}_pivot", self.root)
        cam = bpy.context.scene.camera
        if cam is not None:
            c = self.pivot.constraints.new("LOCKED_TRACK")
            c.target = cam
            c.track_axis = "TRACK_NEGATIVE_Y"
            c.lock_axis = "LOCK_Z"
        self.body = C._empty(f"card_{key}_body", self.pivot)
        self.waist = ((0.0), (1 - WAIST[key]) * ch)
        self.upper = C._empty(f"card_{key}_upper", self.body)  # all above the waist, turning about it
        self.upper.location = (0, 0, self.waist[1])
        path = (lambda n: os.path.join(C.ASSETS, f"card_{key}_{n}.png"))
        wz = self.waist[1]
        # body and head: a fine net
        self.card = C._net(f"card_{key}", cw, ch, *C.NET)
        self.card.parent = self.upper
        self.card.location = (0, 0, -wz)
        self.card.data.materials.append(C._image_mat(f"card_{key}_m", path("torso")))
        self._rest = [tuple(v.co) for v in self.card.data.vertices]
        self._hw = [C._head_weight(key, x / cw + 0.5, 1 - z / ch) for x, _, z in self._rest]
        self._skirt = [C._ss(0.55, 0.8, 1 - z / ch) if key == "munna" else 0.0 for x, _, z in self._rest]
        fx, fy, rx, ry = FACE_AT[key]
        self._fc = ((fx - 0.5) * cw, (1 - fy) * ch, rx * cw, ry * ch)
        self._fw = [self._face_weight(x, z) for x, _, z in self._rest]
        self.parts = {}
        for nm, (p, px, py, fw, fh) in sprites.items():
            o = C._quad(f"card_{key}_{nm}", fw * cw, fh * ch, bottom=-fh * ch / 2)
            o.parent = self.upper
            o.location = ((px - 0.5) * cw, -0.004 - (0.002 if nm == "wide" else 0.0), (1 - py) * ch - wz)
            o.data.materials.append(C._image_mat(f"card_{key}_{nm}_m", p))
            o.visible_shadow = False
            self.parts[nm] = o
        self._place = {nm: tuple(o.location) for nm, o in self.parts.items()}
        self._lidh = {nm: sprites[nm][4] * ch for nm in ("lid0", "lid1")}
        # arms: the sleeve turns at the shoulder, the forearm hangs on it at the elbow
        self.sleeves, self.arms = [], []
        for i in (0, 1):
            s, a = rig["sleeves"][i], arms[i]
            (x0, y0, x1, y1), (sx, sy) = s["box"], s["pivot"]
            o = C._quad(f"card_{key}_sleeve{i}", (x1 - x0) * cw, (y1 - y0) * ch, cx=((x0 + x1) / 2 - sx) * cw, bottom=(sy - y1) * ch)
            o.parent = self.upper
            o.location = ((sx - 0.5) * cw, -0.016 - 0.008 * i, (1 - sy) * ch - wz)
            o.data.materials.append(C._image_mat(f"card_{key}_sleeve{i}_m", path(f"sleeve{i}")))
            self.sleeves.append(o)
            (x0, y0, x1, y1), (ex, ey) = a["box"], a["elbow"]
            q = C._quad(f"card_{key}_arm{i}", (x1 - x0) * cw, (y1 - y0) * ch, cx=((x0 + x1) / 2 - ex) * cw, bottom=(ey - y1) * ch)
            q.parent = o
            q.location = ((ex - sx) * cw, 0.005, (sy - ey) * ch)
            q.data.materials.append(C._image_mat(f"card_{key}_arm{i}_m", path(f"arm{i}")))
            self.arms.append(q)
        # legs: nets bent by a hip - knee - ankle chain
        self.legs = []
        for i in (0, 1):
            g = rig["legs"][i]
            x0, y0, x1, y1 = g["box"]
            o = C._net(f"card_{key}_leg{i}", (x1 - x0) * cw, (y1 - y0) * ch, 8, 30)
            o.parent = self.body
            o.location = (0, 0.010 + 0.004 * i, 0)  # never in one plane: crossing legs or hands would flicker through each other
            o.data.materials.append(C._image_mat(f"card_{key}_leg{i}_m", path(f"leg{i}")))
            ox, oz = ((x0 + x1) / 2 - 0.5) * cw, (1 - y1) * ch
            rest = [(v.co.x + ox, v.co.z + oz) for v in o.data.vertices]
            J = [((g[n][0] - 0.5) * cw, (1 - g[n][1]) * ch) for n in ("hip", "knee", "ankle")]
            self.legs.append((o, rest, J))
        self.shadow = C._quad(f"card_{key}_shadow", cw * 1.15, cw * 0.62, cx=0.0, bottom=-cw * 0.33)
        self.shadow.rotation_euler = (math.radians(90), 0, 0)
        self.shadow.location = (0, 0, 0.01)
        self.shadow.parent = self.root
        self.shadow.data.materials.append(self._shadow_mat())
        self.shadow.visible_shadow = False
        self._wide_z, self._wide_h = self.parts["wide"].location.z, sprites["wide"][4] * ch
        self.mouth_parts = [self.parts["closed"], self.parts["wide"], self.parts["lid0"], self.parts["lid1"]]
        self.mouth_hidden = [True] * 4
        for o in self.mouth_parts:
            o.hide_render = True
        self.objs = [self.card, self.shadow] + self.sleeves + self.arms + [g[0] for g in self.legs] + self.mouth_parts
        for o in self.sleeves + self.arms + [g[0] for g in self.legs]:  # the body's shadow is enough (render time)
            o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
        self._talk = False
        self._head = (0.0,) * 7

    def _face_weight(self, x, z):
        cx, cz, rx, rz = self._fc
        r = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
        return (1 - r) ** 2 if r < 1 else 0.0

    # ------------------------------------------------------------------ the head, the face and the skirt
    def _bend7(self, ang, dx, dz, skirt, yaw, pitch, lag):
        """ang: the head's tilt about the neck; yaw / pitch -1..1: where the face looks; lag: the hair's own swing."""
        self._head = (ang, dx, dz, skirt, yaw, pitch, lag)
        px, pz = (C.NECK[self.key][0] - 0.5) * self.cw, (1 - C.NECK[self.key][1]) * self.ch
        sx, sz = yaw * 0.052 * self.ch, pitch * 0.02 * self.ch
        co = []
        for (x, y, z), w, sk, fw in zip(self._rest, self._hw, self._skirt, self._fw):
            x += sx * fw + sx * 0.22 * w  # the features slide, the whole head goes a little along
            z += sz * fw
            if w > 0.0:
                a = ang * w + lag * (w * (1 - w)) * 2.0
                c, s_ = math.cos(a), math.sin(a)
                rx, rz = x - px, z - pz
                x, z = px + rx * c + rz * s_ + dx * w, pz - rx * s_ + rz * c + dz * w
            co += (x + skirt * sk, y, z)
        self.card.data.vertices.foreach_set("co", co)
        self.card.data.update()
        c, s_ = math.cos(ang), math.sin(ang)
        wz = self.waist[1]
        for nm, o in self.parts.items():
            x, y, z = self._place[nm]
            z += wz
            fw = self._face_weight(x, z)
            rx, rz = x + sx * fw + sx * 0.22 - px, z + sz * fw + (self._wide_drop if nm == "wide" else 0.0) - pz
            o.location = (px + rx * c + rz * s_ + dx, y, pz - rx * s_ + rz * c + dz - wz)
            o.rotation_euler = (0, ang, 0)

    def look(self, v):
        """The face turns toward whoever is talking (render3d calls this after pose); the body follows a little."""
        a, dx, dz, sk, yaw, pitch, lag = self._head
        self.upper.rotation_euler.y += v * 0.07
        self._bend7(a + v * 0.05, dx, dz, sk, max(-1.0, min(1.0, yaw * (1 - min(1.0, abs(v) * 2.2)) + v * 2.6)), pitch, lag)

    # ------------------------------------------------------------------ the legs
    def _leg(self, i, hx, hz, fx, fz, toe, knee_out):
        """hip moved by (hx, hz), foot by (fx, fz) from the picture's pose; the knee bends outward as far as it must."""
        o, rest, ((Hx, Hz), (Kx, Kz), (Ax, Az)) = self.legs[i]
        side = -1 if i == 0 else 1
        a, b = math.hypot(Hx - Kx, Hz - Kz), math.hypot(Kx - Ax, Kz - Az)
        h, f = (Hx + hx, Hz + hz), (Ax + fx, Az + fz)
        dx, dz = f[0] - h[0], f[1] - h[1]
        d = max(1e-4, math.hypot(dx, dz))
        st = 1.0
        if d >= (a + b) * 0.999:
            st = d / (a + b)
            kx, kz = h[0] + dx * a / (a + b), h[1] + dz * a / (a + b)
        else:
            q = (a * a - b * b + d * d) / (2 * d)
            e = math.sqrt(max(0.0, a * a - q * q))
            e = min(e, 0.055 * self.ch) * knee_out  # seen from the front a knee comes toward us: only part of the bend shows
            nx, nz = -dz / d, dx / d
            if nx * side < 0:
                nx, nz = -nx, -nz
            kx, kz = h[0] + dx * q / d + nx * e, h[1] + dz * q / d + nz * e

        def frame(p0, p1, q0, q1):
            """rotation and length change that carry bone p0-p1 onto q0-q1"""
            u, v = (p1[0] - p0[0], p1[1] - p0[1]), (q1[0] - q0[0], q1[1] - q0[1])
            lu, lv = math.hypot(*u), max(1e-6, math.hypot(*v))
            return math.atan2(v[0], -v[1]) - math.atan2(u[0], -u[1]), lv / lu
        ra, sa = frame((Hx, Hz), (Kx, Kz), h, (kx, kz))
        rb, sb = frame((Kx, Kz), (Ax, Az), (kx, kz), f)

        def put(x, z, p, q, r, s):
            rx, rz = x - p[0], (z - p[1]) * s
            c, n = math.cos(r), math.sin(r)
            return q[0] + rx * c - rz * n, q[1] + rx * n + rz * c
        co = []
        band_k, band_a = 0.028 * self.ch, 0.012 * self.ch
        for x, z in rest:
            if z > Hz:  # under the clothes: goes with the hip
                P = (x + hx, z + hz)
                w = C._ss(Hz + 0.045 * self.ch, Hz, z)
                T_ = put(x, z, (Hx, Hz), h, ra, sa)
                P = (P[0] + (T_[0] - P[0]) * w, P[1] + (T_[1] - P[1]) * w)
            else:
                T_ = put(x, z, (Hx, Hz), h, ra, sa)
                S_ = put(x, z, (Kx, Kz), (kx, kz), rb, sb)
                w = C._ss(Kz + band_k, Kz - band_k, z)
                P = (T_[0] + (S_[0] - T_[0]) * w, T_[1] + (S_[1] - T_[1]) * w)
                w = C._ss(Az + band_a, Az - band_a, z)
                if w > 0:
                    F_ = put(x, z, (Ax, Az), f, toe, 1.0)
                    P = (P[0] + (F_[0] - P[0]) * w, P[1] + (F_[1] - P[1]) * w)
            co += (P[0], 0.0, P[1])
        o.data.vertices.foreach_set("co", co)
        o.data.update()
        return st

    # ------------------------------------------------------------------ one frame
    def pose(self, X, Y, st, T, facing, walking, mouth):
        key, ch, cw, seed = self.key, self.ch, self.cw, self.seed
        acts, t = st.get("_acts"), st.get("_t", T)
        tell = st.get("_tell", 0.0)
        p = mixed(key, acts, t, T, seed, tell)
        late = mixed(key, acts, t - 0.055, T - 0.055, seed, tell)  # forearms and head come a moment after the body
        mood, mw = st.get("mood", "happy"), st.get("mood_w", 1.0)
        for md, k in ((mood, mw), (st.get("mood_prev"), 1.0 - mw)):
            if md == "sad":
                late["pitch"] -= 0.35 * k; late["head"] += 2.0 * k; p["crouch"] += 0.006 * k
            elif md == "surprised":
                late["pitch"] += 0.12 * k
        # walking: from the ground covered, not from a clock
        v = st.get("_vx", 0.0)  # world units per second, signed
        go = st.get("_go", max(-1.0, min(1.0, v / 0.5)))
        S0 = 0.15 * ch  # half a step
        dr = 1 if go >= 0 else -1
        go = ease(abs(go))
        ph = (X * dr / (4 * S0)) % 1.0
        feet = []
        for i in (0, 1):
            u = (ph + 0.5 * i) % 1.0
            if u < 0.5:  # on the ground: goes back exactly as fast as the body goes on
                fx, fz, toe = S0 * (1 - 4 * u), 0.0, 0.0
            else:
                q = (u - 0.5) * 2
                fx, fz = S0 * (-1 + 2 * ease(q)), 0.052 * ch * math.sin(math.pi * q) ** 1.2
                toe = 0.35 * math.sin(math.pi * q) * (1 if q < 0.5 else 0.4)
            feet.append([fx * dr * go, fz * go, -toe * dr * go])
        bob = 0.011 * ch * go * math.cos(ph * 2 * TAU) * -1
        p["crouch"] += 0.014 * go
        swing = math.sin(ph * TAU)
        p["uL"] += go * 13 * swing; p["uR"] -= go * 13 * swing
        late["fL"] += go * (14 + 15 * math.sin(ph * TAU - 0.5)); late["fR"] += go * (14 - 15 * math.sin(ph * TAU - 0.5))
        p["bend"] += go * dr * 2.6
        late["yaw"] = late["yaw"] * (1 - go) + dr * 0.8 * go
        late["head"] += go * 1.6 * math.sin(ph * 2 * TAU - 0.7)
        # breathing
        br = math.sin(T * 2.0 + seed)
        # heights
        lift = p["lift"] * ch
        down = p["crouch"] * ch - bob * 0.5 - 0.0012 * ch * br
        hx = p["hip"] * ch
        flip = 1.0
        self.root.location = (X, Y, lift)
        self.root.rotation_euler = (0, 0, 0)
        self.body.rotation_euler = (0, math.radians(p["lean"]), 0)
        sy = 1.0 + p["stretch"]
        self.body.scale = (flip * (2 - sy), 1.0, sy)
        self.upper.location = (hx, 0, self.waist[1] - down)
        self.upper.rotation_euler = (0, math.radians(p["bend"]), 0)
        self.upper.scale = (1.0 - 0.0025 * br, 1.0, 1.0 + 0.004 * br)
        for i in (0, 1):
            n = "L" if i == 0 else "R"
            sgn = 1 if i == 0 else -1
            self.sleeves[i].rotation_euler = (0, math.radians(p["u" + n]) * sgn, 0)
            self.arms[i].rotation_euler = (0, math.radians(late["f" + n]) * sgn, 0)
            step = p["leg" + n]
            side = -1 if i == 0 else 1
            fx = feet[i][0] + side * p["tuck"] * 0.35 * ch
            fz = feet[i][1] + p["tuck"] * ch + 0.045 * ch * step
            self._leg(i, hx, -down, fx, fz, feet[i][2] + side * -0.25 * p["tuck"] / 0.055, 1.0)
        # head, face, hair, skirt
        talk = min(1.0, mouth * 2.5)
        ang = math.radians(late["head"]) - 0.35 * math.radians(p["bend"])
        lag = math.radians(mixed(key, acts, t - 0.16, T - 0.16, seed, tell)["head"] - late["head"]) * 1.6 + go * 0.05 * math.sin(ph * 2 * TAU - 1.6)
        skirt = -0.25 * hx + cw * (0.022 * go * math.sin(ph * 2 * TAU - 0.9) - 0.0035 * late["bend"] + 0.006 * math.sin(T * 1.7 + seed))
        o = min(1.0, mouth * 1.5)
        self._talk = talk > 0.05
        show_closed = mood == "sleep" or (self._talk and o < 0.35)
        show_wide = self._talk and o > 0.6
        self._wide_drop = 0.0
        if show_wide:
            k = 1.0 + 0.4 * (o - 0.6) / 0.4
            self.parts["wide"].scale = (1.0 + 0.06 * (k - 1), 1.0, k)
            self._wide_drop = -self._wide_h * (k - 1) * 0.35
        # a sad child does not smile: the closed smile turned upside down
        sad = mood == "sad" and mw > 0.5 or (mood != "sad" and st.get("mood_prev") == "sad" and mw < 0.5)
        self.parts["closed"].scale = (0.92, 1.0, -0.95) if sad else (1.0, 1.0, 1.0)
        if sad:
            show_closed, show_wide = True, False
        self._bend7(ang, 0.0, 0.0, skirt, max(-1.0, min(1.0, late["yaw"])), max(-1.0, min(1.0, late["pitch"])), lag)
        self.shadow.scale = (1.0 / (1 + lift * 0.9),) * 3
        self.shadow.location = (hx * 0.6, 0, 0.01)
        # blinking: the lid comes down, rests a frame, goes up; now and then twice
        shut = 1.0 if mood == "sleep" else self._blink(T)
        for nm in ("lid0", "lid1"):
            self.parts[nm].scale = (1.0, 1.0, 1.0)
        for part, hidden in ((self.parts["closed"], not show_closed), (self.parts["wide"], not show_wide),
                             (self.parts["lid0"], shut < 0.5), (self.parts["lid1"], shut < 0.5)):
            part.hide_render = hidden
        self.mouth_hidden = [o_.hide_render for o_ in self.mouth_parts]

    def _blink(self, T):
        k = math.floor(T / 2.9)
        at = k * 2.9 + 0.3 + 2.1 * _rnd(self.seed, k)
        d = T - at
        if 0 <= d < 0.13:
            return 1.0
        return 1.0 if _rnd(self.seed, k + 0.4) > 0.75 and 0.27 <= d < 0.38 else 0.0
