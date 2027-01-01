"""Animals of the large store (library.py) are still figures. Here they learn to walk, swim and fly: every point of the body is moved by rule, frame by frame.
The animal looks towards -y and stands on z = 0, in metres. `kind`: walk (four or two legs), hop, crawl (no legs to see), swim (the tail beats sideways), whale
(the tail beats up and down), flap (wings), pulse (jellyfish, octopus), idle (it only breathes and looks around). No bones are needed, so any model can do it."""
from __future__ import annotations

import math
from typing import Any

TAU = 2 * math.pi


def smooth(x: Any, a: float, b: float) -> Any:
    import numpy as np
    q = np.clip((x - a) / max(1e-9, b - a) if b > a else (a - x) / max(1e-9, a - b), 0, 1); return q * q * (3 - 2 * q)


class Body:
    """The measured body: where its legs are, how high they reach, and how each point follows them."""
    def __init__(self, v: Any, legs: int = 4) -> None:
        import numpy as np
        self.v = v; lo, hi = v.min(0), v.max(0); self.lo, self.hi = lo, hi; self.w, self.l, self.h = (hi - lo); x, y, z = v.T; self.s = np.clip((y - lo[1]) / max(1e-9, self.l), 0, 1)          # 0: the nose, 1: the tail
        feet = z < lo[2] + .10 * self.h; fy = y[feet]; self.two = legs == 2
        cut = float(np.median(y)) if self.two or not len(fy) else float(fy.min() + fy.max()) / 2; front = fy[fy < cut]; back = fy[fy >= cut]; self.yf = float(np.median(front)) if len(front) else cut; self.yb = float(np.median(back)) if len(back) else cut
        mid = (abs(y - (self.yf + self.yb) / 2) < .22 * max(.05 * self.l, self.yb - self.yf)) & (abs(x - (lo[0] + hi[0]) / 2) < .25 * self.w) if not self.two else np.zeros(len(v), bool)
        belly = float(np.percentile(z[mid], 3)) - lo[2] if mid.sum() > 12 else .42 * self.h; self.belly = min(belly, .62 * self.h) if belly > .12 * self.h else .30 * self.h; self.hip = self.belly * 1.45
        self.cx = float(np.median(x[feet])) if feet.any() else 0.0; self.fore = smooth(y, cut + .04 * self.l, cut - .04 * self.l) if not self.two else np.zeros(len(v)); side = .07 * self.w; self.left = smooth(x, self.cx - side, self.cx + side)
        self.hang = smooth(z, lo[2] + self.hip, lo[2] + self.belly * .72); reach = .30 * max(.2 * self.l, self.yb - self.yf) if not self.two else .5 * self.l          # how much a point belongs to a leg
        near = np.where(self.fore > .5, abs(y - self.yf), abs(y - self.yb)); self.hang = self.hang * np.where(z > lo[2] + self.belly, smooth(near, reach * 1.5, reach * .6), 1)
        self.knee = smooth(z, lo[2] + self.belly * .62, lo[2] + self.belly * .30)

    def walk(self, t: float, pace: float, phase: float, trot: bool) -> Any:
        import numpy as np
        v = self.v.copy(); x, y, z = self.v.T; leg = self.hip; swing = .40 if trot else .30; stride = 4 * leg * math.sin(swing); f = min(3.2, max(.25, pace / stride)); beat = TAU * (f * t + phase); z0 = self.lo[2]
        offsets = ((0, .5), (.5, 0)) if self.two or trot else ((0, .5), (.25, .75))          # (hind left, hind right), (fore left, fore right)
        for front, pair in enumerate(offsets):
            if self.two and front: break
            for side, off in enumerate(pair):
                much = self.hang * (self.fore if front else 1 - self.fore) * (self.left if side == 0 else 1 - self.left); a = beat + TAU * off; turn = swing * math.sin(a) * much; lift = max(0.0, math.cos(a)); py, pz = (self.yf if front else self.yb), z0 + self.hip          # the foot goes forward in the air and back on the ground
                c, s = np.cos(turn), np.sin(turn); dy, dz = y - py, z - pz; ny, nz = dy * c + dz * s, dz * c - dy * s; v[:, 1] += ny - dy; v[:, 2] += nz - dz
                bend = much * self.knee * lift; v[:, 1] += bend * leg * (.16 if trot else .10) * (1 if not front else 1); v[:, 2] += bend * leg * (.20 if trot else .12)
        v[:, 2] += (.035 if trot else .012) * leg * math.sin(2 * beat); sway = .010 * self.w * math.sin(beat) * (1 - self.hang); v[:, 0] += sway; self.look(v, t, phase, .5, f); return v

    def look(self, v: Any, t: float, phase: float, much: float = 1.0, f: float = 0) -> None:
        """Breathing, a nodding head and a tail that is never quite still."""
        x, y, z = self.v.T; head = smooth(self.s, .30, .02) * smooth(z, self.lo[2] + self.belly, self.lo[2] + self.belly + .25 * self.h); tail = smooth(self.s, .82, 1.0) * smooth(z, self.lo[2] + self.belly * .4, self.lo[2] + self.belly)
        v[:, 2] += head * self.h * (.022 * math.sin(TAU * 2 * f * t + phase) if f else .012 * math.sin(.9 * t + 5 * phase)); v[:, 0] += head * self.h * .030 * math.sin(.7 * t + 9 * phase) * much + tail * self.h * .05 * math.sin(2.3 * t + 7 * phase)
        if not f: import numpy as np; rib = np.exp(-((self.s - .5) / .18) ** 2) * smooth(z, self.lo[2] + self.belly * .8, self.lo[2] + self.belly * 1.2); v[:, 0] += rib * (x - self.cx) * .018 * math.sin(1.9 * t + phase)

    def hop(self, t: float, pace: float, phase: float) -> Any:
        v = self.v.copy(); f = 1.5; k = (f * t + phase) % 1; up = max(0.0, math.sin(math.pi * k / .62)) if k < .62 else 0; down = math.sin(math.pi * (k - .62) / .38) if k >= .62 else 0; v[:, 2] = self.lo[2] + (self.v[:, 2] - self.lo[2]) * (1 + .05 * up - .10 * down) + .30 * self.h * up; return v

    def crawl(self, t: float, pace: float, phase: float) -> Any:
        v = self.v.copy(); v[:, 0] += .035 * self.l * __import__("numpy").sin(TAU * (self.s * 1.1 - .55 * t + phase)) * (.35 + .65 * self.s); return v

    def swim(self, t: float, phase: float, axis: int = 0) -> Any:
        import numpy as np
        v = self.v.copy(); v[:, axis] += .085 * self.l * (.08 + self.s ** 2) * np.sin(TAU * (self.s * .75 - (.75 if axis == 0 else .45) * t + phase)); return v

    def flap(self, t: float, phase: float, slow: bool) -> Any:
        import numpy as np
        v = self.v.copy(); d = self.v[:, 0] - (self.lo[0] + self.hi[0]) / 2; r = abs(d); root = .10 * self.w; out = np.clip(r - root, 0, None); f = .45 if slow else 1.5; a = (.42 if slow else .55) * np.sin(TAU * (f * t + phase) - 1.3 * out / max(1e-6, self.w / 2)); v[:, 2] += out * np.sin(a); v[:, 0] = np.where(r > root, np.sign(d) * (root + out * np.cos(a)) + d * 0 + (self.lo[0] + self.hi[0]) / 2, self.v[:, 0]); v[:, 2] -= .03 * self.w * math.sin(TAU * (f * t + phase)); return v

    def pulse(self, t: float, phase: float) -> Any:
        import numpy as np
        v = self.v.copy(); q = (self.v[:, 2] - self.lo[2]) / max(1e-9, self.h); k = 1 + .10 * np.sin(TAU * (.45 * t + phase) + 2.2 * (1 - q)) * (.35 + .65 * (1 - q)); c = (self.lo + self.hi) / 2
        for i in (0, 1): v[:, i] = c[i] + (self.v[:, i] - c[i]) * k
        v[:, 2] += .03 * self.h * np.sin(TAU * (.45 * t + phase)); return v

    def idle(self, t: float, phase: float) -> Any: v = self.v.copy(); self.look(v, t, phase); return v


def enliven(s: Any, root: Any, objects: list[Any], kind: str, pace: float, phase: float, legs: int = 4) -> None:
    """Take the meshes as they stand, and let the scene move them."""
    import bpy
    import numpy as np
    bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); home = root.matrix_world.inverted(); parts, points = [], []
    for o in objects:
        if o.type != "MESH": continue
        e = o.evaluated_get(g); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=g); n = len(me.vertices)
        if not n: continue
        co = np.empty(n * 3, "f4"); me.vertices.foreach_get("co", co); M = np.array(home @ e.matrix_world, "f8"); new = bpy.data.objects.new(o.name + "_alive", me); bpy.context.scene.collection.objects.link(new); new.parent = root; new.matrix_parent_inverse.identity(); new.matrix_basis.identity()
        for p in me.polygons: p.use_smooth = p.use_smooth
        if np.linalg.det(M[:3, :3]) < 0: me.flip_normals()
        parts.append((me, n)); points.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    for o in objects: bpy.data.objects.remove(o)
    if not parts: return
    b = Body(np.concatenate(points), legs)

    def step(t: float, u: float) -> None:
        v = b.idle(t, phase) if kind == "idle" or kind in ("walk", "hop", "crawl") and not pace else b.walk(t, pace, phase, pace > 2.2 * math.sqrt(max(.2, b.hip))) if kind == "walk" else b.hop(t, pace, phase) if kind == "hop" else b.crawl(t, pace, phase) if kind == "crawl" else b.swim(t, phase, 2 if kind == "whale" else 0) if kind in ("swim", "whale") else b.flap(t, phase, kind == "glide") if kind in ("flap", "glide") else b.pulse(t, phase); i = 0
        for me, n in parts: me.vertices.foreach_set("co", v[i:i + n].astype("f4").ravel()); me.update(); i += n
    s.on(step); step(0, 0)
