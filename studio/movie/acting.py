"""The acting library (Phase 22): what Mishi and Bobo DO, frame by frame.

A character's performance is a list of timed actions plus a face track:
  actions  [{"a": "walk", "t0": 1.0, "t1": 3.2, "to": [x, y]}, {"a": "wave", "t0": 4, "t1": 5.5, "side": "R"}, ...]
  face     [{"t": 0.0, "emo": "surprised"}, {"t": 2.1, "emo": "suspicious"}, ...]   (blended over ~0.25 s)
  look     [{"t": 0.0, "at": "bobo"}, {"t": 3.0, "at": [x, y, z]}, ...]             (eyes first, then the head)
  mouth    per-frame lip-sync values from studio/movie/lipsync.py (only while this character speaks)
Everything is a pure function of time, so every render machine computes exactly the same pose for a frame and no
keyframes have to be stored. Layers are added: idle (breathing, weight shift, sway) + locomotion (walk / run / jump /
sit) + gestures (wave, point, clap, shrug, think, hands on hips, cross arms, give / take, eat, wipe mouth...) +
reactions (laugh, surprised, scared, angry stomp, sad droop, nod, shake head) + face (brows, lids, gaze, mouth) +
blinks + secondary motion (hair swings after the head).

Bone axes (studio/movie/toon.py): spine / chest / neck / head: +X bends forward, +Y turns to the character's own
left, +Z tilts. Arms: -X swings forward, out = -Z (left) / +Z (right). Elbows: -X bends. Thighs: -X lifts forward.
Shins: +X bends the knee. The character's front is -Y; facing +X = rotation +90 degrees.
"""
import math

from mathutils import Vector

D = math.radians
EMO_BLEND = 0.25


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def env(t, t0, t1, a=0.22, b=0.22):
    """0 -> 1 -> 0 over an action, with eased edges (seconds)."""
    if t <= t0 or t >= t1:
        return 0.0
    return min(smooth((t - t0) / max(a, 1e-3)), smooth((t1 - t) / max(b, 1e-3)))


def lerp(a, b, k):
    return a + (b - a) * k


def noise(t, seed, f=0.7):
    """Cheap smooth noise (sum of sines) for natural idle motion."""
    return (math.sin(t * f * 2.1 + seed * 1.7) * 0.5 + math.sin(t * f * 3.7 + seed * 4.1) * 0.3 + math.sin(t * f * 0.9 + seed * 2.3) * 0.2)


# ------------------------------------------------------------------ faces
#             brow raise, brow inner-up (worry +, anger -), lid angle (deg; -28 open, 90 shut), smile, frown, open, wide, round
FACES = {
    "neutral":    dict(raise_=0.0, inner=0.0, lid=-28, smile=0.25, frown=0.0, open=0.0, wide=0.0, round=0.0),
    "happy":      dict(raise_=0.35, inner=0.0, lid=-22, smile=0.9, frown=0.0, open=0.12, wide=0.15, round=0.0),
    "laugh":      dict(raise_=0.55, inner=0.1, lid=38, smile=1.2, frown=0.0, open=0.75, wide=0.35, round=0.0),
    "excited":    dict(raise_=0.7, inner=0.0, lid=-42, smile=1.0, frown=0.0, open=0.35, wide=0.3, round=0.0),
    "surprised":  dict(raise_=1.0, inner=0.2, lid=-50, smile=0.0, frown=0.0, open=0.45, wide=0.0, round=0.8),
    "shock":      dict(raise_=1.15, inner=0.35, lid=-55, smile=0.0, frown=0.3, open=0.9, wide=0.0, round=0.5),
    "scared":     dict(raise_=0.8, inner=0.9, lid=-48, smile=0.0, frown=0.55, open=0.3, wide=0.4, round=0.1),
    "angry":      dict(raise_=-0.55, inner=-1.0, lid=-8, smile=0.0, frown=0.85, open=0.1, wide=0.45, round=0.0),
    "sad":        dict(raise_=-0.1, inner=1.0, lid=22, smile=0.0, frown=0.95, open=0.0, wide=0.0, round=0.0),
    "confused":   dict(raise_=0.35, inner=0.4, lid=-20, smile=0.0, frown=0.35, open=0.05, wide=0.0, round=0.15, asym=0.8),
    "suspicious": dict(raise_=-0.3, inner=-0.4, lid=30, smile=0.15, frown=0.2, open=0.0, wide=0.2, round=0.0, asym=0.6),
    "sheepish":   dict(raise_=0.3, inner=0.7, lid=-10, smile=0.65, frown=0.0, open=0.05, wide=0.35, round=0.0),
    "smug":       dict(raise_=0.15, inner=-0.2, lid=25, smile=0.8, frown=0.0, open=0.0, wide=0.2, round=0.0, asym=0.5),
    "full_mouth": dict(raise_=0.4, inner=0.3, lid=-35, smile=0.3, frown=0.0, open=0.0, wide=0.0, round=0.0, puff=1.0),
}


def face_at(track, t):
    """The blended face values at time t from the [{t, emo}] track."""
    if not track:
        return dict(FACES["neutral"])
    cur = dict(FACES["neutral"])
    for i, k in enumerate(track):
        if k["t"] > t:
            break
        tgt = FACES.get(k["emo"], FACES["neutral"])
        w = smooth((t - k["t"]) / EMO_BLEND)
        cur = {key: lerp(cur.get(key, 0.0), tgt.get(key, 0.0), w) for key in set(cur) | set(tgt)}
    return cur


# ------------------------------------------------------------------ the pose of one frame
class Pose:
    """Accumulates rotations per bone (degrees, XYZ) plus root transform, then writes them to the rig."""

    def __init__(self):
        self.r = {}
        self.hips_up = 0.0
        self.hips_fwd = 0.0

    def add(self, bone, x=0.0, y=0.0, z=0.0, w=1.0):
        a = self.r.setdefault(bone, [0.0, 0.0, 0.0])
        a[0] += x * w
        a[1] += y * w
        a[2] += z * w

    def arm(self, side, fwd=0.0, out=0.0, twist=0.0, elbow=0.0, wrist=0.0, w=1.0):
        s = -1 if side == "L" else 1  # measured: -Z lifts the left arm away from the body, +Z the right
        self.add(f"upper_arm.{side}", -fwd, twist * s, out * s, w)
        self.add(f"forearm.{side}", -elbow, 0, 0, w)
        self.add(f"hand.{side}", -wrist, 0, 0, w)

    def leg(self, side, fwd=0.0, out=0.0, knee=0.0, foot=0.0, w=1.0):
        s = -1 if side == "L" else 1
        self.add(f"thigh.{side}", -fwd, 0, out * s, w)
        self.add(f"shin.{side}", knee, 0, 0, w)
        self.add(f"foot.{side}", foot, 0, 0, w)

    def apply(self, rig):
        for pb in rig.pose.bones:
            v = self.r.get(pb.name, (0, 0, 0))
            pb.rotation_euler = (D(v[0]), D(v[1]), D(v[2]))
        rig.pose.bones["hips"].location = (0.0, self.hips_up, -self.hips_fwd)


REST_ARMS = 6.0  # arms a little away from the body at rest (degrees out)


def idle(p, t, seed, energy=1.0):
    """Never a statue: breathing, a slow weight shift, small head and arm drift."""
    br = math.sin(t * 2 * math.pi / 3.6 + seed)
    p.add("chest", 1.2 * br)
    p.add("spine", 0.0, 2.5 * noise(t, seed, 0.35), 1.6 * noise(t, seed + 3, 0.3))
    p.add("head", 2.0 * noise(t, seed + 1, 0.5) * energy, 4.0 * noise(t, seed + 5, 0.4) * energy, 2.5 * noise(t, seed + 7, 0.45) * energy)
    shift = noise(t, seed + 9, 0.25)
    p.add("hips", 0, 0, 2.0 * shift)
    p.hips_up += -0.006 * abs(shift)
    for side in ("L", "R"):
        p.arm(side, fwd=3 + 2 * noise(t, seed + (2 if side == "L" else 4), 0.4), out=REST_ARMS, elbow=10 + 3 * br)
        p.leg(side, knee=1.5)


# ------------------------------------------------------------------ actions (each: weight w in 0..1, local time u)
def a_walk(p, u, dur, w, a, run=False):
    """A real walk cycle: legs swing with knee bend on the passing pose, arms swing opposite, hips bob and roll."""
    speed = 2.6 if run else 1.75  # steps per second
    ph = u * speed * math.pi
    amp = 34 if run else 24
    for side, sgn in (("L", 1), ("R", -1)):
        s = math.sin(ph) * sgn
        knee = max(0.0, math.cos(ph) * sgn) * (60 if run else 38) + (12 if run else 4)
        p.leg(side, fwd=amp * s, knee=knee, foot=-8 * s, w=w)
        p.arm(side, fwd=-amp * 0.9 * s, elbow=(55 if run else 18), w=w)
    p.hips_up += w * (0.03 if run else 0.018) * abs(math.cos(ph)) - w * (0.05 if run else 0.012)
    p.add("hips", 0, 6 * math.sin(ph) * w, 0)
    p.add("chest", (14 if run else 4) * w, -7 * math.sin(ph) * w, 0)


def a_jump(p, u, dur, w, a):
    """Crouch, launch, airborne tuck, land with a squash."""
    k = u / max(dur, 1e-3)
    if k < 0.25:  # anticipation
        c = smooth(k / 0.25)
        p.hips_up -= 0.16 * c * w
        p.leg("L", fwd=25 * c, knee=55 * c, w=w)
        p.leg("R", fwd=25 * c, knee=55 * c, w=w)
        p.arm("L", fwd=-30 * c, w=w)
        p.arm("R", fwd=-30 * c, w=w)
        p.add("chest", 18 * c * w)
    elif k < 0.75:  # in the air
        c = (k - 0.25) / 0.5
        h = math.sin(c * math.pi)
        p.hips_up += 0.55 * h * w * a.get("height", 1.0)
        for s in ("L", "R"):
            p.leg(s, fwd=20 * h, knee=40 * h, w=w)
            p.arm(s, fwd=40 + 90 * h, out=30, elbow=20, w=w)
        p.add("head", -10 * h * w)
    else:  # landing squash
        c = 1 - smooth((k - 0.75) / 0.25)
        p.hips_up -= 0.12 * c * w
        for s in ("L", "R"):
            p.leg(s, fwd=20 * c, knee=45 * c, w=w)
            p.arm(s, out=35 * c, elbow=30 * c, w=w)


def a_sit(p, u, dur, w, a):
    c = smooth(min(u / 0.6, 1.0)) * w
    p.hips_up -= 0.42 * c
    p.hips_fwd += 0.12 * c
    for s in ("L", "R"):
        p.leg(s, fwd=88 * c, knee=92 * c, foot=-5 * c)
        p.arm(s, fwd=30 * c, elbow=35 * c)
    p.add("spine", -6 * c)


def a_wave(p, u, dur, w, a):
    """Arm out and up beside the head (the big head would hide a hand right above it), waving side to side.
    Angles fitted to where the hand must be (outside the head, forearm up)."""
    side = a.get("side", "R")
    sw = math.sin(u * 2 * math.pi * 2.2)
    p.arm(side, fwd=0, out=120 + 12 * sw, twist=60, elbow=10 + 12 * sw, w=w)
    p.add("head", 0, 0, (8 if side == "R" else -8) * w)


def a_point(p, u, dur, w, a):
    side = a.get("side", "R")
    k = smooth(min(u / 0.25, 1.0))
    p.arm(side, fwd=80 * k, out=100 * k, elbow=0, w=w)
    p.add("chest", 4 * w, (-10 if side == "R" else 10) * w, 0)
    p.add("head", 4 * w)


def a_clap(p, u, dur, w, a):
    beat = 0.5 + 0.5 * math.cos(u * 2 * math.pi * 3.0)  # 1 = hands together
    for s in ("L", "R"):
        p.arm(s, fwd=20, out=-40 * beat + 10 * (1 - beat), elbow=75, w=w)
    p.hips_up += 0.015 * beat * w


def a_shrug(p, u, dur, w, a):
    for s in ("L", "R"):
        p.arm(s, fwd=-20, out=20, twist=30, elbow=90, wrist=-25, w=w)
        p.add(f"shoulder.{s}", 0, 0, 12 * (1 if s == "L" else -1), w)
    p.add("head", 0, 0, 12 * w)


def a_think(p, u, dur, w, a):
    side = a.get("side", "R")
    p.arm(side, fwd=80, out=20, elbow=60, w=w)
    other = "L" if side == "R" else "R"
    p.arm(other, fwd=20, out=-20, twist=-30, elbow=75, w=w)  # the other arm across the waist
    p.add("head", -8 * w, (8 if side == "R" else -8) * w, 10 * w)


def a_hips(p, u, dur, w, a):
    """Hands on hips: bossy / waiting."""
    for s in ("L", "R"):
        p.arm(s, fwd=-40, out=20, twist=-90, elbow=90, w=w)
    p.add("chest", -5 * w)


def a_cross(p, u, dur, w, a):
    """Arms crossed: unimpressed (the left forearm sits a little lower so they fold, not collide)."""
    p.arm("R", fwd=20, out=-20, twist=-30, elbow=75, w=w)
    p.arm("L", fwd=10, out=-20, twist=-30, elbow=82, w=w)
    p.add("head", -4 * w, 0, 6 * w)


def a_behind(p, u, dur, w, a):
    """Hands hidden behind the back: innocent / hiding something."""
    for s in ("L", "R"):
        p.arm(s, fwd=-40, out=-20, elbow=30, w=w)
    p.add("chest", -4 * w)


def a_give(p, u, dur, w, a):
    side = a.get("side", "R")
    k = smooth(min(u / 0.4, 1.0))
    p.arm(side, fwd=60 * k, out=0, elbow=15, wrist=-10, w=w)
    p.add("chest", 6 * k * w)


def a_eat(p, u, dur, w, a):
    side = a.get("side", "R")
    k = smooth(min(u / 0.35, 1.0))
    chew = math.sin(u * 2 * math.pi * 3.0)
    p.arm(side, fwd=100 * k, out=0, elbow=30 * k, w=w)
    p.add("head", (3 + 3 * chew) * w)


def a_wipe(p, u, dur, w, a):
    side = a.get("side", "R")
    p.arm(side, fwd=100, out=10 * math.sin(u * 2 * math.pi * 2.5), elbow=30, w=w)
    p.add("head", 5 * w, 0, -6 * w)


def a_talk(p, u, dur, w, a, seed=0):
    """Beat gestures while speaking: an open hand moves on the stresses of the line."""
    side = a.get("side", "R")
    b = 0.5 + 0.5 * math.sin(u * 2 * math.pi * 1.3 + seed)
    amt = w * a.get("amount", 1.0)
    p.arm(side, fwd=10 * b, out=30 + 15 * b, elbow=80 + 15 * b, wrist=-15, w=amt)
    if a.get("both"):
        o = "L" if side == "R" else "R"
        p.arm(o, fwd=8 * (1 - b), out=30, elbow=80, w=amt)
    p.add("chest", 3 * b * w)
    p.add("head", 4 * math.sin(u * 2 * math.pi * 1.7 + seed) * w)


def a_laugh(p, u, dur, w, a):
    shake = math.sin(u * 2 * math.pi * 6.0)
    p.add("chest", (-10 + 4 * shake) * w)
    p.add("head", (-14 + 5 * shake) * w, 0, 6 * w)
    for s in ("L", "R"):
        p.add(f"shoulder.{s}", 0, 0, 7 * shake * (1 if s == "L" else -1), w)
        p.arm(s, fwd=0, out=20, twist=-30, elbow=90, w=w)  # hands on the belly
    p.hips_up += 0.012 * shake * w


def a_surprised(p, u, dur, w, a):
    k = smooth(min(u / 0.15, 1.0))
    p.hips_up += 0.05 * math.sin(min(u / 0.35, 1.0) * math.pi) * w
    p.add("chest", -14 * k * w)
    p.add("head", -10 * k * w)
    for s in ("L", "R"):
        p.arm(s, fwd=80 * k, out=-20 * k, twist=30 * k, elbow=105 * k, w=w)  # hands up beside the face


def a_scared(p, u, dur, w, a):
    tremble = math.sin(u * 2 * math.pi * 9) * 2.5
    p.hips_up -= 0.06 * w
    p.add("chest", (12 + tremble) * w)
    p.add("head", 10 * w)
    for s in ("L", "R"):
        p.arm(s, fwd=60, out=0, elbow=90, w=w)  # hands in front of the face
        p.leg(s, knee=18, w=w)


def a_angry(p, u, dur, w, a):
    stomp = max(0.0, math.sin(u * 2 * math.pi * 1.6))
    p.add("chest", 10 * w)
    p.add("head", 8 * w)
    for s in ("L", "R"):
        p.arm(s, fwd=-10, out=22, elbow=80, w=w)
    p.leg("R", fwd=30 * stomp, knee=40 * stomp, w=w)
    p.hips_up += 0.03 * stomp * w


def a_sad(p, u, dur, w, a):
    p.add("chest", 16 * w)
    p.add("head", 20 * w)
    p.hips_up -= 0.02 * w
    for s in ("L", "R"):
        p.arm(s, fwd=8, out=-6, elbow=6, w=w)


def a_nod(p, u, dur, w, a):
    p.add("head", 14 * math.sin(u * 2 * math.pi * 2.0) * w)


def a_shake(p, u, dur, w, a):
    p.add("head", 0, 22 * math.sin(u * 2 * math.pi * 2.6) * w, 0)


def a_lookaround(p, u, dur, w, a):
    p.add("head", -5 * w, 40 * math.sin(u * 2 * math.pi * 0.6) * w, 0)
    p.add("chest", 0, 12 * math.sin(u * 2 * math.pi * 0.6) * w, 0)


def a_dance(p, u, dur, w, a):
    b = math.sin(u * 2 * math.pi * 2.0)
    p.hips_up += 0.04 * abs(b) * w
    p.add("hips", 0, 0, 10 * b * w)
    p.add("chest", 0, 0, -12 * b * w)
    for s, sg in (("L", 1), ("R", -1)):
        p.arm(s, fwd=40, out=60 + 30 * b * sg, elbow=70, w=w)
        p.leg(s, knee=20 + 20 * max(0, b * sg), w=w)


ACTIONS = {"walk": a_walk, "run": lambda p, u, d, w, a: a_walk(p, u, d, w, a, run=True), "jump": a_jump, "sit": a_sit,
           "wave": a_wave, "point": a_point, "clap": a_clap, "shrug": a_shrug, "think": a_think, "hips": a_hips,
           "cross": a_cross, "behind": a_behind, "give": a_give, "eat": a_eat, "wipe": a_wipe, "talk": a_talk,
           "laugh": a_laugh, "surprised": a_surprised, "scared": a_scared, "angry": a_angry, "sad": a_sad,
           "nod": a_nod, "shake": a_shake, "lookaround": a_lookaround, "dance": a_dance}
LOCOMOTION = ("walk", "run")


def _near(cur, target):
    """target angle moved by whole turns to be closest to cur (no spinning the long way round)."""
    return cur + ((target - cur + 180) % 360 - 180)


# ------------------------------------------------------------------ the whole character at time t
class Actor:
    """Binds a toon.Toon to its performance and poses it for any time t."""

    def __init__(self, toon_, perf, seed=0):
        self.c = toon_
        self.perf = perf
        self.seed = seed
        self.start = tuple(perf.get("start", (0.0, 0.0)))
        self.face0 = perf.get("facing", 0.0)
        self._brow_rest = {s: tuple(self.c.brows[s].location) for s in ("L", "R")}

    # where the character stands and faces (walks move it; "turn" actions and facing keys rotate it)
    def root(self, t):
        x, y = self.start
        facing = self.face0
        for a in sorted(self.perf.get("actions", []), key=lambda a: a["t0"]):
            if t <= a["t0"]:
                continue
            if a["a"] in LOCOMOTION and "to" in a:
                x0, y0 = x, y
                tx, ty = a["to"]
                dx, dy = tx - x0, ty - y0
                head = math.degrees(math.atan2(dx, -dy)) if dx * dx + dy * dy > 1e-6 else facing
                k = min(1.0, (t - a["t0"]) / max(a["t1"] - a["t0"], 1e-3))
                kk = smooth(k) * 0.35 + k * 0.65  # a little ease in and out
                x, y = lerp(x0, tx, kk), lerp(y0, ty, kk)
                turn = smooth(min(1.0, (t - a["t0"]) / 0.3))  # turns toward where it walks
                facing = lerp(facing, _near(facing, head), turn)
                if t >= a["t1"] and "face_after" in a:
                    facing = lerp(facing, _near(facing, a["face_after"]), smooth((t - a["t1"]) / 0.35))
            elif a["a"] == "turn":
                k = smooth((t - a["t0"]) / max(a["t1"] - a["t0"], 1e-3))
                facing = lerp(facing, _near(facing, a["to_facing"]), k)
        return x, y, facing

    def pose(self, t, others, mouth=None):
        c = self.c
        p = Pose()
        idle(p, t, self.seed)
        for a in self.perf.get("actions", []):
            if a["a"] == "turn":
                continue
            w = env(t, a["t0"], a["t1"], a.get("ease", 0.22), a.get("ease", 0.22))
            if w <= 0:
                continue
            fn = ACTIONS[a["a"]]
            if fn is a_talk:
                fn(p, t - a["t0"], a["t1"] - a["t0"], w, a, self.seed)
            else:
                fn(p, t - a["t0"], a["t1"] - a["t0"], w, a)
        x, y, facing = self.root(t)
        c.arm.location = (x, y, 0.0)
        c.arm.rotation_euler = (0, 0, D(facing))
        # gaze: the head turns part of the way, the eyes the rest
        tgt = self.look_target(t, others)
        f = face_at(self.perf.get("face", []), t)
        yaw = pitch = 0.0
        if tgt is not None:
            hc = c.arm.matrix_world @ Vector((0, 0, 1.75 * c.s))
            d = Vector(tgt) - hc
            ang = math.degrees(math.atan2(d.x, -d.y)) - facing
            ang = (ang + 180) % 360 - 180
            yaw = max(-70, min(70, ang))
            pitch = math.degrees(math.atan2(d.z, max(0.3, math.hypot(d.x, d.y))))
            p.add("head", -pitch * 0.45, yaw * 0.55, 0)
            p.add("neck", -pitch * 0.15, yaw * 0.15, 0)
        p.apply(c.arm)
        # eyes take the rest of the gaze (+ tiny saccades)
        ey = max(-26, min(26, yaw * 0.3 + 3 * noise(t * 3, self.seed + 11, 1.5)))
        ep = max(-16, min(16, pitch * 0.4 + f.get("look_up", 0)))
        for s in ("L", "R"):
            c.eyes[s].rotation_euler = (D(-ep), 0, D(ey))
        self.face(t, f, mouth)
        # hair follows the head a moment later
        sway = noise(t, self.seed + 21, 1.4)
        for i, h in enumerate(c.hair_swing):
            h.rotation_euler = (D(3 * sway + 6 * p.hips_up * 20), D(2 * noise(t, self.seed + 30 + i, 1.1)), D(4 * noise(t - 0.15, self.seed + 40 + i, 1.2)))

    def look_target(self, t, others):
        tr = self.perf.get("look", [])
        at = None
        for k in tr:
            if k["t"] <= t:
                at = k["at"]
        if at is None:
            return None
        if isinstance(at, str):
            o = others.get(at)
            if o is None:
                return None
            return o.c.arm.matrix_world @ Vector((0, 0, 1.75 * o.c.s))
        return at

    def face(self, t, f, mouth):
        c = self.c
        keys = c.keys
        asym = f.get("asym", 0.0)
        for s, sg in (("L", 1), ("R", -1)):
            bx, by, bz = self._brow_rest[s]
            lift = f["raise_"] * 0.075 * c.s + (asym * 0.03 * c.s if s == "L" else -asym * 0.02 * c.s)
            c.brows[s].location = (bx, by, bz + lift)
            c.brows[s].rotation_euler = (0, D(24 * f["inner"] * (1 if s == "L" else -1)), 0)
        lid = f["lid"]
        lid = max(lid, self.blink(t))
        for s in ("L", "R"):
            c.lids[s].rotation_euler = (D(lid + (6 * asym if s == "R" else 0)), 0, 0)
        o = f["open"]
        wd, rd = f["wide"], f["round"]
        sm, fr = f["smile"], f["frown"]
        if mouth:  # lip-sync drives the jaw while speaking; the emotion keeps the corners
            o = max(o * 0.4, mouth.get("open", 0.0))
            wd = lerp(wd, mouth.get("wide", 0.0), 0.8)
            rd = lerp(rd, mouth.get("round", 0.0), 0.85)
            if mouth.get("closed"):
                o, rd = 0.0, 0.0
        keys["open"].value = max(0.0, min(1.3, o))
        keys["wide"].value = max(0.0, min(1.2, wd))
        keys["round"].value = max(0.0, min(1.2, rd))
        keys["smile"].value = max(0.0, min(1.3, sm))
        keys["frown"].value = max(0.0, min(1.2, fr))

    def blink(self, t):
        """A blink every 2-5 s (more when nervous), 0.14 s long; returns the lid angle the blink needs."""
        period = 3.2
        n = math.floor((t + self.seed * 0.37) / period)
        start = n * period + 1.3 * (0.5 + 0.5 * math.sin(n * 12.9898 + self.seed)) - self.seed * 0.37
        k = (t - start) / 0.14
        if 0 <= k <= 1:
            return 90 * math.sin(k * math.pi)
        return -90
