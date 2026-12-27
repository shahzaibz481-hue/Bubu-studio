"""The two children as real solid 3D figures, made in our own code from the owner's model sheet (15 Dec 2026, owner: "har taraf
se photo hai, coding aisi karo ke animation real lage", no paid tools, no outside AI).

The outlines of the front, side and back pictures give every slice of the body its width and depth; the pictures
themselves are laid on the surface (front on the front, side on the sides, back on the back), so they look like the owner's
art from every side. build(key) -> list of parts: dict(name, v, f, uv (front/side/back per vertex), w (the three weights), bone...)."""
import math
import os

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(os.path.dirname(os.path.dirname(HERE)), "docs", "cast", "sheet")
ASSETS = os.path.join(HERE, "assets")
# heights (fraction from the top) of the same body points in the card picture and in the sheet's side / back pictures
LAND = {"mama": dict(card=(0, .225, .341, .672, .927, 1), side=(0, .221, .343, .650, .946, 1), back=(0, .221, .340, .650, .954, 1)),
        "munna": dict(card=(0, .037, .236, .363, .552, .838, .909, 1), side=(0, .069, .236, .346, .517, .769, .900, 1),
                      back=(0, .054, .236, .346, .517, .769, .896, 1))}
AXIS = {"mama": 250, "munna": 284}  # the body's axis in the side picture (pixels of 1400 a figure)
FACING = {"mama": -1, "munna": 1}   # the side picture looks left / right
# the head without ears and loose hair: (height, half width), fractions of the figure's height
# 23 Dec: Mama's skull narrower above the ears (.150 -> .136): the front picture's outline is the hair's, so the locks on top of it
# made a wide bowl over the ears; in the official picture his hair is full on top and short and close at the sides
HEAD = {"mama": ((0.0, 0.0), (.012, .058), (.03, .094), (.064, .122), (.114, .138), (.165, .136), (.215, .124), (.245, .115), (.276, .107), (.306, .086), (.328, .052), (.345, 0.0)),
        "munna": ((.035, 0.0), (.044, .066), (.055, .094), (.081, .124), (.122, .147), (.174, .154), (.226, .144), (.257, .126), (.298, .117), (.329, .096), (.352, .058), (.367, 0.0))}
JAW = {"mama": .331, "munna": .340}  # height of plain chin skin in the front pictures
HAIRPX = {"mama": (.42, 1 - .075), "munna": (.36, 1 - .115)}  # a plain hair-coloured spot of the front picture (u, v)
EAR = {"mama": dict(y=.252, x=.124, r=(.020, .024, .036), d=.058), "munna": dict(y=.266, x=.130, r=(.018, .022, .033), d=.040)}


def load(p):
    return np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255


RICH = {"munna": ((300, 348), 1.22, .97), "mama": ((200, 236), 1.14, .96)}  # hue range (degrees), saturation x, value x


def richer(a, key):
    """22 Dec: the dress's pink and the hoodie's blue as deep as in the official picture (the render came out paler: pink
    246/140/178 against the picture's 252/121/175, blue 15/102/210 against 8/80/200). Only strongly coloured pixels of that
    hue are touched: skin, lips, cheeks, white lace and hair stay as painted."""
    (h0, h1), ks, kv = RICH[key]
    rgb = np.clip(a[..., :3], 0, 1)
    mx, mn = rgb.max(-1), rgb.min(-1)
    c = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    safe = np.where(c > 1e-6, c, 1)
    h = np.where(mx == r, ((g - b) / safe) % 6, np.where(mx == g, (b - r) / safe + 2, (r - g) / safe + 4)) * 60
    s = np.where(mx > 1e-6, c / np.maximum(mx, 1e-6), 0)
    edge = 14.0
    k = np.clip((h - h0 + edge) / edge, 0, 1) * np.clip((h1 + edge - h) / edge, 0, 1) * np.clip((s - .18) / .15, 0, 1)
    s2 = np.clip(s * (1 + (ks - 1) * k), 0, 1)
    v2 = mx * (1 + (kv - 1) * k)
    # back to rgb keeping the hue: every channel keeps its place between min and max
    t = np.where(c[..., None] > 1e-6, (rgb - mn[..., None]) / safe[..., None], 0)
    mn2 = v2 * (1 - s2)
    out = a.copy()
    out[..., :3] = mn2[..., None] + t * (v2 - mn2)[..., None]
    return out


# 27 Dec: Mama's face, ears, neck and hands came out a dull grey-beige in the renders (cheek about 224/165/135, lightness .70)
# against the official picture's warm, glowing peach (253/192/163, lightness .82): the picture's own painted shading and the
# scene's shade fall on top of each other. Skin pixels get their darker tones lifted and a little more warmth; hair (dark),
# lips and cheeks (red), clothes (other hues) and the white T-shirt are not touched. Munna's skin already matches.
GLOW = {"mama": (float(os.environ.get("BUBU_GLOW_LIFT", ".35")), float(os.environ.get("BUBU_GLOW_SAT", "1.12"))), "munna": (0.0, 1.0)}


def skin_glow(a, key):
    """Lifts the shaded skin tones (value v -> 1 - (1 - v) * (1 - lift)) and warms them (saturation x), skin hues only."""
    lift, ks = GLOW.get(key, (0.0, 1.0))
    if lift <= 0 and ks == 1.0:
        return a
    rgb = np.clip(a[..., :3], 0, 1)
    mx, mn = rgb.max(-1), rgb.min(-1)
    c = mx - mn
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    safe = np.where(c > 1e-6, c, 1)
    h = np.where(mx == r, ((g - b) / safe) % 6, np.where(mx == g, (b - r) / safe + 2, (r - g) / safe + 4)) * 60
    s = np.where(mx > 1e-6, c / np.maximum(mx, 1e-6), 0)
    # skin: orange hues 14-40 degrees, not too strong a colour (hair is deep brown), bright enough (hair and brows are dark)
    k = np.clip((h - 8) / 8, 0, 1) * np.clip((46 - h) / 8, 0, 1) * np.clip((.70 - s) / .12, 0, 1) * np.clip((mx - .42) / .14, 0, 1)
    k *= np.clip((s - .06) / .08, 0, 1)  # (greys and whites stay as they are)
    v2 = mx + (1 - mx) * lift * k
    s2 = np.clip(s * (1 + (ks - 1) * k), 0, 1)
    t = np.where(c[..., None] > 1e-6, (rgb - mn[..., None]) / safe[..., None], 0)
    mn2 = v2 * (1 - s2)
    out = a.copy()
    out[..., :3] = mn2[..., None] + t * (v2 - mn2)[..., None]
    return out


def bleed(a, drop=None, rim=2):
    """Colours carried outward over the transparent part, so the surface never picks up the backdrop at an outline."""
    m = nd.binary_erosion(a[..., 3] > 0.9, iterations=rim)
    if drop is not None:  # things that do not belong to the surface (the hands that hang in front of the skirt)
        m &= ~drop
    _, (iy, ix) = nd.distance_transform_edt(~m, return_indices=True)
    rgb = a[iy, ix, :3]
    out = np.where(m[..., None], a[..., :3], nd.gaussian_filter(rgb, (3, 3, 0)))
    return out


def zmap(key, view, fy):
    L = LAND[key]
    return np.interp(fy, L["card"], L[view])


class Views:
    def __init__(self, key):
        self.key = key
        self.card = load(os.path.join(ASSETS, f"card_{key}_torso.png"))
        self.ch, self.cw = self.card.shape[0], self.card.shape[1]
        self.side, self.back = load(os.path.join(SHEET, f"{key}_side.png")), load(os.path.join(SHEET, f"{key}_back.png"))
        self.aspect = self.cw / self.ch

    def depth(self, fy, lo=None, hi=None):
        """(front, back) reach of the side picture at card height fy, in figure heights; forward = negative y."""
        m = self.side[..., 3] > 0.5
        out = []
        for q in np.atleast_1d(fy):
            r = int(np.clip(zmap(self.key, "side", q) * 1399, 0, 1399))
            xs = np.nonzero(m[r])[0]
            if not len(xs):
                out.append((0.0, 0.0)); continue
            d = (xs - AXIS[self.key]) * FACING[self.key] / 1400.0
            out.append((-d.max(), -d.min()))
        return np.array(out)

    def width(self, img, fy):
        m = img[..., 3] > 0.5
        out = []
        for q in np.atleast_1d(fy):
            xs = np.nonzero(m[int(np.clip(q * (m.shape[0] - 1), 0, m.shape[0] - 1))])[0]
            out.append(((xs.min() / self.cw - .5) * self.aspect, (xs.max() / self.cw - .5) * self.aspect) if len(xs) else (0, 0))
        return np.array(out)

    def uv(self, v):
        """Picture coordinates of points v (x, y, z) in the three views (u, v from the bottom left)."""
        fy = 1 - v[:, 2]
        F = np.stack([v[:, 0] / self.aspect + .5, 1 - fy], 1)
        sw, bw = self.side.shape[1], self.back.shape[1]
        S = np.stack([(AXIS[self.key] - v[:, 1] * FACING[self.key] * 1400) / sw, 1 - zmap(self.key, "side", fy)], 1)
        bx = np.nonzero((self.back[..., 3] > .5)[1100:1200].any(0))[0]
        B = np.stack([((bx.min() + bx.max()) / 2 - v[:, 0] * 1400) / bw, 1 - zmap(self.key, "back", fy)], 1)
        return F, S, B


def loft(zs, xc, a, yc, b, n=72, p=2.25):
    """Rings (superellipses) stacked from top to bottom, closed at both ends."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    X = np.sign(c) * np.abs(c) ** (2 / p)
    Y = np.sign(s) * np.abs(s) ** (2 / p)
    v = np.concatenate([np.stack([xc[i] + a[i] * X, yc[i] + b[i] * Y, np.full(n, zs[i])], 1) for i in range(len(zs))])
    f = []
    for i in range(len(zs) - 1):
        for j in range(n):
            k = (j + 1) % n
            f.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
    t, u = len(v), len(v) + 1
    v = np.concatenate([v, [[xc[0], yc[0], zs[0]], [xc[-1], yc[-1], zs[-1]]]])
    m = (len(zs) - 1) * n
    f += [(t, (j + 1) % n, j, j) for j in range(n)] + [(u, m + j, m + (j + 1) % n, m + (j + 1) % n) for j in range(n)]
    return v, [tuple(dict.fromkeys(q))[::-1] for q in f]  # wound so that the faces look outward


def puff(mask, aspect_w, step=3, flat=1.0, cap=None, smooth=6):
    """A flat outline blown up to a round body (arms, hands, the bow): thickest along its middle line."""
    m = nd.binary_fill_holes(mask)
    m = np.pad(m, 4)
    dt = nd.distance_transform_edt(m)
    R = nd.maximum_filter(dt, size=int(2 * dt.max()) | 1)
    R = nd.gaussian_filter(np.where(m, R, 0), 6) / np.maximum(1e-3, nd.gaussian_filter(m.astype(float), 6))
    # the local limb radius: the largest distance found within reach of this point
    loc = dt.copy()
    for _ in range(int(dt.max()) + 2):
        loc = np.where(m, np.maximum(loc, nd.maximum_filter(loc, 3) * (nd.maximum_filter(loc, 3) >= dt)), 0)
        if _ > 14:
            break
    R = np.maximum(dt, nd.gaussian_filter(loc, 3))
    if cap:
        R = np.minimum(R, cap)
    d = np.minimum(dt, R)
    h = flat * np.sqrt(np.maximum(0, d * (2 * R - d)))
    h = nd.gaussian_filter(h, 1.2) * (dt > 0)
    H, W = m.shape
    ys, xs = np.arange(0, H, step), np.arange(0, W, step)
    ok = m[np.ix_(ys, xs)]
    idx = -np.ones(ok.shape, int); idx[ok] = np.arange(ok.sum())
    gy, gx = np.meshgrid(ys, xs, indexing="ij")
    px, py, hh = gx[ok].astype(float), gy[ok].astype(float), h[np.ix_(ys, xs)][ok]
    nb = nd.binary_erosion(ok, structure=np.ones((3, 3)))  # rim points have no thickness
    hh = np.where(nb[ok], hh, 0)
    f = []
    q = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:]
    A, B_, C_, D = idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]
    n = len(px)
    f += list(zip(A, D, C_, B_)) + list(zip(A + n, B_ + n, C_ + n, D + n))
    P = np.concatenate([np.stack([px - 4, -hh, py - 4], 1), np.stack([px - 4, hh, py - 4], 1)])
    # one skin: the rim points of both halves are the same points; then smoothed (the outline comes in steps)
    rim = np.nonzero(~nb[ok])[0]
    to = np.arange(2 * n); to[rim + n] = rim
    f = [tuple(dict.fromkeys(int(to[t]) for t in k)) for k in f]
    f = [k for k in f if len(k) > 2]
    e = np.concatenate([np.array([(k[i], k[(i + 1) % len(k)]) for k in f for i in range(len(k))])])
    e = np.concatenate([e, e[:, ::-1]])
    deg = np.maximum(1, np.bincount(e[:, 0], minlength=2 * n))[:, None]
    for it in range(smooth):
        Q = np.stack([np.bincount(e[:, 0], P[e[:, 1], c], minlength=2 * n) for c in range(3)], 1) / deg
        k_ = .6 if it % 2 == 0 else -.5  # smooths without shrinking
        P = np.where(np.bincount(e[:, 0], minlength=2 * n)[:, None] > 0, P + k_ * (Q - P), P)
    return P, f


def _step(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def cloth(key, a):
    """The card picture with everything dropped that is not the dress / the hoodie and shirt."""
    hsv = np.asarray(Image.fromarray((a[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    h, s_, v_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    if key == "munna":
        bad = (v_ < 135) | ((h < 30) & (s_ > 45))
    else:
        bad = ((h < 30) | (h > 240)) & (s_ > 50) | ((v_ < 70) & (s_ < 120)) | ((h > 130) & (h < 175) & (s_ < 150) & (v_ < 150))
    return nd.binary_dilation(nd.binary_opening(bad, iterations=2), iterations=4)


def normals(v, f):
    n = np.zeros_like(v)
    for k in f:
        a, b, c = v[k[0]], v[k[1]], v[k[2]]
        w = np.cross(b - a, c - a)
        if len(k) == 4:
            w = w + np.cross(c - a, v[k[3]] - a)
        for i in k:
            n[i] += w
    return n / np.maximum(1e-9, np.linalg.norm(n, axis=1))[:, None]


def sm(x, s):
    return nd.gaussian_filter1d(np.asarray(x, float), s, mode="nearest")


_BUILT = {}


def build(key):
    """The figure's parts; worked out once per run (a render machine makes the day's seven videos one after the other)."""
    if key not in _BUILT:
        _BUILT[key] = _build(key)
    V, parts = _BUILT[key]
    return V, [dict(p) for p in parts]


def _build(key):
    V = Views(key)
    parts = []

    def add(name, v, f, views="FSB", tex=None, uv=None):
        n = normals(v, f)
        F, S, B = V.uv(v)
        if name in ("skirt", "trunk") or name.startswith("leg"):  # cloth: less stretching where the surface turns away
            c = (v[:, 0].max() + v[:, 0].min()) / 2
            for k_, y_ in enumerate(np.unique(np.round(v[:, 2], 5))):
                r = np.abs(v[:, 2] - y_) < 2e-5
                a_ = max(1e-4, np.abs(v[r, 0] - c).max())
                q = np.clip((v[r, 0] - c) / a_, -1, 1)
                q2 = (.55 * q + .45 * np.arcsin(q) / (np.pi / 2)) * .95
                F[r, 0] = (c + a_ * q2) / V.aspect + .5
                B[r, 0] = B[r, 0] + (q - q2) * a_ * 1400 / V.back.shape[1]
        if name == "hips":
            B[:, 1] = np.minimum(B[:, 1], 1 - zmap(key, "back", .705))  # (jeans all the way up, not the hoodie's blue)
            B[:, 0] = .5 + (B[:, 0] - .5) * .7  # (the hands hang beside the pockets in the back picture)
        w = np.stack([np.maximum(0, -n[:, 1]), np.abs(n[:, 0]) * 0.9, np.maximum(0, n[:, 1])], 1) ** 2.6
        w[:, 0] += .35 * np.abs(n[:, 2]) ** 2  # tops and soles: the front picture
        for i, k in enumerate("FSB"):
            if k not in views:
                w[:, i] = 0
        if name == "head":  # by the direction round the head: the face is the front picture's alone (the side picture's eye
            # must not show beside it), the side picture starts in front of the ear
            th = np.degrees(np.abs(np.arctan2(v[:, 0], -(v[:, 1] - V.ymid))))
            q_ = 1 - v[:, 2]
            more = (26 * (1 - _step(.235, .275, q_))) if key == "munna" else 22 * (1 - _step(.17, .21, q_))  # the fringe reaches further round
            f_ = 1 - _step(46 + more, 62 + more, th); b_ = _step(112, 140, th)
            # 17 Dec: the cheek goes on to the ear in the face's own skin (the side picture's cheek showed as a pale box)
            low = _step(.176, .196, q_) if key == "mama" else _step(.208, .230, q_)
            f_ = f_ * (1 - low) + (1 - _step(96, 112, th)) * low
            half = np.interp(q_, fy, np.maximum(a, .004))
            r_ = np.abs(v[:, 0]) / half
            r2 = np.where(r_ < .70, r_, .70 + .13 * (1 - (1 - np.clip((r_ - .70) / .30, 0, 1)) ** 2.3))
            F[:, 0] = .5 + (F[:, 0] - .5) * (1 + (r2 / np.maximum(r_, 1e-3) - 1) * low)
            top = _step(.06, .02, 1 - v[:, 2] - HEAD[key][0][0])
            w = np.stack([f_, (1 - f_) * (1 - b_), b_], 1) * (1 - .0 * top)[:, None]
            # under the chin: the jaw's own skin (the pictures have dark hair and shadow there)
            F[:, 0] = .5 + (F[:, 0] - .5) * (1 - .30 * _step(.285, .335, q_))
            F[:, 1] = np.maximum(F[:, 1], 1 - JAW[key])
            k = _step(.35, .8, -n[:, 2]) * _step(.28, .31, q_)
            nape = _step(80, 100, th) * k  # (under the back of the head: cheek skin, not the front picture's mouth)
            F[:, 0] = F[:, 0] * (1 - nape) + (.5 + np.clip(v[:, 0] * 2, -.03, .03) / V.aspect) * nape
            F[:, 1] = F[:, 1] * (1 - nape) + (1 - JAW[key] + .006) * nape
            w = w * (1 - k)[:, None] + np.array([1.0, 0, 0]) * k[:, None]
            # under the locks of hair: plain dark hair (the side and back pictures have a second bow and band there)
            hid = (th > 84) & (q_ < .225) if key == "munna" else (th > 95) & (q_ < .20)
            w[hid] = (1, 0, 0)
            F[hid] = HAIRPX[key]
        w = (w + 1e-6 * np.array([k in views for k in "FSB"])) 
        w /= w.sum(1)[:, None]
        parts.append(dict(name=name, v=v, f=f, uv=(uv if uv is not None else F, S, B), w=w, tex=tex))
    # ---- head
    H = np.array(HEAD[key])
    fy = np.linspace(H[0, 0], H[-1, 0], 64)
    # rings closer together at the round ends
    t = np.linspace(0, np.pi, 64); fy = H[0, 0] + (H[-1, 0] - H[0, 0]) * (1 - np.cos(t)) / 2
    a = np.interp(fy, H[:, 0], H[:, 1]); a = np.maximum(sm(a, 1.5), 0.0); a[0] = a[-1] = 0.002
    d = V.depth(np.clip(fy, H[0, 0] + .006, H[-1, 0] - .010))
    fr, bk = sm(d[:, 0], 4), sm(d[:, 1], 4)
    if key == "munna":  # behind her the long hair runs on: the skull itself is round
        bk = np.minimum(bk, np.interp(fy, (.035, .08, .16, .25, .32, .367), (.07, .125, .145, .13, .10, .05)))
    rnd = np.clip(a / max(a.max(), 1e-6) * 1.9, 0, 1) ** .9
    mid = (fr + bk) / 2
    b = (bk - fr) / 2 * rnd
    v, f = loft(1 - fy, np.zeros(64), a, mid, np.maximum(b, .002))
    hq = fy
    # a small nose
    ny, nr = (.262, .012) if key == "mama" else (.278, .011)
    g = np.exp(-((v[:, 0] / nr) ** 2 + ((1 - v[:, 2] - ny) / nr) ** 2)) * (v[:, 1] < mid.mean())
    v[:, 1] -= .012 * g
    V.ymid = float(np.median(mid))
    add("head", v, f)
    parts[-1]["ymid"] = V.ymid
    e = EAR[key]
    for sd in (-1, 1):
        u = np.linspace(0, np.pi, 14)
        zz = e["r"][2] * np.cos(u)
        v, f = loft(1 - e["y"] + zz, np.full(14, sd * e["x"]), np.maximum(e["r"][0] * np.sin(u), 1e-3), np.full(14, e["d"]), np.maximum(e["r"][1] * np.sin(u), 1e-3), n=20, p=2)
        add(f"ear{sd}", v, f, "FS")
    # real locks of hair over the round head (hair.py)
    ring = (np.maximum(b, .002), mid, a)

    def surf(th, q):
        th, q = np.broadcast_arrays(np.radians(np.asarray(th, float)), np.asarray(q, float))
        sn, cs, e = np.sin(th), np.cos(th), 2 / 2.25
        b_, m_, a_ = (np.interp(q, hq, k) for k in ring)
        return np.stack([a_ * np.sign(sn) * np.abs(sn) ** e, m_ - b_ * np.sign(cs) * np.abs(cs) ** e, 1 - q], -1)
    from . import hair
    band = None
    if key == "munna":
        band = hair.headband(surf, band_line(V))
        v, f, uv = hair.band_mesh(band)
        add("band", v, f, "F", tex="band", uv=uv)
        v, f, uv = flower(key)
        add("earrings", v, f, "F", tex="pearl", uv=uv)
    v, f, uv = hair.locks(key, surf, band)
    add("locks", v, f, "F", tex="locks", uv=uv)
    # ---- trunk
    fy = np.linspace(*((.335, .668) if key == "mama" else (.350, .560)), 40)
    wd = V.width(V.card, fy) if key == "mama" else None
    if key == "mama":
        a0 = np.interp(fy, (.335, .365, .40, .50, .60, .655, .676), (.060, .088, .112, .108, .112, .118, .112))
        d = V.depth(np.clip(fy, .372, .66)); fr, bk = sm(d[:, 0], 3), sm(d[:, 1], 3)
    else:
        a0 = np.interp(fy, (.350, .378, .41, .47, .56), (.038, .070, .098, .094, .096))
        fr = np.interp(fy, (.350, .40, .47, .56), (-.035, -.055, -.065, -.070)); bk = np.interp(fy, (.35, .40, .56), (.045, .06, .065))
    del wd
    v, f = loft(1 - fy, np.zeros(40), a0, (fr + bk) / 2, (bk - fr) / 2, p=2.6)
    if key == "mama":  # the white shirt ends a little above the hoodie's hem
        k_ = (1 - _step(.045, .062, np.abs(v[:, 0]))) * (v[:, 1] < 0)
        v[:, 2] = np.maximum(v[:, 2], (1 - .668) + .030 * k_)
        bb = float((bk - fr)[-6:].mean() / 2); bm = float((bk + fr)[-6:].mean() / 2)
        f = [q for q in f if len(v) - 1 not in q]  # open below: the jeans show there, not a blue lid
    add("trunk", v, f, "FB" if key == "mama" else "F", tex="cloth")  # (her back is under the hair: the front's cloth)
    if key == "mama":  # the seat of the jeans between the two legs
        # 20 Dec: with the picture's own front of the jeans (seams, fly), level with the legs; it was a plain patch that stood
        # out in front of them like a pair of shorts
        t = np.linspace(0, 1, 18)
        v, f = loft(1 - (.60 + .100 * t), np.zeros(18), np.interp(t, (0, .62, .86, 1), (.102, .104, .080, .030)), np.full(18, bm), np.interp(t, (0, .55, .86, 1), (bb - .013, bb - .011, bb - .016, bb - .030)), p=2.5)
        add("hips", v, f, "F", tex="jeansfront", uv=apose_uv(V, v))
    v, f = loft(1 - np.linspace(.32, .40, 6), np.zeros(6), np.array((.034, .038, .042, .042, .042, .042)), np.full(6, .0), np.full(6, .040), n=32, p=2)
    add("neck", v, f, "F")
    if key == "mama":  # 26 Dec: the hood lying round his neck, as in the official picture
        v, f, uv = hood()
        add("hood", v, f, "F", tex="hood", uv=uv)
    if key == "munna":
        fy = np.linspace(.545, .812, 36)
        wd = V.width(V.card, fy); d = V.depth(np.clip(fy, .56, .833))
        a0 = sm((wd[:, 1] - wd[:, 0]) / 2, 2); a0 = np.minimum(a0, np.interp(fy, (.545, .60, .70, .838), (.097, .135, .19, .232)))
        a0 = np.maximum.accumulate(a0); a0 = np.where(fy > .79, a0[fy <= .79][-1] + (fy - .79) * .10, a0)  # 20 Dec: an even round hem (the picture's hem is an arc: the sides came in to a point)
        v, f = loft(1 - fy, np.zeros(36), a0, np.interp(fy, (.545, .60, .838), (-.0025, .004, .012)), np.interp(fy, (.545, .575, .62, .70, .78, .838), (.066, .080, .104, .140, .166, .180)), p=2.1)  # 17 Dec: a bell in the side view too (it bulged in front)
        add("skirt", v, [q for q in f if len(v) - 1 not in q], "F", tex="cloth")  # open at the bottom
        v, f, uv = hem(a0[-1], float(np.interp(.812, (.60, .838), (.004, .012))), float(np.interp(.812, (.78, .838), (.166, .180))))
        add("skirt_lace", v, f, "F", tex="lace", uv=uv)
        # long hair: from behind the ears down the back
        fy = np.linspace(.10, .585, 56)
        bw = np.array([np.ptp(np.nonzero(V.back[int(zmap(key, "back", q) * 1399), :, 3] > .5)[0]) / 2800 for q in fy])
        hw = np.minimum(sm(bw, .8), np.interp(fy, (.10, .16, .25, .33, .42, .50, .55, .575, .585), (.10, .150, .182, .206, .226, .232, .21, .15, .06)))
        back = sm(-((np.array([np.nonzero(V.side[int(zmap(key, "side", q) * 1399), :, 3] > .5)[0].min() for q in fy]) - AXIS[key]) / 1400.0), 3)
        front = np.interp(fy, (.10, .25, .36, .45, .585), (.045, .035, .045, .062, .075))
        v, f = loft(1 - fy, np.zeros(56), hw, (front + back) / 2, np.maximum(.01, (back - front) / 2), p=2.3)
        v[:, 0] *= .93; v[:, 1] = .05 + (v[:, 1] - .05) * .88  # the dark inside of the hair: the locks lie round it
        v[:, 0] *= 1 - .25 * _step(.40, .50, 1 - v[:, 2]); v[:, 2] = np.maximum(v[:, 2], 1 - .50)
        add("hair", v, f, "F", tex="locks", uv=np.stack([.31 + .02 * np.sin(v[:, 0] * 90), np.full(len(v), .12)], 1))
    # ---- legs and shoes
    for i, sd in ((0, -1), (1, 1)):
        import json
        bx = json.load(open(os.path.join(ASSETS, "card_rig.json")))[key]["legs"][i]["box"]
        L = np.zeros((V.ch, V.cw, 4), np.float32)
        im = load(os.path.join(ASSETS, f"card_{key}_leg{i}.png"))
        oy, ox = round(bx[1] * V.ch), round(bx[0] * V.cw)
        L[oy:oy + im.shape[0], ox:ox + im.shape[1]] = im[:V.ch - oy, :V.cw - ox]
        top, cuff = (.63, .925) if key == "mama" else (.76, .912)
        fy = np.linspace(top, cuff, 34)
        wd = V.width(L, np.clip(fy, .70 if key == "mama" else .845, cuff - .004))
        xc, a0 = sm(wd.mean(1), 3), sm((wd[:, 1] - wd[:, 0]) / 2, 2)
        d = V.depth(np.clip(fy, .74 if key == "mama" else .85, cuff - .01)); yc, b0 = sm(d.mean(1), 4), sm((d[:, 1] - d[:, 0]) / 2, 3)
        b0 = np.minimum(b0, a0 * 1.25)
        if key == "mama":  # 20 Dec: inside the hoodie's hem the thighs are slimmer (denim came through the white stripes)
            k_ = 1 - .22 * (1 - _step(.655, .690, fy))
            xc, a0, b0 = xc * (1 - .06 * (1 - _step(.655, .690, fy))), a0 * k_, b0 * k_
        v, f = loft(1 - fy, xc, a0, yc, b0, n=40, p=2.2)
        add(f"leg{i}", v, f, "FSB" if key == "mama" else "FB", tex=f"leg{i}")  # (20 Dec: his trousers' own side picture: the front's rim was smeared round there)
        fy = np.concatenate([np.linspace(cuff - .012, .955, 12), np.linspace(.96, .992, 12)])
        wd = V.width(L, np.clip(fy, cuff + .004, .985)); d = V.depth(np.clip(fy, cuff + .004, .985))
        xc, a0 = sm(wd.mean(1), 2), sm((wd[:, 1] - wd[:, 0]) / 2, 1.5)
        fr, bk = sm(d[:, 0], 1.5), sm(d[:, 1], 1.5)
        v, f = loft(1 - fy, xc, a0, (fr + bk) / 2, (bk - fr) / 2, n=48, p=2.3)
        add(f"shoe{i}", v, f, "FSB", tex=f"leg{i}")
    # ---- arms (from the A-pose picture) and the bow
    A = arm_picture(key, V); K = 2
    P = int(0.2 * V.ch * K); off = (P, P // 4)
    body = np.zeros(A.shape[:2], bool)
    cm = nd.zoom(V.card[..., 3] > .5, 2, order=0)
    body[off[1]:off[1] + cm.shape[0], off[0]:off[0] + cm.shape[1]] = cm[:A.shape[0] - off[1], :A.shape[1] - off[0]]
    for i, sd in ((0, -1), (1, 1)):
        j = __import__("json").load(open(os.path.join(ASSETS, "card_rig.json")))[key]["sleeves"][i]["pivot"]
        sx, sy = off[0] + j[0] * V.cw * K, off[1] + j[1] * V.ch * K
        m = arm_mask(key, i, A, V, off, K)
        m = slim_cuff(m, arm_frame(key, i, V, off, K), key)
        pv, f = puff(m, None, step=4, smooth=30)
        x = ((pv[:, 0] - off[0]) / (V.cw * K) - .5) * V.aspect
        z = 1 - (pv[:, 2] - off[1]) / (V.ch * K)
        v = np.stack([x, pv[:, 1] / (V.ch * K), z], 1)
        uv = np.stack([pv[:, 0] / A.shape[1], 1 - pv[:, 2] / A.shape[0]], 1)
        shp = ((sx - off[0]) / (V.cw * K) * V.aspect - .5 * V.aspect, 1 - (sy - off[1]) / (V.ch * K))
        v = round_shoulder(v, np.array([shp[0], 0, shp[1]]))
        add(f"arm{i}", v, f, "F", tex="apose", uv=uv)
        parts[-1]["shoulder"] = shp
        if key == "munna":
            v, f, uv = frill(arm_frame(key, i, V, off, K), m, V, off, K)
            add(f"arm_lace{i}", v, f, "F", tex="lace", uv=uv)
    if key == "munna":
        c = V.card; hsv = np.asarray(Image.fromarray((c[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
        yy, xx = np.mgrid[0:V.ch, 0:V.cw]
        m = (c[..., 3] > .5) & (hsv[..., 0] > 215) & (hsv[..., 1] > 50) & (hsv[..., 2] > 130) & (xx < .40 * V.cw) & (yy < .215 * V.ch)
        m = nd.binary_closing(nd.binary_opening(m, iterations=1), iterations=3)
        lab, n = nd.label(m); m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))
        pv, f = puff(m, None, step=3, flat=1.0, smooth=24)
        uv = np.stack([pv[:, 0] / V.cw, 1 - pv[:, 2] / V.ch], 1)
        v = np.stack([(pv[:, 0] / V.cw - .5) * V.aspect, pv[:, 1] / V.ch - .094, 1 - pv[:, 2] / V.ch], 1)
        c_ = np.array([np.median(v[:, 0]), -.094, np.median(v[:, 2])])
        v = c_ + (v - c_) * 1.28 + np.array([-.006, 0, .006])  # 20 Dec: the big bow of the official picture
        add("bow", v, f, "F", uv=uv)
    return V, parts


def round_shoulder(v, s, r=.034, t0=-.030, t1=.085):
    """17 Dec: the cut end of the sleeve becomes a round shoulder: a ball of radius r round the joint that runs over into the
    sleeve's own shape (the thin cut end stood up as a spike when the arms came in)."""
    far = v[np.argsort(-np.linalg.norm(v - s, axis=1))[:40]].mean(0)
    d = (far - s) / np.linalg.norm(far - s)
    e = np.array([-d[2], 0, d[0]])  # across the arm, in the picture
    t, q, y = (v - s) @ d, (v - s) @ e, v[:, 1]
    lo = t.min()
    near = t < t1
    t = np.where(near, t1 + (t - t1) * (t1 - t0) / (t1 - lo), t)  # the end sits a little inside the chest
    bins = np.linspace(t0, t1, 15)
    mid = (bins[1:] + bins[:-1]) / 2
    c, hq, hy = [], [], []
    for i in range(14):
        k = (t >= bins[i]) & (t <= bins[i + 1])
        c.append((q[k].max() + q[k].min()) / 2); hq.append(np.ptp(q[k]) / 2); hy.append(np.ptp(y[k]) / 2)
    c, hq, hy = (np.interp(t, mid, sm(x, .8)) for x in (c, hq, hy))
    ball = r * np.sqrt(np.clip(1 - np.clip((t0 + r - t) / r, 0, 1) ** 2, 1e-4, 1))
    w = _step(.035, t1, t)
    q = np.where(near, q * w + np.clip((q - c) / np.maximum(hq, 1e-3), -1, 1) * ball * (1 - w), q)
    y = np.where(near, y * w + np.clip(y / np.maximum(hy, 1e-3), -1, 1) * ball * .95 * (1 - w), y)
    return s + t[:, None] * d + q[:, None] * e + np.stack([0 * y, y, 0 * y], 1)


def cheeks(key, img):
    """17 Dec: the outer cheeks of a face picture in one smooth skin, and above them plain hair: this part of the picture is
    stretched round to the ear (single rows of it showed as stripes there)."""
    h, w = img.shape[:2]
    whole, img = img, img[:int(.42 * h)]  # only the head
    H = np.array(HEAD[key])
    q = (np.arange(len(img)) / h)[:, None]
    a = np.maximum(np.interp(q[:, 0], H[:, 0], H[:, 1]), .004)[:, None]
    r = np.abs(np.arange(w) / w - .5)[None, :] * (w / h) / a
    rgb = img[..., :3]
    v, lum = rgb.max(2), rgb.min(2) / np.maximum(rgb.max(2), 1e-3)
    out = rgb.copy()
    y0 = .186 if key == "mama" else .220  # 20 Dec: higher: the real locks of hair.py end lower than this line (it showed as a straight edge)
    s = h * .022
    for pick, zone, sg in (((v > .80) & (lum > .52) & (r > .5) & (r < .86) & (q > y0 + .012) & (q < JAW[key] - .004), _step(y0 - .004, y0 + .010, q) * _step(.64, .78, r), s),
                           ((v < .45) & (r > .4) & (q < y0) & (q > .10), (1 - _step(y0 - .004, y0 + .010, q)) * _step(.76, .84, r) * _step(.13, .15, q), s * .6)):
        m = pick.astype(np.float32)[..., None]
        k = 4  # worked out small (the fill is smooth anyway)
        lo = cv2.resize(np.concatenate([rgb * m, m], 2), (w // k, len(img) // k), interpolation=cv2.INTER_AREA)
        lo = nd.gaussian_filter(lo, (sg / k, sg / k, 0)) + nd.gaussian_filter(lo, (sg * 4 / k, sg * 4 / k, 0)) * 1e-2
        fill = cv2.resize(lo[..., :3] / (lo[..., 3:] + 1e-6), (w, len(img)), interpolation=cv2.INTER_CUBIC)
        z = (zone * (q < JAW[key] + .02))[..., None]
        z = np.broadcast_to(z, fill.shape[:2] + (1,))
        out = out * (1 - z) + fill * z
    return np.concatenate([out, whole[len(img):, :, :3]])


def hood(n=48, m=16):
    """26 Dec: the boy's hood, fallen back and lying round his neck (the official picture shows a thick blue roll from the
    shoulders round the back of the neck, under the jaw; ours had only the hoodie's thin front edge, so the neck stood
    bare like a stalk). A soft tube along a U round the neck, open in front where the zip and the shirt are; its ends
    get thin and sink into the hoodie's front. -> vertices, faces, uv (u along the hood, v round the tube: 0 inside)."""
    s = np.linspace(-1, 1, n)
    ph = np.radians(142) * s                      # 0 = behind the neck
    cy, ax, ay = .036, .082, .068
    end = _step(.55, 1.0, np.abs(s))              # the two front ends
    cx_, cy_ = ax * np.sin(ph), cy + ay * np.cos(ph)
    cz = (1 - .346) + .016 * np.cos(ph / 2) ** 4 - .012 * end   # it stands up behind the neck, the ends lower
    rh = .028 * (1 - .50 * end)                   # thickness outward
    rv = .024 * (1 - .40 * end)                   # thickness up and down
    out = np.stack([np.sin(ph) * ay, np.cos(ph) * ax, np.zeros(n)], 1)
    out /= np.linalg.norm(out, axis=1)[:, None]
    th = np.linspace(0, 2 * np.pi, m, endpoint=False)
    V_, U_ = [], []
    for i in range(n):
        c = np.array([cx_[i], cy_[i], cz[i]])
        for t in th:
            # a flat-bottomed roll: it rests on the shoulders
            sv = np.sin(t); sv = sv if sv > 0 else .45 * sv
            V_.append(c + out[i] * rh[i] * np.cos(t) + np.array([0, 0, 1]) * rv[i] * sv)
            U_.append(((s[i] + 1) / 2, (1 - np.cos(t)) / 2))
    v = np.array(V_)
    f = []
    for i in range(n - 1):
        for j in range(m):
            k = (j + 1) % m
            f.append((i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j))
    a, b = len(v), len(v) + 1  # close both ends
    v = np.concatenate([v, [[cx_[0], cy_[0], cz[0]], [cx_[-1], cy_[-1], cz[-1]]]])
    U = np.concatenate([np.array(U_), [[0, .5], [1, .5]]])
    L = (n - 1) * m
    f += [(a, (j + 1) % m, j) for j in range(m)] + [(b, L + j, L + (j + 1) % m) for j in range(m)]
    # wound to look outward: check with the first quad
    q = f[0]; nrm = np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])
    if nrm @ (v[q[0]] - np.array([cx_[0], cy_[0], cz[0]])) < 0:
        f = [tuple(reversed(q)) for q in f]
    return v, f, U


def hood_picture(card, w=128, h=64):
    """The hood's cloth: the hoodie's own blue from the front picture, a deeper blue on the inside of the roll and a soft
    lighter crest (u along the hood, v round the roll: 0 and 1 inside, .5 outside)."""
    hsv = np.asarray(Image.fromarray((card[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    y = np.arange(card.shape[0])[:, None] / card.shape[0]
    m = (card[..., 3] > .9) & (hsv[..., 0] > 138) & (hsv[..., 0] < 180) & (hsv[..., 1] > 165) & (hsv[..., 2] > 60) & (y > .35) & (y < .62)
    c = np.median(card[m][:, :3], axis=0) if m.sum() > 50 else np.array([.06, .32, .80])
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    shade = .86 + .30 * np.sin(np.pi * v) ** 1.5           # the inside darker, the outside in full light
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.clip(c[None, None] * shade[..., None], 0, 1)
    return a


def flower(key):
    """The girl's little flower earrings (a gold bead, five white petals round a gold middle) -> vertices, faces, uv."""
    e = EAR[key]
    V_, F_, U_, k = [], [], [], 0

    def bead(c, r, col):
        nonlocal k
        u = np.linspace(0, np.pi, 7)
        v, f = loft(c[2] + r[2] * np.cos(u), np.full(7, c[0]), np.maximum(r[0] * np.sin(u), 1e-4), np.full(7, c[1]), np.maximum(r[1] * np.sin(u), 1e-4), n=10, p=2)
        V_.append(v); F_.extend(tuple(i + k for i in q) for q in f); U_.append(np.tile([[col, .5]], (len(v), 1))); k += len(v)
    for sd in (-1, 1):
        c = np.array([sd * (e["x"] + .010), e["d"] - .024, 1 - e["y"] - e["r"][2] - .004])
        bead(c + (0, 0, .009), (.0035,) * 3, .75)
        m = c - (0, 0, .011)
        for j in range(5):
            a = math.tau * j / 5 + math.pi / 2
            bead(m + np.array([.0078 * math.cos(a), 0, .0078 * math.sin(a)]), (.0058, .0035, .0058), .25)
        bead(m - (0, .003, 0), (.0045, .003, .0045), .75)
    return np.concatenate(V_), F_, np.concatenate(U_)


def band_line(V):
    """The painted headband in the girl's front picture, right half (the bow hides the other): [(x, height)]."""
    c = V.card
    hsv = np.asarray(Image.fromarray((c[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    m = (c[..., 3] > .5) & (hsv[..., 0] > 215) & (hsv[..., 1] > 50) & (hsv[..., 2] > 130)
    out = []
    for k in np.arange(.0, .135, .006):
        ys = np.nonzero(m[:int(.21 * V.ch), int((k / V.aspect + .5) * V.cw)])[0]
        if len(ys):
            out.append((k, float(np.median(ys)) / V.ch))
    return out


def apose_off(V, K=2):
    P = int(0.2 * V.ch * K)
    return P, P // 4


def apose_uv(V, v, K=2):
    """Where points of the standing figure are in the A-pose picture."""
    off = apose_off(V, K)
    A = Image.open(os.path.join(SHEET, f"{V.key}_apose.png")).size
    x, y = off[0] + (v[:, 0] / V.aspect + .5) * V.cw * K, off[1] + (1 - v[:, 2]) * V.ch * K
    return np.stack([x / A[0], 1 - y / A[1]], 1)


def arm_frame(key, i, V, off, K):
    """(shoulder, elbow, direction of the forearm, across it) in pixels of the A-pose picture."""
    import json
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
    import apose
    up, fo = apose.UP[key]
    s, a = json.load(open(os.path.join(ASSETS, "card_rig.json")))[key]["sleeves"][i]["pivot"], json.load(open(os.path.join(ASSETS, "card_arms.json")))[key][i]["elbow"]
    W, H = V.cw * K, V.ch * K
    g = math.radians(up) * (1 if i == 0 else -1)
    sh = np.array([off[0] + s[0] * W, off[1] + s[1] * H])
    e = np.array([(a[0] - s[0]) * W, (a[1] - s[1]) * H])
    e = sh + np.array([math.cos(g) * e[0] - math.sin(g) * e[1], math.sin(g) * e[0] + math.cos(g) * e[1]])
    far = {"munna": ((300, 1310), (1584, 1307)), "mama": ((40, 1279), (1513, 1278))}[key][i]
    d = (np.array(far, float) - e) / np.linalg.norm(np.array(far, float) - e)
    return sh, e, d, np.array([-d[1], d[0]])


SKIN_FROM = {"munna": -14, "mama": 8}  # along the forearm from the elbow (pixels of the A-pose picture): here the sleeve ends


def arm_picture(key, V, K=2):
    """20 Dec: the A-pose picture with clean arms: plain sleeve up to the cuff, then only skin (scraps of lace, backdrop and
    dark rims were smeared round the forearms and fingertips)."""
    A = load(os.path.join(SHEET, f"{key}_apose.png"))
    hsv = np.asarray(Image.fromarray((A[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    h, s_, v_ = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    solid_ = nd.binary_erosion(A[..., 3] > .9, iterations=5)
    skin = solid_ & (h < 30) & (s_ > 48) & (s_ < 150) & (v_ > (178 if key == "munna" else 160))
    skin = nd.binary_erosion(skin, iterations=2)
    pink = nd.binary_erosion(solid_ & (h > 215) & (s_ > 70) & (v_ > 190), iterations=2)
    yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]].astype(float)
    out, off = A.copy(), apose_off(V, K)
    for i in (0, 1):
        _, e, d, n = arm_frame(key, i, V, off, K)
        t, u = (xx - e[0]) * d[0] + (yy - e[1]) * d[1], (xx - e[0]) * n[0] + (yy - e[1]) * n[1]
        box = (np.abs(u) < 190) & (t < 360)
        fore = box & (t >= SKIN_FROM[key])
        jobs = [(fore, skin & box & (t > 34), 2.2)]
        if key == "munna":
            jobs.append((box & (t < SKIN_FROM[key]) & (t > -75), pink & box & (t < -24), 1.0))
        for zone, good, sg in jobs:
            _, (iy, ix) = nd.distance_transform_edt(~good, return_indices=True)
            fill = A[iy, ix, :3]
            soft = nd.gaussian_filter(fill, (sg * 3, sg * 3, 0))
            bad = nd.gaussian_filter((~good).astype(np.float32), 1.6)[..., None]
            z = zone & (A[..., 3] >= 0)
            out[..., :3] = np.where(z[..., None], A[..., :3] * (1 - bad) + soft * bad, out[..., :3])
            out[..., 3] = np.where(z, 1.0, out[..., 3])
    return out


def slim_cuff(m, fr, key):
    """The arm's outline without the flare and the scraps of the painted cuff: the sleeve narrows evenly to the forearm."""
    _, e, d, n = fr
    yy, xx = np.nonzero(m)
    t, u = (xx - e[0]) * d[0] + (yy - e[1]) * d[1], (xx - e[0]) * n[0] + (yy - e[1]) * n[1]

    def span(a, b):
        k = (t > a) & (t < b)
        return np.percentile(u[k], 2), np.percentile(u[k], 98)
    (l0, h0), (l1, h1) = span(-75, -50), span(78, 104)
    c0, w0, c1, w1 = (l0 + h0) / 2, (h0 - l0) / 2 * .94, (l1 + h1) / 2, (h1 - l1) / 2
    at = (-60, -15, 30, 90)
    c, w = np.interp(t, at, (c0, c0 * .8 + c1 * .2, c0 * .4 + c1 * .6, c1)), np.interp(t, at, (w0, w0 * .96, (w0 + w1) / 2, w1))
    bad = (t > -60) & (t < 90) & (np.abs(u - c) > w)
    if key == "mama":
        bad &= t > 0
    out = m.copy(); out[yy[bad], xx[bad]] = False
    return out


def frill(fr, m, V, off, K, n=72, rings=9):
    """The girl's white lace cuff as a real gathered frill round the end of the sleeve -> vertices, faces, uv (both sides)."""
    _, e, d, across = fr
    yy, xx = np.nonzero(m)
    t, u = (xx - e[0]) * d[0] + (yy - e[1]) * d[1], (xx - e[0]) * across[0] + (yy - e[1]) * across[1]
    k = (t > -40) & (t < -10)
    c, r = (np.percentile(u[k], 2) + np.percentile(u[k], 98)) / 2, np.ptp(np.percentile(u[k], (2, 98))) / 2
    px = 1 / (V.ch * K)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v, uv = [], []
    for j in range(rings):
        q = j / (rings - 1)
        wave = np.sin(a * 9) * (.015 + .060 * q ** 1.3)
        rad = r * (1.03 + .03 * np.sin(np.pi * min(1, q * 3)) + .24 * q ** 1.5 + wave)
        tt = -46 + 52 * q + 5.0 * q ** 3 * np.abs(np.sin(a * 13.5))  # the scalloped rim
        p = e + d * tt[:, None] + across * (c + rad * np.cos(a))[:, None]
        v.append(np.stack([((p[:, 0] - off[0]) / (V.cw * K) - .5) * V.aspect, rad * np.sin(a) * px, 1 - (p[:, 1] - off[1]) * px], 1))
        uv.append(np.stack([a / (2 * np.pi) * 3, np.full(n, .02 + .96 * q)], 1))
    v, uv = np.concatenate(v), np.concatenate(uv)
    uv[:, 0] = np.abs((uv[:, 0] + .5) % 1 - .5) * 2  # to and fro: no seam
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings - 1) for i in range(n)]
    return v, f, uv


def hem(a, yc, b, n=160, rings=7):
    """20 Dec: the lace hem of the dress as a real gathered frill (it was only painted on)."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / 2.1), np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / 2.1)
    v, uv = [], []
    for j in range(rings):
        q = j / (rings - 1)
        k = 1.012 + .030 * q + np.sin(t * 20) * .020 * q
        v.append(np.stack([a * k * c, yc + b * k * s, 1 - (.803 + .031 * q + .004 * q ** 3 * np.abs(np.sin(t * 30)))], 1))
        uv.append(np.stack([np.abs((t / (2 * np.pi) * 5 + .5) % 1 - .5) * 2, np.full(n, .02 + .96 * q)], 1))
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(rings - 1) for i in range(n)]
    return np.concatenate(v), f, np.concatenate(uv)


def lace(w=512, h=160):
    """White lace: a ribbon with a pink thread, two rows of little holes and petals (drawn here)."""
    z = 2
    im = np.ones((h * z, w * z, 3), np.float32) * np.array([1.0, .965, .975], np.float32)
    pink = (.965, .60, .77)
    for k in range(33):
        x = int((k + .5) * w * z / 32)
        cv2.circle(im, (x, int(.30 * h * z)), 5 * z // 2, pink, -1, cv2.LINE_AA)
        if k % 2 == 0:
            cv2.ellipse(im, (x, int(.84 * h * z)), (7 * z, 12 * z), 0, 180, 360, pink, 2 * z, cv2.LINE_AA)
            for a in (-40, 0, 40):
                cv2.ellipse(im, (x + int(a * .22 * z), int(.58 * h * z)), (2 * z, 7 * z), a * .7, 0, 360, pink, -1, cv2.LINE_AA)
    cv2.line(im, (0, int(.14 * h * z)), (w * z, int(.14 * h * z)), (.93, .42, .66), 4 * z, cv2.LINE_AA)
    im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    return np.concatenate([im, np.ones((h, w, 1), np.float32)], 2)[::-1]  # (v = 0 at the sleeve)


def jeans_front(V):
    """The front of the boy's jeans between the hoodie's hem and the legs, from the A-pose picture: only denim."""
    A = load(os.path.join(SHEET, f"{V.key}_apose.png"))
    hsv = np.asarray(Image.fromarray((A[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    off = apose_off(V)
    y = (np.arange(A.shape[0])[:, None] - off[1]) / (V.ch * 2)
    x = ((np.arange(A.shape[1])[None, :] - off[0]) / (V.cw * 2) - .5) * V.aspect
    ok = (A[..., 3] > .9) & (hsv[..., 1] < 165) & (hsv[..., 2] < 165) & (hsv[..., 2] > 45) & (hsv[..., 0] > 120) & (hsv[..., 0] < 170) & (y > .655) & (np.abs(x) < .085)
    ok &= (np.abs(x) < .030) | (y > .690)  # (beside the zip: shadow and the hem's threads)
    return bleed(A, ~nd.binary_opening(ok, iterations=1), rim=1)


def arm_mask(key, i, A, V, off, K):
    """The arm's outline in the A-pose picture: sleeve and forearm laid down the same way tools/apose.py does."""
    import json
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
    import apose
    up, fo = apose.UP[key]
    rig, arms = json.load(open(os.path.join(ASSETS, "card_rig.json")))[key], json.load(open(os.path.join(ASSETS, "card_arms.json")))[key]
    full = (A.shape[1], A.shape[0])
    W, H = V.cw * K, V.ch * K

    def put(n, b):
        im = Image.open(os.path.join(ASSETS, f"card_{key}_{n}.png")).convert("RGBA")
        l = Image.new("RGBA", full); l.paste(im.resize((im.width * K, im.height * K), Image.LANCZOS), (off[0] + round(b[0] * W), off[1] + round(b[1] * H)))
        return l
    s, a = rig["sleeves"][i], arms[i]
    sg = -1 if i == 0 else 1
    f = put(f"arm{i}", a["box"]).rotate(sg * fo, center=(off[0] + a["elbow"][0] * W, off[1] + a["elbow"][1] * H))
    f.alpha_composite(put(f"sleeve{i}", s["box"]))
    f = f.rotate(sg * up, center=(off[0] + s["pivot"][0] * W, off[1] + s["pivot"][1] * H))
    m = np.asarray(f)[..., 3] > 128
    m = nd.binary_opening(nd.binary_closing(np.pad(m, 12), iterations=6)[12:-12, 12:-12], iterations=3)
    lab, n = nd.label(m)
    return lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))


def hands(a, y0):
    """Skin-coloured pixels below row y0 (fraction): the hanging hands and forearms in the sheet's side and back pictures."""
    hsv = np.asarray(Image.fromarray((a[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    yy = np.arange(a.shape[0])[:, None] / a.shape[0]
    m = ((hsv[..., 0] < 24) | (hsv[..., 0] > 246)) & (hsv[..., 1] > 45) & (hsv[..., 1] < 170) & (hsv[..., 2] > 130) & (yy > y0) & (yy < .88)
    return nd.binary_dilation(nd.binary_opening(m, iterations=3), iterations=12)


def no_eye(key, a):
    """The side picture without its own eye, brow and mouth (the front picture has them already): plain cheek there."""
    a = a.copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = (xx - AXIS[key]) * FACING[key] / 1400
    y = yy / h
    cheek = a[(d > 0) & (d < .05) & (y > .27) & (y < .30) & (a[..., 3] > .9)][:, :3]
    skin = np.median(cheek[(cheek[:, 0] > .75)], axis=0)
    e0 = .040 if key == "munna" else .026  # (the hair at the temple stays)
    k = _step(e0, e0 + .012, d) * _step(.188, .205, y) * (1 - _step(.335, .345, y))
    a[..., :3] = a[..., :3] * (1 - k[..., None]) + skin * k[..., None]
    return a


def same_blue(a, ref):
    """20 Dec: the hoodie's blue in the sheet's back picture (more violet) brought to the blue of the front picture."""
    def blue(x, sat, hue):
        hsv = np.asarray(Image.fromarray((x[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
        y = np.arange(x.shape[0])[:, None] / x.shape[0]
        return (x[..., 3] > .9) & (hsv[..., 0] > 138) & (hsv[..., 0] < hue) & (hsv[..., 1] > sat) & (hsv[..., 2] > 50) & (y > .30) & (y < .665)
    c, c0 = np.median(ref[blue(ref, 165, 180)][:, :3], axis=0), np.median(a[blue(a, 165, 180)][:, :3], axis=0)
    lum = a[..., :3] @ np.array([.25, .55, .20]) / float(c0 @ np.array([.25, .55, .20]))
    tint = np.clip(c[None, None] * lum[..., None] + .35 * np.maximum(0, lum - 1.1)[..., None], 0, 1)  # the front's blue in the folds' light and shade
    w = np.clip(nd.gaussian_filter(blue(a, 110, 205).astype(np.float32), 1.5), 0, 1)[..., None]
    out = a.copy()
    out[..., :3] = a[..., :3] * (1 - w) + tint * w
    return out


def gaps(a):
    """Light grey spots between the strands at the top of the hair: the old backdrop shining through."""
    hsv = np.asarray(Image.fromarray((a[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    yy = np.arange(a.shape[0])[:, None] / a.shape[0]
    u = np.abs(np.arange(a.shape[1])[None, :] / a.shape[1] - .5)
    lim = np.where(u < .26, .125, .17)  # (20 Dec: not on the forehead: it rubbed out a piece of one eyebrow)
    return nd.binary_dilation((yy < lim) & (hsv[..., 1] < 75) & (hsv[..., 2] > 95), iterations=3)


def lace_rim(a):
    """The white lace left at the top of the girl's cut-out legs: pale pixels above the cuffs."""
    hsv = np.asarray(Image.fromarray((a[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    yy = np.arange(a.shape[0])[:, None] / a.shape[0]
    return nd.binary_dilation((yy < .88) & (hsv[..., 1] < 85) & (a[..., 3] > .1), iterations=4)


def not_jeans(a):
    """Hand and backdrop colours at the rim of the cut-out trouser legs (above the cuff)."""
    hsv = np.asarray(Image.fromarray((a[..., :3] * 255).astype("uint8")).convert("HSV")).astype(int)
    yy = np.arange(a.shape[0])[:, None] / a.shape[0]
    return nd.binary_dilation((yy < .90) & ((hsv[..., 0] < 110) | (hsv[..., 1] < 60)) & (a[..., 3] > .1), iterations=4)
