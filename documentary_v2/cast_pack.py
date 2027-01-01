"""Makes the studio's actors out of MakeHuman's free models, once, on a developer's machine. The daily film only reads the result (`assets/cast`).

    python -m documentary_v2.cast_pack <folder "data" of the Ubuntu/Debian package makehuman-data 1.1.1>

A person is the base body moved towards an age, a build and a face of their own; clothes, hair, brows, lashes, eyes and teeth follow the body.
Characters made with MakeHuman are free for every use (CC0); the models themselves are AGPL3, see assets/cast/README.md.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent / "assets" / "cast"
MOST = 6          # bones that may pull one point of skin
FACE = ["eyebrows/eyebrows-trans-down", "nose/nose-hump-incr", "chin/chin-width-incr", "chin/chin-prominent-incr"]
# skin, age 0 young .. 1 old, how people of a region are built, muscles, height, face of their own, clothes, their colour (None: as they are), shoes, hair, its colour, brows, eyes
PEOPLE = {
    "commander": dict(skin="old_lightskinned_male_diffuse", age=.42, region={"caucasian": 1}, muscle=.35, tall=.25, face={"chin/chin-width-incr": .5, "chin/chin-prominent-incr": .35, "nose/nose-scale-vert-incr": .25, "head/head-rectangular": .45, "mouth/mouth-scale-horiz-incr": .3, "eyebrows/eyebrows-trans-down": .3}, wear="male_casualsuit01", dye=(.97, .98, .97), shoes="shoes03", hair="short04", hue=(1.0, .80, .62), brow="eyebrow011", eye="grey"),
    "engineer": dict(skin="young_lightskinned_male_diffuse2", age=.18, region={"caucasian": 1}, muscle=.1, tall=.1, face={"head/head-oval": .5, "nose/nose-scale-depth-incr": .3, "chin/chin-width-decr": .25, "mouth/mouth-scale-horiz-decr": .15}, wear="male_casualsuit03", dye=(.74, .77, .80), shoes="shoes03", hair="short04", hue=(.30, .22, .16), brow="eyebrow010", eye="brown"),
    "villager": dict(skin="middleage_lightskinned_male_diffuse", tan=(.66, .50, .40), age=.35, region={"asian": .35, "caucasian": .65}, muscle=.15, tall=.0, face={"nose/nose-hump-incr": .45, "head/head-oval": .35, "chin/chin-width-decr": .15}, wear="male_casualsuit01", dye=(.62, .55, .42), shoes="shoes04", hair="short01", hue=(.10, .08, .07), brow="eyebrow012", eye="brown"),
}
PEOPLE.update({
    "woman": dict(sex="female", skin="young_lightskinned_female_diffuse", age=.15, region={"caucasian": .7, "asian": .3}, muscle=.1, tall=.05, face={"head/head-oval": .4}, wear="female_casualsuit01", dye=(.70, .72, .78), shoes="shoes04", hair="ponytail01", hue=(.20, .13, .09), brow="eyebrow010", eye="brown"),
    "lady": dict(sex="female", skin="middleage_lightskinned_female_diffuse", age=.35, region={"caucasian": 1}, muscle=.1, tall=.1, face={"head/head-oval": .3}, wear="female_elegantsuit01", dye=(.55, .20, .20), shoes="shoes01", hair="bob01", hue=(.45, .28, .16), brow="eyebrow011", eye="brown"),
    "worker": dict(skin="middleage_lightskinned_male_diffuse2", age=.3, region={"caucasian": .7, "asian": .3}, muscle=.6, tall=.05, face={"chin/chin-width-incr": .5, "head/head-square": .4}, wear="male_worksuit01", dye=(.45, .50, .62), shoes="shoes04", hair="short02", hue=(.16, .11, .08), brow="eyebrow012", eye="brown"),
    "gentleman": dict(skin="old_lightskinned_male_diffuse2", age=.45, region={"caucasian": 1}, muscle=.1, tall=.15, face={"head/head-rectangular": .3, "nose/nose-hump-incr": .3}, wear="male_elegantsuit01", dye=(.22, .23, .27), shoes="shoes03", hair="short03", hue=(.5, .48, .46), brow="eyebrow011", eye="grey"),
    "sailor": dict(skin="young_darkskinned_male_diffuse", age=.15, region={"african": 1}, muscle=.4, tall=.1, face={"head/head-oval": .3}, wear="male_casualsuit04", dye=(.60, .62, .66), shoes="shoes04", hair="short04", hue=(.06, .05, .05), brow="eyebrow012", eye="brown"),
})
POSES = ["standing01", "standing02", "standing04", "sit01", "run01", "fly01"]


def up(v: np.ndarray) -> np.ndarray: return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1) * .1          # decimetres with y up -> metres with z up; the person looks along -y


def quat(m: np.ndarray) -> np.ndarray:
    """Rotation matrices (n,3,3) -> quaternions w x y z, taken from the largest part so that no half turn is lost."""
    t = np.stack([1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2], 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2], 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2]], 1); k = t.argmax(1); a, b, c = m[:, 2, 1], m[:, 0, 2], m[:, 1, 0]; d, e, f = m[:, 1, 2], m[:, 2, 0], m[:, 0, 1]; s = np.sqrt(t.max(1)) * 2
    rows = [np.stack([s / 4, (a - d) / s, (b - e) / s, (c - f) / s], 1), np.stack([(a - d) / s, s / 4, (c + f) / s, (b + e) / s], 1), np.stack([(b - e) / s, (c + f) / s, s / 4, (a + d) / s], 1), np.stack([(c - f) / s, (b + e) / s, (a + d) / s, s / 4], 1)]
    q = np.stack(rows, 1)[np.arange(len(m)), k]; return q * np.where(q[:, :1] < 0, -1, 1)


def turns(path: Path, bones: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """A BVH file as quaternions (frames, bones, 4) and the way of the hips (frames, 3)."""
    names, sizes = [], []; head, _, motion = path.read_text().partition("MOTION")
    for line in head.splitlines():
        w = line.split()
        if w and w[0] in ("ROOT", "JOINT"): names.append(w[1])
        elif w and w[0] == "CHANNELS": sizes.append(w[2:])
    rows = np.array([[float(x) for x in r.split()] for r in motion.strip().splitlines()[2:]]); out = np.zeros((len(rows), len(bones), 4), "f4"); out[..., 0] = 1; way = np.zeros((len(rows), 3), "f4"); at = 0
    for name, ch in zip(names, sizes):
        m = np.repeat(np.eye(3)[None], len(rows), 0)
        for k, c in enumerate(ch):
            v = rows[:, at + k]
            if c.endswith("position"): way[:, "XYZ".index(c[0])] = v * .1; continue
            a = np.radians(v); i, j = [(1, 2), (2, 0), (0, 1)]["XYZ".index(c[0])]; r = np.repeat(np.eye(3)[None], len(rows), 0); r[:, i, i] = r[:, j, j] = np.cos(a); r[:, j, i] = np.sin(a); r[:, i, j] = -np.sin(a); m = m @ r
        at += len(ch)
        if name in bones: out[:, bones.index(name)] = quat(m)
    return out, way


class Models:
    def __init__(self, data: Path) -> None:
        self.data = data; self.t = np.load(data / "targets.npz"); b = np.load(data / "3dobjs" / "base.npz"); self.base = b["coord"].astype("f8"); self.uv = b["texco"]; keep = b["group"] == 0; self.faces, self.fuv = b["fvert"][keep].astype("i4"), b["fuvs"][keep].astype("i4")
        rig = json.loads((data / "rigs" / "default.mhskel").read_text()); weights = json.loads((data / "rigs" / "default_weights.mhw").read_text())["weights"]; todo, self.bones = dict(rig["bones"]), []
        while todo: [self.bones.append(n) or todo.pop(n) for n in list(todo) if not todo[n]["parent"] or todo[n]["parent"] in self.bones]
        self.parent = [self.bones.index(rig["bones"][n]["parent"]) if rig["bones"][n]["parent"] else -1 for n in self.bones]; self.joint = [rig["joints"][rig["bones"][n]["head"]] for n in self.bones]
        self.w = np.zeros((len(self.base), len(self.bones)), "f4")
        for n, rows in weights.items():
            if rows: i, v = np.array(rows).T; self.w[i.astype(int), self.bones.index(n)] = v
        self.w /= np.maximum(self.w.sum(1, keepdims=True), 1e-6)

    def add(self, v: np.ndarray, name: str, k: float) -> None:
        if k: v[self.t[f"targets/{name}.index"]] += self.t[f"targets/{name}.vector"] * 1e-3 * k

    def body(self, p: dict) -> np.ndarray:
        v = self.base.copy(); ages = {"young": 1 - p["age"], "old": p["age"]}; m = p["muscle"]; sex = p.get("sex", "male")
        for age, a in ages.items():
            for r, k in p["region"].items(): self.add(v, f"macrodetails/{r}-{sex}-{age}", a * k)
            for muscle, b in (("averagemuscle", 1 - m), ("maxmuscle", m)):
                self.add(v, f"macrodetails/universal-{sex}-{age}-{muscle}-averageweight", a * b); self.add(v, f"macrodetails/height/{sex}-{age}-{muscle}-averageweight-maxheight", a * b * p["tall"]); self.add(v, f"macrodetails/proportions/{sex}-{age}-{muscle}-averageweight-idealproportions", a * b * .5)
        for n, k in p["face"].items(): self.add(v, n, k)
        return v

    def worn(self, folder: Path, body: np.ndarray) -> dict:
        """Something that is worn: every point hangs on three points of the body."""
        text = next(folder.glob("*.mhclo")).read_text(errors="ignore").splitlines(); scale = np.ones(3); refs, gone, mode, axis = [], set(), "", {"x_scale": 0, "y_scale": 1, "z_scale": 2}
        for line in text:
            w = line.split()
            if not w or w[0].startswith("#"): continue
            if w[0] in axis: scale[axis[w[0]]] = abs(body[int(w[1])][axis[w[0]]] - body[int(w[2])][axis[w[0]]]) / float(w[3])
            elif w[0] in ("verts", "delete_verts", "weights"): mode = w[0]
            elif not w[0][0].isdigit(): continue
            elif mode == "verts": refs.append([float(x) for x in w] if len(w) > 1 else [float(w[0])] * 3 + [1, 0, 0, 0, 0, 0])
            elif mode == "delete_verts":
                last, run = 0, False
                for x in w:
                    if x == "-": run = True
                    else: gone.update(range(last if run else int(x), int(x) + 1)); last, run = int(x), False
        r = np.array(refs); i, k = r[:, :3].astype(int), r[:, 3:6]; m = np.load(next(folder.glob("*.npz")))
        return {"v": (body[i] * k[..., None]).sum(1) + r[:, 6:9] * scale, "w": (self.w[i] * np.abs(k)[..., None]).sum(1), "f": m["fvert"].astype("i4"), "uv": m["texco"], "fuv": m["fuvs"].astype("i4"), "gone": gone}


def small(m: Models, v: np.ndarray, w: np.ndarray, f: np.ndarray, uv: np.ndarray, fuv: np.ndarray) -> dict:
    """Only the points that are used, with their strongest bones."""
    used, inv = np.unique(f, return_inverse=True); i = np.argsort(-w[used], 1)[:, :MOST]; k = np.take_along_axis(w[used], i, 1); k = k / np.maximum(k.sum(1, keepdims=True), 1e-6)
    return {"v": up(v[used]).astype("f4"), "f": inv.reshape(f.shape).astype("u2"), "uv": uv[fuv].astype("f2"), "wi": i.astype("u1"), "wk": np.round(k * 255).astype("u1")}


def picture(path: Path, size: int, out: Path) -> str:
    from PIL import Image
    im = Image.open(path); clear = im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getextrema()[3][0] < 250; im = im.convert("RGBA" if clear else "RGB"); im.thumbnail((size, size), Image.LANCZOS)
    to = out / f"{path.stem}.{'png' if clear else 'jpg'}"; im.save(to, **({"optimize": True} if clear else {"quality": 88})); return to.name


def main(argv: list[str]) -> int:
    m = Models(Path(argv[0])); d = m.data; HERE.mkdir(parents=True, exist_ok=True); units = json.loads((d / "poseunits" / "face-poseunits.json").read_text())["framemapping"]; unit = turns(d / "poseunits" / "face-poseunits.bvh", m.bones)[0]; pose = np.concatenate([turns(d / "poses" / f"{p}.bvh", m.bones)[0][:1] for p in POSES]); walk, way = turns(d / "animations" / "walks" / "walk1.bvh", m.bones)
    looks = {f.stem: json.loads(f.read_text(encoding="utf-8"))["unit_poses"] for f in sorted((d / "expressions").glob("*.mhpose"))}
    np.savez_compressed(HERE / "moves.npz", bones=np.array(m.bones), parent=np.array(m.parent, "i2"), units=np.array(units), unit=unit.astype("f4"), poses=np.array(POSES), pose=pose, walk=walk, way=way, looks=np.array(json.dumps(looks)))
    for name, p in PEOPLE.items():
        if argv[1:] and name not in argv[1:]: continue
        body = m.body(p); parts, tex = {}, {}; wear = {"wear": d / "clothes" / p["wear"], "shoes": d / "clothes" / p["shoes"], "hair": d / "hair" / p["hair"], "brow": d / "eyebrows" / p["brow"], "lash": d / "eyelashes" / "eyelashes02", "eyes": d / "eyes" / "high-poly", "teeth": d / "teeth" / "teeth_base", "tongue": d / "tongue" / "tongue01"}; gone = np.zeros(len(body), bool)
        for k, folder in wear.items():
            x = m.worn(folder, body); parts[k] = small(m, x["v"], x["w"], x["f"], x["uv"], x["fuv"])
            if k in ("wear", "shoes") and x["gone"]: gone[list(x["gone"])] = True
            for what, mark in (("", "_diffuse"), ("_n", "_normal")):
                if found := sorted(folder.glob(f"*{mark}.png")) or (not what and k in ("brow", "lash", "teeth", "tongue") and sorted(folder.glob("*.png"))): tex[k + what] = picture(found[0], 1024, HERE)
        tex["eyes"] = picture(d / "eyes" / "materials" / f"{p['eye']}_eye.png", 1024, HERE); tex["body"] = picture(d / "skins" / "textures" / f"{p['skin']}.png", 2048, HERE); seen = ~gone[m.faces].any(1); parts["body"] = small(m, body, m.w, m.faces[seen], m.uv, m.fuv[seen])
        np.savez_compressed(HERE / f"{name}.npz", joints=up(np.array([body[j].mean(0) for j in m.joint])).astype("f4"), look=np.array(json.dumps({"tex": tex, "dye": p["dye"], "hue": p["hue"], "tan": p.get("tan")})), **{f"{a}_{b}": v for a, part in parts.items() for b, v in part.items()})
        print(name, {k: len(v["v"]) for k, v in parts.items()}, tex)
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
