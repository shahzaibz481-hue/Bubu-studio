"""Dec 15 (owner: "animations are not realistic yet"): cuts the children's pictures into the parts of a puppet, so that
studio/cast3d/card_actor.py can move them like a real child: whole arms from the shoulder, forearms, legs with knees.
Needs tools/make_cards.py and tools/make_arms.py first.

python tools/make_rig.py  ->  assets/card_<key>_torso.png (head, hair, body: no arms, no legs; what the arms covered is
                              painted in), card_<key>_sleeve0/1.png, card_<key>_leg0/1.png, card_rig.json"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "studio", "cast3d", "assets")
# the left sleeve in the picture (x, y fractions); the right one is its mirror image about `mid`
RIG = {
    "munna": dict(mid=0.5, shoulder=(0.295, 0.418), disc=0.066,
                  sleeve=((0.300, 0.380), (0.330, 0.388), (0.337, 0.42), (0.337, 0.47), (0.322, 0.505), (0.272, 0.600), (0.235, 0.594),
                          (0.148, 0.556), (0.140, 0.528), (0.215, 0.452), (0.270, 0.394))),
    "mama": dict(mid=0.5, shoulder=(0.170, 0.420), disc=0.095,
                 sleeve=((0.175, 0.380), (0.215, 0.393), (0.243, 0.43), (0.246, 0.47), (0.236, 0.51), (0.216, 0.548), (0.208, 0.572),
                         (0.0, 0.572), (0.0, 0.50), (0.06, 0.43), (0.125, 0.386))),
}


def poly(W, H, pts, flip):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([((1 - x if flip else x) * W, y * H) for x, y in pts], fill=255)
    return np.asarray(m) > 0


def crop(im, m, pad=2):
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = max(0, xs.min() - pad), min(im.shape[1], xs.max() + 1 + pad), max(0, ys.min() - pad), min(im.shape[0], ys.max() + 1 + pad)
    out = im[y0:y1, x0:x1].copy()
    out[~m[y0:y1, x0:x1], 3] = 0
    return out, [x0 / im.shape[1], y0 / im.shape[0], x1 / im.shape[1], y1 / im.shape[0]]


def main():
    meta = {}
    for key, R in RIG.items():
        body = np.asarray(Image.open(os.path.join(A, f"card_{key}_body.png")).convert("RGBA")).copy()  # no forearms
        H, W = body.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W]
        hsv = np.asarray(Image.fromarray(body[..., :3]).convert("HSV")).astype(int)
        hh, ss, vv = hsv[..., 0], hsv[..., 1], hsv[..., 2]
        on = body[..., 3] > 0
        torso = body.copy()
        info = dict(sleeves=[], legs=[])
        # ---------------------------------------------------------- sleeves
        for i in (0, 1):
            m = poly(W, H, R["sleeve"], bool(i)) & on
            if key == "munna":  # only the cloth (pink, white lace), not the hair round it
                cloth = (vv > 120) & ((hh > 215) | (ss < 90))
                m &= nd.binary_closing(cloth, iterations=2)
                lab, n = nd.label(m)
                m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))
                m = nd.binary_fill_holes(m)
            m = nd.binary_opening(m, structure=np.ones((3, 3)), iterations=2) & m  # no thin scraps hanging on the cuff
            lab, n = nd.label(m)
            m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))
            sx, sy = (1 - R["shoulder"][0] if i else R["shoulder"][0]), R["shoulder"][1]
            img, bx = crop(body, m)
            Image.fromarray(img).save(os.path.join(A, f"card_{key}_sleeve{i}.png"))
            info["sleeves"].append(dict(box=bx, pivot=[sx, sy]))
            keep = (np.hypot(xx - sx * W, yy - sy * H) < R["disc"] * W)
            hole = nd.binary_dilation(m, iterations=1) & ~keep
            if key == "munna":  # behind her arm is her long hair: mirrored from the hair beside the sleeve, row by row
                hair = on & (vv < 130) & ((hh < 40) | (hh > 235)) & ~nd.binary_dilation(m, iterations=4)
                side = (xx < W * 0.33) if i == 0 else (xx > W * 0.67)
                last = np.arange(int(0.12 * W), int(0.2 * W)) if i == 0 else np.arange(int(0.8 * W), int(0.88 * W))
                for y in np.unique(yy[hole]):
                    cols = np.nonzero(hole[y])[0]
                    src = np.nonzero(hair[y] & side[y])[0]
                    src = src[src < cols.min()] if i == 0 else src[src > cols.max()]
                    if len(src) < 6:
                        src = last
                    last = src
                    run = src[-46:][::-1] if i == 0 else src[:46]  # nearest first
                    d = (cols - cols.min()) if i == 0 else (cols.max() - cols)
                    L = len(run)
                    k = d % (2 * L)
                    k = np.where(k < L, k, 2 * L - 1 - k)
                    torso[y, cols, :3] = (body[y, run[k], :3] * 0.8).astype("uint8")  # a little darker: it lies in the arm's shade
                    torso[y, cols, 3] = 255
                tips = (0.536 + 0.007 * np.sin(xx / W * 47) + 0.004 * np.sin(xx / W * 103 + 1.3)) * H  # the hair ends in soft points
                torso[hole & (yy > tips), 3] = 0
            else:
                torso[hole, 3] = 0
            print(key, "sleeve", i, int(m.sum()))
        # ---------------------------------------------------------- legs
        if key == "munna":
            lace = on & (ss < 95) & (vv > 190) & (yy > 0.78 * H) & (yy < 0.845 * H)
            hem = np.full(W, int(0.80 * H))
            for x in range(W):
                ys = np.nonzero(lace[:, x])[0]
                if len(ys):
                    hem[x] = ys.max()
            hem = nd.maximum_filter1d(hem, 5)
            low = on & (yy > hem[None, :]) & (yy > 0.79 * H)
            top, hip, knee, ankle = 0.74, 0.765, 0.845, 0.905
        else:
            blue = (hh > 138) & (hh < 175) & (ss > 165)  # the hoodie's strong blue
            white = (ss < 60) & (vv > 150)
            coat = on & (blue | white) & (yy < 0.69 * H)
            hem = np.full(W, int(0.645 * H))
            for x in range(int(0.17 * W), int(0.83 * W)):
                ys = np.nonzero(coat[:, x] & (yy[:, x] > 0.62 * H))[0]
                if len(ys):
                    hem[x] = min(ys.max(), int(0.688 * H))
            hem = nd.maximum_filter1d(hem, 3)
            low = on & (yy > hem[None, :]) & (xx > 0.0 * W)
            top, hip, knee, ankle = 0.60, 0.685, 0.80, 0.905
        torso[low, 3] = 0
        if key == "mama":  # below the waist only the hoodie's hem and the zip stay on the body layer, the jeans are the legs'
            torso[(yy > 0.643 * H) & ~(blue | (ss < 75)), 3] = 0
        else:  # loose ends of hair and arm beside the dress
            torso[(yy > 0.535 * H) & (yy < 0.66 * H) & ((vv < 125) | (hh < 30)) & (np.abs(xx / W - 0.5) > 0.17), 3] = 0
        for i in (0, 1):
            half = (xx < 0.5 * W) if i == 0 else (xx >= 0.5 * W)
            m = low & half
            lab, n = nd.label(m)
            m = lab == 1 + int(np.argmax(nd.sum(m, lab, range(1, n + 1))))
            leg = body.copy(); leg[~m, 3] = 0
            # the leg goes on upward under the clothes: the first rows mirrored, so a moving hem never shows a gap
            first = np.array([np.nonzero(m[:, x])[0].min() if m[:, x].any() else -1 for x in range(W)])
            lim = int((0.846 if key == "munna" else 0.70) * H)  # only columns where the leg really starts at the hem
            for x in np.nonzero((first > 0) & (first < lim))[0]:
                f = first[x] + 2
                for y in range(int(top * H), f):
                    yb = min(H - 1, f + (f - y) % 34)
                    if m[yb, x]:
                        leg[y, x, :3] = body[yb, x, :3]; leg[y, x, 3] = 255
            mm = leg[..., 3] > 0
            img, bx = crop(leg, mm)
            Image.fromarray(img).save(os.path.join(A, f"card_{key}_leg{i}.png"))
            cx = float(np.mean(xx[m & (yy > (hip + 0.03) * H) & (yy < ankle * H)])) / W
            info["legs"].append(dict(box=bx, hip=[cx, hip], knee=[cx, knee], ankle=[cx, ankle]))
            print(key, "leg", i, int(m.sum()), "x", round(cx, 3))
        lab, n = nd.label(torso[..., 3] > 40)
        size = nd.sum(torso[..., 3] > 40, lab, range(1, n + 1))
        for k_ in range(n):
            if size[k_] < 500:
                torso[lab == k_ + 1, 3] = 0
        Image.fromarray(torso).save(os.path.join(A, f"card_{key}_torso.png"))
        meta[key] = info
    json.dump(meta, open(os.path.join(A, "card_rig.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
