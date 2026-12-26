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

from documentary_v2 import auto_producer as A, media_checks as M, packs, parts, revoice, standards as S, storyboard as B

PIECE = 48                          # frames in one slice
Span = tuple[int, int]
X264 = ["-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p"]


def plan(pid: str, pack: dict[str, Any]) -> dict[str, Any]:
    """The storyboard of the finished documentary, rebuilt from its script and the timing in its subtitle files."""
    subs = Path(A.SUBS) / pid; at = revoice.spoken_at((subs / "main_subtitles_ur.srt").read_text(encoding="utf-8")); chapters = pack["chapters"]
    if len(at) != sum(len(c["lines"]) for c in chapters): raise RuntimeError("The script and the subtitles do not have the same lines")
    k = iter(at); clips = [[{"wav": "", "marks": [], "engine": "", "duration": (t := next(k))[1] - t[0]} for _ in c["lines"]] for c in chapters]; gaps = [b[0] - a[1] for a, b in zip(at, at[1:])]
    v = B.layout(chapters, "main", {"clips": revoice.pauses(chapters, clips, gaps), "gap": min(gaps) - B.GAP["main"], "rate": 0}); v.update(id="main", title=pack["title_en"])
    for x, (s, e) in zip(v["lines"], at):
        if abs(x["start"] - s) > .06: raise RuntimeError(f"Timing could not be restored ({x['start']:.2f} and {s:.2f})")
        x["start"], x["end"] = s, e
    shown = re.findall(r"(\S+) --> (\S+)\n(.+)", (subs / "main_subtitles_en.vtt").read_text(encoding="utf-8")); sec = lambda t: sum(float(x) * m for x, m in zip(t.split(":"), (3600, 60, 1)))
    v["cues"] = [{"start": sec(a), "end": sec(b), "text": t} for a, b, t in shown]; return v


def spans(v: dict[str, Any], scenes: list[str]) -> list[Span]:
    """First and last (excluded) frame of every shot of these scenes."""
    out, at = [], 0
    for s in v["shots"]:
        if s["scene"] in scenes: out.append((at, at + s["frames"]))
        at += s["frames"]
    return out


def pieces(todo: list[Span]) -> list[Span]: return [(i, min(i + PIECE, b)) for a, b in todo for i in range(a, b, PIECE)]


def overlap(todo: list[Span], a: int, b: int) -> list[Span]: return [(max(a, x), min(b, y)) for x, y in todo if x < b and y > a]


def sew(old: Path, new: Path, todo: list[Span], first: int, frames: int, look: str, fps: int, rate: str, out: Path) -> None:
    """Replace frames of `old` by those of `new`, which counts from the start of the documentary. `look` is what the old picture got as well."""
    cuts, at, part = [], 0, []
    for a, b in [(x - first, y - first) for x, y in todo]:
        if a > at: cuts.append(("old", at, a))
        cuts.append(("new", a, b)); at = b
    if at < frames: cuts.append(("old", at, frames))
    n = sum(c[0] == "old" for c in cuts); m = len(cuts) - n; graph = [f"[1:v]trim=start_frame={first}:end_frame={first + frames},setpts=PTS-STARTPTS,{look}[drawn]", "[0:v]split=" + str(n) + "".join(f"[o{i}]" for i in range(n)) if n else "", f"[drawn]split={m}" + "".join(f"[n{i}]" for i in range(m))]; i = j = 0
    for k, (which, a, b) in enumerate(cuts):
        src = f"[o{i}]" if which == "old" else f"[n{j}]"; i, j = i + (which == "old"), j + (which == "new")
        graph.append(f"{src}trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,setsar=1[c{k}]"); part.append(f"[c{k}]")
    graph.append("".join(part) + f"concat=n={len(part)}:v=1:a=0,fps={fps}[v]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(old), "-i", str(new), "-filter_complex", ";".join(g for g in graph if g), "-map", "[v]", "-map", "0:a", *X264, "-crf", "17", "-maxrate", rate, "-bufsize", "12M", "-r", str(fps), "-frames:v", str(frames), "-c:a", "copy", "-movflags", "+faststart", str(out)], check=True)


def filmstrip(folder: Path, v: dict[str, Any], todo: list[Span], out: Path) -> None:
    """One silent video with the new frames at their own times. The gaps are filled with black and never used."""
    fps, at, files = v["fps"], 0, []
    def gap(n: int) -> None:
        f = out.with_name(f"gap_{at}.mp4"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s={v['width']}x{v['height']}:r={fps}", "-frames:v", str(n), *X264, "-crf", "30", "-g", str(fps), "-video_track_timescale", "24000", str(f)], check=True); files.append(f)
    for a, b in pieces(todo):
        if a > at: gap(a - at)
        files.append(folder / f"new_{a:06d}.mp4"); at = b
    if at < v["frames"]: gap(v["frames"] - at)
    listing = out.with_suffix(".txt"); listing.write_text("".join(f"file '{f.resolve()}'\n" for f in files)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(out)], check=True)


def finish(pid: str, pack: dict[str, Any], v: dict[str, Any], todo: list[Span], work: Path, now: int, version: int) -> list[str]:
    from documentary_v2 import graphics
    tag = f"doc-v2-{pid}"; suffix = lambda n: f"_v{n}" if n > 1 else ""; film = work / "drawn.mp4"; filmstrip(work, v, todo, film); fonts = str(graphics.ASSETS).replace(":", r"\:"); done = []
    credit = "Sources: " + ", ".join(dict.fromkeys(s["title"].split(":")[0] for s in pack["sources"][:3])); at = parts.cut_points(v); n = len(at) - 1; jobs = [("main", None)] + [(p["id"], p) for p in (parts.clip_plan(v, a, b, k, n) for k, (a, b) in enumerate(zip(at, at[1:]), 1))]
    for name, p in jobs:
        first, frames = (p["first"], p["frames"]) if p else (0, v["frames"]); here = overlap(todo, first, first + frames)
        if not here: continue
        A.download(tag, f"{name}{suffix(now)}.mp4", work); old, new, ass = work / f"{name}{suffix(now)}.mp4", work / f"{name}{suffix(version)}.mp4", work / f"{name}.ass"; had = M.analyse(old)["frames"]
        if had != frames: raise RuntimeError(f"{name}: {had} frames, expected {frames}")
        if p: p["cues"] = [{**c, "start": c["start"] - first / v["fps"], "end": c["end"] - first / v["fps"]} for c in v["cues"] if first / v["fps"] <= c["start"] < (first + frames) / v["fps"]]
        B.write_ass(p or v, v["title"], credit, ass, **({"badge": f"Part {p['part']}/{p['parts']}"} if p else {})); look = parts.look(ass, fonts) if p else f"ass={ass}:fontsdir={fonts}"
        sew(old, film, here, first, frames, look, v["fps"], "8M" if p else f"{min(6000, int(92 * 8192 / v['duration'] - 200))}k", new); a = M.analyse(new)
        bad = [x for x, ok in (("damaged", not a["decode_errors"]), ("length", a["frames"] == frames), ("sound length", a["av_gap"] <= .15), ("black", not a["black"]), ("frozen", not a["freeze"]), ("silence", not a["silence"])) if not ok]; print(f"[redraw] {name}: {a['frames']} frames, {a['lufs']} LUFS", bad or "passed", flush=True)
        if bad: raise RuntimeError(f"{name}: {', '.join(bad)}")
        A.upload(tag, new); A.verify_url(f"{S.RELEASE_BASE}{tag}/{new.name}", new.stat().st_size); done.append(name)
    return done


def still_ours(pid: str, names: list[str], log: list[dict[str, Any]], when: datetime) -> list[str]:
    """The videos of which no old post is out, or waiting at vidIQ where only a helper can take it back."""
    gone = lambda r: r["status"] == "published" or r["status"] == "scheduled" and (r["route"] == "vidiq" or datetime.fromisoformat(r["publish_at"]) <= when)
    return [n for n in names if not any(gone(r) for r in log if r["production_id"] == (pid if n == "main" else f"{pid}-{n}"))]


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("command", choices=("list", "render", "finish", "apply")); ap.add_argument("--piece", type=int, default=0); ap.add_argument("--work", default="/tmp/redraw"); a = ap.parse_args()
    want = json.loads((A.DATA / "redraw_request.json").read_text(encoding="utf-8")); pid, version, work = want["pid"], int(want["version"]), Path(a.work); work.mkdir(parents=True, exist_ok=True)
    item = next(i for i in A.load(A.DATA / "review_queue.json", []) if i["production_id"] == pid); pack = next(p for p in packs.load_all(A.DATA / "packs") if p["id"] == item["pack_id"]); v = plan(pid, pack); todo = spans(v, want["scenes"])
    if a.command == "list": print(json.dumps(list(range(len(pieces(todo))))))
    elif a.command == "render":
        from documentary_v2 import render_shard as R
        s, e = pieces(todo)[a.piece]; frames = work / "frames"
        if R.render(v, s, e, frames): return 1
        R.encode(frames, s, e, v["fps"], work / f"new_{s:06d}.mp4")
    elif a.command == "finish": print("[redraw] ready:", finish(pid, pack, v, todo, work, int(want["now"]), version))
    else:
        at = parts.cut_points(v); names = ["main"] + [f"part-{k:02d}" for k, (x, y) in enumerate(zip(at, at[1:]), 1) if overlap(todo, round(x * v["fps"]), round(y * v["fps"]))]
        names = still_ours(pid, names, A.load(A.DATA / "publish_log.json", []), datetime.now(timezone.utc)); print("[redraw] for approval:", names); revoice.apply(pid, version, names, want["why"])
    return 0


if __name__ == "__main__": sys.exit(main())
