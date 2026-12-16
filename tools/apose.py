"""A-pose pictures of the two children (arms away from the body) made from the owner's pictures with the puppet's parts
(tools/make_rig.py): the input for the image-to-3D model, which needs the arms free of the body.
python tools/apose.py -> docs/cast/sheet/<key>_apose.png (transparent)"""
import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "studio", "cast3d", "assets")
UP = {"munna": (14, 6), "mama": (46, 8)}
K = 2


def main():
    rig, arms = json.load(open(os.path.join(A, "card_rig.json"))), json.load(open(os.path.join(A, "card_arms.json")))
    op = lambda k, n: (lambda im: im.resize((im.width * K, im.height * K), Image.LANCZOS))(Image.open(os.path.join(A, f"card_{k}_{n}.png")).convert("RGBA"))
    for key, (up, fo) in UP.items():
        W, H = Image.open(os.path.join(A, f"card_{key}_torso.png")).size
        W, H = W * K, H * K
        P = int(0.2 * H)
        full = (W + 2 * P, H + P // 2)
        cv = Image.new("RGBA", full, (0, 0, 0, 0))

        def put(im, x, y):
            l = Image.new("RGBA", full, (0, 0, 0, 0)); l.paste(im, (P + round(x), P // 4 + round(y))); return l
        for i in (0, 1):
            b = rig[key]["legs"][i]["box"]; cv.alpha_composite(put(op(key, f"leg{i}"), b[0] * W, b[1] * H))
        cv.alpha_composite(put(op(key, "torso"), 0, 0))
        for i in (0, 1):
            s, a = rig[key]["sleeves"][i], arms[key][i]
            sg = -1 if i == 0 else 1
            px, py = P + s["pivot"][0] * W, P // 4 + s["pivot"][1] * H
            f = put(op(key, f"arm{i}"), a["box"][0] * W, a["box"][1] * H).rotate(sg * fo, center=(P + a["elbow"][0] * W, P // 4 + a["elbow"][1] * H), resample=Image.BICUBIC)
            f.alpha_composite(put(op(key, f"sleeve{i}"), s["box"][0] * W, s["box"][1] * H))
            cv.alpha_composite(f.rotate(sg * up, center=(px, py), resample=Image.BICUBIC))
        cv.save(os.path.join(ROOT, "docs", "cast", "sheet", f"{key}_apose.png"))


if __name__ == "__main__":
    main()
