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


if __name__ == "__main__":
    for key, name, src in PAIRS:
        img = cut(os.path.join(ROOT, "docs", "cast", src))
        img.save(os.path.join(ROOT, "studio", "cast3d", "assets", f"card_{key}.png"))
        img.save(os.path.join(ROOT, "docs", "cast", f"thumb_{name}.png"))
        print(key, img.size)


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


if __name__ == "__main__":
    for key, _, _ in PAIRS:
        print(key, "mouth box", [round(v, 4) for v in mouths(key)])
