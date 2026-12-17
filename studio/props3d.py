"""Dec 15: the stories' things as real 3D models (ball, balloon, gift, apple, car ...). They were flat drawings on cards
standing between leafy trees and round children: the weakest part of every picture.

build(kind, colour) -> one Blender object in the same frame as the old picture card (render3d.PropCards): x to the right,
y up, z toward the viewer, standing on y = 0, the thing about half a unit high. None = no model: the drawn card is used."""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from draw import COLORS


class _Mesh:
    """Collects shapes with their materials into one mesh."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats, self.smooth = [], {}

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _tag(self, before, m, smooth):
        i = self.slot(m)
        new = [f for f in self.bm.faces if f not in before]
        for f in new:
            f.material_index = i
            f.smooth = smooth
        return new

    @staticmethod
    def _m(loc, scale=(1, 1, 1), rot=(0, 0, 0)):
        return Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1.0))

    def ball(self, loc, r, m, rot=(0, 0, 0), seg=28):
        r = (r, r, r) if isinstance(r, (int, float)) else r
        b = set(self.bm.faces)
        bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=seg // 2, radius=1.0, matrix=self._m(loc, r, rot))
        return self._tag(b, m, True)

    def box(self, loc, size, m, rot=(0, 0, 0), bevel=0.02):
        b = set(self.bm.faces)
        t = bmesh.new()
        bmesh.ops.create_cube(t, size=1.0, matrix=Matrix.Diagonal((*size, 1.0)))
        if bevel:
            bmesh.ops.bevel(t, geom=t.edges[:], offset=min(bevel, min(size) * 0.45), segments=3, affect="EDGES", profile=0.5)
        t.transform(self._m(loc, (1, 1, 1), rot))
        me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free()
        self.bm.from_mesh(me); bpy.data.meshes.remove(me)
        return self._tag(b, m, False)

    def cyl(self, loc, r, h, m, axis="y", r2=None, seg=28, rot=None):
        """A cylinder / cone, r at the low end, r2 at the high end of its axis."""
        b = set(self.bm.faces)
        rt = rot or {"y": (-math.pi / 2, 0, 0), "z": (0, 0, 0), "x": (0, math.pi / 2, 0)}[axis]
        bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=self._m(loc, (1, 1, 1), rt))
        new = self._tag(b, m, True)
        for f in new:
            if len(f.verts) > 4:
                f.smooth = False
        return new

    def prism(self, pts, z0, z1, m, smooth=False):
        """A flat outline (x, y) given a thickness."""
        b = set(self.bm.faces)
        a = [self.bm.verts.new((x, y, z0)) for x, y in pts]
        c = [self.bm.verts.new((x, y, z1)) for x, y in pts]
        self.bm.faces.new(c); self.bm.faces.new(a[::-1])
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            self.bm.faces.new((a[i], a[j], c[j], c[i]))
        return self._tag(b, m, smooth)

    def tube(self, pts, radii, m, seg=10):
        b = set(self.bm.faces)
        rings = []
        for i, p in enumerate(pts):
            d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            s = d.cross(Vector((0, 0, 1)))
            s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
            u = s.cross(d).normalized()
            rings.append([self.bm.verts.new(Vector(p) + (s * math.cos(a) + u * math.sin(a)) * radii[i])
                          for a in (k / seg * math.tau for k in range(seg))])
        for r0, r1 in zip(rings, rings[1:]):
            for k in range(seg):
                self.bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
        self.bm.faces.new(rings[0][::-1]); self.bm.faces.new(rings[-1])
        return self._tag(b, m, True)

    def done(self, name):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me); self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def _eyes(g, M, x, y, z, s=1.0, gap=0.05):
    for sd in (-1, 1):
        g.ball((x + sd * gap * s, y, z), (0.028 * s, 0.034 * s, 0.016 * s), M("#FFFFFF", 0.3), seg=14)
        g.ball((x + sd * gap * s + 0.004, y, z + 0.011 * s), (0.016 * s, 0.021 * s, 0.01 * s), M("#1E1E2A", 0.2), seg=12)


def _wheels(g, M, xs, y, r, w, z):
    for x in xs:
        for sd in (-1, 1):
            g.cyl((x, y, sd * z), r, w, M("#2E2E38", 0.7), axis="z")
            g.cyl((x, y, sd * (z + w / 2)), r * 0.5, 0.012, M("#E8ECF2", 0.35), axis="z", seg=18)


def ball(g, M, c):
    other = "#FFFFFF" if c.upper() != "#FFFFFF" else "#FF7EB6"
    a, b = M(c, 0.3, coat=0.6), M(other, 0.3, coat=0.6)
    tilt = Matrix.Rotation(0.45, 3, "Z") @ Matrix.Rotation(0.35, 3, "X")
    cen = Vector((0, 0.275, 0))
    faces = g.ball(tuple(cen), 0.255, a, rot=tilt.to_euler(), seg=36)
    ib = g.slot(b)
    inv = tilt.inverted()
    for f in faces:
        p = inv @ (f.calc_center_median() - cen)
        if abs(p.z) > 0.235 or int((math.atan2(p.y, p.x) / math.tau + 1) * 6) % 2:
            f.material_index = ib


def balloon(g, M, c):
    g.ball((0, 0.27, 0), (0.185, 0.215, 0.185), M(c, 0.12, coat=1.0))
    g.cyl((0, 0.045, 0), 0.03, 0.035, M(c, 0.3), r2=0.008, seg=14)
    pts = [(0.018 * math.sin(i * 0.9), 0.03 - i * 0.045, 0.0) for i in range(11)]
    g.tube(pts, [0.005] * 11, M("#FFFFFF", 0.6), seg=6)


def gift(g, M, c):
    rib = "#FFD21F" if c.upper() not in ("#FFD93B", "#FFD21F") else "#FF4F9A"
    g.box((0, 0.2, 0), (0.44, 0.36, 0.4), M(c, 0.45), bevel=0.025)
    g.box((0, 0.375, 0), (0.47, 0.08, 0.43), M(c, 0.45), bevel=0.02)
    R = M(rib, 0.35, coat=0.4)
    g.box((0, 0.21, 0), (0.085, 0.412, 0.442), R, bevel=0.008)
    g.box((0, 0.21, 0), (0.482, 0.412, 0.08), R, bevel=0.008)
    for s in (-1, 1):
        g.ball((s * 0.085, 0.465, 0.01), (0.095, 0.05, 0.05), R, rot=(0, 0, s * 0.35), seg=18)
        g.box((s * 0.07, 0.4, 0.16), (0.05, 0.012, 0.15), R, rot=(0.35, s * 0.35, 0), bevel=0.004)
    g.ball((0, 0.45, 0.015), 0.04, R, seg=14)


def apple(g, M, c):
    c = "#86C232" if c.upper() == "#4CD964" else c  # a green apple, not a mint one
    cen = Vector((0, 0.235, 0))
    for f in g.ball(tuple(cen), (0.225, 0.21, 0.225), M(c, 0.25, coat=0.5), rot=(math.pi / 2, 0, 0), seg=32):
        for v in f.verts:
            v.tag = True
    for v in g.bm.verts:
        if v.tag:
            r = math.hypot(v.co.x, v.co.z)
            if v.co.y > cen.y:
                v.co.y -= 0.075 * math.exp(-(r / 0.07) ** 2)
            else:
                v.co.x *= 1 - 0.45 * (cen.y - v.co.y); v.co.z *= 1 - 0.45 * (cen.y - v.co.y)
            v.tag = False
    g.tube([(0, 0.37, 0), (0.008, 0.43, 0), (0.028, 0.485, 0)], [0.011, 0.01, 0.014], M("#6B4226", 0.8))
    g.ball((0.085, 0.455, 0.0), (0.07, 0.012, 0.034), M("#4DB848", 0.5), rot=(0.3, 0, 0.35), seg=16)


def orange_fruit(g, M, c):
    g.ball((0, 0.225, 0), (0.215, 0.205, 0.215), M("#FF9A1F", 0.42, coat=0.25), seg=32)
    g.ball((0, 0.43, 0), (0.028, 0.012, 0.028), M("#3E8F35", 0.7), seg=10)
    g.ball((0.07, 0.45, 0.01), (0.072, 0.011, 0.034), M("#4DB848", 0.5), rot=(0.3, 0, 0.3), seg=16)


def banana(g, M, c):
    n = 18
    pts, rad = [], []
    for i in range(n + 1):
        u = i / n
        a = math.radians(200 + 135 * u)
        pts.append((0.29 * math.cos(a), 0.36 + 0.3 * math.sin(a), 0))
        rad.append(0.058 * (math.sin(math.pi * (0.1 + 0.82 * u)) ** 0.55))
    g.tube(pts, rad, M("#FFD93B", 0.45), seg=12)
    g.ball(pts[0], 0.022, M("#7A5A2A", 0.8), seg=10)
    d = Vector(pts[-1]) - Vector(pts[-2])
    g.tube([pts[-1], tuple(Vector(pts[-1]) + d * 1.2)], [rad[-1] * 0.8, 0.016], M("#B79A2E", 0.7), seg=10)


def carrot(g, M, c):
    g.cyl((0, 0.215, 0), 0.012, 0.41, M("#FF8A1F", 0.5), r2=0.095)
    g.ball((0, 0.42, 0), (0.095, 0.035, 0.095), M("#FF8A1F", 0.5), seg=24)
    for y, r in ((0.16, 0.048), (0.25, 0.066), (0.34, 0.084)):
        g.cyl((0, y, 0), r * 0.97, 0.008, M("#E06F10", 0.6), seg=24)
    for dx, dz, h in ((0, 0, 0.2), (-0.05, 0.02, 0.17), (0.05, 0.02, 0.17), (0.0, 0.04, 0.15)):
        g.ball((dx * 1.2, 0.44 + h / 2, dz), (0.022, h / 2, 0.022), M("#4DB848", 0.6), rot=(dz * 4, 0, -dx * 7), seg=12)


def watermelon(g, M, c):
    def half(r):
        return [(r * math.cos(a), 0.29 + r * math.sin(a)) for a in (math.pi + math.pi * k / 28 for k in range(29))]
    g.prism(half(0.255), -0.05, 0.05, M("#2F9A3C", 0.4))
    g.prism(half(0.228), -0.054, 0.054, M("#EAF7D0", 0.5))
    g.prism(half(0.21), -0.058, 0.058, M("#FF4B5C", 0.45))
    for x, y in ((-0.12, 0.23), (-0.06, 0.19), (0.0, 0.235), (0.06, 0.185), (0.12, 0.23), (-0.01, 0.135)):
        g.ball((x, y, 0.06), (0.011, 0.018, 0.006), M("#2A1A1A", 0.3), seg=10)


def cake(g, M, c):
    icing = M("#FFFFFF", 0.4)
    g.cyl((0, 0.012, 0), 0.3, 0.02, M("#E8ECF2", 0.2, coat=0.6), seg=36)
    g.cyl((0, 0.11, 0), 0.245, 0.18, M("#FF9CC4", 0.6), seg=36)
    g.cyl((0, 0.21, 0), 0.252, 0.035, icing, seg=36)
    g.cyl((0, 0.275, 0), 0.16, 0.12, M("#FFE08A", 0.6), seg=32)
    g.cyl((0, 0.34, 0), 0.167, 0.03, icing, seg=32)
    for k in range(14):
        a = k / 14 * math.tau
        g.ball((0.235 * math.cos(a), 0.192 - 0.018 * (k % 2), 0.235 * math.sin(a)), (0.03, 0.035, 0.03), icing, seg=10)
    for k in range(7):
        a = k / 7 * math.tau
        g.ball((0.2 * math.cos(a), 0.245, 0.2 * math.sin(a)), 0.026, M("#E6243C", 0.25, coat=0.6), seg=12)
    for k, (x, z, cc) in enumerate(((-0.07, 0.02, "#3FA9F5"), (0.0, 0.05, "#FF4F9A"), (0.07, 0.02, "#4CD964"))):
        g.cyl((x, 0.4, z), 0.011, 0.1, M(cc, 0.5), seg=10)
        g.ball((x, 0.475, z), (0.013, 0.026, 0.013), M("#FFC83D", 0.5, emit=3.0), seg=10)


def ice_cream(g, M, c):
    g.cyl((0, 0.135, 0), 0.008, 0.26, M("#D99A4E", 0.8), r2=0.1, seg=24)
    for k in range(5):
        g.cyl((0, 0.06 + k * 0.045, 0), 0.018 + (0.06 + k * 0.045) * 0.335, 0.007, M("#B9772F", 0.8), seg=24)
    g.ball((-0.06, 0.31, 0), 0.088, M("#FF8FC0", 0.55), seg=22)
    g.ball((0.06, 0.31, 0), 0.088, M("#8BE0C4", 0.55), seg=22)
    g.ball((0, 0.31, 0.05), 0.07, M("#B98A5E", 0.55), seg=22)
    g.ball((0, 0.415, 0), 0.085, M("#FFE27A", 0.55), seg=22)
    g.ball((0.01, 0.51, 0), 0.028, M("#E6243C", 0.2, coat=0.8), seg=14)


def star(g, M, c):
    b = set(g.bm.faces)
    cy, R, r = 0.27, 0.26, 0.135
    rim = [((R if k % 2 == 0 else r) * math.sin(k / 10 * math.tau), cy + (R if k % 2 == 0 else r) * math.cos(k / 10 * math.tau)) for k in range(10)]
    fr = [g.bm.verts.new((x, y, 0.022)) for x, y in rim]
    bk = [g.bm.verts.new((x, y, -0.022)) for x, y in rim]
    f0, b0 = g.bm.verts.new((0, cy, 0.1)), g.bm.verts.new((0, cy, -0.1))
    for k in range(10):
        j = (k + 1) % 10
        g.bm.faces.new((f0, fr[j], fr[k])); g.bm.faces.new((b0, bk[k], bk[j])); g.bm.faces.new((fr[k], fr[j], bk[j], bk[k]))
    g._tag(b, M(c, 0.25, emit=0.35, coat=0.6), False)
    _eyes(g, M, 0, cy + 0.015, 0.085, 1.0, 0.055)
    g.tube([(0.035 * math.sin(a), cy - 0.045 - 0.02 * math.cos(a), 0.094) for a in (-1.1 + 0.275 * k for k in range(9))], [0.005] * 9, M("#7A2A2A", 0.5), seg=6)


def flower(g, M, c):
    P = M(c, 0.5)
    g.tube([(0, 0.0, 0), (0.012, 0.12, 0), (0.0, 0.24, 0), (0.0, 0.36, -0.01)], [0.013, 0.012, 0.011, 0.011], M("#3E9B35", 0.6))
    for s in (-1, 1):
        g.ball((s * 0.07, 0.12 + s * 0.02, 0), (0.075, 0.014, 0.03), M("#4DB848", 0.5), rot=(0.3, 0, s * 0.55), seg=14)
    for k in range(6):
        a = k / 6 * math.tau + 0.26
        g.ball((0.092 * math.cos(a), 0.385 + 0.092 * math.sin(a), 0.01), (0.07, 0.05, 0.022), P, rot=(0, 0, a), seg=18)
    g.ball((0, 0.385, 0.028), (0.052, 0.052, 0.03), M("#FFC61F" if c.upper() not in ("#FFD93B", "#FFD21F") else "#F27A1A", 0.6), seg=18)


def block(g, M, c):
    rot = (0.0, 0.5, 0.0)
    g.box((0, 0.21, 0), (0.36, 0.38, 0.36), M(c, 0.4, coat=0.3), rot=rot, bevel=0.035)
    R = Euler(rot).to_matrix()
    for n, s in (((0, 0, 1), (0.25, 0.26, 0.012)), ((-1, 0, 0), (0.012, 0.26, 0.25)), ((1, 0, 0), (0.012, 0.26, 0.25))):
        p = R @ (Vector(n) * 0.18)
        g.box((p.x, 0.21, p.z), s, M("#FFF6DC", 0.5), rot=rot, bevel=0.004)
        q = R @ (Vector(n) * 0.188)
        g.ball((q.x, 0.21, q.z), (0.075 if n[2] else 0.008, 0.075, 0.008 if n[2] else 0.075), M(c, 0.4), rot=rot, seg=20)


def crown(g, M, c):
    gold = M("#FFC928", 0.22, metal=0.35, coat=0.5)
    b = set(g.bm.faces)
    n, r = 40, 0.22
    lo, hi = [], []
    for k in range(n):
        a = k / n * math.tau
        h = 0.2 + 0.15 * (1 - abs(((k / n * 8) % 1) * 2 - 1)) ** 1.0
        lo.append(g.bm.verts.new((r * math.sin(a), 0.02, r * math.cos(a))))
        hi.append(g.bm.verts.new((r * 1.12 * math.sin(a), h, r * 1.12 * math.cos(a))))
    for k in range(n):
        j = (k + 1) % n
        g.bm.faces.new((lo[k], lo[j], hi[j], hi[k]))
    g._tag(b, gold, True)
    g.cyl((0, 0.045, 0), 0.232, 0.05, gold, seg=40)
    for k in range(8):
        a = (k + 0.5) / 8 * math.tau
        g.ball((r * 1.12 * math.sin(a), 0.36, r * 1.12 * math.cos(a)), 0.026, M("#FF7EB6", 0.2, coat=0.8), seg=12)
        g.ball((r * 1.07 * math.sin(a), 0.14, r * 1.07 * math.cos(a)), 0.026, M(("#E6243C", "#3FA9F5", "#4CD964")[k % 3], 0.15, coat=1.0), seg=12)


def kite(g, M, c):
    cy = 0.46
    pts = ((0, 0.68), (0.155, cy), (0, 0.24), (-0.155, cy))
    alt = "#FFD93B" if c.upper() != "#FFD93B" else "#FF7EB6"
    for k in range(4):
        tri = [(0, cy), pts[k], pts[(k + 1) % 4]]
        g.prism(tri, -0.006, 0.006, M(c if k % 2 else alt, 0.5))
    g.box((0, cy, 0.01), (0.012, 0.44, 0.012), M("#8A5530", 0.7), bevel=0)
    g.box((0, cy, 0.01), (0.31, 0.012, 0.012), M("#8A5530", 0.7), bevel=0)
    tail = [(0.03 * math.sin(k * 0.9), 0.24 - k * 0.025, 0) for k in range(10)]
    g.tube(tail, [0.004] * 10, M("#FFFFFF", 0.6), seg=6)
    for i, cc in ((2, "#FF4F9A"), (5, "#3FA9F5"), (8, "#4CD964")):
        x, y, _ = tail[i]
        for s in (-1, 1):
            g.ball((x + s * 0.02, y, 0), (0.022, 0.013, 0.008), M(cc, 0.5), seg=10)


GLASS = "#BFE9FF"


def car(g, M, c):
    B = M(c, 0.25, coat=0.7)
    g.box((0, 0.18, 0), (0.6, 0.15, 0.28), B, bevel=0.05)
    g.box((-0.01, 0.31, 0), (0.33, 0.17, 0.25), B, bevel=0.05)
    G = M(GLASS, 0.1, coat=1.0)
    for x in (-0.085, 0.065):
        g.box((x, 0.315, 0), (0.125, 0.1, 0.262), G, bevel=0.015)
    g.box((-0.01, 0.315, 0), (0.342, 0.1, 0.2), G, bevel=0.015)
    for z in (-0.08, 0.08):
        g.ball((0.295, 0.19, z), (0.02, 0.028, 0.028), M("#FFF3B0", 0.2, emit=0.6), seg=12)
        g.ball((-0.295, 0.19, z), (0.014, 0.022, 0.022), M("#E6243C", 0.2, emit=0.3), seg=12)
    g.box((0.3, 0.125, 0), (0.03, 0.035, 0.27), M("#E8ECF2", 0.3), bevel=0.01)
    _wheels(g, M, (-0.18, 0.18), 0.09, 0.085, 0.06, 0.125)


def bus(g, M, c):
    g.box((0, 0.24, 0), (0.75, 0.3, 0.3), M(c, 0.25, coat=0.6), bevel=0.05)
    G = M(GLASS, 0.1, coat=1.0)
    for k in range(4):
        g.box((-0.265 + k * 0.165, 0.295, 0), (0.125, 0.11, 0.308), G, bevel=0.015)
    g.box((0.37, 0.28, 0), (0.02, 0.14, 0.24), G, bevel=0.008)
    g.box((0, 0.19, 0), (0.755, 0.025, 0.306), M("#FFFFFF", 0.4), bevel=0.004)
    _wheels(g, M, (-0.23, 0.22), 0.08, 0.08, 0.06, 0.13)


def truck(g, M, c):
    g.box((-0.13, 0.235, 0), (0.47, 0.28, 0.3), M(c, 0.35, coat=0.4), bevel=0.025)
    g.box((0.24, 0.2, 0), (0.23, 0.22, 0.28), M("#FF9F2E" if c.upper() != "#FF9F2E" else "#3FA9F5", 0.25, coat=0.6), bevel=0.04)
    G = M(GLASS, 0.1, coat=1.0)
    g.box((0.26, 0.245, 0), (0.12, 0.085, 0.29), G, bevel=0.012)
    g.box((0.352, 0.245, 0), (0.014, 0.085, 0.22), G, bevel=0.006)
    g.box((0, 0.085, 0), (0.72, 0.03, 0.24), M("#3A3A46", 0.6), bevel=0.008)
    _wheels(g, M, (-0.25, 0.23), 0.075, 0.075, 0.06, 0.125)


def train(g, M, c):
    B = M(c, 0.25, coat=0.6)
    g.box((-0.1, 0.105, 0), (0.46, 0.06, 0.26), M("#3A3A46", 0.6), bevel=0.012)
    g.cyl((-0.02, 0.225, 0), 0.105, 0.28, B, axis="x", seg=30)
    g.box((-0.25, 0.28, 0), (0.17, 0.3, 0.25), B, bevel=0.025)
    g.box((-0.25, 0.44, 0), (0.22, 0.035, 0.3), M("#FFD93B", 0.4), bevel=0.012)
    g.box((-0.25, 0.335, 0), (0.1, 0.1, 0.258), M(GLASS, 0.1, coat=1.0), bevel=0.012)
    g.cyl((0.06, 0.375, 0), 0.028, 0.11, M("#3A3A46", 0.5), r2=0.042, seg=20)
    g.cyl((0.125, 0.225, 0), 0.085, 0.02, M("#FFD93B", 0.3), axis="x", seg=28)
    for x, y, r in ((0.07, 0.48, 0.04), (0.02, 0.55, 0.055), (-0.06, 0.62, 0.065)):
        g.ball((x, y, 0), r, M("#FFFFFF", 0.9, emit=0.25), seg=16)
    _wheels(g, M, (-0.25, -0.09, 0.06), 0.06, 0.06, 0.04, 0.12)
    W = M("#3FA9F5" if c.upper() != "#3FA9F5" else "#4CD964", 0.3, coat=0.5)
    g.box((0.285, 0.17, 0), (0.21, 0.15, 0.25), W, bevel=0.02)
    g.box((0.15, 0.1, 0), (0.08, 0.025, 0.04), M("#3A3A46", 0.6), bevel=0.005)
    _wheels(g, M, (0.22, 0.35), 0.055, 0.052, 0.04, 0.12)


def boat(g, M, c):
    b = set(g.bm.faces)
    rings = []
    for y, w, d in ((0.06, 0.18, 0.06), (0.13, 0.25, 0.1), (0.2, 0.31, 0.125), (0.2, 0.285, 0.105), (0.15, 0.25, 0.08)):
        rings.append([g.bm.verts.new((w * math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)), y + 0.03 * abs(math.cos(a)) ** 3, d * math.sin(a))) for a in (k / 32 * math.tau for k in range(32))])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(32):
            g.bm.faces.new((r0[k], r0[(k + 1) % 32], r1[(k + 1) % 32], r1[k]))
    g.bm.faces.new(rings[0][::-1]); g.bm.faces.new(rings[-1])
    g._tag(b, M(c, 0.3, coat=0.5), True)
    g.cyl((0, 0.35, 0), 0.012, 0.42, M("#8A5530", 0.7), seg=12)
    g.prism([(0.02, 0.22), (0.23, 0.22), (0.02, 0.54)], -0.006, 0.006, M("#FFFFFF", 0.6))
    g.prism([(-0.02, 0.22), (-0.15, 0.22), (-0.02, 0.48)], -0.006, 0.006, M("#FFD93B", 0.6))
    g.prism([(0.0, 0.55), (0.08, 0.575), (0.0, 0.6)], -0.004, 0.004, M("#FF4F9A", 0.5))
    g.cyl((0, 0.57, 0), 0.008, 0.06, M("#8A5530", 0.7), seg=8)


def plane(g, M, c):
    B, W = M(c, 0.25, coat=0.6), M("#3FA9F5" if c.upper() != "#3FA9F5" else "#FFD93B", 0.3, coat=0.4)
    g.ball((0, 0.21, 0), (0.35, 0.095, 0.095), B, seg=32)
    g.box((0.02, 0.2, 0), (0.15, 0.022, 0.74), W, rot=(0, -0.12, 0), bevel=0.01)
    g.box((-0.29, 0.245, 0), (0.08, 0.018, 0.28), W, bevel=0.008)
    g.prism([(-0.34, 0.22), (-0.22, 0.26), (-0.3, 0.4), (-0.37, 0.4)], -0.012, 0.012, W)
    for k in range(4):
        g.ball((-0.11 + k * 0.075, 0.235, 0.088), (0.02, 0.022, 0.01), M(GLASS, 0.1, coat=1.0), seg=12)
    g.ball((0.22, 0.25, 0), (0.075, 0.045, 0.066), M(GLASS, 0.1, coat=1.0), seg=18)
    g.ball((0.355, 0.21, 0), 0.028, M("#FFD93B", 0.3), seg=14)


def toybox(g, M, c):
    w = M(c, 0.5)
    g.box((0, 0.165, 0), (0.52, 0.31, 0.36), w, bevel=0.02)
    g.box((0, 0.345, 0), (0.56, 0.07, 0.4), M("#FFD93B" if c.upper() != "#FFD93B" else "#FF7EB6", 0.45), bevel=0.02)
    for x in (-0.2, 0.2):
        g.box((x, 0.19, 0), (0.05, 0.37, 0.41), M("#FFFFFF", 0.5), bevel=0.006)
    g.box((0, 0.3, 0.205), (0.07, 0.09, 0.02), M("#FFC928", 0.25, metal=0.3), bevel=0.008)
    # a star on the front
    pts = [((0.075 if k % 2 == 0 else 0.034) * math.sin(k / 10 * math.tau), 0.15 + (0.075 if k % 2 == 0 else 0.034) * math.cos(k / 10 * math.tau)) for k in range(10)]
    g.prism(pts[::-1], 0.178, 0.19, M("#FFFFFF", 0.5))


def xylophone(g, M, c):
    tilt = (-0.55, 0, 0)
    R = Euler(tilt).to_matrix()

    def at(x, y, z):
        v = R @ Vector((x, y, z))
        return (v.x, v.y + 0.2, v.z)
    for s in (-1, 1):
        g.box(at(0, s * 0.11, -0.03), (0.6, 0.035, 0.035), M("#A86B3C", 0.6), rot=(tilt[0], 0, -s * 0.11), bevel=0.01)
    for k, col in enumerate(("#FF4D4D", "#FF9F2E", "#FFD93B", "#4CD964", "#3FA9F5", "#A66CFF")):
        g.box(at(-0.24 + k * 0.096, 0, 0), (0.078, 0.38 - k * 0.04, 0.03), M(col, 0.5), rot=tilt, bevel=0.012)
    g.tube([at(0.02, 0.02, 0.06), at(0.2, 0.2, 0.2)], [0.009, 0.009], M("#A86B3C", 0.6))
    g.ball(at(0.02, 0.02, 0.06), 0.034, M("#FF4F9A", 0.3, coat=0.6), seg=16)


def yoyo(g, M, c):
    for z in (-0.045, 0.045):
        g.ball((0, 0.145, z), (0.14, 0.14, 0.036), M(c, 0.2, coat=0.8), seg=32)
    g.cyl((0, 0.145, 0), 0.05, 0.07, M("#FFFFFF", 0.4), axis="z")
    g.ball((0, 0.145, 0.074), (0.055, 0.055, 0.014), M("#FFFFFF", 0.3), seg=20)
    g.tube([(0.0, 0.16, 0), (0.01, 0.3, 0), (0.0, 0.42, 0), (0.0, 0.54, 0)], [0.006] * 4, M("#FFFFFF", 0.6), seg=6)
    for k in range(12):  # the loop for the finger
        a = k / 12 * math.tau
        g.ball((0.022 * math.sin(a), 0.565 + 0.022 * math.cos(a), 0), 0.006, M("#FFFFFF", 0.6), seg=8)


def sandcastle(g, M, c):
    """17 Dec: a sand castle (the beach stories): a keep, four towers with battlements, a door, shells, a flag."""
    sand, dark, deep = M("#F2C777", 0.95), M("#E2AE58", 0.95), M("#B9853C", 0.95)
    g.ball((0, 0.0, 0), (0.42, 0.045, 0.34), sand)
    g.box((0, 0.15, 0), (0.46, 0.24, 0.34), sand, bevel=0.03)
    for x in (-0.23, 0.23):
        for z in (-0.16, 0.16):
            g.cyl((x, 0.18, z), 0.095, 0.34, sand, r2=0.08)
            g.cyl((x, 0.36, z), 0.10, 0.04, dark)
            g.cyl((x, 0.45, z), 0.088, 0.15, dark, r2=0.004)
    g.cyl((0, 0.33, 0), 0.13, 0.26, sand, r2=0.11)
    for k in range(7):
        a = k / 7 * math.tau
        g.box((math.cos(a) * 0.105, 0.48, math.sin(a) * 0.105), (0.04, 0.05, 0.04), dark, bevel=0.008)
    for k in range(5):
        g.box((-0.14 + k * 0.07, 0.29, 0.155), (0.04, 0.05, 0.04), dark, bevel=0.008)
    g.box((0, 0.10, 0.172), (0.12, 0.15, 0.02), deep, bevel=0.008)
    g.ball((0, 0.175, 0.172), (0.06, 0.05, 0.011), deep)
    for x, col in ((-0.14, "#FF8FB0"), (0.14, "#8FD8FF")):
        g.ball((x, 0.14, 0.172), (0.035, 0.035, 0.02), M(col, 0.4), seg=14)
    g.cyl((0, 0.58, 0), 0.008, 0.26, M("#FFFFFF", 0.4), seg=10)
    g.prism([(0.005, 0.60), (0.005, 0.71), (0.15, 0.655)], -0.006, 0.006, M(c, 0.6))


def sandpile(g, M, c):
    """What a wave leaves of the castle."""
    sand, dark = M("#E9BB69", 0.95), M("#D9A552", 0.95)
    g.cyl((0, 0.05, 0), 0.40, 0.10, sand, r2=0.26)
    for x, y, z, r in ((-0.12, 0.10, 0.04, 0.17), (0.14, 0.09, 0.02, 0.15), (0.02, 0.12, -0.06, 0.15), (0.27, 0.04, 0.10, 0.08), (-0.28, 0.04, 0.10, 0.08)):
        g.ball((x, y, z), (r, r * 0.5, r * 0.85), sand if r > 0.15 else dark)
    g.cyl((0.16, 0.19, 0.08), 0.008, 0.18, M("#FFFFFF", 0.4), rot=(-math.pi / 2, 0.5, 0), seg=10)
    g.prism([(0.17, 0.20), (0.21, 0.28), (0.32, 0.20)], 0.08, 0.092, M(c, 0.6))


MODELS = {f.__name__: f for f in (ball, balloon, gift, apple, orange_fruit, banana, carrot, watermelon, cake, ice_cream,
                                  star, flower, block, crown, kite, toybox, xylophone, yoyo, car, bus, truck, train, boat, plane, sandcastle, sandpile)}


def build(kind, colour, mat):
    """mat: render3d.mat (shared, cached materials)."""
    f = MODELS.get(kind)
    if f is None:
        return None
    c = colour if str(colour or "").startswith("#") else COLORS.get(colour or "red", "#FF4D4D")
    g = _Mesh()

    def M(col, rough=0.5, **k):  # the things stand right under the key light: a little darker, or their colours burn out
        if not k.get("emit"):
            v = [int(col.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
            f_ = 0.92 if min(v) > 200 else 0.8
            col = "#%02X%02X%02X" % tuple(int(x * f_) for x in v)
        return mat(col, rough, **k)
    f(g, M, c)
    return g.done(f"prop3d_{kind}")
