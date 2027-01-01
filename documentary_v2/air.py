"""What fills a place: real light and small things in the air.
Light: eight measured photographs of the whole sky and of rooms (HDRI, Poly Haven, CC0; they come with Blender, nothing is fetched) light every scene and are
mirrored in metal and glass. The sky that the camera sees stays the film's own, so its hour still follows the words.
Particles: dust in the light of a room, sand behind what walks or drives in a desert, embers over a fire, and snowflakes only when the words let it snow."""
from __future__ import annotations

import functools
import math
import re
from pathlib import Path
from typing import Any

BY_HOUR = {"dawn": "sunrise", "day": "courtyard", "gold": "sunset", "dusk": "sunset", "night": "night"}
BY_LAND = {"forest": "forest", "room": "interior", "table": "interior", "museum": "studio"}
INSIDE = {"archive": "interior", "laboratory": "studio", "auction_room": "interior", "workshop": "interior", "mission_control": "studio", "factory": "studio"}
NOT_HERE = {"deep", "space", "mine"}          # no sky and no lamp of a room reaches these
CAVES = {"cave", "salt_mine", "pink_salt", "cave_jungle", "under_ice", "deep_sea", "diving_ball", "diamond", "spacecraft", "moon_ship", "drain"}
SNOWS = re.compile(r"\bsnowstorms?\b|\bblizzards?\b|\bsnowing\b|\bsnowfall\b|\bit snowed\b|\bsnow (?:fell|was falling|began to fall|falls)\b|\bfalling snow\b", re.I)


def light_of(shot: dict[str, Any]) -> str:
    """Which photograph lights this shot; empty: none fits."""
    p = shot.get("params") or {}; land = p.get("land", "") if shot["scene"] == "story_set" else ""
    if land in NOT_HERE or shot["scene"] in CAVES: return ""
    return BY_LAND.get(land) or INSIDE.get(shot["scene"]) or ("city" if land == "street" and p.get("sky") in (None, "day") else BY_HOUR.get(p.get("sky") or "gold", ""))


@functools.lru_cache(16)
def _file(name: str) -> str:
    import bpy
    p = Path(bpy.utils.system_resource("DATAFILES")) / "studiolights" / "world" / f"{name}.exr"; return str(p) if p.exists() else ""


def lit(s: Any) -> bool:
    """Put the photograph behind everything except the camera's own view. Its mean brightness is that of the scene's sky, and its sun is held down, because the scene has one already."""
    import bpy
    import numpy as np
    from documentary_v2 import scenes
    name = light_of(s.shot); w = s.scene.world
    if not name or not w or not w.use_nodes or not _file(name): return False
    T = w.node_tree; out = next((n for n in T.nodes if n.type == "OUTPUT_WORLD"), None)
    if not out or not out.inputs[0].links: return False
    img = bpy.data.images.load(_file(name), check_existing=True); px = np.empty(len(img.pixels), "f4"); img.pixels.foreach_get(px); rgb = px.reshape(-1, img.channels)[:, :3]; top = float(np.percentile(rgb.max(1), 99.3)); mean = float(np.clip(rgb, 0, top).mean()); inside = name in ("interior", "studio")
    if inside: want = .030
    else: _, _, _, _, zen, hor, _, strength = scenes.SKIES[getattr(s, "sky_name", "gold") if getattr(s, "sky_name", "gold") in scenes.SKIES else "gold"]; want = (sum(zen) + sum(hor)) / 6 * strength
    old = out.inputs[0].links[0].from_socket; new = T.nodes.new; env = new("ShaderNodeTexEnvironment"); env.image = img; co, mp = new("ShaderNodeTexCoord"), new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, (int(s.shot.get("seed", 0)) % 12) * math.pi / 6); T.links.new(co.outputs["Generated"], mp.inputs[0]); T.links.new(mp.outputs[0], env.inputs[0])
    low = new("ShaderNodeVectorMath"); low.operation = "MINIMUM"; low.inputs[1].default_value = (top,) * 3; T.links.new(env.outputs[0], low.inputs[0]); bg = new("ShaderNodeBackground"); T.links.new(low.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = want / max(1e-6, mean)
    ray = new("ShaderNodeLightPath"); sea = (s.shot.get("params") or {}).get("land") == "sea" or s.shot["scene"] in ("ocean_ship", "lifeboat", "ice_ship", "ship_deck", "airplane"); share = new("ShaderNodeMath"); share.operation = "MULTIPLY"; share.inputs[1].default_value = .6 if not inside else .8
    if sea: T.links.new(ray.outputs["Is Diffuse Ray"], share.inputs[0])          # water mirrors the sky that is seen above it
    else: no = new("ShaderNodeMath"); no.operation = "SUBTRACT"; no.inputs[0].default_value = 1; T.links.new(ray.outputs["Is Camera Ray"], no.inputs[1]); T.links.new(no.outputs[0], share.inputs[0])
    mix = new("ShaderNodeMixShader"); T.links.new(share.outputs[0], mix.inputs[0]); T.links.new(old, mix.inputs[1]); T.links.new(bg.outputs[0], mix.inputs[2]); T.links.new(mix.outputs[0], out.inputs[0]); return True


def _bits(s: Any, n: int, colour: tuple[float, float, float], glow: float, size: tuple[float, float], path: Any, rng: Any) -> None:
    """`n` small balls; `path(q, t)` gives the place of each (q: its own four random numbers), and how large it is there."""
    import bpy
    me = None; m = s.glow(f"airbit{colour[0]:.2f}", colour, glow)
    for _ in range(n):
        q = [rng.random() for _ in range(4)]; r = size[0] + (size[1] - size[0]) * rng.random() ** 2
        if me is None: o = s.ball((0, 0, -50), 1.0, m, 6); me = o.data
        else: o = s.link(bpy.data.objects.new("airbit", me))
        o.visible_shadow = False; o.visible_glossy = False

        def step(t: float, u: float, o: Any = o, q: Any = q, r: float = r) -> None: p, k = path(q, t); o.location = p; o.scale = (max(1e-5, r * k),) * 3
        s.on(step); step(0, 0)


def _view(s: Any) -> tuple[Any, Any, Any, Any]:
    from mathutils import Vector
    q = s.cam.rotation_quaternion; return s.cam.location.copy(), q @ Vector((0, 0, -1)), q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))


def motes(s: Any, rng: Any, reach: float) -> None:
    """Dust that hangs in the lamplight, seen only where the lens is near it."""
    eye, ahead, right, up = _view(s); k = reach / 3.2

    def path(q: list[float], t: float) -> tuple[Any, float]:
        d = reach * (.25 + .75 * q[0]); return eye + ahead * d + right * d * (1.3 * (q[1] - .5) + .020 * math.sin(.5 * t + 9 * q[3])) + up * d * (.8 * (q[2] - .5) + .012 * math.sin(.37 * t + 7 * q[0]) - .006 * t), .55 + .45 * math.sin(1.1 * t + 20 * q[3])
    _bits(s, 60, (1.0, .84, .62), .32, (.0007 * k, .0016 * k), path, rng)


def snowfall(s: Any, rng: Any, reach: float) -> None:
    eye, ahead, right, up = _view(s)

    def path(q: list[float], t: float) -> tuple[Any, float]:
        d = reach * (.12 + .88 * q[0]); fall = (q[2] + t * (1.5 + .7 * q[3]) / (1.2 * d)) % 1; p = eye + ahead * d + right * d * (1.5 * (q[1] - .5)); p.x += .5 * t * .8 + .12 * math.sin(1.7 * t + 9 * q[3]); p = p + up * d * (.62 - 1.2 * fall); return p, 1.0
    _bits(s, 420, (.86, .90, .97), .7, (.005, .012), path, rng)


def embers(s: Any, at: Any, size: float, rng: Any) -> None:
    """Glowing bits that the heat carries up from a fire."""
    def path(q: list[float], t: float) -> tuple[Any, float]:
        life = 1.6 + 1.6 * q[0]; k = (t / life + q[1]) % 1; a = math.tau * q[2]; w = size * (.25 + .7 * k); return (at.x + w * math.cos(a + 1.5 * k) + .3 * k * size, at.y + w * math.sin(a + 1.5 * k), at.z + size * 2.6 * k ** .8), 1 - k
    _bits(s, 60, (1.0, .32, .05), 9.0, (.006 * max(1, size * .6), .016 * max(1, size * .6)), path, rng)


DUSTS = {"desert": ((.78, .66, .52), (.90, .76, .58)), "field": ((.42, .37, .28), (.50, .44, .32)), "hills": ((.50, .44, .36), (.60, .52, .42)), "snow": ((.86, .88, .92), (.90, .92, .96)), "street": ((.40, .38, .35), (.48, .45, .41))}


def kicked(s: Any, things: list[Any], land: str, pace: float, size: tuple[float, float], rng: Any, strong: float = 1.0) -> None:
    """Dust that feet and wheels leave behind: each puff is born where the thing is at that moment, grows and fades."""
    import bpy
    from documentary_v2.cinema import _puffs
    if land not in DUSTS or not pace: return
    me = _puffs(s, *DUSTS[land]); w, l = size; s.scene.cycles.transparent_max_bounces = max(40, s.scene.cycles.transparent_max_bounces)
    for thing in things[:6]:
        home = thing.location.copy(); ahead = (math.sin(thing.rotation_euler.z), -math.cos(thing.rotation_euler.z))
        for i in range(16 if len(things) < 3 else 7):
            o = s.link(bpy.data.objects.new("kicked", me)); c = o.constraints.new("COPY_ROTATION"); c.target = s.cam; o.visible_shadow = False; life, ph, side, big = (1.0 if pace > 4 else 1.5) + .9 * rng.random(), rng.random(), rng.uniform(-.4, .4) * w, (.30 + .25 * rng.random()) * min(1.6, .45 * (w + .35 * l)) * (1.25 + .07 * pace)

            def step(t: float, u: float, o: Any = o, home: Any = home, ahead: Any = ahead, life: float = life, ph: float = ph, side: float = side, big: float = big) -> None:
                k = (t / life + ph) % 1; born = t - k * life; d = pace * born - l * .35; r = big * (.45 + 1.5 * k ** .6); o.location = (home.x + ahead[0] * d + ahead[1] * side, home.y + ahead[1] * d - ahead[0] * side, home.z + r * .32 + .25 * big * k); o.scale = (r * 1.5, r * .8, r); o.color = (1, 1, 1, min(.95, .55 + .06 * pace) * strong * math.sin(math.pi * min(1, k * 1.15)) if k < .87 else 0)
            s.on(step); step(0, 0)


def apply(s: Any, rng: Any, snow: float = 0) -> None:
    """Called for every finer picture, after its surfaces are done."""
    lit(s); land = (s.shot.get("params") or {}).get("land", ""); inside = land in ("room", "table", "museum") or s.shot["scene"] in INSIDE
    if inside: motes(s, rng, {"table": 1.6, "room": 5.0, "museum": 5.0}.get(land, 5.0))
    if snow and not inside and land not in NOT_HERE and s.shot["scene"] not in CAVES: snowfall(s, rng, 16)
