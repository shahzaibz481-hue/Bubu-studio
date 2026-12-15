"""Shorts from the owner's own free Google Flow clips (15 Dec 2026). Google gives every account 50 free credits a day; a Veo 3.1
Lite clip of 8 s costs 10: five clips, a 40 s Short a day, no money. The owner makes the clips by hand in Flow (its
website is not automated); this tool writes the prompts and turns the finished clips into one video.

python tools/flow_story.py prompts            -> docs/flow/prompts.md from data/flow_stories.json
python tools/flow_story.py join <story id> out.mp4 clip1.mp4 clip2.mp4 ...   (never posts anything)"""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "studio")]
STORIES = os.path.join(ROOT, "data", "flow_stories.json")
LOOK = ("Same two cartoon characters as in the reference image, same faces, hair and clothes. Mishi: little girl, long dark brown hair, "
        "pink headband with a big bow, pink floral dress with white lace, pink leggings, pink shoes. Bobo: boy, tousled dark brown hair, "
        "open blue hoodie with white stripes, white T-shirt, jeans, blue-white sneakers. Both the same height. "
        "High quality 3D animated family film, soft warm sunlight, bright colours, blurred background, natural body movement, vertical 9:16. ")
END = " No text, no captions, no logos, no signs, no other people. No background music."


def stories():
    return json.load(open(STORIES, encoding="utf-8"))


def prompts():
    out = ["# Google Flow ke prompts (Mishi aur Bobo)", "",
           "Model: **Veo 3.1 Lite**, 8 second, 9:16. Reference: `docs/cast/reference_official.png`. Har clip 10 credits, roz 50 free.", ""]
    for s in stories():
        out += [f"## {s['title']}  (`{s['id']}`)", ""]
        for i, c in enumerate(s["clips"], 1):
            out += [f"**Clip {i}**", "", "```", prompt(s, c), "```", ""]
    p = os.path.join(ROOT, "docs", "flow", "prompts.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write("\n".join(out))
    return p


def prompt(s, c):
    say = " ".join(f'{w} says in Hindi, in a cute natural child voice: "{t}"' for w, t in c.get("say", []))
    return LOOK + "Place: " + s["place"] + " " + c["do"] + (" " + say if say else " Nobody speaks.") + END


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def duration(p, what="v"):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", what, "-show_entries", "stream=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    v = r.strip().split(",")[0]
    return float(v) if v and v != "N/A" else 0.0


def join(story, out, clips, size=(1080, 1920), fps=30):
    """Hard cuts, one picture size, every clip's speech equally loud, our own quiet music dipping under it, the title on
    the first seconds, the channel's name, YouTube loudness."""
    import cairo
    from scipy.io import wavfile

    import audio
    import engine
    W, H = size
    tmp = tempfile.mkdtemp(prefix="flow_")
    parts, sound, total = [], [], 0.0
    for i, c in enumerate(clips):
        d = duration(c)
        if d <= 0.5:
            raise SystemExit(f"{c}: not a video")
        v = os.path.join(tmp, f"v{i}.mp4")
        n = int(round(d * fps))
        run(["ffmpeg", "-y", "-i", c, "-an", "-vf", f"fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},"
             "unsharp=5:5:0.5,setsar=1,tpad=stop_mode=clone:stop=3", "-frames:v", str(n), "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", v])
        parts.append(v)
        m = int(round(n / fps * audio.SR))
        x = np.zeros(m)
        if duration(c, "a") > 0:
            w = os.path.join(tmp, f"a{i}.wav")
            run(["ffmpeg", "-y", "-i", c, "-vn", "-ac", "1", "-ar", str(audio.SR), "-af", "highpass=f=80,loudnorm=I=-17:TP=-2:LRA=9", w])
            sr, y = wavfile.read(w)
            y = y.astype(float) / 32768
            if sr != audio.SR:
                y = np.interp(np.arange(int(len(y) * audio.SR / sr)) * sr / audio.SR, np.arange(len(y)), y)
            x[:min(m, len(y))] = y[:m]
            k = int(.03 * audio.SR)  # no click at the cuts
            x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
        sound.append(x); total += n / fps
    voice = np.concatenate(sound)
    mus = audio.make_music(total + .5, story.get("music", "happy"), story.get("seed", 5))[:len(voice)]
    mus = np.pad(mus, (0, len(voice) - len(mus)))
    k = int(1.2 * audio.SR)
    mus[-k:] *= np.linspace(1, 0, k)
    mix = audio.soft_clip(voice + mus * .20 * (1 - .7 * audio.duck_envelope(voice)))
    wav = os.path.join(tmp, "mix.wav")
    wavfile.write(wav, audio.SR, (np.clip(np.stack([mix, mix], 1), -1, 1) * 32767).astype(np.int16))
    audio.master_loudness(wav)
    lst = os.path.join(tmp, "l.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))

    def layer(name, draw):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        draw(cairo.Context(s)); p = os.path.join(tmp, name); s.write_to_png(p)
        return p
    title = layer("t.png", lambda c: engine.bubble_text(c, story.get("thumb") or story["title"].upper(), W / 2, H * .13, W * .12, "#FF4D8B", 1.0, max_w=W * .86))

    def brand(c):
        c.select_font_face("Archivo Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(W * .034)
        c.move_to(W * .04, H * .045); c.text_path("Bubu Toons"); c.set_source_rgba(0, 0, 0, .35); c.set_line_width(5); c.stroke_preserve(); c.set_source_rgba(1, 1, 1, .85); c.fill()
    logo = layer("b.png", brand)
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", logo, "-loop", "1", "-t", "2.6", "-i", title, "-i", wav, "-filter_complex",
         "[2]format=rgba,fade=t=in:d=0.2:alpha=1,fade=t=out:st=2.2:d=0.4:alpha=1[t];[0][1]overlay[a];[a][t]overlay=eof_action=pass[v]",
         "-map", "[v]", "-map", "3:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out])
    return total


if __name__ == "__main__":
    if sys.argv[1] == "prompts":
        print(prompts())
    else:
        st = next(s for s in stories() if s["id"] == sys.argv[2])
        print("seconds:", round(join(st, sys.argv[3], sys.argv[4:]), 1))
