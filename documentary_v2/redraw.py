"""Draw some scenes of a finished documentary again with the present code, for example after a map was corrected.

Only those frames are rendered; everything else, the sound included, stays as it was. `render` makes one slice, `finish` puts
the new frames into the documentary and into every part that shows them, `apply` asks the owner to approve what is not out yet.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from documentary_v2 import auto_producer as A, filmic, looks, media_checks as M, packs, parts, revoice, standards as S, storyboard as B

PIECE = 48                          # frames in one slice
FILMIC_SINCE = "2027-01-01T16:52"          # films finished after this hour were cut and coloured the new way
Span = tuple[int, int]
X264 = ["-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p"]


def cues_of(file: Path) -> list[dict[str, Any]]:
    sec = lambda t: sum(float(x) * m for x, m in zip(t.split(":"), (3600, 60, 1))); return [{"start": sec(a), "end": sec(b), "text": t} for a, b, t in re.findall(r"(\S+) --> (\S+)\n(.+)", file.read_text(encoding="utf-8"))]


def plan(pid: str, pack: dict[str, Any]) -> dict[str, Any]:
    """The storyboard of the finished documentary, rebuilt from its script and the timing in its subtitle files."""
    subs = Path(A.SUBS) / pid; at = revoice.spoken_at((subs / "main_subtitles_ur.srt").read_text(encoding="utf-8")); chapters = pack["chapters"]
    if len(at) != sum(len(c["lines"]) for c in chapters): raise RuntimeError("The script and the subtitles do not have the same lines")
    k = iter(at); clips = [[{"wav": "", "marks": [], "engine": "", "duration": (t := next(k))[1] - t[0]} for _ in c["lines"]] for c in chapters]; gaps = [b[0] - a[1] for a, b in zip(at, at[1:])]
    v = B.layout(chapters, "main", {"clips": revoice.pauses(chapters, clips, gaps), "gap": min(gaps) - B.GAP["main"], "rate": 0}); v.update(id="main", title=pack["title_en"], subject=pack.get("subject", ""))
    for x, (s, e) in zip(v["lines"], at):
        if abs(x["start"] - s) > .06: raise RuntimeError(f"Timing could not be restored ({x['start']:.2f} and {s:.2f})")
        x["start"], x["end"] = s, e
    v["cues"] = cues_of(subs / "main_subtitles_en.vtt")
    if (pack.get("look") or {}).get("fine"): A.staged(v, pack)
    return v


def as_drawn(pid: str, script: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    """The script with the shots of this finished film; for the films since 1 January 2027 also what their cameras were chosen from."""
    pack = looks.redress(script, pid, A.DATA / "looks.json"); seen = {s["scene"]: {k: s[k] for k in ("scene", "cam", "params") if k in s} for c in script["chapters"] + script["shorts"] for s in reversed(c["shots"])}
    if str(item.get("submitted_at", "")) > FILMIC_SINCE and any((s.get("params") or {}).get("fine") for c in pack["chapters"] for s in c["shots"]): pack["look"] = {"fine": True, "asked": list(seen.values())}
    return pack


def spans(v: dict[str, Any], scenes: list[str], instead: list[dict[str, Any]] | None = None) -> list[Span]:
    """First and last (excluded) frame of every shot of these scenes. `instead`: what is shown at a moment (`at`, in seconds) from now on: a scene, a camera and its params."""
    out, at = [], 0
    for s in v["shots"]:
        new = next((x for x in instead or [] if at <= x["at"] * v["fps"] < at + s["frames"]), None)
        if new: fine = (s.get("params") or {}).get("fine"); s.update(scene=new["scene"], cam=new.get("cam", 0), params={**({"fine": fine} if fine else {}), **new.get("params", {})}); s.pop("of", None)
        if new or s["scene"] in scenes: out.append((at, at + s["frames"]))
        at += s["frames"]
    return out


def pieces(todo: list[Span]) -> list[Span]: return [(i, min(i + PIECE, b)) for a, b in todo for i in range(a, b, PIECE)]


def overlap(todo: list[Span], a: int, b: int) -> list[Span]: return [(max(a, x), min(b, y)) for x, y in todo if x < b and y > a]


def own(look: str, n: int) -> str:
    """Each new piece goes through the same filters under names of its own."""
    return re.sub(r"\[([a-z]+)\]", rf"[\g<1>{n}]", look)


def sew(old: Path, folder: Path, todo: list[Span], first: int, frames: int, look: str, fps: int, rate: str, out: Path) -> None:
    """Replace frames of `old`, a piece of the documentary that starts at frame `first`, by the new ones. `look` is what the old picture got as well."""
    even = "scale=out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1"; inputs, graph, cuts, at = ["-i", str(old)], [], [], 0      # old and new pictures may be coded differently
    for n, (a, b) in enumerate(todo, 1):
        x, y = max(a, first), min(b, first + frames)
        if x >= y: continue
        listing = folder / f"new_{a:06d}.txt"; listing.write_text("".join(f"file '{(folder / f'new_{i:06d}.mp4').resolve()}'\n" for i, _ in pieces([(a, b)]))); inputs += ["-f", "concat", "-safe", "0", "-i", str(listing)]
        if x - first > at: cuts.append((f"o{n}", at, x - first))
        graph.append(f"[{inputs.count('-i') - 1}:v]trim=start_frame={x - a}:end_frame={y - a},setpts=PTS-STARTPTS+{x - first}/{fps}/TB,{even},{own(look, n)},setpts=PTS-STARTPTS,setsar=1[n{n}]"); cuts.append((f"n{n}", x - first, y - first)); at = y - first
    if at < frames: cuts.append(("last", at, frames))
    kept = [c for c in cuts if c[0][0] != "n"]
    if kept: graph += [f"[0:v]{even},split={len(kept)}" + "".join(f"[_{n}]" for n, _, _ in kept)] + [f"[_{n}]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[{n}]" for n, a, b in kept]
    graph.append("".join(f"[{n}]" for n, _, _ in cuts) + f"concat=n={len(cuts)}:v=1:a=0,fps={fps},tpad=stop_mode=clone:stop=2[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "0:a", *X264, "-color_range", "tv", "-colorspace", "bt709", "-crf", "17", "-maxrate", rate, "-bufsize", "12M", "-r", str(fps), "-frames:v", str(frames), "-c:a", "copy", "-movflags", "+faststart", str(out)], check=True)


def cuts(pid: str, v: dict[str, Any], rows: list[dict[str, Any]]) -> list[float]:
    """Where the parts of a finished film begin and end: counted from the parts that were delivered, because the rule that chose the places may have changed since."""
    made = [int((i.get("render_evidence") or {}).get("frames") or 0) for i in sorted((i for i in rows if i.get("mode") == "clip" and i.get("main_production_id") == pid), key=lambda i: i["part"])]
    if made and all(made) and abs(sum(made) - v["frames"]) <= 2: return [sum(made[:k]) / v["fps"] for k in range(len(made))] + [v["duration"]]
    return parts.cut_points(v, pid=pid)


def finish(pid: str, pack: dict[str, Any], v: dict[str, Any], todo: list[Span], work: Path, now: int, version: int) -> list[str]:
    from documentary_v2 import graphics
    tag = f"doc-v2-{pid}"; suffix = lambda n: f"_v{n}" if n > 1 else ""; fonts = str(graphics.ASSETS).replace(":", r"\:"); done = []
    credit = "Sources: " + ", ".join(dict.fromkeys(s["title"].split(":")[0] for s in pack["sources"][:3])); at = cuts(pid, v, A.load(A.DATA / "review_queue.json", [])); n = len(at) - 1; close = parts.close_up(pid); jobs = [("main", None)] + [(p["id"], p) for p in (parts.clip_plan(v, a, b, k, n) for k, (a, b) in enumerate(zip(at, at[1:]), 1))]
    for name, p in jobs:
        first, frames = (p["first"], p["frames"]) if p else (0, v["frames"]); here = overlap(todo, first, first + frames)
        if not here: continue
        A.download(tag, f"{name}{suffix(now)}.mp4", work); old, new, ass = work / f"{name}{suffix(now)}.mp4", work / f"{name}{suffix(version)}.mp4", work / f"{name}.ass"; had = M.analyse(old)["frames"]
        if abs(had - frames) > 2: raise RuntimeError(f"{name}: {had} frames, expected {frames}")
        frames = had          # a corrected voice may have shortened the end by a frame or two
        words = Path(A.SUBS) / pid / f"{name}_subtitles_en.vtt"
        if p and v.get("filmic") and words.exists(): p["cues"] = cues_of(words)
        elif p: p["cues"] = [{**c, "start": c["start"] - first / v["fps"], "end": c["end"] - first / v["fps"]} for c in v["cues"] if first / v["fps"] <= c["start"] < (first + frames) / v["fps"]]
        film = bool(v.get("filmic")); quick = film and parts.quick_open()
        if p and film: p.update(quick=quick, next=parts.scene(v, at[p["part"]], at[p["part"] + 1]) if p["part"] < n else "")
        B.write_ass(p or v, p["scene"] or v["title"] if p and film else v["title"], credit, ass, **({"badge": parts.badge(v, p["part"], n, quick) if film else f"Part {p['part']}/{p['parts']}"} if p else {}), close=close); look = (filmic.natural((v["width"], v["height"])) if film else "") + (parts.look(ass, fonts, close, p["charts"], film) if p else f"ass={ass}:fontsdir={fonts}")
        sew(old, work, todo, first, frames, look, v["fps"], "8M" if p else f"{min(6000, int(92 * 8192 / v['duration'] - 200))}k", new); a = M.analyse(new)
        bad = [x for x, ok in (("damaged", not a["decode_errors"]), ("length", a["frames"] == frames), ("sound length", a["av_gap"] <= .15), ("black", not a["black"]), ("frozen", not a["freeze"]), ("silence", not a["silence"])) if not ok]; print(f"[redraw] {name}: {a['frames']} frames, {a['lufs']} LUFS", bad or "passed", flush=True)
        if bad: raise RuntimeError(f"{name}: {', '.join(bad)}")
        A.upload(tag, new); A.verify_url(f"{S.RELEASE_BASE}{tag}/{new.name}", new.stat().st_size); done.append(name)
    if "main" in done and (phone := next(i for i in A.load(A.DATA / "review_queue.json", []) if i["production_id"] == pid)).get("tall_video_url"):          # Facebook's tall film is put together from the parts
        from documentary_v2 import tall
        names = [p["id"] for _, p in jobs if p]; [A.download(tag, f"{x}{suffix(now)}.mp4", work) for x in names if x not in done]; sound = work / f"main{suffix(version)}.mp4"
        made = tall.make([(work / f"{x}{suffix(version if x in done else now)}.mp4", (Path(A.SUBS) / pid / f"{x}_subtitles_en.vtt").read_text(encoding="utf-8")) for x in names], sound, phone["chapters"], pack["subject"], "", work / f"{tall.NAME}_v{version}.mp4", v["fps"])
        if bad := tall.faults(made, phone["duration_seconds"]): raise RuntimeError(f"tall film: {', '.join(bad)}")
        A.upload(tag, made); A.verify_url(f"{S.RELEASE_BASE}{tag}/{made.name}", made.stat().st_size)
    return done


def still_ours(pid: str, names: list[str], log: list[dict[str, Any]], when: datetime) -> list[str]:
    """The videos of which no old post is out, or waiting at vidIQ where only a helper can take it back."""
    gone = lambda r: r["status"] == "published" or r["status"] == "scheduled" and (r["route"] == "vidiq" or datetime.fromisoformat(r["publish_at"]) <= when)
    return [n for n in names if not any(gone(r) for r in log if r["production_id"] == (pid if n == "main" else f"{pid}-{n}"))]


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("command", choices=("list", "render", "finish", "apply")); ap.add_argument("--piece", type=int, default=0); ap.add_argument("--work", default="/tmp/redraw"); a = ap.parse_args()
    want = json.loads((A.DATA / "redraw_request.json").read_text(encoding="utf-8")); pid, version, work = want["pid"], int(want["version"]), Path(a.work); work.mkdir(parents=True, exist_ok=True)
    item = next(i for i in A.load(A.DATA / "review_queue.json", []) if i["production_id"] == pid); pack = as_drawn(pid, next(p for p in packs.load_all(A.DATA / "packs") if p["id"] == item["pack_id"]), item); v = plan(pid, pack); todo = spans(v, want.get("scenes", []), want.get("instead"))
    if a.command == "list": print(json.dumps(list(range(len(pieces(todo))))))
    elif a.command == "render":
        from documentary_v2 import render_shard as R
        s, e = pieces(todo)[a.piece]; frames = work / "frames"
        if R.render(v, s, e, frames): return 1
        R.encode(frames, s, e, v["fps"], work / f"new_{s:06d}.mp4")
    elif a.command == "finish": print("[redraw] ready:", finish(pid, pack, v, todo, work, int(want["now"]), version))
    else:
        at = cuts(pid, v, A.load(A.DATA / "review_queue.json", [])); names = ["main"] + [f"part-{k:02d}" for k, (x, y) in enumerate(zip(at, at[1:]), 1) if overlap(todo, round(x * v["fps"]), round(y * v["fps"]))]
        names = still_ours(pid, names, A.load(A.DATA / "publish_log.json", []), datetime.now(timezone.utc)); print("[redraw] for approval:", names); revoice.apply(pid, version, names, want["why"])
    return 0


if __name__ == "__main__": sys.exit(main())
