"""Faces for the solid children: the owner's front picture with other eyes, brows and mouths (from the picture itself and from
the mouth row of the model sheet). faces(key) -> {name: RGBA float picture, same size as the card}."""
import json
import os

import cv2
import numpy as np

from . import solid as S
from .card_actor import FACE

# mouths on the model sheet (x0, y0, x1, y1), the mouth's own box inside (cx, cy, half width)
MOUTHS = {"oh": ((402, 738, 526, 822), (464, 776, 24)), "open": ((262, 738, 398, 822), (326, 778, 34)), "pout": ((663, 738, 778, 822), (721, 770, 30))}


def _paste(img, sprite, cx, cy, w, h):
    """A sprite (RGBA 0..255) laid over the picture at a centre, size in pixels."""
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    s = cv2.resize(sprite, (int(round(w)), int(round(h))), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    a = s[..., 3:]
    R = img[y0:y0 + s.shape[0], x0:x0 + s.shape[1]]
    R[..., :3] = R[..., :3] * (1 - a) + s[..., :3] * a


def _read(p):
    return cv2.cvtColor(cv2.imread(p, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)


def _brows(img, key, tilt, lift):
    """Moves the brows: tilt > 0 lifts their inner ends (worried), < 0 lowers them (cross); in picture heights."""
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dy = np.zeros((H, W), np.float32)
    for ex, ey in FACE[key]["eyes"]:
        inner = (0.5 - ex) / abs(0.5 - ex)
        bx, by = ex * W, (ey - .052) * H
        u = (xx - bx) / (.10 * W if key == "munna" else .14 * W)
        v = (yy - by) / (.034 * H)
        k = np.clip(1 - np.abs(u) ** 4, 0, 1) * np.clip(1 - v * v, 0, 1) ** 1.5
        dy += k * (lift + tilt * u * inner) * H
    return cv2.remap(img, xx, yy + dy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def faces(key):
    base = S.load(os.path.join(S.ASSETS, f"card_{key}_torso.png")).copy()
    H, W = base.shape[:2]
    f = FACE[key]
    mx, my = f["mouth"]
    lids = json.load(open(os.path.join(S.ASSETS, "card_lids.json")))[key]
    sheet = cv2.cvtColor(cv2.imread(os.path.join(S.SHEET, "model_sheet.png")), cv2.COLOR_BGR2RGB)

    def blink(im):
        im = im.copy()
        for i, (x, y, w, h) in enumerate(lids):
            _paste(im, _read(os.path.join(S.ASSETS, f"card_{key}_lid{i}.png")), x * W, y * H, w * W, h * H)
        return im

    def mouth(im, n, flip=False, k=1.0):
        im = im.copy()
        s = _read(os.path.join(S.ASSETS, f"card_{key}_{n}.png"))
        _paste(im, s[::-1].copy() if flip else s, mx * W, my * H, s.shape[1], s.shape[0] * k)
        return im

    def from_sheet(im, n, width):
        """A mouth of the sheet set into the closed-mouth face, its skin matched to the picture's."""
        (x0, y0, x1, y1), (cx, cy, hw) = MOUTHS[n]
        z = width * W / (2 * hw)
        c = cv2.resize(sheet[y0:y1, x0:x1], None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
        r = int(hw * z * 1.35)
        px, py = int((cx - x0) * z), int((cy - y0) * z)
        c = cv2.copyMakeBorder(c, r, r, r, r, cv2.BORDER_REPLICATE)[py:py + 2 * r, px:px + 2 * r]
        m = np.zeros(c.shape[:2], np.uint8)
        cv2.ellipse(m, (r, r), (int(r * .86), int(r * .72)), 0, 0, 360, 255, -1)
        closed = mouth(im, "closed")
        dst = (np.clip(closed[..., :3], 0, 1) * 255).astype(np.uint8)
        out = cv2.seamlessClone(c, dst, m, (int(mx * W), int((my + .004) * H)), cv2.NORMAL_CLONE)
        closed[..., :3] = out.astype(np.float32) / 255
        return closed
    sad = _brows(mouth(base, "closed", flip=True), key, .011, .002)
    oh = _brows(from_sheet(base, "open", .105 if key == "munna" else .15), key, .002, .010)
    cross = _brows(mouth(base, "closed", flip=True, k=.9), key, -.016, -.005)
    laugh = _brows(mouth(base, "wide"), key, .003, .004)
    out = dict(smile=base, closed=mouth(base, "closed"), sad=sad, oh=oh, cross=cross, laugh=laugh, wide=mouth(base, "wide"))
    for n in ("smile", "closed", "sad", "laugh", "wide", "cross", "oh"):
        out[n + "_b"] = blink(out[n])
    return out


# ---------------------------------------------------------------------------------------- talking (15 Dec 2026, night)
# the mouth row of the model sheet: panel x0, x1 and the mouth's centre (pixels of the sheet)
TALK = {"rest": (8, 128, 66, 777), "small": (134, 256, 195, 779), "aa": (263, 397, 329, 783), "oh": (404, 527, 465, 779), "ee": (535, 656, 593, 773),
        "pout": (663, 779, 723, 775), "mid": (783, 899, 840, 775), "laugh": (1176, 1305, 1243, 782)}


class Face:
    """One character's face with any mouth of the sheet, any brows, eyes that look aside, lids. make(mouth, brows, gaze, shut)."""

    def __init__(self, key):
        self.key = key
        self.base = S.load(os.path.join(S.ASSETS, f"card_{key}_torso.png"))
        self.H, self.W = self.base.shape[:2]
        self.sheet = cv2.cvtColor(cv2.imread(os.path.join(S.SHEET, "model_sheet.png")), cv2.COLOR_BGR2RGB)
        self.lids = json.load(open(os.path.join(S.ASSETS, "card_lids.json")))[key]
        f = FACE[key]
        self.mx, self.my = f["mouth"][0] * self.W, f["mouth"][1] * self.H
        self.hw = f["mouth_w"] * self.W / 2
        # the face without a mouth: the closed smile with its line painted out
        im = self.base.copy()
        s = _read(os.path.join(S.ASSETS, f"card_{key}_closed.png"))
        _paste(im, s, self.mx, self.my, s.shape[1], s.shape[0])
        rgb = (np.clip(im[..., :3], 0, 1) * 255).astype(np.uint8)
        m = np.zeros(rgb.shape[:2], np.uint8)
        cv2.ellipse(m, (int(self.mx), int(self.my + self.hw * .10)), (int(self.hw * 1.46), int(self.hw * .62)), 0, 0, 360, 255, -1)  # 17 Dec: wide enough for the dimples (they stayed as a smudge beside other mouths)
        for sd in (-1, 1):  # 20 Dec: the dimples at the corners of the painted smile (a brown smudge on the cheek of a sad face)
            cv2.circle(m, (int(self.mx + sd * self.hw * 1.56), int(self.my - self.hw * .28)), int(self.hw * .42), 255, -1)
        rgb = cv2.inpaint(rgb, m, 5, cv2.INPAINT_TELEA)
        soft = cv2.GaussianBlur(rgb, (0, 0), self.hw * .22)
        a = cv2.GaussianBlur(m, (0, 0), self.hw * .10).astype(np.float32)[..., None] / 255
        self.blank = im
        self.blank[..., :3] = (rgb * (1 - a) + soft * a) / 255

    def frown(self):
        """17 Dec: the small closed frown of the sheet's sad faces, drawn as one soft line with a lower lip (the sheet's open
        "pout", stretched to this size, looked like a moustache)."""
        z = 4  # drawn large, then made small: smooth edges
        out = self.blank.copy()
        w = self.hw
        R = int(w * 1.3)
        n = 2 * R * z
        line, lip = np.zeros((n, n), np.uint8), np.zeros((n, n), np.uint8)
        t = np.linspace(-1, 1, 41)
        pts = np.stack([R * z + t * w * .60 * z, R * z + (np.abs(t) ** 2.0 * .30 - .10) * w * z], 1)
        for i in range(40):
            k = (1 - .62 * abs(t[i]) ** 1.5) * w * .115 * z
            cv2.line(line, tuple(int(x) for x in pts[i]), tuple(int(x) for x in pts[i + 1]), 255, max(1, int(k)), cv2.LINE_AA)
        cv2.ellipse(lip, (R * z, int((R + w * .105) * z)), (int(w * .30 * z), int(w * .13 * z)), 0, 0, 360, 255, -1)
        line = cv2.resize(cv2.GaussianBlur(line, (0, 0), z * .9), (2 * R, 2 * R), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        lip = cv2.resize(cv2.GaussianBlur(lip, (0, 0), w * .06 * z), (2 * R, 2 * R), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        x, y = int(self.mx) - R, int(self.my + w * .10) - R
        S_ = out[y:y + 2 * R, x:x + 2 * R, :3]
        S_[:] = S_ * (1 - .50 * lip) + np.array([.93, .55, .52], np.float32) * .50 * lip
        S_[:] = S_ * (1 - .88 * line) + np.array([.50, .20, .18], np.float32) * .88 * line
        return out

    def mouth(self, name):
        if name == "pout":
            return self.frown()
        x0, x1, cx, cy = TALK[name]
        c = self.sheet[739:819, x0 + 1:x1 - 1]
        big = name in ("aa", "oh", "laugh")  # 16 Dec: open mouths a little smaller and lower, so the upper lip stays whole under the nose
        z = self.hw / 27.0 * (.84 if big else 1.0)
        c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)
        px, py = (cx - x0 - 1) * z, (cy - 739) * z
        rx = int(min(px, c.shape[1] - px, self.hw * 1.65)) - 2
        tp, bt = int(min(py, self.hw * (.92 if big else .66))) - 1, int(min(c.shape[0] - py, self.hw * 1.15)) - 2  # stays clear of the nose
        c = c[int(py) - tp:int(py) + bt, int(px) - rx:int(px) + rx]
        ry = (tp + bt) // 2
        h, w = c.shape[:2]
        m = np.zeros((h, w), np.uint8)
        cv2.ellipse(m, (w // 2, h // 2), (int(rx * .80), int(ry * (.86 if big else .80))), 0, 0, 360, 255, -1)
        a = cv2.GaussianBlur(m, (0, 0), self.hw * (.09 if big else .13)).astype(np.float32)[..., None] / 255
        out = self.blank.copy()
        x, y = int(round(self.mx - w / 2)), int(round(self.my + self.hw * (.24 if big else .06) + (bt - tp) / 2 - h / 2))
        R = out[y:y + h, x:x + w, :3]
        src = c.astype(np.float32) / 255
        # the sheet's skin takes the tone of this face, point by point (only smooth, large differences); lips, teeth and the
        # dark of the mouth keep their colour
        hsv = cv2.cvtColor(c, cv2.COLOR_RGB2HSV)
        skin = ((hsv[..., 2] > 200) & (hsv[..., 1] > 35) & (hsv[..., 1] < 125)).astype(np.float32)
        skin = cv2.erode(skin, np.ones((5, 5)))[..., None]
        sg = self.hw * .45
        ws = cv2.GaussianBlur(skin, (0, 0), sg)[..., None] + 1e-3
        g = cv2.GaussianBlur((R - src) * skin, (0, 0), sg) / ws
        # the near-black inside of the open mouth: a warm dark red (from a distance the black read as a moustache)
        dk = np.clip((.30 - src.max(2, keepdims=True)) / .18, 0, 1)
        src = src * (1 - .75 * dk) + np.array([.36, .085, .09], np.float32) * .75 * dk
        # the lips a child's, not painted: closer to the skin around them (the boy's more than the girl's)
        mx_, mn_ = src.max(2), src.min(2)
        lip = ((mx_ > .62) & (mn_ / np.maximum(mx_, 1e-3) < .66) & (src[..., 0] > src[..., 2] * 1.25)).astype(np.float32)
        lip = cv2.GaussianBlur(lip, (0, 0), self.hw * .03)[..., None] * (.36 if self.key == "mama" else .24)
        src = src * (1 - lip) + np.median(R.reshape(-1, 3), axis=0) * np.array([.97, .90, .88], np.float32) * lip
        src = np.clip(src + g * np.clip(src.mean(2, keepdims=True) * 1.6 - .35, 0, 1), 0, 1)
        out[y:y + h, x:x + w, :3] = R * (1 - a) + src * a
        return out

    def gaze(self, im, g, up=0.0):
        """Moves the iris sideways inside the eye (g -1..1, the picture's left / right)."""
        f = FACE[self.key]
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        dx, dy = np.zeros_like(xx), np.zeros_like(yy)
        for ex, ey in f["eyes"]:
            rx, ry = f["eye_w"] * self.W * .50, f["eye_h"] * self.H * .62
            r = ((xx - ex * self.W) / rx) ** 2 + ((yy - ey * self.H) / ry) ** 2
            k = np.clip(1 - r, 0, 1) ** .6
            dx += k * g * rx * .34
            dy += k * up * ry * .2
        return cv2.remap(im, xx - dx, yy + dy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def lid(self, im, glad):
        """17 Dec: closed eyes painted whole: the socket in smooth skin, a soft shadow of the lid, one thick lash line
        (glad: the laughing arch of the model sheet, otherwise the resting curve). The old lids were two flat discs."""
        f = FACE[self.key]
        out = im.copy()
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        hole = np.zeros((self.H, self.W), np.uint8)
        E = [(ex * self.W, ey * self.H, f["eye_w"] * self.W * .5, f["eye_h"] * self.H * .5) for ex, ey in f["eyes"]]
        for x, y, rx, ry in E:
            cv2.ellipse(hole, (int(x + (x - self.W / 2) * .04), int(y - ry * .12)), (int(rx * 1.46), int(ry * 1.46)), 0, 0, 360, 255, -1)
        rgb = (np.clip(out[..., :3], 0, 1) * 255).astype(np.uint8)
        x0, x1 = int(min(e[0] - e[2] * 2 for e in E)), int(max(e[0] + e[2] * 2 for e in E))
        y0, y1 = int(E[0][1] - E[0][3] * 2), int(E[0][1] + E[0][3] * 2.2)
        src = rgb[y0:y1, x0:x1].astype(np.float32) / 255  # only clean skin flows in (lashes and brows left brown smears)
        mx_, mn_ = src.max(2), src.min(2)
        ok = ((mx_ > .80) & (mn_ / np.maximum(mx_, 1e-3) > .55) & (mn_ / np.maximum(mx_, 1e-3) < .90) & (hole[y0:y1, x0:x1] == 0)).astype(np.float32)
        ok = cv2.erode(ok, np.ones((5, 5)))
        fill, ww = 0, 1e-6
        for sg, g in ((.35, 1.0), (.8, 3e-2), (2.0, 1e-3)):
            ww = ww + g * cv2.GaussianBlur(ok, (0, 0), E[0][2] * sg)[..., None]
            fill = fill + g * cv2.GaussianBlur(src * ok[..., None], (0, 0), E[0][2] * sg)
        fill = cv2.GaussianBlur((fill / ww).astype(np.float32), (0, 0), E[0][2] * .15)
        a = cv2.GaussianBlur(hole, (0, 0), E[0][2] * .07).astype(np.float32)[y0:y1, x0:x1, None] / 255
        out[y0:y1, x0:x1, :3] = out[y0:y1, x0:x1, :3] * (1 - a) + fill * a
        z = 4
        for x, y, rx, ry in E:
            sd = 1 if x > self.W / 2 else -1
            # the round of the lid: a little lighter on top, a warm shade near the line
            r = ((xx - x) / (rx * 1.15)) ** 2 + ((yy - (y + ry * .05)) / (ry * .95)) ** 2
            k = np.clip(1 - r, 0, 1)[..., None] ** .8
            g = np.clip((yy - (y - ry * .7)) / (ry * 1.7), 0, 1)[..., None]
            out[..., :3] = out[..., :3] * (1 + k * (.05 - .13 * g * (1, 1.25, 1.2)))
            n = int(rx * 1.7)
            m = np.zeros((2 * n * z, 2 * n * z), np.uint8)
            t = np.linspace(-1, 1, 49)
            bow = (-.52 if glad else .34) * (1 - t ** 2) + (.18 if glad else .06)
            px, py = n + t * rx * 1.02, n + (bow + (.10 if glad else .16)) * ry
            for i in range(48):
                w = (.45 + .55 * (1 - abs(t[i]) ** 2.2)) * rx * .165 * z
                cv2.line(m, (int(px[i] * z), int(py[i] * z)), (int(px[i + 1] * z), int(py[i + 1] * z)), 255, max(1, int(w)), cv2.LINE_AA)
            for q, ln in ((.97, .30), (.80, .24)) if self.key == "munna" else ((.97, .13),):  # lashes at the outer corner
                i = int((q * sd + 1) / 2 * 48)
                cv2.line(m, (int(px[i] * z), int(py[i] * z)), (int((px[i] + sd * ln * rx) * z), int((py[i] - ln * .55 * rx * (1 if glad else .2)) * z)), 255, int(rx * .065 * z), cv2.LINE_AA)
            m = cv2.resize(cv2.GaussianBlur(m, (0, 0), z * .6), (2 * n, 2 * n), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
            X, Y = int(x) - n, int(y) - n
            S_ = out[Y:Y + 2 * n, X:X + 2 * n, :3]
            S_[:] = S_ * (1 - .92 * m) + np.array([.17, .09, .07], np.float32) * .92 * m
        return out

    BROWS = {"": (0, 0), "sad": (.011, .003), "up": (.002, .010), "cross": (-.016, -.005), "happy": (.001, .005)}

    def make(self, mouth="smile", brows="", gaze=0, shut=False):
        im = self.base.copy() if mouth == "smile" else self.mouth(mouth)
        if gaze and not shut:
            im = self.gaze(im, gaze / 2)
        t, u = self.BROWS[brows]
        if t or u:
            im = _brows(im, self.key, t, u)
        if shut:
            im = self.lid(im, brows == "happy" or mouth == "laugh")  # 20 Dec: a blink in surprise is a plain blink, not laughing eyes
        return im


def viseme(v):
    """lipsync.py's mouth values -> a mouth of the sheet."""
    if v is None:
        return None
    if v["closed"] or max(v["open"], v["round"], v["wide"]) < .12:
        return "rest"
    if v["round"] > .35:
        return "oh"
    if v["open"] > .58:
        return "aa"
    if v["wide"] > .48:
        return "ee" if v["open"] < .34 else "small"
    return "small" if v["open"] > .2 else "rest"
