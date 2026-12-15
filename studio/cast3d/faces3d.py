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
