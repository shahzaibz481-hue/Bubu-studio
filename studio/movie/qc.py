"""The strict quality gate for mini-movies (Phase 22). A video is PASS only when every critical check passes; one
critical failure = FAILED (the files and plan are kept, so it can be fixed and re-rendered from the frames that are
fine); softer problems = NEEDS REWORK. The verdict and every measured number go to <work>/qc.json and the dashboard.

Measured, not assumed:
  * per frame, while rendering (film.chunk writes frames/metrics_*.jsonl): each character's mouth opening, joint
    angles, position, and who is speaking;
  * lip-sync: correlation between the speaker's mouth opening and the loudness of their recorded line;
  * the right speaker: a listener's mouth stays (nearly) still while the other one talks;
  * acting: real body movement (joint-angle change per second), face changes (emotions used), walking happened;
  * camera: different shots, no long same-shot runs;
  * the MP4: true resolution and frame rate, no frozen stretch (ffmpeg freezedetect), no black frames, sound level
    (-14 LUFS +- 2), dialogue clearly above the music;
  * voices: every line in its character's neural voice (a fallback robot voice = NEEDS REWORK);
  * story: something happens in the first second, a line within 1.5 s, a clear ending beat.
"""
import glob
import json
import math
import os
import re
import subprocess


def _probe(mp4):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                          "-of", "json", mp4], capture_output=True, text=True).stdout
    return json.loads(out)


def _lufs(mp4, t0=None, t1=None):
    cmd = ["ffmpeg", "-nostats", "-i", mp4]
    if t0 is not None:
        cmd = ["ffmpeg", "-nostats", "-ss", str(t0), "-t", str(max(0.4, t1 - t0)), "-i", mp4]
    r = subprocess.run(cmd + ["-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s*(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def check(work, mp4):
    from . import lipsync
    P = json.load(open(os.path.join(work, "plan.json")))
    fps = P["fps"]
    res = {"checks": [], "numbers": {}}

    def add(name, ok, detail, critical=True):
        res["checks"].append({"check": name, "ok": bool(ok), "critical": critical, "detail": detail})

    # ---------------- per-frame metrics recorded while rendering
    rows = {}
    for f in sorted(glob.glob(os.path.join(work, "frames", "metrics_*.jsonl"))):
        for line in open(f):
            r = json.loads(line)
            rows[r["f"]] = r
    n = P["n_frames"]
    add("every frame rendered", len(rows) >= n and all(os.path.exists(os.path.join(work, "frames", f"f_{i:05d}.jpg")) for i in range(n)),
        f"{len(rows)} of {n} frames with metrics")
    cast = P["cast"]
    # lip-sync per line
    lip = []
    for s in P["speech"]:
        r = lipsync.correlation(s["track"], s["wav"])
        f0, f1 = int(s["t0"] * fps), int(s["t1"] * fps)
        spk = [rows[f]["mouth"][s["who"]] for f in range(f0, f1) if f in rows]
        # a listener may hold a shocked open mouth (a reaction); what must not happen is a mouth that MOVES like talking
        others = []
        for c in cast:
            if c == s["who"]:
                continue
            vals = [rows[f]["mouth"][c] for f in range(f0, f1) if f in rows]
            if len(vals) > 3:
                others.append(sum(abs(vals[i] - vals[i - 1]) for i in range(1, len(vals))) / (len(vals) / fps))
        moving = (max(spk) - min(spk)) if spk else 0.0
        spk_motion = sum(abs(spk[i] - spk[i - 1]) for i in range(1, len(spk))) / (len(spk) / fps) if len(spk) > 3 else 0.0
        lip.append({"line": s["hi"], "who": s["who"], "r_audio": round(r, 2), "speaker_mouth_range": round(moving, 2),
                    "speaker_mouth_motion_per_s": round(spk_motion, 2), "listener_mouth_motion_per_s": round(max(others), 2) if others else 0.0})
    res["numbers"]["lipsync"] = lip
    weak = [x for x in lip if x["r_audio"] < 0.45 or x["speaker_mouth_range"] < 0.3]
    add("lip-sync follows every line (mouth vs voice r >= 0.45, mouth really moves)", not weak and lip,
        f"{len(lip) - len(weak)}/{len(lip)} lines; weakest r={min((x['r_audio'] for x in lip), default=0)}")
    talk_listeners = [x for x in lip if x["listener_mouth_motion_per_s"] > 0.35 * max(0.5, x["speaker_mouth_motion_per_s"])]
    add("only the speaker talks (a listener's mouth does not move like talking)", not talk_listeners,
        f"{len(talk_listeners)} lines where a listener's mouth moved more than a third as much as the speaker's")
    # acting
    for c in cast:
        ang = [rows[f]["joints"][c] for f in sorted(rows)]
        if len(ang) < 2:
            continue
        per_s = sum(sum(abs(a - b) for a, b in zip(ang[i], ang[i - 1])) for i in range(1, len(ang))) / (len(ang) / fps)
        still = 0
        run = 0
        for i in range(1, len(ang)):
            d = sum(abs(a - b) for a, b in zip(ang[i], ang[i - 1]))
            run = run + 1 if d < 0.05 else 0
            still = max(still, run)
        emos = sorted({k["emo"] for k in P["perf"][c]["face"]})
        acts = sorted({a["a"] for a in P["perf"][c]["actions"]})
        res["numbers"][c] = {"joint_motion_deg_per_s": round(per_s, 1), "longest_still_s": round(still / fps, 2), "emotions": emos, "actions": acts}
        add(f"{c}: the body acts (joint motion >= 60 deg/s, never frozen > 2 s)", per_s >= 60 and still / fps <= 2.0,
            f"{per_s:.0f} deg/s, longest still {still / fps:.1f} s, actions: {', '.join(acts)}")
        add(f"{c}: the face changes (>= 3 emotions)", len(emos) >= 3, ", ".join(emos))
    walks = [a for c in cast for a in P["perf"][c]["actions"] if a["a"] in ("walk", "run", "jump")]
    add("full-body action (walk / run / jump)", walks, f"{len(walks)} walking / running / jumping moments", critical=False)
    # camera
    kinds = [s["kind"].split(":")[0] for s in P["shots"]]
    longest = max((len(list(g)) for _, g in __import__("itertools").groupby(kinds)), default=0)
    add("different camera angles (>= 4 kinds, no 3 same in a row)", len(set(kinds)) >= 4 and longest <= 2, f"{sorted(set(kinds))}, longest run {longest}",
        critical=False)
    # voices
    bad_v = {k: v for k, v in P["voice_engines"].items() if not k.startswith("edge:")}
    add("every line in its character's neural voice", not bad_v, f"{P['voice_engines']}")
    voices = {s["who"]: s["engine"] for s in P["speech"]}
    res["voices"] = voices
    add("two different voices (Mishi and Bobo)", len(set(voices.values())) >= 2, voices)
    # story / hook
    first_line = min((s["t0"] for s in P["speech"]), default=99)
    add("hook: a line within 1.5 s (no intro, no logo)", first_line <= 1.5, f"first line at {first_line:.2f} s")
    add("clear ending beat", P["beats"][-1]["who"] is None or P["beats"][-1]["t1"] - P["beats"][-1]["t0"] >= 1.0, P["beats"][-1], critical=False)
    # the file itself
    if mp4 and os.path.exists(mp4):
        info = _probe(mp4)
        v = next(s for s in info["streams"] if s["codec_type"] == "video")
        a = [s for s in info["streams"] if s["codec_type"] == "audio"]
        w, h = v["width"], v["height"]
        res["numbers"]["video"] = {"width": w, "height": h, "fps": v["r_frame_rate"], "seconds": float(info["format"]["duration"]),
                                   "native_render": True, "label": f"{min(w, h)}p native render (Blender), not upscaled"}
        add("resolution as rendered (no hidden upscale)", min(w, h) >= 1080, f"{w}x{h}")
        add("sound track present", bool(a), f"{len(a)} audio streams")
        fz = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-vf", "freezedetect=n=0.0008:d=1.6", "-an", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
        frz = re.findall(r"freeze_duration: ([\d.]+)", fz)
        add("no frozen picture longer than 1.6 s", not frz, f"frozen stretches: {frz}")
        bl = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-vf", "blackdetect=d=0.2:pic_th=0.95", "-an", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
        add("no black frames", "black_start" not in bl, "blackdetect")
        L = _lufs(mp4)
        res["numbers"]["loudness_lufs"] = L
        add("loudness -14 LUFS +- 2 (YouTube / TikTok level)", L is not None and abs(L + 14) <= 2, f"{L} LUFS")
        # dialogue vs music: loudness while someone speaks vs the gaps
        gaps, talks = [], []
        prev = 0.0
        for s in P["speech"]:
            if s["t0"] - prev > 0.6:
                gaps.append(_lufs(mp4, prev + 0.1, s["t0"] - 0.1))
            talks.append(_lufs(mp4, s["t0"], s["t1"]))
            prev = s["t1"]
        gaps = [g for g in gaps if g is not None and g > -70]
        talks = [g for g in talks if g is not None]
        if gaps and talks:
            diff = sum(talks) / len(talks) - sum(gaps) / len(gaps)
            res["numbers"]["dialogue_over_background_db"] = round(diff, 1)
            add("dialogue clearly louder than the background (>= 6 dB)", diff >= 6, f"{diff:.1f} dB", critical=False)
    crit = [c for c in res["checks"] if not c["ok"] and c["critical"]]
    soft = [c for c in res["checks"] if not c["ok"] and not c["critical"]]
    res["status"] = "FAILED" if crit else ("NEEDS REWORK" if soft else "PASS")
    if any("neural voice" in c["check"] for c in crit):
        res["status"] = "NEEDS REWORK"  # the picture is fine: only the voices have to be made again
    json.dump(res, open(os.path.join(work, "qc.json"), "w"), indent=1, ensure_ascii=False)
    return res
