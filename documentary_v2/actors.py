"""People with a face: they stand, walk, look, blink, are afraid and speak in time with a recorded line.

The models are in `assets/cast` (made by `cast_pack.py` from MakeHuman, free). Everything that moves is worked out here with
numpy, so no motion file, service or language model is needed. A person is an actor of ours and never a likeness of a real one.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

CAST = Path(__file__).parent / "assets" / "cast"
PEOPLE = ("commander", "engineer", "villager")          # who can play somebody of the story
MEN, WOMEN = (*PEOPLE, "worker", "gentleman", "sailor"), ("woman", "lady")          # who can stand, walk or sit in a place
# how a feeling sits in a face, softer than the models' own expressions, which are made to be read on a small picture
FEELS = {
    "calm": {"LeftUpperLidClosed": .10, "RightUpperLidClosed": .10},
    "worry": {"LeftInnerBrowUp": .7, "RightInnerBrowUp": .7, "LeftBrowDown": .25, "RightBrowDown": .25, "MouthLeftPullDown": .25, "MouthRightPullDown": .25, "JawDrop": .05},
    "fear": {"LeftUpperLidOpen": .55, "RightUpperLidOpen": .55, "LeftInnerBrowUp": .8, "RightInnerBrowUp": .8, "LeftOuterBrowUp": .25, "RightOuterBrowUp": .25, "NasolabialDeepener": .3, "JawDrop": .16, "MouthLeftPullSide": .18, "MouthRightPullSide": .18},
    "shock": {"LeftUpperLidOpen": .85, "RightUpperLidOpen": .85, "LeftInnerBrowUp": .7, "RightInnerBrowUp": .7, "LeftOuterBrowUp": .6, "RightOuterBrowUp": .6, "JawDrop": .34},
    "resolve": {"LeftBrowDown": .55, "RightBrowDown": .55, "LeftLowerLidUp": .3, "RightLowerLidUp": .3, "lowerLipUp": .2, "MouthLeftPullSide": .12, "MouthRightPullSide": .12},
    "relief": {"LeftCheekUp": .4, "RightCheekUp": .4, "MouthLeftPullUp": .4, "MouthRightPullUp": .4, "LeftUpperLidClosed": .2, "RightUpperLidClosed": .2, "LeftInnerBrowUp": .3, "RightInnerBrowUp": .3},
}
# the shapes a mouth makes; the sound of a recorded line chooses between them
MOUTHS = {"a": {"JawDrop": .55, "MouthLeftPullSide": .1, "MouthRightPullSide": .1}, "e": {"JawDrop": .24, "MouthLeftPullSide": .4, "MouthRightPullSide": .4, "UpperLipUp": .15}, "o": {"JawDrop": .34, "LipsKiss": .55}, "s": {"JawDrop": .08, "MouthLeftPullSide": .25, "MouthRightPullSide": .25, "lowerLipDown": .25, "UpperLipUp": .2}, "m": {"lowerLipUp": .25}}


def matrices(q: np.ndarray) -> np.ndarray:
    w, x, y, z = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(*q.shape[:-1], 3, 3)


def times(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    w, x, y, z = np.moveaxis(a, -1, 0); W, X, Y, Z = np.moveaxis(b, -1, 0)
    return np.stack([w * W - x * X - y * Y - z * Z, w * X + x * W + y * Z - z * Y, w * Y - x * Z + y * W + z * X, w * Z + x * Y - y * X + z * W], -1)


def part_of(q: np.ndarray, k: float) -> np.ndarray:
    """A share of a turn; more than one is allowed."""
    half = np.arccos(np.clip(q[..., :1], -1, 1)); s = np.sin(half); return np.where(s > 1e-6, np.concatenate([np.cos(half * k), q[..., 1:] * np.sin(half * k) / np.maximum(s, 1e-6)], -1), np.array([1, 0, 0, 0.0]))


def euler(x: float, y: float, z: float) -> np.ndarray:
    """Degrees round the person's own axes: x nods forward, y tilts to a side, z turns."""
    q = [np.array([math.cos(math.radians(a) / 2), *(math.sin(math.radians(a) / 2) * v for v in e)]) for a, e in ((x, (1, 0, 0)), (y, (0, 1, 0)), (z, (0, 0, 1)))]; return times(q[2], times(q[1], q[0]))


class Moves:
    """The shared bones, face units and body poses."""
    _one: Any = None

    def __init__(self) -> None:
        z = np.load(CAST / "moves.npz"); self.bones = [str(x) for x in z["bones"]]; self.at = {n: i for i, n in enumerate(self.bones)}; self.parent = z["parent"].astype(int); self.units = {str(n): q for n, q in zip(z["units"], z["unit"])}; self.poses = {str(n): q for n, q in zip(z["poses"], z["pose"])}; self.walk, self.looks = z["walk"], json.loads(str(z["looks"]))

    @classmethod
    def get(cls) -> "Moves":
        cls._one = cls._one or cls(); return cls._one


def mix(a: dict[str, float], b: dict[str, float], k: float) -> dict[str, float]:
    return {n: a.get(n, 0) * (1 - k) + b.get(n, 0) * k for n in {*a, *b}}


class Body:
    """The numbers of one person: points in, points out. Knows nothing of Blender."""

    def __init__(self, name: str) -> None:
        z = np.load(CAST / f"{name}.npz"); self.look = json.loads(str(z["look"])); self.joints = z["joints"].astype("f8"); self.moves = Moves.get(); parts = [k[:-2] for k in z.files if k.endswith("_v")]
        self.parts = {p: {k: z[f"{p}_{k}"] for k in ("v", "f", "uv")} for p in parts}; self.v = np.concatenate([z[f"{p}_v"] for p in parts]).astype("f8"); floor = self.v[:, 2].min(); self.v[:, 2] -= floor; self.joints[:, 2] -= floor; [x.__setitem__("v", x["v"] - np.array([0, 0, floor], "f4")) for x in self.parts.values()]; self.wi = np.concatenate([z[f"{p}_wi"] for p in parts]).astype(int); self.wk = np.concatenate([z[f"{p}_wk"] for p in parts]) / 255.0; self.wk /= np.maximum(self.wk.sum(1, keepdims=True), 1e-6)
        n, self.cut = 0, {}
        for p in parts: self.cut[p] = slice(n, n + len(z[f"{p}_v"])); n = self.cut[p].stop

    def points(self, pose: np.ndarray, turns: dict[str, tuple[float, float, float]], face: dict[str, float]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """All points, and every bone's turn and place."""
        m, q = self.moves, pose.astype("f8").copy()
        for n, k in face.items():
            if abs(k) > 1e-3: q = times(part_of(m.units[n].astype("f8"), k), q)
        for n, a in turns.items(): q[m.at[n]] = times(euler(*a), q[m.at[n]])
        local = matrices(q); R, P = np.zeros((len(q), 3, 3)), np.zeros((len(q), 3)); J = self.joints
        for i, up in enumerate(m.parent):
            if up < 0: R[i], P[i] = local[i], J[i]
            else: R[i], P[i] = R[up] @ local[i], P[up] + R[up] @ (J[i] - J[up])
        T = P - np.einsum("nij,nj->ni", R, J); A = np.einsum("vk,vkij->vij", self.wk, R[self.wi]); return np.einsum("vij,vj->vi", A, self.v) + np.einsum("vk,vki->vi", self.wk, T[self.wi]), R, P


def speech(sound: Path, fps: int) -> list[dict[str, float]]:
    """The mouth for every frame of a recorded line, read from its loudness and its colour: open for loud and dark, wide for bright, round for low, shut for silence."""
    import subprocess
    raw = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(sound), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout, "i2") / 32768; n, out, size = int(len(raw) / 16000 * fps) + 1, [], 640; pad = np.concatenate([np.zeros(size), raw, np.zeros(size * 2)]); hz = np.fft.rfftfreq(size, 1 / 16000)
    rows = [np.abs(np.fft.rfft(pad[(i := int(k / fps * 16000) + size // 2):i + size] * np.hanning(size))) ** 2 for k in range(n)]; loud = np.array([math.sqrt(r.sum()) for r in rows]); top = np.percentile(loud, 92) or 1
    for r, a in zip(rows, loud / top):
        whole = r.sum() + 1e-9; low, mid, high = r[(hz > 80) & (hz < 500)].sum() / whole, r[(hz >= 500) & (hz < 1100)].sum() / whole, r[(hz >= 1100) & (hz < 3000)].sum() / whole; hiss = r[hz >= 3000].sum() / whole; k = min(1.0, a ** .7)
        if a < .07: out.append(dict(MOUTHS["m"])); continue
        v = {"a": mid * 1.6, "e": high * 1.6, "o": low * .55, "s": hiss * 2.0}; t = sum(v.values()) + 1e-9; shape: dict[str, float] = {}
        for name, share in v.items():
            for unit, x in MOUTHS[name].items(): shape[unit] = shape.get(unit, 0) + x * share / t * (k if name != "s" else 1)
        out.append(shape)
    return [mix(mix(out[max(0, i - 1)], out[min(n - 1, i + 1)], .5), out[i], .5) for i in range(n)]


class Actor:
    """A person on the stage. `play(t)` gives, at any second: pose, feeling, where they look and how their limbs turn away from the pose."""

    def __init__(self, s: Any, name: str, at=(0, 0, 0), turn: float = 0.0, play: Any = None, size: float = 1.0, detail: int = 1) -> None:
        import bpy
        self.s, self.body, self.play = s, Body(name), play or (lambda t: {}); self.root = s.empty(at); self.root.rotation_euler.z = math.radians(turn); self.root.scale = (size,) * 3; self.meshes = {}; isinstance(self, Figure) and [self.body.parts.pop(p, None) for p in ("teeth", "tongue", "lash")]; self.phase = (sum(map(ord, name)) % 17) / 5
        for p, x in self.body.parts.items():
            me = bpy.data.meshes.new(f"actor_{p}"); f = x["f"].astype("i4"); tri = f[:, 3] == f[:, 0]; me.from_pydata(x["v"].tolist(), [], [r[:3] if t else r for r, t in zip(f.tolist(), tri)]); uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", np.concatenate([c[:3] if t else c for c, t in zip(x["uv"].astype("f4"), tri)]).ravel())
            me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(self.cloth(p)); o = s.link(bpy.data.objects.new(f"actor_{p}", me)); o.parent = self.root; self.meshes[p] = o
            if p == "lash": o.visible_shadow = False
            if detail and p in ("body", "wear", "eyes"): k = o.modifiers.new("smooth", "SUBSURF"); k.levels = k.render_levels = detail
        s.on(self.move); self.move(0, 0)

    def cloth(self, part: str) -> Any:
        """Skin that light goes into, wet eyes, hair with a sheen, woven cloth."""
        import bpy
        from documentary_v2.cinema import _maths, _node, _nodes
        look = self.body.look; tex = look["tex"]; m = bpy.data.materials.new(f"actor_{part}"); _nodes(m); T = m.node_tree; end = T.nodes.new("ShaderNodeOutputMaterial")
        def image(file: str, data: bool = False) -> Any:
            i = bpy.data.images.load(str(CAST / file), check_existing=True); i.colorspace_settings.name = "Non-Color" if data else "sRGB"; return _node(T, "TexImage", image=i)
        pic = image(tex[part]) if part in tex else None; colour = pic.outputs[0] if pic else None; clear = pic is not None and tex[part].endswith(".png") and part not in ("wear", "shoes"); at = _node(T, "NewGeometry").outputs["Position"]
        if part == "eyes": colour = _node(T, "BrightContrast", {"Color": colour, "Bright": .04, "Contrast": .10}).outputs[0]
        if part == "body" and look.get("tan"): colour = _node(T, "MixRGB", {0: 1.0, 1: colour, 2: (*look["tan"], 1)}, blend_type="MULTIPLY").outputs[0]
        if part in ("wear", "hair", "brow"): colour = _node(T, "MixRGB", {0: 1.0, 1: _node(T, "HueSaturation", {"Saturation": .0 if part == "wear" else .8, "Value": 1.0, "Color": _node(T, "Gamma", {"Color": colour, "Gamma": .38 if part == "wear" else 1.0}).outputs[0]}).outputs[0], 2: (*(look["dye"] if part == "wear" else look["hue"] if part == "hair" else (.6, .5, .4)), 1)}, blend_type="MULTIPLY").outputs[0]
        rough = {"body": .46, "eyes": .06, "hair": .62, "teeth": .18, "tongue": .3, "shoes": .3, "wear": .86}.get(part, .6); b = _node(T, "BsdfPrincipled", {"Roughness": rough}); T.links.new(colour, b.inputs["Base Color"]) if colour else setattr(b.inputs["Base Color"], "default_value", (.80, .77, .70, 1))
        if part in ("body", "tongue", "teeth"): b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value, b.inputs["Subsurface Radius"].default_value = (.35, .012, (1.0, .35, .18)) if part == "body" else (.3, .006, (1, .5, .4))
        if part == "body":          # pores, and skin that shines unevenly
            uv = _node(T, "TexCoord").outputs["UV"]; pore = _node(T, "TexNoise", {"Vector": uv, "Scale": 620, "Detail": 3, "Roughness": .7}).outputs[0]; patch = _node(T, "TexNoise", {"Vector": uv, "Scale": 34, "Detail": 3}).outputs[0]
            T.links.new(_node(T, "Bump", {"Strength": .22, "Distance": .0011, "Height": pore}).outputs[0], b.inputs["Normal"]); T.links.new(_maths(T, "ADD", .30, _maths(T, "MULTIPLY", patch, .30)), b.inputs["Roughness"])
        elif f"{part}_n" in tex: T.links.new(_node(T, "NormalMap", {"Strength": 1.0, "Color": image(tex[f"{part}_n"], True).outputs[0]}).outputs[0], b.inputs["Normal"])
        if part == "hair": b.inputs["Specular IOR Level"].default_value, b.inputs["Anisotropic"].default_value = .10, .6
        if part == "eyes": b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 1.0, .02
        shade = b.outputs[0]
        if clear and part != "eyes": shade = _node(T, "MixShader", {0: _maths(T, "MINIMUM", 1, _maths(T, "MULTIPLY", pic.outputs[1], .5 if part == "lash" else 1.25)), 1: _node(T, "BsdfTransparent").outputs[0], 2: shade}).outputs[0]
        elif clear: shade = _node(T, "MixShader", {0: pic.outputs[1], 1: _node(T, "MixShader", {0: .05, 1: _node(T, "BsdfTransparent").outputs[0], 2: _node(T, "BsdfGlossy", {"Roughness": .02}).outputs[0]}).outputs[0], 2: shade}).outputs[0]
        T.links.new(shade, end.inputs[0]); return m

    def skin(self, k: float) -> None:
        """An actor made smaller: light goes less far into the skin, and pores are finer."""
        for o in self.meshes.values():
            for n in o.active_material.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED": n.inputs["Subsurface Scale"].default_value *= k
                elif n.type == "BUMP": n.inputs["Distance"].default_value *= k

    def move(self, t: float, u: float) -> None:
        d = self.play(t); m = self.body.moves; pose = d.get("pose", "standing01"); q = m.poses[pose] if isinstance(pose, str) else pose
        if (w := d.get("walk")) is not None: k = (w % 1) * (len(m.walk) - 1); i = int(k); a, b = m.walk[i].astype("f8"), m.walk[min(i + 1, len(m.walk) - 1)].astype("f8"); b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); q = a + (b - a) * (k - i); q = q / np.linalg.norm(q, axis=-1, keepdims=True)
        feel = d.get("feel", "calm"); face = dict(FEELS[feel] if isinstance(feel, str) else feel); p = self.phase; breath = math.sin(t * 1.9 + p); x, z = d.get("gaze", (0, 0)); x += .8 * math.sin(t * 7.3 + p) * (math.sin(t * 1.7 + p) > .75); mouth = d.get("mouth")
        if mouth: keep = {n: v for n, v in face.items() if not n.startswith(("Jaw", "Lips", "Mouth", "lowerLip", "UpperLip"))}; face = {**keep, **{n: v + .25 * face.get(n, 0) for n, v in mouth.items()}}
        blink = d.get("blink"); blink = max(0.0, 1 - abs(((t + p) % 3.1) - .15) / .11) if blink is None else blink
        for side in ("Left", "Right"): face[f"{side}UpperLidClosed"] = face.get(f"{side}UpperLidClosed", 0) * (1 - blink) + blink; face[f"{side}UpperLidOpen"] = face.get(f"{side}UpperLidOpen", 0) * (1 - blink)
        turns = {n: tuple(v) for n, v in d.get("turn", {}).items()}
        for n, extra in (("eye.L", (-z, 0, x)), ("eye.R", (-z, 0, x)), ("spine02", (-.5 * breath, 0, 0)), ("neck02", (.35 * breath + .7 * math.sin(t * .83 + p), .5 * math.sin(t * .61 + p), .9 * math.sin(t * .47 + p)))): a = turns.get(n, (0, 0, 0)); turns[n] = tuple(i + j for i, j in zip(a, extra))
        co, self.R, self.P = self.body.points(q, turns, face)
        for part, o in self.meshes.items(): me = o.data; me.vertices.foreach_set("co", co[self.body.cut[part]].astype("f4").ravel()); me.update()

    def place(self, bone: str) -> tuple[float, float, float]:
        """Where a bone is now, in the room."""
        i = self.body.moves.at[bone]; a = self.root.rotation_euler.z; x, y, z = self.P[i] * self.root.scale[0]; l = self.root.location; return (l.x + x * math.cos(a) - y * math.sin(a), l.y + x * math.sin(a) + y * math.cos(a), l.z + z)


SIT = {**{f"upperleg01.{e}": (-62, 0, 0) for e in "LR"}, **{f"lowerleg01.{e}": (82, 0, 0) for e in "LR"}, **{f"upperarm01.{e}": (14, 0, 0) for e in "LR"}, **{f"lowerarm01.{e}": (-22, 0, 0) for e in "LR"}}          # on a chair; the hips are .99 m above the root, so the root goes .5 m down


class Figure(Actor):
    """Somebody in a place, seen whole: walks, stands or sits, in clothes of any colour. Teeth and lashes are left out, nobody sees them from there."""

    def __init__(self, s: Any, name: str, at=(0, 0, 0), turn: float = 0.0, pace: float = 0.0, phase: float = 0.0, dye: tuple | None = None, size: float = 1.0, pose: str = "", arms: dict | None = None) -> None:
        self.dye = dye; away = (math.sin(math.radians(turn)), -math.cos(math.radians(turn))); start = at; sits = pose == "sit"; still = "standing01" if sits else pose or ("standing01", "standing02", "standing04")[int(phase * 89) % 3]

        def play(t: float) -> dict:
            if sits: return {"pose": still, "gaze": (9 * math.sin(t * .5 + phase * 9), 0), "turn": {**SIT, **(arms or {})}}
            if not pace: return {"pose": still, "gaze": (9 * math.sin(t * .5 + phase * 9), 0), "turn": arms or {}}
            self.root.location.x, self.root.location.y = start[0] + away[0] * pace * t, start[1] + away[1] * pace * t
            return {"walk": pace * t / (1.45 * size) + phase, "turn": arms or {}}
        super().__init__(s, name, at, turn, play, size, 0); self.phase = phase * 7

    def cloth(self, part: str) -> Any:
        if part == "wear" and self.dye: self.body.look = {**self.body.look, "dye": self.dye}
        return super().cloth(part)
