"""Cut the owner's character pictures out of their white background (9 Dec 2026).

docs/cast/munna_pose.jpg (the girl) and mama_pose.jpg (the boy) -> studio/cast3d/assets/card_<key>.png (the 3D card
characters) and docs/cast/thumb_<name>.png (thumbnails). White touching the border is background; white pockets inside
the outline are background too when they are as bright as the backdrop (the gap between the legs), but not the
slightly shaded white of a T-shirt. The soft grey floor shadow under the feet is removed.
"""
import os

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = (("munna", "churail", "munna_pose.jpg"), ("mama", "kharoos", "mama_pose.jpg"))


def cut(src):
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(int)
    near = (a.min(2) >= 236) & ((a.max(2) - a.min(2)) < 14)
    lab, n = ndimage.label(near)
    border = set(lab[0, :]) | set(lab[-1, :]) | set(lab[:, 0]) | set(lab[:, -1])
    border.discard(0)
    bg = np.isin(lab, list(border))
    for i in range(1, n + 1):
        if i in border:
            continue
        m = lab == i
        if m.sum() >= 150 and a[m].mean() > 245:
            bg |= m
    fg = ~bg
    fg = ndimage.binary_opening(fg, iterations=1)
    l2, n2 = ndimage.label(fg)
    sizes = ndimage.sum(fg, l2, range(1, n2 + 1))
    fg = l2 == (int(np.argmax(sizes)) + 1)
    ys = np.nonzero(fg.any(1))[0]
    sat = a.max(2) - a.min(2)
    # the floor shadow: in every column near the feet, the greyish-light pixels below the lowest dark outline (the
    # shoe's bottom edge) are floor; columns with no shoe lose all of their greyish-light pixels. The sole stays.
    top = int(ys.min() + (ys.max() - ys.min()) * 0.9)
    cand = (sat < 22) & (a.min(2) > 150)
    cand[:top] = False
    dark = a.min(2) < 120
    dark[:top] = False
    for x in range(fg.shape[1]):
        d = np.nonzero(dark[:, x])[0]
        lo = d.max() + 1 if len(d) else top
        fg[lo:, x] &= ~cand[lo:, x]
    l4, n4 = ndimage.label(fg)
    fg = l4 == (int(np.argmax(ndimage.sum(fg, l4, range(1, n4 + 1)))) + 1)
    fg = ndimage.binary_opening(fg, iterations=1)
    alpha = Image.fromarray((fg * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    return out.crop(out.getbbox())


# Dec 10: the shoes' outlines traced by hand on the cut-out cards (pixels of card_<key>.png). The floor shadow under
# the feet is the same light grey as the white shoe parts, so no brightness rule can separate them (it ate Mama's
# white toe and left a white block and streaks beside the feet). Below FEET_FROM the card shows only these shapes.
FEET_FROM = {"munna": 903, "mama": 911}
LEGS = {"munna": (860, ((168, 262), (284, 378)))}  # just above the shoes only the legs (a streak of floor shadow beside them)
FEET = {
    "munna": [[(160, 903), (158.3, 926.7), (153.3, 940), (151.7, 955), (155, 966), (171.7, 970.5), (210, 971), (240, 967.5),
               (251.7, 958.3), (253.5, 940), (252, 920), (251, 903)],
              [(301, 903), (296.7, 923.3), (294, 940), (295, 953.3), (303.3, 963.3), (326.7, 970.3), (366.7, 971), (390, 966.7),
               (395, 955), (393.5, 940), (388.3, 923.3), (387, 913), (383, 903)]],
    "mama": [[(61.7, 911), (40, 935), (30.7, 948.3), (25.3, 960), (22.3, 972.7), (23.3, 986), (29.3, 995), (66.7, 1000),
              (110, 996.7), (143.3, 989.3), (156, 980), (156, 951.7), (156.7, 930), (165, 911)],
             [(213.3, 911), (218.3, 930), (220, 958.3), (222.7, 976.7), (233.3, 987.3), (266.7, 994.3), (300, 997.3),
              (333.3, 996), (347.3, 990.7), (350.7, 977.3), (346.7, 963.3), (333.3, 948.3), (320, 933.3), (311.7, 911)]],
}


def feet(img, key):
    """Below the ankles, the card is exactly the traced shoes (soft edge); the picture's own colours show through."""
    from PIL import ImageDraw
    W, H = img.size
    K = 4
    m = Image.new("L", (W * K, H * K), 0)
    d = ImageDraw.Draw(m)
    for poly in FEET[key]:
        d.polygon([(x * K, y * K) for x, y in poly], fill=255)
    m = np.asarray(m.resize((W, H), Image.LANCZOS)).astype(np.float32)
    a = np.asarray(img).copy()
    y0 = FEET_FROM[key]
    a[y0:, :, 3] = m[y0:].clip(0, 255).astype(np.uint8)
    if key in LEGS:
        ly, spans = LEGS[key]
        keep = np.zeros(W, bool)
        for x0, x1 in spans:
            keep[x0:x1] = True
        a[ly:y0, ~keep, 3] = 0
    return Image.fromarray(a, "RGBA")


def clean_edges(img):
    """Dec 10: no white outline around the children (it made them look like stickers in the 3D sets).
    1. Light-grey backdrop caught between hair strands (next to the dark hair, low colour) is cut away.
    2. Edge pixels that are lighter than the colour just inside them were mixed with the white backdrop: they take the
       inside colour. White parts of the clothes (lace, T-shirt, shoes) have light colour inside too, so they stay."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3].copy()
    lum = np.array([0.299, 0.587, 0.114])
    solid = al >= 250
    sat = rgb.max(2) - rgb.min(2)
    L = rgb @ lum
    hair = solid & (L < 115) & (rgb[..., 0] >= rgb[..., 2]) & (sat > 12)  # dark brown (not the blue hoodie)
    light = (rgb.min(2) > 135) & (sat < 26) & (al > 0)
    zone = (ndimage.distance_transform_edt(al >= 128) <= 28) & (ndimage.distance_transform_edt(~hair) <= 12)
    seed = light & zone & (ndimage.distance_transform_edt(al >= 128) <= 3)
    gone = ndimage.binary_propagation(seed, mask=light & zone)
    al[gone] = 0
    al = np.minimum(al, np.asarray(Image.fromarray(al.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)
                    + (al >= 250) * 255)
    # colour of the edge from just inside
    core = ndimage.binary_erosion(al >= 250, iterations=3)
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    inner = rgb[iy, ix]
    li, lc = inner @ lum, rgb @ lum
    near = (al > 0) & ((al < 250) | (ndimage.distance_transform_edt(al >= 128) <= 4))
    w = (np.clip((lc - li - 18) / 40.0, 0, 1) * (near & (li < 205)))[..., None]
    out = rgb * (1 - w) + inner * w
    ring = (al > 0) & (al < 250) & (li < 205)
    out[ring] = inner[ring]
    return Image.fromarray(np.dstack([out, al]).clip(0, 255).astype(np.uint8), "RGBA"), int(gone.sum())


if __name__ == "__main__" and "--mouths" not in __import__("sys").argv:
    for key, name, src in PAIRS:
        img = cut(os.path.join(ROOT, "docs", "cast", src))
        img, n = clean_edges(feet(img, key))  # same size as cut(): card_actor's face numbers stay right
        img.save(os.path.join(ROOT, "studio", "cast3d", "assets", f"card_{key}.png"))
        img.save(os.path.join(ROOT, "docs", "cast", f"thumb_{name}.png"))
        print(key, img.size, "backdrop specks removed:", n)


# ------------------------------------------------------------------ talking mouths (made once here, used by card_actor)
def mouths(key):
    """card_<key>_closed.png: the mouth region with the open mouth painted out (OpenCV inpainting, so the skin's own
    light and shade carry across) and a thin smile line; card_<key>_wide.png: the picture's own open mouth, cut out
    softly, which card_actor stretches downward as the voice gets louder."""
    import cv2
    import sys
    sys.path.insert(0, os.path.join(ROOT, "studio"))
    from cast3d.card_actor import FACE
    f = FACE[key]
    src = os.path.join(ROOT, "studio", "cast3d", "assets", f"card_{key}.png")
    rgba = np.asarray(Image.open(src).convert("RGBA"))
    H, W = rgba.shape[:2]
    mx, my = f["mouth"][0] * W, f["mouth"][1] * H
    mw, mh = f["mouth_w"] * W, f["mouth_h"] * H
    bw, bh = int(mw * 1.5), int(mh * 3.4)
    x0, y0 = int(mx - bw / 2), int(my - bh / 2)
    crop = rgba[y0:y0 + bh, x0:x0 + bw, :3].copy()
    # the open mouth: darker / redder than the skin around it
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    yy, xx = np.mgrid[0:bh, 0:bw]
    inside = ((xx - bw / 2) / (mw * 0.7)) ** 2 + ((yy - bh / 2) / (mh * 1.25)) ** 2 < 1
    mouth = inside & ((hsv[..., 2] < 175) | (hsv[..., 1] > 95) | (crop.min(2) > 225))
    mouth = cv2.dilate(mouth.astype(np.uint8) * 255, np.ones((5, 5), np.uint8), iterations=2)
    filled = cv2.inpaint(np.ascontiguousarray(crop[..., ::-1]), mouth, 9, cv2.INPAINT_TELEA)[..., ::-1]
    im = Image.fromarray(filled).convert("RGBA")
    from PIL import ImageDraw
    K = 4
    big = im.resize((bw * K, bh * K), Image.LANCZOS)
    d = ImageDraw.Draw(big)
    lw = max(3, int(mh * K * 0.11))
    d.arc((int((bw / 2 - mw * 0.36) * K), int((bh / 2 - mh * 1.0) * K), int((bw / 2 + mw * 0.36) * K), int((bh / 2 + mh * 0.55) * K)),
          25, 155, fill=(150, 62, 62, 255), width=lw)
    im = big.resize((bw, bh), Image.LANCZOS)
    a = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(a).ellipse((int(bw * 0.06), int(bh * 0.1), int(bw * 0.94), int(bh * 0.9)), fill=255)
    im.putalpha(a.filter(ImageFilter.GaussianBlur(min(bw, bh) * 0.08)))
    im.save(os.path.join(ROOT, "studio", "cast3d", "assets", f"card_{key}_closed.png"))
    # the picture's own open mouth, softly cut out
    wide = Image.fromarray(np.ascontiguousarray(rgba[y0:y0 + bh, x0:x0 + bw]))
    a = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(a).ellipse((int(bw / 2 - mw * 0.6), int(bh / 2 - mh * 0.95), int(bw / 2 + mw * 0.6), int(bh / 2 + mh * 1.25)), fill=255)
    wide.putalpha(a.filter(ImageFilter.GaussianBlur(mh * 0.35)))
    wide.save(os.path.join(ROOT, "studio", "cast3d", "assets", f"card_{key}_wide.png"))
    return (x0 + bw / 2) / W, (y0 + bh / 2) / H, bw / W, bh / H


if __name__ == "__main__" and "--mouths" in __import__("sys").argv:  # Dec 10: only when asked (the cards change, the mouths need not)
    for key, _, _ in PAIRS:
        print(key, "mouth box", [round(v, 4) for v in mouths(key)])


# ------------------------------------------------------------------ blinking eyelids (made once here, used by card_actor)
def lids(key):
    """Dec 10: closed eyes that melt into the face (the old flat skin-coloured ovals showed as discs in close-ups).
    The eye (lashes, white, iris) is found on the picture; the lid is a smooth surface fitted to the skin colours just
    around it (so the light and shade of the cheek carry across), feathered at the rim, with a smiling lash curve.
    Writes card_<key>_lid0/1.png and the lids' place on the card into card_lids.json (fractions: x, y, width, height)."""
    import json
    import sys
    from PIL import ImageDraw
    sys.path.insert(0, os.path.join(ROOT, "studio"))
    from cast3d.card_actor import FACE
    f = FACE[key]
    assets = os.path.join(ROOT, "studio", "cast3d", "assets")
    rgba = np.asarray(Image.open(os.path.join(assets, f"card_{key}.png")).convert("RGBA"))
    H, W = rgba.shape[:2]
    a = rgba[..., :3].astype(np.float32)
    L = a @ np.array([0.299, 0.587, 0.114])
    sat = a.max(2) - a.min(2)
    res = []
    lash = (48, 28, 22, 255)
    for i, (ex, ey) in enumerate(f["eyes"]):
        cx, cy, r = int(ex * W), int(ey * H), int(0.12 * W)
        x0, y0 = cx - r, cy - r
        reg, Lr, sr = a[y0:y0 + 2 * r, x0:x0 + 2 * r], L[y0:y0 + 2 * r, x0:x0 + 2 * r], sat[y0:y0 + 2 * r, x0:x0 + 2 * r]
        lab, _ = ndimage.label(ndimage.binary_closing((Lr < 95) | ((reg.min(2) > 215) & (sr < 25)), iterations=2))
        c = lab[r, r] or np.bincount(lab[r - 5:r + 5, r - 5:r + 5].ravel()).argmax()
        eye = ndimage.binary_fill_holes(lab == c)
        m = ndimage.binary_dilation(eye, iterations=9)
        ring = ndimage.binary_dilation(m, iterations=13) & ~ndimage.binary_dilation(m, iterations=2)
        skin = ring & (Lr > 150) & (reg[..., 0] > reg[..., 2] + 10)
        skin &= Lr >= np.percentile(Lr[skin], 35)  # the lit skin, not the shade in the eye socket
        yy, xx = np.mgrid[0:2 * r, 0:2 * r].astype(np.float32) / (2 * r)
        A = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1)
        fill = np.zeros_like(reg)
        for ch in range(3):
            coef, *_ = np.linalg.lstsq(A[skin], reg[..., ch][skin], rcond=None)
            fill[..., ch] = A @ coef
        ys, xs = np.nonzero(m)
        ys0, xs0 = np.nonzero(eye)
        bx0, bx1, by0, by1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
        al = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4.0)))
        al = np.maximum(al, (ndimage.binary_dilation(eye, iterations=3) * 255).astype(np.uint8))
        sp = Image.fromarray(np.dstack([fill.clip(0, 255), al]).astype(np.uint8), "RGBA").crop((bx0, by0, bx1, by1))
        K = 4
        w, h = sp.size
        big = sp.resize((w * K, h * K), Image.LANCZOS)
        d = ImageDraw.Draw(big)
        ew, eh = xs0.max() - xs0.min(), ys0.max() - ys0.min()
        mx0, mx1 = (xs0.min() - bx0 + ew * 0.14) * K, (xs0.max() - bx0 - ew * 0.14) * K
        my = (ys0.min() - by0 + eh * 0.5) * K
        lw = max(3, int(eh * 0.075 * K))
        d.arc((mx0, my - eh * 0.42 * K, mx1, my + eh * 0.3 * K), 15, 165, fill=lash, width=lw)
        if key == "munna":  # two little lashes at the outer corner
            side = -1 if i == 0 else 1
            ax_, ay_ = (mx0 if side < 0 else mx1) - side * 0.03 * ew * K, my - 0.02 * eh * K
            for dx, dy in ((0.11, -0.16), (0.08, 0.02)):
                d.line((ax_, ay_, ax_ + side * dx * ew * K, ay_ + dy * eh * K), fill=lash, width=max(2, lw * 2 // 3))
        big.resize((w, h), Image.LANCZOS).save(os.path.join(assets, f"card_{key}_lid{i}.png"))
        res.append([round(float((x0 + (bx0 + bx1) / 2) / W), 4), round(float((y0 + (by0 + by1) / 2) / H), 4),
                    round(w / W, 4), round(h / H, 4)])
    p = os.path.join(assets, "card_lids.json")
    meta = json.load(open(p)) if os.path.exists(p) else {}
    meta[key] = res
    json.dump(meta, open(p, "w"), indent=1)
    return res


if __name__ == "__main__" and "--mouths" not in __import__("sys").argv:
    for key, _, _ in PAIRS:
        print(key, "eyelids", lids(key))
