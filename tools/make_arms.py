"""Dec 15: cuts the children's forearms (with the hands) out of their picture cards, so studio/cast3d/card_actor.py can
swing them at the elbow (wave, clap, walk, talk with the hands). Run again after tools/make_cards.py.

python tools/make_arms.py  ->  studio/cast3d/assets/card_<key>_body.png (the card without forearms),
                               card_<key>_arm0/1.png (left / right in the picture), card_arms.json (place, elbow)"""
import json
import os

import numpy as np
from PIL import Image
from scipy import ndimage as nd

A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio", "cast3d", "assets")
# the box (x0, y0, x1, y1) the forearm lies in, the elbow (just inside the sleeve), the sleeve's hem (two points: the arm
# is what lies beyond it) and the arm's half thickness there; fractions of the picture's width / height
ARMS = {"munna": (((0.0, 0.53, 0.275, 0.70), (0.215, 0.556), ((0.135, 0.548), (0.262, 0.592)), 0.062),
                  ((0.725, 0.53, 1.0, 0.70), (0.785, 0.556), ((0.865, 0.548), (0.738, 0.592)), 0.062)),
        "mama": (((0.0, 0.545, 0.175, 0.72), (0.10, 0.555), ((0.03, 0.555), (0.166, 0.57)), 0.07),
                 ((0.825, 0.545, 1.0, 0.72), (0.90, 0.555), ((0.97, 0.555), (0.829, 0.57)), 0.07))}


def skin(rgb):
    hsv = np.asarray(Image.fromarray(rgb).convert("HSV")).astype(int)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return ((h < 26) | (h > 250)) & (s > 28) & (s < 190) & (v > 110)


def main():
    meta = {}
    for key, arms in ARMS.items():
        im = np.asarray(Image.open(os.path.join(A, f"card_{key}.png")).convert("RGBA")).copy()
        H, W = im.shape[:2]
        body = im.copy()
        meta[key] = []
        for i, ((x0, y0, x1, y1), (ex, ey), (pa, pb), half) in enumerate(arms):
            b = (int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))
            part = im[b[1]:b[3], b[0]:b[2]]
            hsv = np.asarray(Image.fromarray(part[..., :3]).convert("HSV")).astype(int)
            h, sa, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
            yy, xx = np.mgrid[b[1]:b[3], b[0]:b[2]].astype(float)
            ax, ay, bx, by = pa[0] * W, pa[1] * H, pb[0] * W, pb[1] * H
            t = np.clip((xx - ax) / (bx - ax), -0.3, 1.3)
            below = yy - (ay + t * (by - ay))  # how far under the hem (pixels)
            lace = ((h > 232) | (sa < 62)) & (v > 150) & (below < 17) if key == "munna" else np.zeros(h.shape, bool)
            m = skin(part[..., :3]) & (part[..., 3] > 60) & (below > 0) & ~lace
            m = nd.binary_opening(m, iterations=1)
            lab, n = nd.label(m)
            if not n:
                raise SystemExit(f"no arm found: {key} {i}")
            m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))
            m = nd.binary_fill_holes(nd.binary_closing(m, iterations=3)) & ~lace & (below > 0) & (v > 105)
            cloth = ((h > 130) & (h < 185) & (sa > 80)) if key == "mama" else (((h > 225) & (sa > 70)) | (v < 95) | lace)
            rim = nd.binary_dilation(m, iterations=4) & (part[..., 3] > 0) & ~cloth & (below > 0)
            arm = m | rim
            out = part.copy(); out[~arm, 3] = 0
            if key == "munna":  # the red shade of her cuff on the skin: dropped, a swung arm would carry it along
                out[(h > 232) & (sa > 75) & (below < 40), 3] = 0
            # the arm goes on a little inside the sleeve (round end at the elbow), so swinging it never opens a gap
            solid = nd.binary_erosion(m, iterations=3)
            _, (iy, ix) = nd.distance_transform_edt(~solid, return_indices=True)
            ins = ((xx - ex * W) ** 2 + (yy - ey * H) ** 2 < (half * W) ** 2) | ((below < 22) & (below > -4) & nd.binary_dilation(m, iterations=14) & (np.hypot(xx - ex * W, yy - ey * H) < half * W * 1.35))
            cover = nd.binary_erosion((part[..., 3] > 240) & ~arm, iterations=2)  # only where the sleeve hides it at rest
            fill = ins & cover & (~arm | (part[..., 3] < 250))
            out[fill, :3] = part[iy[fill], ix[fill], :3]; out[fill, 3] = 255
            pad = np.zeros((out.shape[0] + 40, out.shape[1], 4), "uint8"); pad[40:] = out  # room for the round end above the box
            yy2, xx2 = np.mgrid[b[1] - 40:b[3], b[0]:b[2]].astype(float)
            cap = ((xx2 - ex * W) ** 2 + (yy2 - ey * H) ** 2 < (half * W) ** 2) & (pad[..., 3] == 0)
            cov = im[b[1] - 40:b[3], b[0]:b[2], 3] > 240
            cov[40:] &= ~arm
            cap &= nd.binary_erosion(cov, iterations=2)
            pad[cap] = (*[int(c) for c in np.median(part[solid][:, :3], axis=0)], 255)
            have = pad[..., 3] > 200
            seam = nd.binary_closing(np.pad(have, 12), iterations=9)[12:-12, 12:-12] & ~have
            seam &= (yy2 - (ay + np.clip((xx2 - ax) / (bx - ax), -0.3, 1.3) * (by - ay))) < 14  # the thin gap at the hem only
            core = nd.binary_erosion(have, iterations=2)
            _, (jy, jx) = nd.distance_transform_edt(~core, return_indices=True)
            pad[seam, :3] = pad[jy[seam], jx[seam], :3]; pad[seam, 3] = 255
            Image.fromarray(pad).save(os.path.join(A, f"card_{key}_arm{i}.png"))
            sub = body[b[1]:b[3], b[0]:b[2]]
            sub[arm, 3] = 0
            if key == "mama":  # skin-coloured leftovers along the jacket
                sub[(below > 2) & ~cloth & (v > 60) & nd.binary_dilation(arm, iterations=8), 3] = 0
            # specks that belong to nothing any more
            meta[key].append(dict(box=[b[0] / W, (b[1] - 40) / H, b[2] / W, b[3] / H], elbow=[ex, ey]))
            print(key, i, int(arm.sum()), "px")
        lab, n = nd.label(body[..., 3] > 40)
        size = nd.sum(body[..., 3] > 40, lab, range(1, n + 1))
        for k_ in range(n):
            if size[k_] < 400:
                body[lab == k_ + 1, 3] = 0
        Image.fromarray(body).save(os.path.join(A, f"card_{key}_body.png"))
    json.dump(meta, open(os.path.join(A, "card_arms.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
