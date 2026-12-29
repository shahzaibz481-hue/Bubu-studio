"""A long film that is already being drawn gets more chapters. What is drawn stays: the chapters before the first new one keep
their voice, their pictures and every frame; only what comes after is spoken, dressed and cut into slices again."""
from __future__ import annotations

import copy
import shutil
from pathlib import Path
from typing import Any, Callable

from documentary_v2 import looks, storyboard as B
from documentary_v2.slicing import span

def told(c: dict[str, Any]) -> tuple[Any, ...]: return c.get("key"), tuple(x["ur"] for x in c["lines"])


def grown(prod: dict[str, Any], pack: dict[str, Any]) -> bool:
    """Has the script of a film in work got chapters that its plan does not know yet?"""
    return pack.get("long") is True and len(pack["chapters"]) > len(prod["pack"]["chapters"])


def common(prod: dict[str, Any], pack: dict[str, Any]) -> int:
    n = 0
    for a, b in zip(prod["pack"]["chapters"], pack["chapters"]):
        if told(a) != told(b): break
        n += 1
    return n


def dress_new(old: dict[str, Any], pack: dict[str, Any], bundle: Path, remembered: list[dict[str, Any]], pid: str, collect: Any = None, tries: int = 1) -> tuple[dict[str, Any], dict[str, Any]]:
    """The new script with the pictures the film has; only new chapters look for their own."""
    have = {told(c): c for c in old["chapters"]}; new = [c for c in pack["chapters"] if told(c) not in have]; out = copy.deepcopy(pack); own = {s for c in new for s in c["sources"]}; was = {s["id"] for s in old["sources"]}
    mine = next((r for r in remembered if r["pid"] == pid), {"pid": pid, "pictures": [], "scenes": []}); part = {**copy.deepcopy(pack), "chapters": copy.deepcopy(new), "shorts": [], "sources": sorted((s for s in pack["sources"] if s["id"] in own), key=lambda s: s["id"] in was)}
    box = bundle.parent / "more"; dressed, row = looks.dress(part, box, [r for r in remembered if r["pid"] != pid] + [{**mine, "pid": "earlier"}], pid, collect, tries, palette=(old.get("look") or {}).get("palette", ""), fine=bool((old.get("look") or {}).get("fine")))
    named = lambda f: f"look/n_{Path(f).name}"; (bundle / "look").mkdir(parents=True, exist_ok=True)
    for f in (box / "look").glob("*"):
        if f.is_file(): shutil.copy(f, bundle / named(f.name))
    for c in dressed["chapters"]:
        for s in c["shots"]:
            p = s.get("params") or {}; p.pop("hook", None)          # the big opening belongs to the film's first picture
            if str(p.get("file", "")).startswith("look/"): p["file"] = named(p["file"])
            if p.get("more"): p["more"] = [named(f) for f in p["more"]]
    fresh = {told(c): c for c in dressed["chapters"]}; out["chapters"] = [copy.deepcopy(have.get(told(c)) or fresh[told(c)]) for c in pack["chapters"]]; out["shorts"] = copy.deepcopy(old["shorts"]); out["look"] = old.get("look"); out["pictures"] = [*old.get("pictures", []), *dressed.get("pictures", [])]
    shots = [[{k: s[k] for k in ("scene", "cam", "weight", "params", "at") if k in s} for s in sec["shots"]] for sec in out["chapters"] + out["shorts"]]
    return out, {**mine, "scenes": sorted({*mine.get("scenes", []), *row["scenes"]}), "pictures": [*mine.get("pictures", []), *row["pictures"]], "shots": shots}


def frames_of(v: dict[str, Any], chapters: int) -> int:
    """How many frames the first chapters take."""
    return round(v["chapter_starts"][chapters] * v["fps"]) if chapters < len(v["chapter_starts"]) else v["frames"]


def lay(old: dict[str, Any], sections: list[dict[str, Any]], keep: int, audio: Path, say: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """The new plan of the whole film. The first `keep` chapters are taken over as they are, sound included."""
    box = audio.parent / "next"; shutil.rmtree(box, ignore_errors=True); box.mkdir(parents=True); n = sum(len(c["lines"]) for c in sections[:keep]); done = {x["wav"]: x for x in old["lines"][:n]}
    def speak(text: str, wav: Path, **how: Any) -> dict[str, Any]:
        if not (x := done.get(wav.name)): return say(text, wav, **how)
        shutil.copy(audio / wav.name, wav); return {"duration": x["end"] - x["start"], "marks": x["marks"], "engine": old["voice_engines"][0]}
    voice = B.narrate(sections, "main", box, speak, long=True)
    if voice["rate"] != old["speech_rate"] or voice["gap"]: raise RuntimeError(f"The longer script has the wrong length: it would need another pace ({voice['rate']:+d}%) than what is already drawn")
    v = B.layout(sections, "main", voice, seed=11); limit = frames_of(v, keep); shots = sum(len(c["shots"]) for c in sections[:keep])
    if frames_of(old, keep) != limit or old["shots"][:shots] != v["shots"][:shots]: raise RuntimeError("The drawn beginning would change; the film keeps its first plan")
    v["lines"][:n] = old["lines"][:n]; edge = old["chapter_starts"][keep] if keep < len(old["chapter_starts"]) else old["duration"]; v["cues"] = [c for c in old["cues"] if c["start"] < edge] + [c for c in v["cues"] if c["start"] >= edge]
    v.update({k: old[k] for k in ("id", "title", "tint")}); shutil.rmtree(audio); box.rename(audio); return v


def slices(old: list[dict[str, Any]], before: dict[str, Any], v: dict[str, Any], drawn: set[int], limit: int, size: int) -> list[dict[str, Any]]:
    """Drawn slices keep their number and their frames; the rest of the film is cut anew."""
    main = [c for c in old if c["group"] == "main"]; last = max((i for i, c in enumerate(main) if c["id"] in drawn), default=-1); kept = [list(span(before, c)) for c in main[:last + 1]]; at = kept[-1][1] if kept else 0
    if at > limit: raise RuntimeError("Something after the first new chapter is already drawn")
    n = max(1, round((v["frames"] - at) / size)); rows = kept + [[at + (v["frames"] - at) * i // n, at + (v["frames"] - at) * (i + 1) // n] for i in range(n)]; out = [{"id": i, "video": v["id"], "shard": i, "shards": len(rows), "frames": r, "group": "main"} for i, r in enumerate(rows)]
    return out + [{**c, "id": len(rows) + i} for i, c in enumerate(c for c in old if c["group"] != "main")]


def grow(prod: dict[str, Any], pack: dict[str, Any], bundle: Path, say: Callable[..., dict[str, Any]], drawn: set[int], size: int, remembered: list[dict[str, Any]], collect: Any = None, tries: int = 1) -> tuple[dict[str, Any], dict[str, Any]]:
    if any(c["id"] in drawn for c in prod["chunks"] if c["group"] != "main"): raise RuntimeError("The Shorts of this film are already drawn")
    keep = common(prod, pack); old = next(v for v in prod["videos"] if v["id"] == "main"); dressed, row = dress_new(prod["pack"], pack, bundle, remembered, prod["production_id"], collect, tries); v = lay(old, dressed["chapters"], keep, bundle / "audio" / "main", say)
    return {**prod, "pack": dressed, "videos": [v, *(x for x in prod["videos"] if x["id"] != "main")], "chunks": slices(prod["chunks"], old, v, drawn, frames_of(old, keep), size)}, row
