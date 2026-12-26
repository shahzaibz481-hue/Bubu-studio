"""Real hair for the solid children (16 Dec 2026): tapered, curling locks laid over the round head of solid.py, as in the owner's
official picture (Bobo: thick and tousled; Mishi: long soft waves past the shoulders). Same locks every time (fixed seed).

locks(key, surf) -> vertices, faces, uv. The colour is a small painted strip picture (strands()), no picture from outside."""
import math

import numpy as np

COLS = 8  # different strands side by side in the picture
FRONT = 5  # 23 Dec: Munna's locks over each shoulder, down the front
# root, middle, light, tip: the browns of the owner's pictures
# 20 Dec: cooler (under the warm light they came out red-brown; the official picture's hair is a deep, neutral dark brown)
# 21 Dec: Mama's a touch warmer and lighter (he read as a black helmet in the close shots; the picture's is dark brown with a sheen)
# 22 Dec: Munna's with more shine and depth (the official picture's hair runs from 40/10/1 in the shade to 90/47/24 in the light;
# ours was a flat 53-67 red): darker roots, a warmer, brighter band of light
TONE = {"mama": ("#160F0D", "#2C1F1A", "#715244", "#3A2A24"), "munna": ("#170E0A", "#3B2A25", "#9A6444", "#4E3A30")}


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def strands(key, w=64, h=512):
    """The hair's colour: fine strands along the lock, darker at the root and the rims, one soft band of light."""
    r = np.random.RandomState(11)
    root, mid, light, tip = (_rgb(c) for c in TONE[key])
    v = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, w * COLS, 4), np.float32)
    for c in range(COLS):
        u = np.linspace(-1, 1, w)[None, :]
        fine = np.zeros((1, w))
        for s, a in ((1.2, .55), (3.0, .45)):
            k = np.exp(-.5 * (np.arange(-12, 13) / s) ** 2)
            n = np.convolve(r.randn(w + 24), k / np.sqrt((k ** 2).sum()), mode="valid")
            fine = fine + a * n[None, :]
        base = root * (1 - np.clip(v / .28, 0, 1))[..., None] + mid * np.clip(v / .28, 0, 1)[..., None]
        t = np.clip((v - .55) / .45, 0, 1)[..., None]
        base = base * (1 - t) + tip * t
        at = .34 + .10 * r.rand()
        band = np.exp(-((v - at - .03 * fine) / .13) ** 2) * np.exp(-(u / .62) ** 2)
        band2 = .45 * np.exp(-((v - at - .38 - .03 * fine) / .09) ** 2) * np.exp(-(u / .6) ** 2)
        col = base + (light - mid) * ((band + band2) * (.62 + .38 * fine))[..., None]
        col = col * (1 + .17 * fine - .34 * np.abs(u) ** 3)[..., None]
        out[:, c * w:(c + 1) * w, :3] = np.clip(col, .02, 1)
    out[..., 3] = 1
    return out[::-1]  # v = 0 (the root) at the bottom of the picture


def _lock(P, out, w, t, col, sides=8):
    """One lock: an oval tube along the points P, flat side outward; w, t half width and half thickness per point."""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    N = out - T * (out * T).sum(1)[:, None]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    B = np.cross(T, N)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    n = len(P)
    v = (P[:, None] + B[:, None] * (np.cos(a)[None, :, None] * w[:, None, None]) + N[:, None] * (np.sin(a)[None, :, None] * t[:, None, None])).reshape(-1, 3)
    uu = (col + .5 + .46 * np.cos(a)) / COLS
    uv = np.stack([np.tile(uu, n), np.repeat(np.linspace(.01, .99, n), sides)], 1)
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    f += [tuple(range(sides))[::-1], tuple((n - 1) * sides + j for j in range(sides))]
    return v, f, uv


def _taper(s, root=.45, tip=.06, full=.35):
    """Width along a lock: a little narrower at the root, fullest at `full`, a soft point."""
    up = root + (1 - root) * np.clip(s / full, 0, 1) ** .7
    dn = np.clip((1 - s) / (1 - full), 0, 1) ** .62
    return up * (tip + (1 - tip) * dn)


def locks(key, surf, band=None):
    """surf(th, q) -> points on the round head (th 0 = the face, 90 = the picture's right; q = height from the top)."""
    r = np.random.RandomState(5 if key == "mama" else 8)
    parts = []

    def add(P, c, w, t, curve):
        o = P - c
        parts.append(_lock(P, o / (np.linalg.norm(o, axis=1)[:, None] + 1e-9), w * _taper(curve), t * _taper(curve), r.randint(COLS)))
    _boy(r, surf, add) if key == "mama" else _girl(r, surf, add, band)
    V, F, U, k = [], [], [], 0
    for v, f, uv in parts:
        V.append(v); U.append(uv); F += [tuple(i + k for i in q) for q in f]
        k += len(v)
    return np.concatenate(V), F, np.concatenate(U)


def _boy(r, surf, add):
    c = np.array([0, .01, 1 - .17])
    n = 11
    s = np.linspace(0, 1, n)
    part = 24.0  # the parting: a little to the picture's right, as in the owner's picture

    def edge(th):  # how low the hair comes all round
        # 23 Dec: ends just above the ear (it hid the ears; in the official picture they show under a short, neat side)
        return float(np.interp(abs(th), (0, 30, 52, 64, 82, 100, 125, 180), (.128, .146, .178, .194, .202, .206, .275, .305)))

    def sides(th):  # 23 Dec: 1 over the ears, 0 on the crown, the fringe and the back: the sides lie close to the head
        a = np.abs((np.asarray(th, float) + 180) % 360 - 180)
        return np.clip((a - 32) / 26, 0, 1) * np.clip((150 - a) / 30, 0, 1)
    def dome(P):  # 17 Dec: a round, full top (the skull under it is nearly flat there)
        return P + np.array([0, 0, 1.0]) * (.042 * np.clip(1 - ((P[:, 0] / .150) ** 2 + ((P[:, 1] - .01) / .150) ** 2), 0, 1) ** .8)[:, None]
    # 21 Dec: closer to the head and tidier (the official picture: tousled on top, neat over the ears; it was a big messy nest)
    # 24 Dec: tips flick out more and the clumps are a little narrower, so the outline is tousled pieces as in the official
    # picture (it read as one smooth helmet / mushroom in close shots)
    rows = ((.58, 1.0, .000, .022, 24), (.38, .92, .004, .030, 22), (.18, .76, .009, .034, 19), (.02, .60, .013, .030, 16), (.0, .34, .016, .024, 11))
    for a0, a1, lift, flick, cnt in rows:
        for k in range(cnt):
            th = -180 + 360 * (k + .5 * r.rand() + .25) / cnt
            side = 1 if th > part else -1
            sweep = side * (26 + 16 * r.rand()) if abs(th) < 110 else 24 + 16 * (r.rand() - .5)  # a whorl at the back of the crown
            e = edge(th + sweep)
            q = np.maximum(.004, e * (a0 + (a1 - a0) * s ** .9) + (r.rand() - .5) * .012 * s)
            P = surf(th + sweep * s ** 1.3, q)
            o = P - c; o /= np.linalg.norm(o, axis=1)[:, None]
            h = lift + .012 * np.sin(np.pi * np.minimum(1, s * 1.1)) + flick * (.5 + r.rand()) * s ** 3
            sd_ = sides(th + sweep * s ** 1.3)  # 23 Dec: close at the sides, the tips tucked in (it stood out like a bowl over the ears)
            h = h * (1 - .80 * sd_) - .008 * sd_ * s ** 2
            bend = (r.rand() - .5) * .030 * np.sin(np.pi * s * 1.5) + side * .022 * r.rand() * np.sin(2 * np.pi * s) * s  # clumps that curl, not straight blades
            P = dome(P) + o * h[:, None] + np.cross(o, np.array([0, 0, 1.0])) * bend[:, None]
            add(P, c, .020 + .011 * r.rand(), .0125 * (1 - .25 * sd_.mean()), s)
    for k in range(7):  # over the parting
        th = part - 14 + 30 * (k + .5) / 7
        q = np.maximum(.004, np.linspace(.004, (.104, .118, .134, .142, .136, .120, .106)[k], n))
        P = surf(th + (k - 3) * 7 * s ** 1.2, q)
        o = P - c; o /= np.linalg.norm(o, axis=1)[:, None]
        add(dome(P) + o * (.012 + .018 * np.sin(np.pi * np.minimum(1, s * .9)))[:, None], c, .024, .012, s)
    for sd in (-1, 1):  # sideburns: soft strands that end in front of the ears
        for k in range(4):
            t = np.linspace(0, 1, n)
            P = surf(sd * (72 + 8 * k + 4 * np.sin(np.pi * t)), .13 + ((.196, .206, .212, .206)[k] - .13) * t)  # 23 Dec: end at the ear's top
            o = P - c; o /= np.linalg.norm(o, axis=1)[:, None]
            add(P + o * (.004 + .005 * np.sin(np.pi * t))[:, None], c, .0105, .0055, t)
    for k in range(22):  # loose ends that curl over the top (21 Dec: only on the crown and lower: they stood off all round)
        th = -170 + 340 * (k + r.rand()) / 22
        q = np.maximum(.004, np.linspace(.01, edge(th) * (.22 + .26 * r.rand()), n))
        P = surf(th + (25 * r.rand() - 12) * s, q)
        o = P - c; o /= np.linalg.norm(o, axis=1)[:, None]
        out = (.020 + (.018 + .016 * r.rand()) * np.sin(np.pi * .62 * s) ** 2) * (1 - .6 * sides(th))
        P = dome(P) + o * out[:, None] + np.cross(o, np.array([0, 0, 1.0])) * ((r.rand() - .5) * .035 * s ** 2)[:, None]
        add(P, c, .0115, .0075, s)


def headband(surf, line):
    """The girl's headband as a real band: line = (x, height) of the painted one in the front picture -> points from ear to ear."""
    x, q = np.array(line).T
    from scipy.ndimage import gaussian_filter1d
    th = []
    for xi, qi in zip(x, q):  # the place on the round head that the front picture is laid on there
        t = np.linspace(0, 90, 181)
        th.append(t[np.argmin(np.abs(surf(t, np.full(181, qi))[:, 0] - xi))])
    th = gaussian_filter1d(np.array(th), 2, mode="nearest"); q = gaussian_filter1d(q, 2, mode="nearest")
    th, q = np.append(th, (90, 91, 92)), np.append(q, (max(.17, q[-1] + .02), .20, .235))
    H = surf(th, q)
    H = np.concatenate([(H * (-1, 1, 1))[:0:-1], H])
    d = np.append(0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1)))  # even steps
    t = np.linspace(0, d[-1], 45)
    return np.stack([gaussian_filter1d(np.interp(t, d, H[:, i]), 1.5, mode="nearest") for i in range(3)], 1)


def band_mesh(P):
    o = P - np.array([0, .02, 1 - .20]); o /= np.linalg.norm(o, axis=1)[:, None]
    return _lock(P + o * .014, o, np.full(len(P), .0165), np.full(len(P), .0085), 0, sides=12)  # (20 Dec: a little prouder: locks cut into its edge)


def _girl(r, surf, add, band):
    from scipy.spatial import cKDTree
    c = np.array([0, .02, 1 - .20])
    g = surf(*[k.ravel() for k in np.meshgrid(np.linspace(-180, 178, 180), np.linspace(.036, .34, 90))])
    d = g - c; rad = np.linalg.norm(d, axis=1)
    tree = cKDTree(d / rad[:, None])

    def head(u):  # the point of the head in direction u from its middle
        u = u / np.linalg.norm(u, axis=1)[:, None]
        _, i = tree.query(u, k=8)
        return c + u * rad[i].mean(1)[:, None]
    n = 52
    s = np.linspace(0, 1, n)
    m = len(band)
    ba = np.arctan2(band[:, 0], band[:, 2] - c[2]); bi = np.argsort(ba)

    def behind(P):  # 20 Dec: the hair stays behind the headband down to the ear (it crept over its edge there)
        by = np.interp(np.arctan2(P[:, 0], P[:, 2] - c[2]), ba[bi], band[bi, 1])
        k = np.clip((P[:, 2] - (band[:, 2].min() - .01)) / .03, 0, 1)
        out = P.copy(); out[:, 1] = P[:, 1] + k * np.maximum(0, by + .020 + .013 * np.clip(np.abs(P[:, 0]) / .13, 0, 1) ** 2 - P[:, 1])
        return out
    for layer, cnt in ((0, 23), (1, 25), (2, 21)):  # 24 Dec: more locks, one full curtain (gaps showed the garden through it)
        for k in range(cnt):
            b = .07 + .86 * (k + .5 + .5 * (r.rand() - .5)) / cnt  # along the band: 0 the ear on the picture's left, 1 the other
            j = b * (m - 1); j0 = int(min(m - 2, j))
            root = band[j0] + (band[j0 + 1] - band[j0]) * (j - j0) + np.array([0, .016, -.004])  # starts under the band
            th = 84 + (276 - 84) * (1 - b) if layer else 90 + 180 * (1 - b)
            sn, cs = math.sin(math.radians(th)), -math.cos(math.radians(th))  # to the side, to the back
            q_ex = .225
            ex = np.array([.165 * np.sign(sn) * abs(sn) ** .85, .03 + .14 * max(cs, 0) ** .8, 1 - q_ex])
            w = np.clip(s / .42, 0, 1)[:, None]
            H = head((root - c) * (1 - w) + (ex - c) * w)
            # 22 Dec: down to the hips as in the official picture (it ended at the waist)
            q1 = (.605, .60, .565)[layer] - .022 * r.rand() - .03 * abs(sn)
            q = np.where(s < .42, 0, q_ex + (q1 - q_ex) * (s - .42) / .58)
            # 24 Dec: the curtain fans out wider below the shoulders, as in the official picture (from the front it read as two
            # narrow bunches beside the arms; the picture's hair is about one and a half heads wide at the elbows)
            rx = np.interp(q, (.22, .28, .33, .42, .50, .58, .62), (.170, .192, .216, .248, .262, .252, .238))
            ry = np.interp(q, (.22, .28, .33, .42, .50, .58, .62), (.140, .147, .145, .142, .140, .132, .128))
            F = np.stack([rx * np.sign(sn) * abs(sn) ** .85, .030 + ry * max(cs, 0) ** .8, 1 - q], 1)
            P = np.where((s < .42)[:, None], H, F)
            for _ in range(44):  # rounds the place where the hair leaves the head
                P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
            o = P - np.stack([P[:, 0] * 0, P[:, 0] * 0 + .02, np.maximum(P[:, 2] * 0 + 1 - .20, 0) * (s < .42) + P[:, 2] * (s >= .42)], 1)
            o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9
            lift = (.002, .011, .019)[layer] + (-.004, .009, .006)[layer] * np.clip((s - .3) / .3, 0, 1)
            lift = lift + .028 * abs(sn) ** 2 * np.sin(np.pi * np.clip(s / .75, 0, 1))  # fuller beside the cheeks
            # 17 Dec: neighbours wave together (big soft waves as in the owner's picture, not a tangle), more toward the ends
            # 21 Dec: longer, rounder waves (the short ones read as tight ripples / ringlets next to the official picture's soft waves)
            ph, am = 2.4 * math.sin(b * 7.5) + 1.1 * layer + .9 * r.rand(), (.012 + .004 * r.rand()) * np.clip((s - .36) / .3, 0, 1) * (1 + .35 * s)
            wv = 2 * np.pi * (1 - P[:, 2]) / .165 + ph
            side = np.array([-cs, sn, 0.0])
            P = P + o * (lift * np.clip(s / .06, 0, 1) + am * np.sin(wv))[:, None] + side * (am * 1.0 * np.cos(wv))[:, None]
            top = 1 - np.clip(s / .46, 0, 1) ** 2 * (3 - 2 * np.clip(s / .46, 0, 1))  # over the crown: wide and flat, one smooth head of hair
            P = behind(P)
            # 26 Dec: a little wider below the ears, so neighbours overlap into one full mass (close shots showed thin strands with
            # the garden between them beside her cheeks, against the official picture's thick soft waves)
            low = np.clip((s - .40) / .25, 0, 1) * (1 - .5 * np.clip((s - .85) / .15, 0, 1))
            add(P, P - o, (.0235 + .006 * r.rand()) * (1 + .30 * top + .26 * low), .0125 * (1 - .28 * top), np.interp(s, (0, .06, .72, 1), (.14, .35, .50, 1)))
    # 23 Dec: as in the official picture, some long waves come forward over the shoulders and fall down the front of the
    # dress to the chest (all of it hung behind the shoulders, so from the front only two narrow bunches showed beside the neck)
    for sd in (-1, 1):
        for k in range(FRONT):
            t = np.linspace(0, 1, 40)
            j = k / max(1, FRONT - 1)
            ctrl = np.array([  # (x, y, q): under the band behind the ear, behind the ear, over the shoulder, down the front
                (.118 + .010 * j, .055 + .030 * j, .150),
                (.150 + .008 * j, .050 + .025 * j, .262),
                (.148 + .008 * j, .046 + .020 * j, .330),  # behind the flower earring
                (.128 + .008 * j, -.018 + .016 * j, .372),
                (.098 + .012 * j, -.074 + .010 * j, .400),  # inside the puffed sleeve, on the chest
                (.088 + .016 * j, -.088 + .008 * j, .460),
                (.086 + .020 * j, -.090 + .006 * j, .520 - .030 * j - .02 * r.rand())])
            d = np.append(0, np.cumsum(np.linalg.norm(np.diff(ctrl, axis=0), axis=1))); d /= d[-1]
            P = np.stack([np.interp(t, d, ctrl[:, i]) for i in range(3)], 1)
            for _ in range(30):
                P[1:-1] = .25 * P[:-2] + .5 * P[1:-1] + .25 * P[2:]
            ph = 1.7 * k + 2.0 * r.rand() + (0 if sd > 0 else 1.3)
            am = (.010 + .003 * r.rand()) * np.clip((t - .40) / .25, 0, 1)
            wv = 2 * np.pi * P[:, 2] / .150 + ph
            P[:, 0] = sd * (P[:, 0] + am * np.sin(wv))
            P[:, 1] = P[:, 1] + .35 * am * np.cos(wv)
            P[:, 2] = 1 - P[:, 2]
            o = np.stack([P[:, 0], P[:, 1] * .4 + .02 * (P[:, 1] > 0), np.zeros(len(t))], 1)
            o = o / (np.linalg.norm(o, axis=1)[:, None] + 1e-9)
            add(P, P - o, .0225 + .004 * r.rand(), .0115, np.interp(t, (0, .08, .7, 1), (.2, .4, .55, 1)))
    for sd in (-1, 1):  # in front of the ears: short soft strands over the temple, in front of the band
        for k in range(9):
            t = np.linspace(0, 1, 16)
            th = sd * (49 + 4.0 * k + (9 - .9 * k) * t + 5 * np.sin(np.pi * t))
            q0, q1 = .112 + .008 * k, (.226, .243, .252, .246, .268, .256, .282, .270, .290)[k]
            P = surf(th, q0 + (q1 - q0) * t)
            o = P - c; o /= np.linalg.norm(o, axis=1)[:, None]
            add(P + o * (-.001 + .005 * np.sin(np.pi * t))[:, None], c, .0098, .0040, t)


def ribbon(w=512, h=256):
    """Pink cloth of the headband with small white specks, like the bow's."""
    r = np.random.RandomState(3)
    u = np.linspace(-1, 1, w // COLS)[None, :]
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.tile((_rgb("#F58ABB") * (1.04 - .20 * np.abs(u) ** 3)[..., None]), (h, COLS, 1))
    for _ in range(420):
        y, x = r.randint(2, h - 2), r.randint(2, w - 2)
        a[y:y + 2, x:x + 2, :3] = _rgb("#FFE3F0")
    return np.clip(a, 0, 1)
