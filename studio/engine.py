"""Bubu Toons (Dudi & Dam Dam) story renderer: story JSON -> MP4 (16:9 long video or 9:16 Short)."""
import json
import math
import os
import random
import subprocess
import tempfile

import cairo
import numpy as np
from scipy.io import wavfile

import animals
import audio
import draw
import draw_cast
import draw_kid

FPS = 30
BRAND = os.environ.get("STUDIO_BRAND", "Bubu Toons")
FORMATS = {"long": (1920, 1080), "short": (1080, 1920), "thumb": (1280, 720)}
TRANS = 0.35  # iris transition half-length (s)


# ------------------------------------------------------------------ helpers
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def keyframes(spec, t, dur, default=0.0):
    """spec: number | [a, b] (eased over scene) | [[t, v], [t, v], ...]."""
    if spec is None:
        return default
    if isinstance(spec, (int, float)):
        return float(spec)
    if len(spec) == 2 and all(isinstance(v, (int, float)) for v in spec):
        return spec[0] + (spec[1] - spec[0]) * ease(t / max(dur, 1e-6))
    pts = sorted(spec, key=lambda p: p[0])
    if t <= pts[0][0]:
        return float(pts[0][1])
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * ease((t - t0) / max(t1 - t0, 1e-6))
    return float(pts[-1][1])


def active_item(lst, t, default):
    """lst: [[t, value], ...] -> value active at time t, plus time since it started."""
    cur, since = default, t
    for item in sorted(lst or [], key=lambda p: p[0]):
        if t >= item[0]:
            cur, since = item[1], t - item[0]
    return cur, since


# ------------------------------------------------------------------ character animation
ACTION_MOOD = {"sleep": "sleep", "laugh": "laugh", "surprised": "surprised", "sad": "sad"}
ACTIONS = ["idle", "walk", "hop", "jump", "dance", "spin", "wave", "clap", "sleep", "laugh",
           "surprised", "sad", "roll", "nod", "shake", "float", "shiver", "eat"]


def animate(action, tl, t, s, ph):
    """Return a pose dict for an action, tl = time since action start, t = scene time."""
    st = {"lift": 0.0, "squash": (1.0, 1.0), "tilt": 0.0, "step": 0.0, "arm_l": 0.35, "arm_r": 0.35,
          "antenna": math.sin(t * 3 + ph) * 0.25}
    br = 1 + 0.02 * math.sin(t * 2.5 + ph)
    st["squash"] = (2 - br, br)
    if action == "walk":
        st["step"] = tl * 10
        st["lift"] = abs(math.sin(tl * 10)) * s * 0.04
        st["tilt"] = math.sin(tl * 10) * 0.05
        st["antenna"] = math.sin(tl * 10) * 0.4
        st["arm_l"] = 0.35 + 0.3 * math.sin(tl * 10); st["arm_r"] = 0.35 - 0.3 * math.sin(tl * 10)
    elif action == "hop":
        p = (tl * 2.2) % 1
        st["lift"] = math.sin(p * math.pi) * s * 0.3
        k = 1 - abs(math.cos(p * math.pi)) ** 8 * 0.18 if p < 0.12 or p > 0.88 else 1.0
        st["squash"] = (2 - k, k)
        st["antenna"] = math.cos(p * math.tau) * 0.5
        st["arm_l"] = st["arm_r"] = 0.35 + 0.6 * math.sin(p * math.pi)
    elif action == "jump":
        if tl < 0.15:
            k = 1 - 0.1 * math.sin(tl / 0.15 * math.pi); st["squash"] = (2 - k, k)
        elif tl < 0.95:
            p = (tl - 0.15) / 0.8
            st["lift"] = math.sin(p * math.pi) * s * 0.75
            k = 1 + 0.1 * math.sin(p * math.pi)  # Dec 14: stretched in the air, eased (it snapped at take-off and landing)
            st["squash"] = (2 - k, k)
            st["arm_l"] = st["arm_r"] = 0.35 + 0.95 * math.sin(p * math.pi) ** 1.3  # Dec 15: thrown up and down again, eased
            st["antenna"] = -0.6 * math.cos(p * math.pi)
        elif tl < 1.25:
            k = 1 - 0.15 * math.sin((tl - 0.95) / 0.3 * math.pi); st["squash"] = (2 - k, k)
    elif action == "dance":
        st["tilt"] = math.sin(tl * 6.5) * 0.2
        st["lift"] = abs(math.sin(tl * 6.5)) * s * 0.1
        st["arm_l"] = 0.4 + 0.9 * max(0, math.sin(tl * 6.5)); st["arm_r"] = 0.4 + 0.9 * max(0, -math.sin(tl * 6.5))
        st["antenna"] = math.sin(tl * 13) * 0.6
        st["step"] = tl * 6.5
    elif action == "spin":
        st["facing_mul"] = math.cos(tl * 9)
        st["lift"] = abs(math.sin(tl * 4.5)) * s * 0.08
        st["arm_l"] = st["arm_r"] = 0.9
    elif action == "wave":
        st["arm_r"] = 1.4 + 0.45 * math.sin(tl * 12)
        st["tilt"] = math.sin(tl * 3) * 0.05
    elif action == "clap":
        c = math.sin(tl * 7) ** 2  # Dec 15: round at both ends (it bounced off zero with a jerk)
        st["arm_l"] = st["arm_r"] = 0.5 + 0.45 * c
        st["lift"] = c * s * 0.03
    elif action == "sleep":
        b = 1 + 0.04 * math.sin(t * 1.6)
        st["squash"] = (2 - b, b * 0.97); st["tilt"] = 0.12; st["arm_l"] = st["arm_r"] = 0.1
        st["antenna"] = 0.6 + math.sin(t) * 0.05
    elif action == "laugh":
        st["tilt"] = math.sin(tl * 28) * 0.05
        st["lift"] = abs(math.sin(tl * 14)) * s * 0.04
        st["arm_l"] = st["arm_r"] = 0.7
    elif action == "surprised":
        if tl < 0.4:
            st["lift"] = math.sin(tl / 0.4 * math.pi) * s * 0.2
        # Dec 8: a quick "oh!" with the hands up, then they relax (holding them out looked like a stiff T-pose)
        st["arm_l"] = st["arm_r"] = 0.95 if tl < 1.0 else max(0.45, 0.95 - (tl - 1.0))
        st["antenna"] = math.sin(tl * 25) * 0.4 * max(0, 1 - tl)
    elif action == "sad":
        st["squash"] = (1.04, 0.95); st["arm_l"] = st["arm_r"] = -0.3; st["antenna"] = 0.9
    elif action == "roll":
        st["tilt"] = tl * 7
        st["lift"] = s * 0.02
    elif action == "nod":
        st["tilt"] = 0; st["squash"] = (1.0, 1 - 0.05 * abs(math.sin(tl * 8)))
    elif action == "shake":
        st["tilt"] = math.sin(tl * 16) * 0.12
    elif action == "float":
        st["lift"] = s * (0.35 + 0.08 * math.sin(tl * 2.5)); st["arm_l"] = st["arm_r"] = 1.0
        st["tilt"] = math.sin(tl * 1.5) * 0.1
    elif action == "shiver":
        st["tilt"] = math.sin(tl * 40) * 0.04; st["arm_l"] = st["arm_r"] = -0.2
    elif action == "eat":
        st["squash"] = (1 + 0.04 * abs(math.sin(tl * 10)), 1 - 0.04 * abs(math.sin(tl * 10)))
        st["arm_l"] = st["arm_r"] = 0.9
    return st


# ------------------------------------------------------------------ effects
class Particles:
    def __init__(self):
        self.items = []

    def burst(self, kind, x, y, t0, u, seed):
        r = random.Random(seed)
        n = {"confetti": 60, "sparkles": 24, "hearts": 12, "stars": 14, "splash": 30, "pop": 16}.get(kind, 20)
        for i in range(n):
            a = r.uniform(0, math.tau)
            sp = r.uniform(0.3, 1.0) * u * (1.2 if kind == "confetti" else 0.7)
            self.items.append({"k": kind, "x": x, "y": y, "vx": math.cos(a) * sp, "vy": math.sin(a) * sp - u * 0.5,
                               "t0": t0, "life": r.uniform(1.0, 1.8), "c": r.choice(list(draw.COLORS.keys())[:7]),
                               "rot": r.uniform(0, 6), "sz": r.uniform(0.6, 1.2)})

    def draw(self, ctx, t, u):
        for p in self.items:
            dt = t - p["t0"]
            if dt < 0 or dt > p["life"]:
                continue
            g = u * (1.2 if p["k"] in ("confetti", "splash", "pop") else 0.15)
            x = p["x"] + p["vx"] * dt
            y = p["y"] + p["vy"] * dt + 0.5 * g * dt * dt
            a = 1 - dt / p["life"]
            k = p["k"]
            ctx.save(); ctx.translate(x, y); ctx.rotate(p["rot"] + dt * 6)
            if k == "confetti":
                ctx.rectangle(-u * 0.008, -u * 0.014, u * 0.016, u * 0.028); ctx.set_source_rgba(*draw.col(p["c"], a)); ctx.fill()
            elif k in ("sparkles", "stars"):
                draw.star_path(ctx, 0, 0, u * 0.022 * p["sz"], 4 if k == "sparkles" else 5, 0.4)
                ctx.set_source_rgba(*draw.col("yellow" if k == "stars" else "white", a)); ctx.fill()
            elif k == "hearts":
                draw.heart_path(ctx, 0, 0, u * 0.03 * p["sz"]); ctx.set_source_rgba(*draw.col("pink", a)); ctx.fill()
            elif k in ("splash", "pop"):
                ctx.arc(0, 0, u * 0.01 * p["sz"], 0, math.tau); ctx.set_source_rgba(*draw.col("sky" if k == "splash" else p["c"], a)); ctx.fill()
            ctx.restore()


def bubble_text(ctx, text, x, y, size, color, t_in, font="Archivo Black", max_w=None):
    sc = min(1.0, max(0.0, t_in / 0.25))
    sc = sc * (1 + 0.15 * math.sin(sc * math.pi))
    if sc <= 0:
        return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    if max_w and ext.width > max_w:
        size = size * max_w / ext.width
        ctx.set_font_size(size)
        ext = ctx.text_extents(text)
    ctx.move_to(-ext.width / 2 - ext.x_bearing, ext.height / 2)
    ctx.text_path(text)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(1, 1, 1, 1); ctx.set_line_width(size * 0.22); ctx.stroke_preserve()
    ctx.set_source_rgba(*draw.col(color)); ctx.fill()
    ctx.restore()


# ------------------------------------------------------------------ story compile
def brand_scenes(kind, a="dudi", b="damdam"):
    if a != "dudi":  # Munna & Mama stories: the intro and outro show them, never the old cast
        sc = brand_scenes(kind)
        sc["characters"] = {{"dudi": a, "damdam": b}[k]: v for k, v in sc["characters"].items()}
        sc["say"] = [[t, {"dudi": a, "damdam": b}.get(w, w), x] for t, w, x in sc["say"]]
        return sc
    if kind == "intro":
        return {"duration": 3.0, "background": "party", "_brand": "intro",
                "characters": {"dudi": {"x": [[0, -0.2], [0.6, 0.36]], "actions": [[0, "hop"], [0.6, "jump"], [1.8, "dance"]]},
                               "damdam": {"x": [[0, 1.2], [0.8, 0.64]], "facing": -1, "actions": [[0, "hop"], [0.8, "jump"], [1.8, "dance"]]}},
                "effects": [[1.2, "confetti", 0.5, 0.35]], "say": [[0.0, "dudi", "__jingle__"]]}
    return {"duration": 3.5, "background": "meadow", "_brand": "outro",
            "characters": {"dudi": {"x": 0.38, "actions": [[0, "wave"]]}, "damdam": {"x": 0.62, "facing": -1, "actions": [[0, "wave"]]}},
            "effects": [[0.3, "hearts", 0.5, 0.5]], "say": [[0.3, "dudi", "bye bye!"], [1.3, "damdam", "bye bye!"]],
            "sfx": [[2.4, "kiss"]]}


def compile_story(story, fmt, scene_range=None):
    scenes = list(story["scenes"])
    if scene_range:
        a, b = scene_range
        scenes = scenes[a - 1:b]
    ab = ("munna", "mama") if "munna" in (story.get("cast") or {}) else ("dudi", "damdam")
    if fmt == "long" and story.get("intro", True) and not scene_range:
        scenes = [brand_scenes("intro", *ab)] + scenes
    if fmt == "long" and story.get("outro", True) and not scene_range:
        outro = brand_scenes("outro", *ab)
        last_bg = scenes[-1].get("background", "meadow") if scenes else "meadow"
        outro["background"] = last_bg if last_bg not in ("rain",) else "meadow"
        scenes = scenes + [outro]
    t = 0.0
    out = []
    for sc in scenes:
        sc = dict(sc)
        sc["_t0"] = t
        sc["duration"] = float(sc.get("duration", 5))
        out.append(sc)
        t += sc["duration"]
    return out, t


# ------------------------------------------------------------------ renderer
class Renderer:
    def __init__(self, story, fmt="long", scene_range=None, size=None):
        self.story = story
        self.fmt = fmt
        self.W, self.H = size or FORMATS[fmt]
        self.vertical = self.H > self.W
        self.u = min(self.W, self.H)
        self.scenes, self.total = compile_story(story, fmt, scene_range)
        self.bgs = {}
        self.particles = Particles()
        self.seed = int(story.get("seed", 7))
        self._events()

    def _x(self, x):
        if not self.vertical:
            return x * self.W
        v = 0.5 + (x - 0.5) * 1.4
        if 0.0 <= x <= 1.0:
            v = min(0.94, max(0.06, v))
        return v * self.W

    def _events(self):
        self.voice, self.sfx = [], []
        u = self.u
        for i, sc in enumerate(self.scenes):
            t0 = sc["_t0"]
            for ev in sc.get("say", []):
                self.voice.append((t0 + ev[0], ev[1], ev[2]))
            for ev in sc.get("sfx", []):
                self.sfx.append((t0 + ev[0], ev[1]) + tuple(ev[2:3]))
            for name, ch in sc.get("characters", {}).items():
                for (ta, act) in ch.get("actions", []):
                    if act == "jump":
                        self.sfx.append((t0 + ta + 0.15, "boing", 0.6))
                    if act == "spin":
                        self.sfx.append((t0 + ta, "whoosh", 0.7))
                    if act == "clap":
                        for k in range(6):
                            self.sfx.append((t0 + ta + 0.17 + k * 0.35, "clap", 0.5))
                    if act == "sleep":
                        self.sfx.append((t0 + ta + 0.5, "snore", 0.5))
            for pr in sc.get("props", []):
                if pr.get("pop_at") is not None:
                    self.sfx.append((t0 + pr["pop_at"], "pop"))
            for ef in sc.get("effects", []):
                tt, kind = ef[0], ef[1]
                ex = self._x(ef[2] if len(ef) > 2 else 0.5)
                ey = (ef[3] if len(ef) > 3 else 0.45) * self.H
                self.particles.burst(kind, ex, ey, t0 + tt, u, self.seed + i * 31 + int(tt * 10))
                snd = {"confetti": "tada", "sparkles": "twinkle", "stars": "twinkle", "hearts": "kiss", "splash": "splash", "pop": "pop"}.get(kind)
                if snd:
                    self.sfx.append((t0 + tt, snd, 0.8))
            if i > 0 and sc.get("transition", "iris") == "iris":
                self.sfx.append((t0 - 0.2, "whoosh", 0.4))
            for pr in sc.get("props", []):
                if pr.get("pop_at") is not None:
                    if pr.get("held_by") in sc.get("characters", {}):
                        ch = sc["characters"][pr["held_by"]]
                        cs = u * (0.33 if self.vertical else 0.3)
                        px = self._x(keyframes(ch.get("x", 0.5), pr["pop_at"], sc["duration"])) + pr.get("hand", 1) * cs * 0.55
                        py = self.bg(sc.get("background", "meadow")).ground - cs * 0.45 - u * pr.get("size", 0.15) * 1.6
                    else:
                        px = self._x(keyframes(pr.get("x", 0.5), pr["pop_at"], sc["duration"]))
                        py = keyframes(pr.get("y"), pr["pop_at"], sc["duration"], 0.5) * self.H
                    self.particles.burst("pop", px, py, t0 + pr["pop_at"], u, self.seed + i)

    def soundtrack(self, path):
        mood = self.story.get("music", "happy")
        # music_seed: a fixed seed gives the same Bubu theme tune in every episode (kids learn to recognise it)
        song = self.story.get("song")  # sung videos: music stays up under the voice and starts on the first beat
        off = (self.scenes[0]["duration"] if self.scenes and self.scenes[0].get("_brand") == "intro" else 0.0) if song else 0.0
        stereo, self.envs = audio.build_soundtrack(self.total + 0.05, mood, self.story.get("music_seed", self.seed), self.voice, self.sfx,
                                                   duck_amount=0.25 if song else 0.72, music_gain=0.42 if song else 0.26, music_offset=off,
                                                   places=[] if song else [(sc["_t0"], sc["_t0"] + sc["duration"], sc.get("background", "meadow")) for sc in self.scenes])
        # Dec 13: clipped before the 16-bit cast: a sample over 1.0 used to wrap round to -1.0 (a loud click)
        wavfile.write(path, audio.SR, (np.clip(stereo, -1.0, 1.0) * 32767).astype(np.int16))

    def bg(self, kind):
        if kind not in self.bgs:
            self.bgs[kind] = draw.Background(kind, self.W, self.H, seed=self.seed)
        return self.bgs[kind]

    def mouth_at(self, who, T):
        e = self.envs.get(who) if hasattr(self, "envs") else None
        if e is None:
            return 0.0
        i = int(T * audio.SR)
        if i >= len(e):
            return 0.0
        v = float(e[i])
        return min(1.0, v * 1.3) if v > 0.05 else 0.0

    def frame(self, ctx, T, overlay=False):
        """overlay=True: only words, sparkles, logo and transitions (drawn over the 3D picture by studio/render3d.py)."""
        W, H, u = self.W, self.H, self.u
        sc = self.scenes[-1]
        for s in self.scenes:
            if s["_t0"] <= T < s["_t0"] + s["duration"]:
                sc = s
                break
        t = T - sc["_t0"]
        d = sc["duration"]
        bg = self.bg(sc.get("background", "meadow"))
        ground = bg.ground
        # camera
        cam = sc.get("camera", {})
        z = keyframes(cam.get("zoom"), t, d, 1.0)
        fx, fy = cam.get("focus", [0.5, 0.65])
        if cam.get("focus_x"):  # the camera can pan to a character for a moment (comic punch-in)
            fx = keyframes(cam["focus_x"], t, d, fx)
        if self.vertical:
            z *= 1.25  # Shorts: closer, so the people fill the tall frame
            fy = max(fy, 0.66)
        ctx.save()
        if abs(z - 1) > 1e-3:
            cx, cy = self._x(fx), fy * H
            ctx.translate(cx, cy); ctx.scale(z, z); ctx.translate(-cx, -cy)
        if cam.get("shake"):
            ctx.translate(math.sin(T * 50) * u * 0.006, math.cos(T * 43) * u * 0.006)
        if not overlay:
            bg.draw(ctx, T)
        if sc.get("burst") and not overlay:  # thumbnails: bright sun-ray burst behind the heroes, to grab the eye
            bx, by = W * 0.5, H * 0.55
            ctx.save(); ctx.translate(bx, by)
            for i in range(24):
                ctx.move_to(0, 0); ctx.arc(0, 0, math.hypot(W, H), i * math.tau / 24, (i + 0.5) * math.tau / 24); ctx.close_path()
                ctx.set_source_rgba(1, 1, 0.85, 0.28); ctx.fill()
            ctx.restore()
            g = cairo.RadialGradient(bx, by, 0, bx, by, H * 0.6)
            g.add_color_stop_rgba(0, 1, 1, 0.9, 0.75); g.add_color_stop_rgba(1, 1, 1, 0.9, 0)
            ctx.rectangle(0, 0, W, H); ctx.set_source(g); ctx.fill()
        props = sc.get("props", [])
        # characters (sorted by y so nearer ones are drawn last)
        chars = sc.get("characters", {})
        order = sorted(chars.items(), key=lambda kv: kv[1].get("depth", 0))
        cs = u * (0.33 if self.vertical else 0.3)
        names = list(chars.keys())
        self._held = {}
        cast_keys = set((self.story.get("cast") or {}).keys())
        for name, ch in chars.items():
            if name in draw.CHAR_DRAW or name in cast_keys:
                hx = self._x(keyframes(ch.get("x", 0.5), t, d, 0.5))
                act, tl0 = active_item(ch.get("actions"), t, "idle")
                pose = animate(act, tl0, T, cs, (sum(map(ord, name)) % 100) / 10)
                hs = cs * keyframes(ch.get("size"), t, d, 1.0)
                self._held[name] = (hx, ground - keyframes(ch.get("y"), t, d, 0.0) * u - pose["lift"], hs)
        if not overlay:
            self._props(ctx, props, t, d, ground, T, behind=True)
        for name, ch in (order if not overlay else []):
            if name not in draw.CHAR_DRAW and name not in cast_keys:
                continue
            if "enter" in ch and t < ch["enter"]:
                continue
            if "exit" in ch and t > ch["exit"]:
                continue
            x = self._x(keyframes(ch.get("x", 0.5), t, d, 0.5))
            yoff = keyframes(ch.get("y"), t, d, 0.0) * u
            s = cs * keyframes(ch.get("size"), t, d, 1.0)
            action, tl = active_item(ch.get("actions"), t, "idle")
            ph = (sum(map(ord, name)) % 100) / 10
            st = animate(action, tl, T, s, ph)
            mood, _ = active_item(ch.get("mood"), t, ACTION_MOOD.get(action, "happy"))
            if action in ACTION_MOOD and not ch.get("mood"):
                mood = ACTION_MOOD[action]
            st["mood"] = mood
            facing = ch.get("facing", 1)
            if isinstance(facing, list):
                facing, _ = active_item(facing, t, 1)
            st["facing"] = facing * st.pop("facing_mul", 1.0)
            # blink
            bp = (T + ph * 0.37) % 3.4
            st["blink"] = math.sin(bp / 0.14 * math.pi) if bp < 0.14 else 0.0
            # look at the other character by default
            others = [n for n in names if n != name]
            if "look" in ch:
                st["look"] = tuple(ch["look"])
            elif others:
                ox = self._x(keyframes(chars[others[0]].get("x", 0.5), t, d, 0.5))
                st["look"] = (0.8 if ox > x else -0.8, 0) if st["facing"] >= 0 else (-0.8 if ox > x else 0.8, 0)
            st["mouth"] = self.mouth_at(name, T)
            look = (self.story.get("cast") or {}).get(name)
            st["_T"] = T
            if look and look.get("animal"):  # real-looking animals (Mano the cat, the neighbour's dog...)
                animals.draw_character(ctx, x, ground - yoff, s, st, look)
            elif look and look.get("grown"):  # the family's grown-ups (Dadi, Ammi, Abbu)
                draw_kid.draw_grownup(ctx, x, ground - yoff, s, st, look)
            elif look and look.get("kid"):  # human toddler friends
                draw_kid.draw_kid(ctx, x, ground - yoff, s, st, look)
            elif look and look.get("classic") in draw.CHAR_DRAW:
                draw.CHAR_DRAW[look["classic"]](ctx, x, ground - yoff, s, st)
            elif look:  # a different pair of friends in every video
                draw_cast.draw_buddy(ctx, x, ground - yoff, s, st, look)
            else:
                draw.CHAR_DRAW[name](ctx, x, ground - yoff, s, st)
            if action == "sleep":
                draw.draw_prop(ctx, "zzz", x + s * 0.3, ground - s * 1.0, s * 0.6, T)
        if not overlay:
            self._props(ctx, props, t, d, ground, T, behind=False)
        self.particles.draw(ctx, T, u)
        ctx.restore()
        # text overlay (big bubbly word, optional)
        for tx in sc.get("text", []) if isinstance(sc.get("text"), list) else ([sc["text"]] if sc.get("text") else []):
            if tx.get("start", 0) <= t <= tx.get("end", d):
                bubble_text(ctx, tx["value"], W * 0.5, H * tx.get("y", 0.2), u * tx.get("size", 0.14), tx.get("color", "red"), t - tx.get("start", 0), max_w=W * 0.9)
        # brand intro logo
        if sc.get("_brand") == "intro" and t > 0.5:
            bubble_text(ctx, self.story.get("brand", BRAND), W * 0.5, H * 0.2, u * 0.13, "#2E9C7E", t - 0.5)
        # watermark
        ctx.select_font_face("Archivo Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(u * 0.03); ctx.move_to(u * 0.03, u * 0.06)
        ctx.text_path(self.story.get("brand", BRAND)); ctx.set_source_rgba(1, 1, 1, 0.55); ctx.set_line_width(u * 0.006); ctx.stroke_preserve()
        ctx.set_source_rgba(0.18, 0.61, 0.49, 0.6); ctx.fill()
        # iris transitions
        idx = self.scenes.index(sc)
        r = None
        if idx > 0 and t < TRANS and sc.get("transition", "iris") == "iris":
            r = ease(t / TRANS)
        elif idx < len(self.scenes) - 1 and d - t < TRANS and self.scenes[idx + 1].get("transition", "iris") == "iris":
            r = ease((d - t) / TRANS)
        if r is not None and r < 1:
            maxr = math.hypot(W, H) / 2
            ctx.rectangle(0, 0, W, H); ctx.arc_negative(W / 2, H * 0.55, max(r * maxr, 1), math.tau, 0)
            ctx.set_source_rgba(0.12, 0.1, 0.2, 1); ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ctx.fill(); ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        # fade out at the end of long videos. Dec 13: no fade in from black any more: the first frame is what
        # people see while scrolling (TikTok, Shorts, Reels) and a black one made them scroll on; Shorts also end
        # without a fade so they loop cleanly.
        if not self.vertical and self.total - T < 0.5:
            ctx.rectangle(0, 0, W, H); ctx.set_source_rgba(0, 0, 0, 1 - (self.total - T) / 0.5); ctx.fill()

    def _props(self, ctx, props, t, d, ground, T, behind):
        u = self.u
        for pr in props:
            if bool(pr.get("behind", False)) != behind:
                continue
            if t < pr.get("start", 0) or t > pr.get("end", d):
                continue
            if pr.get("pop_at") is not None and t >= pr["pop_at"]:
                continue
            x = self._x(keyframes(pr.get("x", 0.5), t, d, 0.5))
            yv = pr.get("y")
            size = u * keyframes(pr.get("size"), t, d, 0.15)
            hb = pr.get("held_by")
            if hb and hb in getattr(self, "_held", {}):
                hx, hy, hs = self._held[hb]
                side = pr.get("hand", 1)
                if pr.get("type") == "balloon":
                    x, y = hx + side * hs * 0.55, hy - hs * 0.45 - size * 1.2
                else:
                    x, y = hx + side * hs * 0.55, hy - hs * 0.25
            elif yv is None:
                y = ground + u * keyframes(pr.get("ground_offset"), t, d, 0.0)
            else:
                y = keyframes(yv, t, d, 0.5) * self.H
            tl = t - pr.get("start", 0)
            m = pr.get("motion")
            if m == "bounce":
                y -= abs(math.sin(tl * 4)) * u * 0.12
            elif m == "float":
                y += math.sin(tl * 2) * u * 0.02
            elif m == "fall":
                y = min(ground, y + 0.5 * u * 2.5 * tl * tl)
            appear = max(0.02, min(1.0, tl / 0.2)) if pr.get("pop_in", True) else 1.0
            ctx.save()
            if appear < 1:
                ctx.translate(x, y); ctx.scale(appear, appear); ctx.translate(-x, -y)
            if m == "spin":
                ctx.translate(x, y - size * 0.5); ctx.rotate(tl * 4); ctx.translate(-x, -(y - size * 0.5))
            extra = {"label": pr.get("label", ""), "baby": pr.get("baby", False)}
            x2 = self._x(keyframes(pr.get("x", 0.5), min(d, t + 0.1), d, 0.5))
            extra["walking"] = abs(x2 - x) > self.u * 0.002
            extra["facing"] = pr.get("facing") or ((1 if x2 > x else -1) if extra["walking"] else (1 if x < self.W / 2 else -1))
            if pr.get("type") == "rainbow":
                extra["reveal"] = min(1.0, tl / pr.get("reveal_time", 1.5))
            draw.draw_prop(ctx, pr.get("type", "ball"), x, y, size, T, pr.get("color"), extra)
            ctx.restore()


def render(story, out_path, fmt="long", scene_range=None, size=None, crf=21):
    r = Renderer(story, fmt, scene_range, size)
    tmp = tempfile.mkdtemp()
    wav = os.path.join(tmp, "a.wav")
    r.soundtrack(wav)
    mastered = audio.master_loudness(wav) is not None  # Dec 10: two-pass loudness (YouTube level)
    W, H = r.W, r.H
    n = int(round(r.total * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-af", audio.MASTER_AF if mastered else "loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.8:level=disabled", "-shortest", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    for i in range(n):
        ctx.save(); ctx.set_source_rgb(1, 1, 1); ctx.paint(); ctx.restore()
        r.frame(ctx, i / FPS)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()
    return r.total


def still(story, T, path, fmt="long", size=None, scene_range=None, title=None):
    r = Renderer(story, fmt, scene_range, size)
    r.envs = {}
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, r.W, r.H)
    ctx = cairo.Context(surf)
    r.frame(ctx, T)
    if title:
        bubble_text(ctx, title, r.W * 0.5, r.H * 0.16, r.u * 0.16, "#FF4D4D", 1.0, max_w=r.W * 0.9)
    surf.write_to_png(path)


def contact_sheet(story, path, fmt="long", scene_range=None, cols=4):
    """One frame from the middle of every scene, for the Director's review."""
    r = Renderer(story, fmt, scene_range)
    r.envs = {}
    tw = 480 if fmt == "long" else 270
    th = int(tw * r.H / r.W)
    k = len(r.scenes)
    rows = math.ceil(k / cols)
    sheet = cairo.ImageSurface(cairo.FORMAT_ARGB32, tw * cols, th * rows)
    sctx = cairo.Context(sheet)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, r.W, r.H)
    for i, sc in enumerate(r.scenes):
        ctx = cairo.Context(surf)
        r.frame(ctx, sc["_t0"] + sc["duration"] * 0.55)
        sctx.save(); sctx.translate((i % cols) * tw, (i // cols) * th); sctx.scale(tw / r.W, th / r.H)
        sctx.set_source_surface(surf, 0, 0); sctx.paint(); sctx.restore()
        sctx.set_source_rgba(0, 0, 0, 0.6); sctx.rectangle((i % cols) * tw, (i // cols) * th, 40, 28); sctx.fill()
        sctx.set_source_rgba(1, 1, 1, 1); sctx.select_font_face("DejaVu Sans", 0, 1); sctx.set_font_size(18)
        sctx.move_to((i % cols) * tw + 8, (i // cols) * th + 21); sctx.show_text(str(i + 1))
    sheet.write_to_png(path)
