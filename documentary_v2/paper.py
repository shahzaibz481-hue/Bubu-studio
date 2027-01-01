"""Pages that a hand reads, points at and turns: a book, a letter, an account book, or an emergency list whose next page is empty."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

from documentary_v2 import flightdeck as C
from documentary_v2.scenes_story import area, smooth

W, H = .155, .215
INK = (28, 28, 34)


class Place:
    """Where the pages lie: `o` the middle of the spine, `tilt` how far they lean towards the reader."""

    def __init__(self, o: Any, tilt: float) -> None: self.o, self.a = Vector(o), math.radians(tilt)

    def at(self, u: float, v: float, lift: float = 0) -> Vector:
        """u: to the reader's right of the spine, v: up the page from its middle."""
        return self.o + Vector((-u, -v * math.cos(self.a), v * math.sin(self.a))) + Vector((0, math.sin(self.a), math.cos(self.a))) * lift


def printed(s: Any, name: str, draw: Any, paper: tuple[int, int, int] = (236, 231, 216)) -> Any:
    im = Image.new("RGB", (775, 1075), paper); draw(ImageDraw.Draw(im)); rng = np.random.default_rng(4); a = np.asarray(im).astype("f4") + rng.normal(0, 2.2, (1075, 775, 1)); file = Path(s.cache) / f"page_{name}.png"; file.parent.mkdir(parents=True, exist_ok=True); Image.fromarray(a.clip(0, 255).astype("u1")).save(file)
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; t = T.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(file)); b = T.nodes["Principled BSDF"]; T.links.new(t.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .75; return m


def index(d: Any) -> None:
    d.rectangle((40, 46, 735, 140), fill=(150, 22, 18)); d.text((66, 56), "EMERGENCY", font=C.F(60), fill=(245, 240, 228)); y = 190
    for t in ("ENGINE FIRE", "ONE ENGINE OUT", "ENGINE RESTART", "FUEL LEAK", "CABIN PRESSURE", "SMOKE IN CABIN"): d.text((56, y), t, font=C.F(50), fill=INK); d.line((56, y + 84, 720, y + 84), fill=(150, 145, 135), width=3); y += 132


def text(d: Any) -> None:
    """Printed lines, too small to be read: grey words of different lengths."""
    r = np.random.default_rng(9)
    for k in range(17):
        x = 70 if k % 6 else 110
        while x < (690 if k % 6 != 5 else 420): w = int(r.integers(22, 92)); d.rounded_rectangle((x, 84 + k * 56, min(700, x + w), 84 + k * 56 + 13), 4, fill=(96, 92, 88)); x += w + 16


def written(d: Any) -> None:
    """Lines by hand, as of a pen that is hardly lifted; no word can be read, because we do not know what was written."""
    r = np.random.default_rng(12)
    for k in range(14):
        x, y, end = 74.0, 130 + k * 66, 690 if k % 7 != 6 else 360
        while x < end:
            n = int(r.integers(3, 9)); pts = []
            for _ in range(n * 6): x += 2.6; pts.append((x, y + (13 if r.random() < .09 else 6.5) * math.sin(x * .52 + r.random()) - 4 * r.random()))
            d.line(pts, fill=(38, 42, 74), width=4, joint="curve"); x += 15


def sums(d: Any) -> None:
    """An account book: columns and rows with strokes instead of figures."""
    r = np.random.default_rng(5); [d.line((x, 60, x, 1010), fill=(170, 84, 76), width=3) for x in (120, 430, 560, 690)]
    for k in range(15):
        y = 100 + k * 61; d.line((50, y + 34, 725, y + 34), fill=(150, 165, 186), width=2); d.line([(140 + i * 3, y + 14 - 7 * math.sin(i * .6 + k) * r.random()) for i in range(int(r.integers(35, 85)))], fill=(42, 44, 70), width=4)
        for x in (450, 580): d.line([(x + i * 3, y + 14 - 9 * math.sin(i * 1.1 + k)) for i in range(int(r.integers(12, 30)))], fill=(42, 44, 70), width=4)


def steps(d: Any) -> None:
    d.text((56, 54), "NORMAL", font=C.F(56), fill=INK); [d.line((56, 190 + k * 62, 56 + (560 if k % 4 else 380), 190 + k * 62), fill=(120, 118, 116), width=9) for k in range(13)]


def blank(d: Any) -> None: [d.line((56, 150 + k * 66, 720, 150 + k * 66), fill=(205, 200, 188), width=2) for k in range(13)]


def leaf(s: Any, at: Place, mats: tuple[Any, Any], n: int = 14, m: int = 4) -> Any:
    """One leaf with two printed sides; the result turns it from the right (0) to the left (1)."""
    obs = []
    for side, mat in enumerate(mats):
        me = bpy.data.meshes.new("leaf"); f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; me.from_pydata([(0, 0, 0)] * ((n + 1) * (m + 1)), [], f if side == 0 else [q[::-1] for q in f]); uv = me.uv_layers.new()
        for l in me.loops: i, j = l.vertex_index % (n + 1), l.vertex_index // (n + 1); uv.data[l.index].uv = ((i / n) if side == 0 else 1 - i / n, j / m)
        me.materials.append(mat); me.polygons.foreach_set("use_smooth", [True] * len(f)); obs.append(s.link(bpy.data.objects.new("leaf", me)))

    def bend(k: float, lift: float = .004) -> None:
        co = []; a = math.pi * k; curl = 1.15 * math.sin(a)
        for j in range(m + 1):
            x = z = 0.0; row = [(0, 0)]; twist = .20 * math.sin(a) * (j / m)
            for i in range(n): th = min(math.pi, max(0, a - curl * (1 - (i + .5) / n) * .9 + curl * .10 + twist * (i / n))); x += math.cos(th) * W / n; z += math.sin(th) * W / n; row.append((x, z))
            co += [(x, (j / m - .5) * H, z) for x, z in row]
        for i, o in enumerate(obs): o.data.vertices.foreach_set("co", np.array([at.at(u, v, w + lift + (.0006 if i == 0 else 0) * (1 if k < .5 else -1)) for u, v, w in co], "f4").ravel()); o.data.update()
    return bend


def read(s: Any, at: Place, kind: str, who: str, seat: tuple[float, float], T: float, pilot: bool = False, turning: bool = True, x: float = 0.0) -> Any:
    """Lay the pages down and let a person read them. Returns the person. `T`: seconds; the leaf turns a little after the middle."""
    look = {"emergency": (index, steps, blank), "book": (text, text, text), "blank": (text, text, blank), "account": (sums, sums, sums), "letter": (written, written, blank)}[kind]; old = (226, 208, 172) if kind in ("letter", "account") else (236, 231, 216); front, left_, next_ = (printed(s, f"{kind}{i}", d, old) for i, d in enumerate(look)); back = printed(s, "back", blank, old)
    cover = s.mat("cover", (.10, .012, .012) if kind == "emergency" else (.10, .055, .025), rough=.5); edge = s.mat("edge", (.72, .69, .60), rough=.9)
    if kind == "letter": sheet = leaf(s, at, (front, back)); sheet(0.0, .003); turning = False
    else:
        c = s.mesh("cover", [tuple(at.at(u, v, -.012)) for u, v in ((-W - .008, -H / 2 - .008), (W + .008, -H / 2 - .008), (W + .008, H / 2 + .008), (-W - .008, H / 2 + .008))], [(0, 1, 2, 3)], cover); q = c.modifiers.new("t", "SOLIDIFY"); q.thickness, q.offset = .006, -1
        leaf(s, at, (back, left_))(1.0, -.001); leaf(s, at, (next_, next_))(0.0, -.001); turn = leaf(s, at, (front, back)); turn(0.0)
        for d in (-1, 1): s.mesh("stack", [tuple(at.at(d * u, v, w)) for w in (-.010, -.0022) for u, v in ((.002, -H / 2), (W, -H / 2), (W, H / 2), (.002, H / 2))], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], edge)
        if kind == "emergency":
            ring = s.mat("ring", (.6, .6, .6), rough=.25, metal=1); [s.path([tuple(at.at(.013 * math.cos(a), -H / 2 + H * (k + .5) / 7, .013 * math.sin(a) - .003)) for a in np.linspace(-.3, math.pi + .3, 12)], .0013, ring) for k in range(7)]
    t1 = T * .43; t2 = t1 + .75; turned = lambda t: smooth(min(1, max(0, (t - t1) / (t2 - t1))))
    if turning: s.on(lambda t, u: turn(turned(t)))
    hold = dict(at=tuple(at.at(-W - .045, -.095, -.066 if pilot else .012)), fingers=(-.55, -.75, .25) if pilot else (-.35, -.9, -.1), palm=(-.35, .25, .9) if pilot else (0, -.1, -1), curl=(18, 22, 14), thumb=(5, 5), elbow=(.36, 0, .72))
    line = lambda u, v, l=.008: dict(tip=tuple(at.at(u, v, l)), fingers=(.42, -.72, -.42), palm=(.15, -.35, -.9), elbow=(-.36, -.02, .80))
    def page(k: float) -> dict[str, Any]: a = math.pi * k; return dict(tip=tuple(at.at(W * .97 * math.cos(a), -.05, W * .97 * math.sin(a) + .012)), fingers=(.42 - .25 * k, -.70, -.40), palm=(.15 + .5 * math.sin(a), -.3, -.9), elbow=(-.34, -.02, .82))
    L = lambda r: dict(L=hold, R=r, lean=8, twist=0); down = lambda a, b, y0, y1, n=4: [(a + (b - a) * i / n, L(line(.040 + .022 * ((i * 7) % 3) / 2, y0 + (y1 - y0) * i / n))) for i in range(n + 1)]
    keys = [*down(0, t1 - .25, .055, -.045), (t1, L(page(.02))), *[(t1 + (t2 - t1) * k, L(page(smooth(k)))) for k in (.25, .5, .75)], (t2, L(page(.97))), (t2 + .3, L(line(.03, .05, .04))), *down(t2 + .6, max(t2 + .9, T), .045, -.02)] if turning else down(0, T, .06, -.06, 6)
    return C.Crew(s, who, x, keys, lambda t: {"feel": "worry", "turn": {"head": (30, 0, 0), "neck01": (10, 0, 0)}}, hip=seat, headset=pilot, dressed=pilot)
