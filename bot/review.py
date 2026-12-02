"""Reviewer (the Director's quality check): checks a story before rendering and the MP4 after."""
import json
import subprocess


def check_story(story, kind):
    problems = []
    scenes = story.get("scenes", [])
    total = sum(s.get("duration", 5) for s in scenes)
    if kind == "main" and not (35 <= total <= 180):
        problems.append(f"main video length {total:.0f}s outside 35-180s")
    if kind == "short" and not (20 <= total <= 40):
        problems.append(f"short length {total:.0f}s outside 20-40s")
    for i, sc in enumerate(scenes):
        chars = sc.get("characters", {})
        if not chars:
            problems.append(f"scene {i+1} has no character")
        # babble from the same character must not overlap
        last = {}
        for t, who, text in sorted(sc.get("say", []), key=lambda e: e[0]):
            if who in last and t - last[who] < 0.7:
                problems.append(f"scene {i+1}: {who} talks too fast")
            last[who] = t
            if any(c.isdigit() for c in text):
                problems.append(f"scene {i+1}: digits in babble")
        if sc.get("duration", 5) < 2.5:
            problems.append(f"scene {i+1} too short")
    return problems


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                          "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(out)


def check_video(path, kind):
    problems = []
    info = probe(path)
    dur = float(info["format"]["duration"])
    streams = info.get("streams", [])
    v = [s for s in streams if s.get("codec_type") == "video"]
    a = [s for s in streams if s.get("codec_type") == "audio"]
    if not v or not a:
        problems.append("missing video or audio stream")
    else:
        w, h = v[0]["width"], v[0]["height"]
        if kind == "short" and not h > w:
            problems.append("short is not vertical")
        if kind == "main" and not w > h:
            problems.append("main video is not horizontal")
    if kind == "short" and dur > 59.5:
        problems.append("short longer than 60s")
    # black-frame scan (long black stretches mean a broken render)
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-vf", "blackdetect=d=1.5:pix_th=0.05", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    if "black_start" in r.stderr:
        problems.append("long black section found")
    return problems, dur
