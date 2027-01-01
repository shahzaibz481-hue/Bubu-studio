"""Scenes as a film crew would shoot them (the owner's yes to the Gimli sample, 1 January 2027): an airliner above real clouds, its
flight deck and captain, a hand that reads and turns pages, and a face that listens. Each has its own lens, light and action,
and does only what the sentence says: `params` carries that (see cutaways.py)."""
from __future__ import annotations

import math
from typing import Any

import bpy
from mathutils import Vector

from documentary_v2 import actors, airliner as air, drama, flightdeck as deck, paper
from documentary_v2.scenes import TAU
from documentary_v2.scenes_story import _studio, area, smooth

SIZE, SAMPLES = 60, 6          # per cent of the full size and light samples, as in the sample the owner approved
HOURS = {"gold": (1.0, (1, .64, .38), .17, 1.0), "day": (1.0, (1, .90, .78), .24, 2.4), "dusk": (.85, (1, .48, .24), .13, .5), "night": (.10, (.55, .70, 1), .008, 1.6)}          # sun, its colour, sky, height


def k(a: float, b: float, t: float) -> float: return smooth(min(1, max(0, (t - a) / max(1e-6, b - a))))


def shoot(s: Any, eyes: list, looks: list, lens: float, stop: float = 0, focus: Any = None, hand: float = .004, hits: Any = None, far: float = 2.5e5) -> None:
    """`lens` as it was on the upright sample; a wide film comes a third nearer."""
    drama.film(s, eyes, looks, lens / .74, stop, focus, hits, hand); s.cam.data.clip_end = far


def camera_ready(s: Any) -> None:
    """The renderer's settings of these scenes: few light samples, a good denoiser, blur where something moves."""
    c, r = s.scene.cycles, s.scene.render; c.samples, c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.sample_clamp_indirect, c.denoising_prefilter = SAMPLES, 4, 2, 2, 10, 6, "FAST"; s.scene.view_settings.exposure = 0


def above_clouds(s: Any) -> None:
    """The airliner. `cam` 0: it comes towards us; 1: it flies away into the light; 2: close to one engine. `stop`: the engine runs down during the shot."""
    camera_ready(s); cam = int(s.shot.get("cam", 0)) % 3; T = (s.frames - 1) / s.fps; sun, tone, sky, high = HOURS.get(s.p.get("sky", "gold"), HOURS["gold"]); az, el = ((-62, 12), (13, 4.6), (-38, 13))[cam]; night = s.p.get("sky") == "night"
    deck.world(s, el * high + (3.5 if cam == 1 else 0), az, sky, 5.2 * sun, tone); haze = (.012, .018, .035) if night else (.88, .60, .42) if cam == 1 and high < 2 else (.74, .66, .66)
    sea = air.sea(bpy, z=-2500, n=900, cx=8000 if cam == 2 else 0, mat=air.material(bpy, haze, 60000), seed=3 + int(s.shot.get("seed", 0)) % 5); plane, fans, _ = air.airliner(bpy, tuple(s.p.get("tail", (.36, .022, .02)))); dead = bool(s.p.get("stop")); t0 = min(.8, T * .2)
    bank = -1 if s.p.get("turn") == "left" else 1
    def fly(t: float, u: float) -> None:
        sea.location = (0, t * 235, 0); plane.rotation_euler = (math.radians(.8 * math.sin(t * .8) - (2.2 if cam == 1 else 0) - (2.5 * k(0, T, t) if dead and cam == 0 else 0)), math.radians(1.2 * math.sin(t * .6 + 1) + (bank * 1.4 * t if cam == 0 else 0)), 0)
        if dead and cam == 2: q = max(0, t - t0); spin = 44 * min(t, t0) + 42 * .5 * (1 - math.exp(-q / .5)) + 1.2 * q          # it runs down until single blades can be seen; then only the wind moves it
        else: spin = (2.4 if dead else 44) * t
        for f in fans: f.rotation_euler.y = spin
    s.on(fly)
    if cam == 1 and not night and high < 2: v = Vector((math.sin(math.radians(13)) * math.cos(.08), -math.cos(math.radians(13)) * math.cos(.08), math.sin(.08))) * 90000; s.ball(tuple(v), 760, s.glow("sunball", (1, .72, .38), 40), 32)
    if night: s.ball((-7.9 * 3.02, 31.9, 1.66), .16, s.glow("red", (1, .05, .03), 60), 10, plane); s.ball((7.9 * 3.02, 31.9, 1.66), .16, s.glow("green", (.05, 1, .25), 60), 10, plane)
    if cam == 0: shoot(s, [(-27, -46, 25), (-38, -34, 15)], [(-1, 17, -2), (-1, 18, -2)], 31 if s.portrait else 25, hand=.0012)
    elif cam == 1: shoot(s, [(-11, 58, 8.5), (-24, 128, 34)], [(-2, 18, 3.5), (2, 2, 11)], 31 if s.portrait else 25, hand=.001)
    else: area(s, (-11.5, 10.5, -.5), (-7.9, 17.3, -2.5), 900 * (.08 if night else 1), (1, .80, .62) if not night else (.6, .75, 1), 3.0); shoot(s, [(-11.9, 10.6, -1.2), (-10.1, 12.0, -2.0)], [(-7.7, 17.2, -2.3), (-7.85, 17.4, -2.5)], 34 if s.portrait else 27, 2.0, (-7.9, 17.2, -2.5), .0016, [(t0, .25)] if dead else None)


SCREENS = (("eng", 0), ("hsi", -1.06), ("adi", -1.06), ("hsi", 0), ("adi", 0), ("eicas", 0))


def cockpit(s: Any) -> None:
    """The flight deck. `cam` 0: the instruments, past the captain's arm; 1: the captain's face; 2: the book of emergencies on his knees; 3: his eyes.
    `black`: the screens go dark during the shot (or `dark`: they already are). `alarm`: warning lights. `feel`, `was`: his face."""
    camera_ready(s); cam = int(s.shot.get("cam", 0)) % 4; T = (s.frames - 1) / s.fps; p = s.p; night = p.get("sky") == "night"; sun, tone, sky, high = HOURS.get(p.get("sky", "gold"), HOURS["gold"]); alarm = bool(p.get("alarm")); deck.world(s, 13 * min(1.6, high), 58, sky, 4.0 * sun, tone); R = deck.room(s, failed=alarm)
    air.sea(bpy, z=-3000, n=600, mat=air.material(bpy, (.012, .018, .035) if night else (.62, .50, .50))); G = deck.GRIP; off = {key: -1.0 if p.get("dark") else T * (.22 + .62 * i / 5) if p.get("black") else 1e6 for i, key in enumerate(SCREENS)}; gone_at = -1.0 if p.get("dark") else T * .6 if p.get("black") else 1e6
    alive = lambda key, t: 0 if t > off[key] else 1 if t < off[key] - .22 else .25 if int(t * s.fps) % 2 else .9
    glow = area(s, (-.06, -.74, .92), (0, .08, 1.27), 3.2, (.55, .76, 1), .30); dome = area(s, (-.5, -.55, 1.64), (0, .1, 1.1), 5, (.72, .84, 1), .9); back = area(s, (-.3, 1.35, 1.74), (-.5, -.6, .8), 5, (1, .82, .62), .7); warn = area(s, (.12, -.62, 1.04), (0, .1, 1.25), 0, (1, .16, .06), .10)
    lit = lambda m, v: setattr(m.node_tree.nodes["Emission"].inputs[1], "default_value", v)
    def lights(t: float, u: float) -> None:
        v = 0.0
        for key in SCREENS: a = alive(key, t); R[key].default_value = 2.4 * a; v += a * (1.6 if key[1] == 0 else .3)
        blink = (1 if (t * 2.1) % 1 < .62 else .12) * alarm; gone = k(gone_at, gone_at + .3, t); glow.data.energy = .30 + 1.0 * v; lit(R["warn"], 9 * blink); lit(R["caut"], 5 * alarm); warn.data.energy = .55 * blink; [lit(m, 1.4 * (1 - .97 * gone)) for m in (*R["digits"], *R["over"])]; dome.data.energy = (5 - 1.6 * gone) * (.3 if night else 1); back.data.energy = (5 - 3.2 * gone) * (.3 if night else 1)
    s.on(lights); feel, was = (actors.FEELS[p.get(n, d)] for n, d in (("feel", "worry"), ("was", "calm"))); cut = min(1.1, T * .35); own = {"L": G(1), "R": G(-1)}; side = lambda t: {"feel": "worry" if alarm else "calm", "gaze": (12 * k(cut, cut + .5, t), -6), "turn": {"head": (6, 0, 22 * k(cut, cut + .6, t)), "neck01": (4, 0, 10 * k(cut, cut + .6, t))}}
    if cam == 0:
        reach = dict(at=(-.45, -.385, .845), fingers=(-.22, -.95, -.10), palm=(0, -.12, -1), elbow=(-.34, -.10, .76), curl=(22, 38, 20)); deck.Crew(s, "commander", 0, [(0, own), (T * .5, own), (T * .5 + .7, {"L": G(1), "R": reach, "lean": 10, "twist": 6})], lambda t: {"feel": "shock" if alarm else "calm", "turn": {"head": (6, 0, -12)}})
        shoot(s, [(-.56, .20, 1.34), (-.46, .06, 1.24)], [(-.20, -.86, .89), (-.24, -.86, .86)], 17 if s.portrait else 15, 3.2, (-.2, -.84, .85), .004, [(.02, .25)] if alarm else None); return
    if cam == 2:
        at = paper.Place((0.0, -.30, .735), 27); paper.read(s, at, "emergency" if alarm else "book", "commander", (.10, .56), T, pilot=True); area(s, (-.25, -.25, 1.45), tuple(at.o), 2.6, (1, .86, .68), .16); shoot(s, [(-.03, -.085, 1.16), (-.045, -.13, 1.09)], [(-.02, -.285, .74), (-.05, -.295, .745)], 24, 3.2, tuple(at.at(.06, 0)), .004); return
    def act(t: float) -> dict[str, Any]:
        q = k(cut, cut + .45, t); blink = max(0, 1 - abs(t - cut - .05) / .10); wander = math.sin(t * .8)
        return {"feel": actors.mix(was, feel, q), "gaze": ((-5 + 13 * q if cam == 3 else 5 - 14 * q) + 2 * wander, (-13 + 15 * q if cam == 3 else -8 + 6 * q)), "blink": blink if abs(t - cut) < .3 else None, "turn": {"head": (15 - 14 * q if cam == 3 else 6 - 4 * q, 1.5 * q, -4 + 8 * q + wander), "neck01": (7 - 6 * q if cam == 3 else 3, 0, 2 * q)}}
    a = deck.Crew(s, "commander", 0, [(0, {**own, "lean": 4})], act).a; cam == 1 and deck.Crew(s, "engineer", -1.06, [(0, own)], side, 3); s.update(0); h = Vector(a.place("head")); eye = lambda: Vector(a.place("head")) + Vector((0, -.10, .06))
    if cam == 1: shoot(s, [h + Vector((-.27, -.78, .01)), h + Vector((-.19, -.64, .04))], [h + Vector((-.005, 0, -.02)), h + Vector((-.01, 0, 0))], 31 if s.portrait else 27, 2.2, eye, .004)
    else: shoot(s, [h + Vector((.15, -.46, 0)), h + Vector((.11, -.40, .03))], [h + Vector((-.03, -.03, .012)), h + Vector((-.03, 0, .045))], 40 if s.portrait else 34, 2.0, eye, .004)


def reading(s: Any) -> None:
    """A table, a lamp and a hand on paper. `kind`: book, letter, account, blank (the next page is empty). `who`: whose hand. `old`: a candle instead of a lamp."""
    camera_ready(s); T = (s.frames - 1) / s.fps; p = s.p; kind = p.get("kind", "book"); _studio(s, (.008, .010, .014)); at = paper.Place((0, -.34, .775), 9); cam = int(s.shot.get("cam", 0)) % 2; wood = s.mat("table", (.16, .075, .032), rough=.42, vary=.35, scale=7, bump=.06)
    s.box((0, -.50, .735), (1.7, .95, .05), wood); s.box((0, -2.3, 1.2), (5, .1, 3), s.mat("wall", (.07, .065, .06), rough=.9)); rng = s.rng
    for i in range(3): b = s.box((.46 + .01 * i, -.60 + .012 * i, .782 + .036 * i), (.20, .28, .034), s.mat(f"old{i}", ((.16, .03, .025), (.03, .07, .11), (.12, .09, .04))[i], rough=.7)); b.rotation_euler.z = rng.uniform(-.2, .2)
    pen = s.cyl((-.30, -.42, .768), (-.24, -.56, .768), .0045, s.mat("pen", (.02, .02, .022), rough=.25), seg=10)
    light = (1, .62, .30) if p.get("old") else (1, .80, .58); glow = s.glow("flame", light, 30); s.ball((.36, -.86, 1.02), .018 if p.get("old") else .05, glow, 14)
    if p.get("old"): s.cyl((.36, -.86, .76), (.36, -.86, .99), .014, s.mat("wax", (.80, .74, .60), rough=.6), seg=16)
    key = area(s, (.34, -.78, 1.25), tuple(at.o), 7.0, light, .16); area(s, (-.9, -.2, 1.5), tuple(at.o), 3.2, (.45, .62, 1), .8); wob = .10 if p.get("old") else .0; s.on(lambda t, u: setattr(key.data, "energy", 7.0 * (1 + wob * math.sin(t * 9) * math.sin(t * 5.3))))
    paper.read(s, at, kind, p.get("who", "engineer"), (.14, .50), T, turning=kind in ("book", "blank", "account") and T > 2.4)
    eyes, looks = (([(-.03, -.06, 1.20), (-.05, -.12, 1.12)], [(-.02, -.33, .78), (-.05, -.335, .78)]) if cam == 0 else ([(-.42, -.70, .98), (-.33, -.64, .93)], [(-.03, -.34, .785), (-.05, -.335, .785)])); shoot(s, eyes, looks, 25 if s.portrait else 22, 2.8, tuple(at.at(.05, 0)), .004)


def face(s: Any) -> None:
    """A person alone with the news, near the lens: the feeling changes while we look. `cam` 0: head and shoulders; 1: the eyes. `behind`: room, outside, or dark (a place under a roof: only a little light far behind)."""
    camera_ready(s); p = s.p; cam = int(s.shot.get("cam", 0)) % 2; T = (s.frames - 1) / s.fps; out = p.get("behind") == "outside"; sky = p.get("sky", "gold"); rng = s.rng; left = -1 if p.get("left") else 1
    if out: s.sky(sky if sky in ("dawn", "day", "gold", "dusk", "night") else "gold"); s.grid(160, 160, 40, 40, s.mat("land", (.16, .13, .09), rough=1, vary=.3), lambda x, y: .9 * math.sin(x * .09 + 1) * math.cos(y * .07) - .5 - .02 * max(0, -y - 20), (0, -40, 0)); _sun = [o for o in bpy.data.objects if o.type == "LIGHT"]
    else:
        _studio(s, (.022, .024, .030)); area(s, (-left * .8, .9, 2.4), (-left * .5, 2.4, 1.4), 60, (1, .74, .48), .8); s.box((0, 2.6, 1.6), (7, .1, 4), s.mat("wall", tuple(p.get("wall", (.16, .13, .105))), rough=.9, vary=.45, scale=1.5))
        for i in range(0 if p.get("behind") == "dark" else 44): c = ((.20, .05, .03), (.05, .09, .12), (.16, .12, .06), (.07, .10, .06))[i % 4]; s.box((-2.4 + (i % 22) * .215 + rng.uniform(-.02, .02), 2.35, 1.30 + (i // 22) * .52), (.14, .22, rng.uniform(.28, .40)), s.mat(f"spine{i % 4}", c, rough=.8))
        for z in (1.09, 1.61) if p.get("behind") != "dark" else (): s.box((0, 2.35, z), (5.2, .30, .035), s.mat("shelf", (.12, .065, .03), rough=.6))
        for x, z, e in ((-left * 1.05, 1.80, 9), (left * 1.5, 1.45, 5)): s.ball((x, 1.9, z), .07, s.glow("lamp", (1, .66, .34), e), 16)
    feel, was = (actors.mix(actors.FEELS["calm"], actors.FEELS[p.get(n, "calm")], .62 if p.get(n) == "resolve" else .9) for n in ("feel", "was")); cut = min(1.1, T * .35); drop = p.get("feel") in ("worry", "fear")
    def act(t: float) -> dict[str, Any]:
        q = k(cut, cut + .55, t); blink = max(0, 1 - abs(t - cut) / .10); w = math.sin(t * .8)
        return {"pose": "standing01", "feel": actors.mix(was, feel, q), "gaze": (left * (16 - 13 * q) + 2 * w, -6 + (-2 if drop else 6) * q), "blink": blink if abs(t - cut) < .3 else None, "turn": {"neck01": (3 + (1 if drop else -2) * q, 0, left * (4 - 5 * q)), "head": (5 + (2 if drop else -4) * q, left * 2 * q, left * (9 - 13 * q) + w), "spine03": (1.2 * math.sin(t * .9), 0, left * 2 * q)}}
    a = actors.Actor(s, p.get("who", "engineer"), (0, 0, 0), 0, act); s.update(0); h = Vector(a.place("head")); eye = lambda: Vector(a.place("head")) + Vector((0, -.11, .06)); dim = {"night": .6, "dusk": .9}.get(sky, 1.25) if out else 1.35
    area(s, tuple(h + Vector((left * .95, -.75, .45))), tuple(h), 15 * dim, (1, .84, .66), .55); area(s, tuple(h + Vector((-left * 1.1, -.35, .05))), tuple(h), 6 * dim, (.50, .68, 1), .8); area(s, tuple(h + Vector((-left * .55, .95, .65))), tuple(h), 20 * dim, (.78, .88, 1), .45)
    if cam == 0: shoot(s, [h + Vector((left * .30, -.98, -.02)), h + Vector((left * .22, -.80, .02))], [h + Vector((-left * .05, 0, -.03)), h + Vector((-left * .04, 0, .0))], 31 if s.portrait else 27, 2.0, eye, .004, far=4000)
    else: shoot(s, [h + Vector((left * .17, -.52, .0)), h + Vector((left * .12, -.44, .03))], [h + Vector((-left * .03, -.03, .012)), h + Vector((-left * .03, 0, .04))], 40 if s.portrait else 33, 2.0, eye, .004, far=4000)


FILM: dict[str, Any] = {f.__name__: f for f in (above_clouds, cockpit, reading, face)}
