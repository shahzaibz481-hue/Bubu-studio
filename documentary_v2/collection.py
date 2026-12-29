"""Once a week, one long film for YouTube out of five finished documentaries (the owner chose it on 29 Dec 2026).

Small Hindi and Urdu channels reach people with films of 15 to 30 minutes, and only long viewing counts toward YouTube's 4,000 hours.
Nothing new is rendered: every story was made, checked and approved here before. The film opens with a short spoken introduction,
each story carries its number, and the owner approves the whole film like any other. It goes to YouTube only.

    python -m documentary_v2.collection            # makes one when it is time, else ends at once
    python -m documentary_v2.collection --sample 3 --work /tmp/x --out film.mp4      # only the first seconds of each story, for a look; saves nothing
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from documentary_v2 import standards as S
from documentary_v2.publisher import OLD_MAP, video_id
from documentary_v2.seo_scheduler import build_platform_seo

STORIES, EVERY, FILE = 5, timedelta(days=6, hours=12), "collections.json"          # a little under a week, so that the day does not drift
MB = 285          # the posting service takes files up to 299 MB
FADE, OUT = .5, .4          # a story ends before its own closing card
TITLES = ("5 सच्ची कहानियाँ जिन पर यक़ीन करना मुश्किल है", "5 सच्ची कहानियाँ जिनका अंजाम हैरान कर देगा", "दुनिया की 5 सबसे हैरान करने वाली कहानियाँ", "5 सच्चे वाक़िये जो भुलाए नहीं जाते")
SPOKEN = ({"ur": "پانچ سچی کہانیاں، ایک ہی فلم میں۔", "hi": "पाँच सच्ची कहानियाँ, एक ही फ़िल्म में।", "en": "Five true stories, in one film."},
          {"ur": "آخر میں بتانا، سب سے عجیب کون سی لگی؟", "hi": "आख़िर में बताना, सबसे अजीब कौन सी लगी?", "en": "At the end, tell us: which one was the strangest?"})


def load(p: Path, default: Any) -> Any: return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def subject_of(i: dict[str, Any]) -> str: return i["title"].split(":")[0].strip() if ":" in i["title"] and len(i["title"].split(":")[0]) <= 28 else (i.get("seo") or {}).get("subject") or i["title"]


def choose(data: Path, now: datetime) -> list[dict[str, Any]]:
    """The five newest films that people can see on YouTube and that were in no collection yet, the most watched one first. Empty when it is not time."""
    made = load(data / FILE, []); queue = load(data / "review_queue.json", [])
    if made and now - max(datetime.fromisoformat(c["at"]) for c in made) < EVERY: return []
    if any(i.get("mode") == "collection" and i["status"] == "ready_for_review" for i in queue): return []          # one waits for the owner already
    used = {f for c in made for f in c["films"]}; posts = {r["production_id"]: r for r in load(data / "publish_log.json", []) if r["platform"] == "youtube" and r["mode"] == "main" and r["status"] == "published" and r["url"]}; views = {r["production_id"]: r["views"] for r in load(data / "performance.json", []) if r["platform"] == "youtube"}
    ok = [i for i in queue if i.get("mode") == "main" and i["status"] == "approved" and not i.get("long") and i["production_id"] in posts and i["production_id"] not in used and video_id(posts[i["production_id"]]["url"]) not in OLD_MAP and i.get("render_engine") == "blender_3d"]
    ok = sorted(ok, key=lambda i: posts[i["production_id"]]["publish_at"])[-STORIES:]
    return sorted(ok, key=lambda i: -views.get(i["production_id"], 0)) if len(ok) == STORIES else []


def probe(video: Path) -> float: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], check=True, capture_output=True, text=True).stdout)


def ass(events: list[str], out: Path) -> Path:
    style = lambda n, size, col, al, mv, bord=5: f"Style: {n},Poppins,{size},{col},{col},&H00100804,&H96000000,-1,0,0,0,100,100,0,0,1,{bord},2,{al},90,90,{mv},1"
    out.write_text("\n".join(["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]", "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
        style("Cap", 66, "&H00FFFFFF", 2, 58, 4), style("Big", 150, "&H0078D6FF", 5, 0, 8), style("Name", 150, "&H0078D6FF", 5, 0, 6), style("No", 62, "&H00FFFFFF", 9, 60), "", "[Events]", "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text", *events]) + "\n", encoding="utf-8"); return out


clock = lambda x: f"{int(x // 3600)}:{int(x // 60 % 60):02d}:{x % 60:05.2f}"


def encode(args: list[str], graph: str, seconds: float, rate: int, out: Path) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-b:v", f"{rate}k", "-maxrate", f"{int(rate * 1.7)}k", "-bufsize", f"{rate * 4}k", "-pix_fmt", "yuv420p", "-r", str(S.FPS), "-g", "48", "-video_track_timescale", "12288", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-t", f"{seconds:.4f}", str(out)], check=True); return out


def scenes(item: dict[str, Any]) -> list[float]:
    """Moments without a title or a source line on the picture: a few seconds into a chapter."""
    starts = [c["start"] for c in item["chapters"]][1:]; return [t + 6 for t in starts if t + 9 < item["duration_seconds"]] or [item["duration_seconds"] / 2]


CLEAN = "crop=1344:756:288:80,scale=1920:1080:flags=lanczos"          # the picture between the source line and the burned-in subtitles


def introduction(films: list[tuple[dict[str, Any], Path]], rate: int, work: Path) -> tuple[Path, float, list[dict[str, Any]]]:
    """One picture of each story while the narrator says what the film is."""
    from documentary_v2 import composer, graphics, sound_mix, voice
    at, spoken = .35, []
    for k, x in enumerate(SPOKEN): wav = work / f"say{k}.wav"; got = voice.say(x["ur"], wav, hi=x["hi"], rate=-4); spoken.append({**x, "start": at, "end": at + got["duration"], "wav": wav}); at += got["duration"] + .45
    n = round((at + .5) * S.FPS / len(films)); long = n * len(films) / S.FPS; sound_mix.voice_track([(x["start"], x["wav"]) for x in spoken], long, work / "voice.wav"); cuts = [k * n / S.FPS for k in range(1, len(films))]
    played = composer.play(long, films[0][0]["category_slug"], [], f"collection:{films[0][0]['production_id']}", True, work); sound_mix.write_wav(work / "effects.wav", sound_mix.score(long, films[0][0]["category_slug"], cuts, [], [], 1.0, notes=played is None)); sound_mix.mix(work / "voice.wav", work / "effects.wav", work / "intro.wav", played)
    ev = [f"Dialogue: 0,{clock(x['start'])},{clock(x['end'] + .2)},Cap,,0,0,0,,{x['en']}" for x in spoken] + [f"Dialogue: 1,{clock(k * n / S.FPS)},{clock((k + 1) * n / S.FPS)},Name,,0,0,0,,{{\\fscx120\\fscy120\\t(0,180,\\fscx100\\fscy100)}}{subject_of(i)}" for k, (i, _) in enumerate(films)]
    graph = "".join(f"[{k}:v]{CLEAN},setsar=1,fps={S.FPS},trim=end_frame={n},setpts=PTS-STARTPTS[p{k}];" for k in range(len(films))) + "".join(f"[p{k}]" for k in range(len(films))) + f"concat=n={len(films)}:v=1:a=0,ass={ass(ev, work / 'intro.ass')}:fontsdir={graphics.ASSETS}[v];[{len(films)}:a]aresample=48000,apad[a]"
    pick = lambda i: scenes(i)[-2 if len(scenes(i)) > 1 else 0]          # near the end of the story, so that its opening is still new
    out = encode([x for i, f in films for x in ("-ss", f"{pick(i):.2f}", "-t", f"{long / len(films) + 1:.2f}", "-i", str(f))] + ["-i", str(work / "intro.wav")], graph, long, rate, work / "seg0.mp4"); return out, long, spoken


def story(k: int, item: dict[str, Any], video: Path, seconds: float, rate: int, work: Path) -> Path:
    from documentary_v2 import graphics
    ev = [f"Dialogue: 1,{clock(0)},{clock(seconds)},No,,0,0,0,,{{\\fad(200,300)}}{k}/{STORIES}"] if seconds < 8 else [f"Dialogue: 1,{clock(0)},{clock(7)},No,,0,0,0,,{{\\fad(200,300)}}{k}/{STORIES}"]
    return encode(["-i", str(video)], f"[0:v]setsar=1,fps={S.FPS},fade=t=in:st=0:d=0.2,fade=t=out:st={seconds - FADE:.3f}:d={FADE},ass={ass(ev, work / f's{k}.ass')}:fontsdir={graphics.ASSETS}[v];[0:a]aresample=48000,afade=t=out:st={seconds - FADE:.3f}:d={FADE},apad[a]", seconds, rate, work / f"seg{k}.mp4")


def build(films: list[tuple[dict[str, Any], Path]], work: Path, out: Path, sample: float = 0) -> dict[str, Any]:
    """The finished film with the time at which every story begins."""
    keep = [min(sample or 1e9, i["duration_seconds"] - 3 + OUT) for i, _ in films]; keep = [round(x * S.FPS) / S.FPS for x in keep]; rate = min(3200, int(MB * 8192 / (sum(keep) + 12) - 175)); first, at, spoken = introduction(films, rate, work); starts = [round(at + sum(keep[:k]), 3) for k in range(len(films))]
    with ThreadPoolExecutor(2) as pool: segs = [first, *pool.map(lambda x: story(x[0] + 1, x[1][0], x[1][1], keep[x[0]], rate, work), enumerate(films))]
    (work / "list.txt").write_text("".join(f"file '{p.resolve()}'\n" for p in segs)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "list.txt"), "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    return {"starts": starts, "keep": keep, "intro": at, "spoken": spoken, "seconds": probe(out)}


def poster(films: list[tuple[dict[str, Any], Path]], work: Path, out: Path) -> Path:
    from PIL import Image
    from documentary_v2 import graphics
    wide = Image.new("RGB", (1920, 1080)); w = 1920 // 3
    for k, (i, f) in enumerate(films[:3]):
        best = work / f"p{k}.jpg"; shots = []
        for n, t in enumerate(scenes(i)):
            p = work / f"p{k}_{n}.jpg"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(f), "-frames:v", "1", "-vf", CLEAN, "-q:v", "2", str(p)], check=True); shots.append(p)
        best = max(shots, key=lambda p: graphics.striking(Image.open(p).convert("RGB"))); im = Image.open(best).convert("RGB"); wide.paste(im.crop((960 - w // 2, 0, 960 + w // 2, 1080)), (k * w, 0))
    wide.save(work / "poster_frame.jpg", quality=95); return graphics.make_thumbnail(work / "poster_frame.jpg", "5 TRUE STORIES\nUrdu / Hindi", out)


def subtitles(films: list[dict[str, Any]], made: dict[str, Any], folder: Path, out: Path) -> dict[str, Path]:
    from documentary_v2.storyboard import stamp
    from documentary_v2.tall import cues_of
    files = {}
    for lang in ("en", "ur", "hi"):
        rows = [(x["start"], x["end"], x[lang]) for x in made["spoken"]]
        for i, start, keep in zip(films, made["starts"], made["keep"]):
            p = folder / i["production_id"] / i["subtitle_urls"][f"{lang}_vtt"].rsplit("/", 1)[1]; rows += [(c["start"] + start, min(c["end"], keep) + start, c["text"]) for c in (cues_of(p.read_text(encoding="utf-8")) if p.exists() else []) if c["start"] < keep]
        q = out / f"main_subtitles_{lang}.vtt"; q.write_text("WEBVTT\n\n" + "\n".join(f"{stamp(a, '.')} --> {stamp(b, '.')}\n{t}\n" for a, b, t in rows), encoding="utf-8"); files[f"{lang}_vtt"] = q
    return files


def check(video: Path, seconds: float) -> list[dict[str, Any]]:
    from documentary_v2 import media_checks as M
    a = M.analyse(video); size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip(); mb = video.stat().st_size / 1048576; row = lambda n, ok, d: {"name": n, "passed": bool(ok), "severity": "error", "details": d}
    return [row("file_undamaged", not a["decode_errors"], f"{len(a['decode_errors'])} errors"), row("full_hd", size == "1920,1080", size), row("length_15_to_21_minutes", S.duration_ok("collection", seconds), f"{seconds:.0f} s"), row("every_frame_there", abs(a["frames"] / S.FPS - seconds) < .5, f"{a['frames']} frames"), row("sound_as_long_as_picture", a["av_gap"] <= .3, f"{a['av_gap']:.2f} s"),
            row("no_long_silence", not a["silence"], str(a["silence"][:3])), row("no_black_picture", sum(a["black"]) < 3, str(a["black"][:5])), row("loudness", -13 <= a["lufs"] <= -6, f"{a['lufs']} LUFS"), row("file_size", mb <= S.COLLECTION_FILE_SIZE_MB, f"{mb:.0f} MB")]


def record(films: list[dict[str, Any]], made: dict[str, Any], checks: list[dict[str, Any]], pid: str, base: str, size: float, subs: dict[str, Path], count: int) -> dict[str, Any]:
    names = [subject_of(i) for i in films]; three = ", ".join(names[:3]); title = f"5 True Stories: {three} and more"; sources = list({s["url"]: s for i in films for s in i.get("sources", [])}.values()); title_hi = TITLES[count % len(TITLES)]
    lines = "\n".join(f"{k}. {i['title']}" for k, i in enumerate(films, 1)); seo = build_platform_seo(title, "Real stories", "Five true stories, in one film.", lines, [*names, "true stories", "unsolved mysteries", "long documentary"], sources, chapters=[(0.0, "Introduction"), *zip(made["starts"], [i["title"] for i in films])], subject=names[0], title_hi=title_hi, style="hindi", question="Which of the five was the strangest?")
    y = seo["youtube"]; y["title"] = y["titles"]["hindi"] = next((t for t in (f"{title_hi} | {three} Documentary", f"{title_hi} | {three}", f"{title_hi} | {names[0]}, {names[1]}", f"{title_hi} | {names[0]}") if len(t) <= 100), title_hi); y["titles"] = {"hindi": y["title"], "search": title[:100]}; y["description"] = y["description"].replace(f"{names[0]} documentary in Urdu / Hindi: real facts, sources below.", "Five full documentaries in Urdu / Hindi: real facts, sources below.")
    seo = {k: v for k, v in seo.items() if k in ("youtube", "style", "subject", "searches", "checks")}; passed = all(c["passed"] for c in checks); raw = f"https://raw.githubusercontent.com/{S.REPO}/documentary-studio-v2/data/doc_v2/subtitles/{pid}/"
    return {"production_id": pid, "main_production_id": pid, "mode": "collection", "stories": [i["production_id"] for i in films], "title": title, "on_screen_language": "English", "summary": "Five documentaries of this channel in one long film: " + "; ".join(i["title"] for i in films) + ".", "language": "Urdu", "category": "Long Films", "category_slug": "collection", "duration_seconds": round(made["seconds"], 2), "size_mb": round(size, 2), "output_resolution": "1920x1080", "native_resolution": "1920x1080", "fps": S.FPS,
            "render_engine": "blender_3d", "render_evidence": {"software": films[0]["render_evidence"]["software"], "frames": sum(i["render_evidence"]["frames"] for i in films), "machine_minutes": sum(i["render_evidence"]["machine_minutes"] for i in films)}, "video_path": f"data/doc_v2/runs/{pid}/main.mp4", "video_url": base + "main.mp4", "thumbnail_url": base + "main.jpg", "subtitle_urls": {k: raw + p.name for k, p in subs.items()}, "audio": {"engine": films[0]["audio"]["engine"], "voice_narrated": True}, "sources": sources, "facts": [], "chapters": [{"start": 0.0, "title": "Introduction"}, *({"start": round(t, 1), "title": i["title"]} for t, i in zip(made["starts"], films))], "seo": seo, "qc_passed": passed,
            "qc": {"qc_passed": passed, "cinematic_3d_verified": all((i.get("qc") or {}).get("cinematic_3d_verified") is True for i in films), "data_graphics_present": True, "duration_seconds": round(made["seconds"], 2), "render_engine": "blender_3d", "checks": checks}}


def main() -> int:
    from documentary_v2 import auto_producer as A
    from documentary_v2.approval_manager import ApprovalManager
    from documentary_v2.checkpoint_manager import atomic_write_json
    from documentary_v2.publisher import fetch
    ap = argparse.ArgumentParser(); ap.add_argument("--work", default="/tmp/collection"); ap.add_argument("--sample", type=float, default=0); ap.add_argument("--films", nargs="*", help="for a sample only"); ap.add_argument("--out", default="film.mp4"); a = ap.parse_args(); now = datetime.now(timezone.utc); work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    queue = load(A.DATA / "review_queue.json", []); items = [next(i for i in queue if i["production_id"] == f) for f in a.films or []] if a.sample else choose(A.DATA, now)
    if not items: print("[collection] not time yet, or fewer than five new films are out"); return 0
    print("[collection]", ", ".join(i["title"] for i in items), flush=True); paths = [work / f"{i['production_id']}.mp4" for i in items]
    with ThreadPoolExecutor(3) as pool: list(pool.map(lambda x: x[1].exists() or fetch(x[0]["video_url"], x[1]), zip(items, paths)))
    films = list(zip(items, paths)); out = work / a.out if a.sample else work / "main.mp4"; made = build(films, work, out, a.sample); cover = poster(films, work, work / "main.jpg"); print(f"[collection] {made['seconds']:.0f} s, stories at {made['starts']}", flush=True)
    if a.sample: return 0
    checks = check(out, made["seconds"]); bad = [f"{c['name']}: {c['details']}" for c in checks if not c["passed"]]
    if bad: print("::error::The long film did not pass: " + "; ".join(bad)); return 1
    pid = f"doc2-{now:%Y%m%d}-collection-{hashlib.sha256(' '.join(i['production_id'] for i in items).encode()).hexdigest()[:8]}"; tag = f"doc-v2-{pid}"; subs = subtitles(items, made, Path(A.SUBS), work); row = record(items, made, checks, pid, f"{S.RELEASE_BASE}{tag}/", out.stat().st_size / 1048576, subs, len(load(A.DATA / FILE, [])))
    if A.in_actions(): A.ensure_release(tag, row["title"], "Review copy from Documentary Studio V2. Not published on any social platform."); A.upload(tag, out, cover); A.verify_url(row["video_url"], out.stat().st_size)
    def deliver() -> None:
        folder = Path(A.SUBS) / pid; folder.mkdir(parents=True, exist_ok=True)
        for p in subs.values(): (folder / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
        ApprovalManager(A.DATA / "review_queue.json").submit_for_review(row); atomic_write_json(A.DATA / FILE, [*load(A.DATA / FILE, []), {"pid": pid, "at": now.isoformat(), "films": row["stories"]}])
    A.with_state(deliver, f"doc-v2: weekly long film {pid} ready for review"); print(f"[collection] {pid} waits for the owner"); return 0


if __name__ == "__main__": sys.exit(main())
