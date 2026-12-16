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
        cv2.ellipse(m, (int(self.mx), int(self.my + self.hw * .10)), (int(self.hw * 1.25), int(self.hw * .50)), 0, 0, 360, 255, -1)
        rgb = cv2.inpaint(rgb, m, 5, cv2.INPAINT_TELEA)
        soft = cv2.GaussianBlur(rgb, (0, 0), self.hw * .22)
        a = cv2.GaussianBlur(m, (0, 0), self.hw * .10).astype(np.float32)[..., None] / 255
        self.blank = im
        self.blank[..., :3] = (rgb * (1 - a) + soft * a) / 255

    def mouth(self, name):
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

    BROWS = {"": (0, 0), "sad": (.011, .003), "up": (.002, .010), "cross": (-.016, -.005), "happy": (.001, .005)}

    def make(self, mouth="smile", brows="", gaze=0, shut=False):
        im = self.base.copy() if mouth == "smile" else self.mouth(mouth)
        if gaze and not shut:
            im = self.gaze(im, gaze / 2)
        t, u = self.BROWS[brows]
        if t or u:
            im = _brows(im, self.key, t, u)
        if shut:
            for i, (x, y, w, h) in enumerate(self.lids):
                _paste(im, _read(os.path.join(S.ASSETS, f"card_{self.key}_lid{i}.png")), x * self.W, y * self.H, w * self.W, h * self.H)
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
