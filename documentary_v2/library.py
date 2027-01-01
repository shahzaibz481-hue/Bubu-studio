"""The large store: real models made by thousands of people and given away free (Objaverse, 800,000 objects on Hugging Face).

`data/doc_v2/library.json` holds the ones that were looked at one by one: for a word the model, its true size in metres, where it belongs, which way it
looks and who made it. Only models under CC BY or CC0 are in it, and every maker is named in the text of the video. The file itself is fetched when a
picture needs it; if that fails, the scene shows the next model or something of its own (props.py), so no film ever waits for it. No AI, no key, no cost."""
from __future__ import annotations

import functools
import json
import math
import os
import re
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

FILE = Path(__file__).resolve().parent.parent / "data" / "doc_v2" / "library.json"
HOME = "https://huggingface.co/datasets/allenai/objaverse/resolve/main/"
STORE = Path(os.environ.get("DOC_V2_MODELS", Path(tempfile.gettempdir()) / "doc_v2_models"))
# everyday words with a second meaning: they count as a thing only when somebody has one, or it is one of its kind
TWO_SIDED = set("""watch ring key lock spring fan iron bow cross seal saw plate bowl stamp nail screw bolt drill fork pot cup jar glass match book map bell drum pen scale gear egg bone coffee corn orange chess
table desk chair bed door window stove oven sink cabinet drawer safe barrel shield spear mirror rope hook boot shoe hat glove ticket flag engine turbine battery radio camera clock lamp candle bottle
rock tree bush flower rose well gate wall fence bridge tower cave grave tomb ruins bunker trench castle palace school hotel shop restaurant hospital church temple mosque museum theater factory cart crane van bus train truck car taxi
bear bat fly duck goose turkey kite eagle fox wolf dog cat horse goat pig crow jet glider whale shark squid moon sun earth mars planet sculpture statue bust idol mask helmet crown medal coin diamond pearl crystal treasure uniform dress painting skull skeleton brain tooth mouse computer fuse needle pipe cage bench garage""".split())
VERBS = set("saw rose ring cross well spring ferry fly drill iron plate bow watch spear seal".split())          # the word must follow its article at once: "a wave rose" is no flower
PROPER = re.compile(r"titanic|voyager|sputnik|hubble|stonehenge|colosseum|eiffel|big ben|liberty|buddha|sphinx|rosetta|zeppelin|viking|jupiter|saturn|venus|mars|mercury|earth|moon|sun|moai|great|bible|christmas|rubik", re.I)          # these are written with a capital; any other capital inside a sentence is somebody's name
# not the thing itself: what something is only compared with, and a few fixed phrases
NOT_BEFORE = re.compile(r"(?:\bas \w+ as(?: an?| the)?|\bsize of(?: an?| the)?|\blike(?: an?| the)?|\bcalled(?: the| an?)?|\bnames?d?(?: of)?(?: the| an?)?|\bno|\bwithout(?: an?| any)?|\bwere no|\bwas no|\bwild|\bwater|\bfuel|\bair|\boxygen|\bsilk|\bloaf of|\bloaves of|\blake|\bsea|\briver|\bcaught(?: the)?) $", re.I)
NOT_AFTER = re.compile(r"^(?:[- ]sized|'s eye|s? of (?:air|water|oxygen|fuel|gas|oil|the|his|her)\b|s? (?:team|practice|pitch(?:es)?|fields?|island|skins?|bay|river|street|on the map|appeared|fire\b|and supplies))", re.I)
OWNER = r"(?:an?|his|her|their|its|our|this|that|these|those|one|two|three|four|five|six|seven|eight|nine|ten|dozens? of|hundreds? of|thousands? of|old|small|little|big|huge|giant|tiny|wooden|iron|steel|golden|gold|silver|stone|broken|empty|first|last|\d[\d,.]*)"
LIFE = {"street": "street", "land": "", "table": "table", "room": "room", "museum": "museum", "sea": "sea", "air": "air", "deep": "deep", "space": "space"}


@functools.lru_cache(1)
def rows() -> dict[str, dict[str, Any]]: return json.loads(FILE.read_text(encoding="utf-8"))["things"] if FILE.exists() else {}


def many(word: str) -> str:
    """How the word is written for one and for several."""
    last = word.split()[-1]; front = re.escape(word[:-len(last)]); odd = {"man": "men", "wolf": "wolves", "knife": "knives", "mouse": "mice", "goose": "geese", "tooth": "teeth", "foot": "feet", "ox": "oxen", "loaf": "loaves", "leaf": "leaves"}
    if last in odd: return f"{front}(?:{last}|{odd[last]})"
    return f"{front}{last[:-1]}(?:y|ies)" if last.endswith("y") and last[-2] not in "aeou" else f"{front}{last}(?:es)?" if last.endswith(("s", "x", "ch", "sh")) else f"{front}{last}s?"


@functools.lru_cache(1)
def table() -> list[tuple[str, Any]]:
    """Every word of the store with its rule, the longest first: a steam locomotive is no engine."""
    out = []
    for w, x in rows().items():
        for v in (w, *x.get("also", [])): out.append((w, v, re.compile((rf"\b{OWNER} " if v in VERBS else rf"\b{OWNER} (?:\w+ )?" if v in TWO_SIDED else r"\b") + rf"(?P<it>{many(v)})\b(?! (?:of time|by|off|up|down|out)\b)", re.I)))
    return [(w, rule) for w, v, rule in sorted(out, key=lambda r: -len(r[1]))]


def a_name(words: str, a: int, b: int) -> bool:
    """A capital inside a sentence: Elephant Island has no elephants."""
    return words[a].isupper() and not words[a:b].isupper() and a > 0 and words[:a].rstrip()[-1:] not in ".!?:\"" or bool(re.match(r" (?:Island|Bay|River|Street|Lake|Park|Mountain|Hill|Creek|Point|Rock|Valley)s?\b", words[b:b + 12]))


@functools.lru_cache(4096)
def named(words: str) -> tuple[tuple[int, str], ...]:
    """(place in the sentence, name) of the things that these words name; what lies inside a longer name does not count."""
    found, taken = [], []
    for w, rule in table():
        m = rule.search(words)
        if not m: continue
        a, b = m.span("it")
        if any(a < d and c < b for c, d in taken): continue
        if NOT_BEFORE.search(words[max(0, a - 24):a]) or NOT_AFTER.search(words[b:b + 24]) or a_name(words, a, b) and not PROPER.search(m["it"]): continue
        taken.append((a, b)); found.append((a, "lib:" + w))
    return tuple(sorted(found))


@functools.lru_cache(1)
def things() -> dict[str, dict[str, Any]]:
    """The models as things of story_set.py."""
    return {"lib:" + w: {"make": functools.partial(put, w), "words": w, "size": tuple(x["box"]), "many": x.get("many", 1), "moves": x.get("moves", ""), "pace": x.get("pace"), "where": LIFE[x["place"]], "since": x.get("since", 0), "until": 9999, "indoors": x["place"] in ("room", "table", "museum")} for w, x in rows().items()}


def fetch(path: str) -> Path | None:
    """The file of one model, from the store of this machine or from the net; None when it cannot be had."""
    to = STORE / Path(path).name
    if to.exists() and to.stat().st_size > 500: return to
    STORE.mkdir(parents=True, exist_ok=True)
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(HOME + path, headers={"User-Agent": "documentary-renderer"}), timeout=60) as r: data = r.read()
            if data[:4] != b"glTF": raise ValueError("no model")
            part = to.with_suffix(f".{os.getpid()}.part"); part.write_bytes(data); part.replace(to); return to
        except Exception as e: print(f"[library] {path}: {e!r}", flush=True); time.sleep(2 + 4 * k)
    return None


def put(word: str, kit: Any) -> Any:
    """The model stands on the ground under the kit's root, in its true size, and looks towards -y."""
    import bpy
    from mathutils import Matrix, Vector
    x = rows()[word]; before = set(bpy.data.objects); file = fetch(x["path"]); S = bpy.context.scene
    if file is None: return instead(word, kit)
    try: bpy.ops.import_scene.gltf(filepath=str(file))
    except Exception as e: print(f"[library] {word}: {e!r}", flush=True); return instead(word, kit)
    new = [o for o in bpy.data.objects if o not in before]; new = [o for o in new if o.type not in ("LIGHT", "CAMERA") and not (o.type == "MESH" and o.name.startswith("Icosphere") and not o.material_slots and len(o.data.vertices) in (12, 42, 162)) or bpy.data.objects.remove(o)]          # a bare ball is only the importer's sign for a bone
    for o in new: o.animation_data_clear() if not x.get("plays") else None
    bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in new:
        if o.type == "MESH": e = o.evaluated_get(g); pts += [e.matrix_world @ Vector(c) for c in e.bound_box]
    if not pts: return instead(word, kit)
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)]); d = hi - lo; k = x["size"] / max(max(d), 1e-9); base = kit.s.empty(); base.parent = kit.root
    base.matrix_local = Matrix.Rotation(math.radians(x.get("turn", 0)), 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z + d.z * x.get("sunk", 0))))
    for o in new:
        if o.parent is None: o.parent = base
    for m in {s.material for o in new if o.type == "MESH" for s in o.material_slots if s.material}: calm(m, x["place"] in ("land", "street", "deep", "sea") and x.get("moves") not in ("drive", "fly"))
    if x.get("gait"):
        from documentary_v2 import gait
        gait.enliven(kit.s, kit.root, new, x["gait"], kit.going, kit.phase, x.get("legs", 4))
    return None


def calm(m: Any, matter: bool = False) -> None:
    """Nothing glows by itself like a toy, and nothing shines like wet plastic. `matter`: stone, wood or skin, which some makers forgot to say is no metal."""
    if not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            r, e = n.inputs["Roughness"], n.inputs["Emission Strength"]
            if matter and not n.inputs["Metallic"].is_linked: n.inputs["Metallic"].default_value = 0
            if not r.is_linked and r.default_value < .18 and n.inputs["Metallic"].default_value < .5 and n.inputs["Transmission Weight"].default_value < .1: r.default_value = .35
            if not e.is_linked and e.default_value > 1.5: e.default_value = 1.5


def instead(word: str, kit: Any) -> Any:
    """The net is silent: something plain of our own in about this size, so that the film goes on."""
    w, l, h = rows()[word]["box"]; kit.s.box((0, 0, h / 2), (w * .8, l * .8, h), kit.s.mat("plain_case", (.20, .115, .06), rough=.8, vary=.35, scale=3, bump=.25), parent=kit.root); return None


def makers(shots: list[dict[str, Any]]) -> list[str]:
    """Who made the models that these shots show, for the text below the video (CC BY asks for it)."""
    names = [n[4:] for s in shots if s.get("scene") == "story_set" for n in (s.get("params") or {}).get("things", []) if n.startswith("lib:")]
    return list(dict.fromkeys(f"{rows()[n]['name']} by {rows()[n]['by']}" for n in names if n in rows() and rows()[n].get("free") != "cc0"))
