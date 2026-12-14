"""Reviewer (the Director's quality check): checks a story before rendering and the MP4 after."""
import json
import re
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


SLOT = re.compile(r"\{[A-Za-z_]{1,8}\}")


def text_problems(item):
    """Phase 21: the posting text of one video (title, description, the platform captions) is checked before the owner
    sees it: an unfilled story slot ("پانچ {T}!" reached TikTok on 14 Dec 2026), empty or too long fields, more than
    5 hashtags on Instagram, a "4K" or "trending" claim the video does not back up."""
    out = []
    fields = {k: item.get(k) for k in ("title", "description", "tiktok_caption", "instagram_caption", "facebook_caption") if item.get(k) is not None}
    for k, v in fields.items():
        if SLOT.search(str(v)):
            out.append(f"{k}: unfilled slot {SLOT.search(str(v)).group(0)}")
        if not str(v).strip():
            out.append(f"{k}: empty")
    if len(str(item.get("title", ""))) > 100:
        out.append("title: longer than 100 characters (YouTube cuts it)")
    for k in ("tiktok_caption", "instagram_caption", "facebook_caption", "description"):
        if len(str(item.get(k) or "")) > (5000 if k == "description" else 2200):
            out.append(f"{k}: too long")
    if item.get("instagram_caption") and len(re.findall(r"#\w+", item["instagram_caption"])) > 5:
        out.append("instagram_caption: more than 5 hashtags")
    allt = " ".join(str(v) for v in fields.values()).lower()
    if re.search(r"\b4k\b|\b2160p\b|\buhd\b", allt) and "rendered at 2160" not in str(item.get("resolution", "")):
        out.append("text claims 4K but the video was not rendered at 4K")
    if re.search(r"\btrending\b|\bviral now\b", allt):
        out.append("text claims something is trending (not verifiable): remove it")
    if not item.get("tags"):
        out.append("no tags")
    return out


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,width,height,avg_frame_rate,sample_rate,channels",
                          "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(out)


def _fps(v):
    try:
        a, b = v.get("avg_frame_rate", "0/1").split("/")
        return float(a) / float(b or 1)
    except (ValueError, ZeroDivisionError):
        return 0.0


def check_video(path, kind):
    """studio-v2 quality gate, run on every MP4 before it goes to the owner for approval:
    streams, shape, size, frame rate, a full decode (playback), black stretches, frozen picture, sound level and clipping."""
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
        if min(w, h) < 1080:
            problems.append(f"picture is only {w}x{h} (below 1080p)")
        fps = _fps(v[0])
        if fps < 23.5:
            problems.append(f"frame rate {fps:.1f} fps is too low")
    if kind == "short" and dur > 59.5:
        problems.append("short longer than 60s")
    if kind == "main" and dur < 60:
        problems.append(f"main video is only {dur:.0f} s (should be 4-5 min)")
    if kind == "short" and dur < 8:
        problems.append(f"short is only {dur:.0f} s")
    # Dec 13: the opening frame is what people judge while scrolling: it must not be black or nearly black
    fr = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", path, "-vf", "select=eq(n\\,0)+eq(n\\,5),scale=64:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                         "-frames:v", "2", "-f", "null", "-"], capture_output=True, text=True)
    ys = [float(x) for x in re.findall(r"YAVG=([\d.]+)", fr.stderr + fr.stdout)]
    if ys and min(ys) < 30:
        problems.append(f"the video starts on a black/dark frame (brightness {min(ys):.0f}/255)")
    # one pass over the whole file: decoding errors (= it would not play), black stretches, a frozen picture, sound level
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostats", "-i", path,
                        "-vf", "blackdetect=d=1.5:pix_th=0.05,freezedetect=n=0.002:d=4", "-af", "volumedetect,silencedetect=n=-45dB:d=4",
                        "-f", "null", "-"], capture_output=True, text=True)
    r2 = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", path,
                         "-vf", "blackdetect=d=1.5:pix_th=0.05,freezedetect=n=0.002:d=4", "-af", "volumedetect,silencedetect=n=-45dB:d=4",
                         "-f", "null", "-"], capture_output=True, text=True)
    err = [ln for ln in r.stderr.splitlines() if ln.strip()]
    if r.returncode or len(err) > 3:
        problems.append(f"the file has decoding errors ({len(err)}): it may not play everywhere")
    log = r2.stderr
    if "black_start" in log:
        problems.append("long black section found")
    if "freeze_start" in log:
        problems.append("picture freezes for 4+ seconds somewhere (stuck animation)")
    if "silence_start" in log:
        problems.append("4+ seconds of silence somewhere")
    mean = re.search(r"mean_volume: (-?[\d.]+) dB", log)
    peak = re.search(r"max_volume: (-?[\d.]+) dB", log)
    if mean and float(mean.group(1)) < -30:
        problems.append(f"sound is too quiet (mean {mean.group(1)} dB)")
    if peak and float(peak.group(1)) > -0.1:
        problems.append("sound clips (peak at 0 dB)")
    lu = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lu.stderr)
    if m and not (-18.0 <= float(m[-1]) <= -11.0):
        problems.append(f"loudness {float(m[-1]):.1f} LUFS is far from YouTube's -14")
    return problems, dur
