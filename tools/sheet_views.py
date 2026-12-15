"""Cuts the turnaround (front, side, back) of the two children out of the owner's model sheet (docs/cast/sheet/model_sheet.png).
python tools/sheet_views.py -> docs/cast/sheet/<key>_<front|side|back>.png, transparent, all 1400 px from sole to hair top"""
import os

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "docs", "cast", "sheet")
# x0, x1 of each figure in the first row
BOX = {("munna", "front"): (1, 169), ("mama", "front"): (162, 296), ("munna", "side"): (574, 692), ("mama", "side"): (698, 820),
       ("munna", "back"): (826, 966), ("mama", "back"): (964, 1082)}
Z = 5


def main():
    im = cv2.imread(os.path.join(D, "model_sheet.png"))
    for (key, view), (x0, x1) in BOX.items():
        c = im[2:345, x0:x1]
        h, w = c.shape[:2]
        # the backdrop: a smooth grey, fitted row by row from grey pixels
        g = c.astype(np.float32)
        sat = g.max(2) - g.min(2)
        mk = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
        grey = (sat < 14) & (g.mean(2) > 120) & (g.mean(2) < 200)
        mk[~grey] = cv2.GC_PR_FGD
        mk[sat > 60] = cv2.GC_FGD
        mk[g.mean(2) < 75] = cv2.GC_FGD
        mk[:2] = cv2.GC_BGD
        a, b = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(c, mk, None, a, b, 6, cv2.GC_INIT_WITH_MASK)
        m = ((mk == 1) | (mk == 3)).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
        m = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
        # white shirt, lace and soles inside the figure belong to it
        ff = np.zeros((h + 2, w + 2), np.uint8); inv = (1 - m).copy()
        cv2.copyMakeBorder(inv, 0, 0, 0, 0, cv2.BORDER_CONSTANT)
        for x in range(w):
            for y in (0, h - 1):
                if inv[y, x] == 1:
                    cv2.floodFill(inv, ff, (x, y), 2)
        for y in range(h):
            for x in (0, w - 1):
                if inv[y, x] == 1:
                    cv2.floodFill(inv, ff, (x, y), 2)
        n, lab, st, _ = cv2.connectedComponentsWithStats((inv == 1).astype(np.uint8))
        for k in range(1, n):
            if st[k, 4] < 60:
                m[lab == k] = 1
        big = cv2.resize(c, None, fx=Z, fy=Z, interpolation=cv2.INTER_LANCZOS4)
        big = cv2.addWeighted(big, 1.5, cv2.GaussianBlur(big, (0, 0), 3.2), -0.5, 0)
        al = cv2.GaussianBlur(cv2.resize(m * 255, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC), (0, 0), 3.5)
        al = np.clip((al.astype(np.float32) - 110) * 4, 0, 255).astype(np.uint8)
        ys, xs = np.nonzero(al > 128)
        out = np.dstack([big, al])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        k = 1400 / out.shape[0]
        out = cv2.resize(out, (round(out.shape[1] * k), 1400), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        cv2.imwrite(os.path.join(D, f"{key}_{view}.png"), out)
        print(key, view, out.shape)


if __name__ == "__main__":
    main()
