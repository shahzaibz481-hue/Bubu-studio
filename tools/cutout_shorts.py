"""Munna & Mama Shorts in the look of the owner's own pictures (9 Dec 2026).

The characters ARE the owner's pictures (docs/cast/munna_pose.jpg, mama_pose.jpg, cut out into docs/cast/cutout/),
animated as 2.5D puppets on colourful 3D-rendered background plates: breathing, a happy bounce while they talk,
jumps, walks, dances, sad droops, eye blinks, a camera that pushes in on whoever speaks, props, sparkles, captions,
their Urdu voices (Edge TTS), the narrator, and the studio's own music and sound effects.

python tools/cutout_shorts.py [--stub-voice] [names...]   ->  out/cutout/<name>.mp4 (1080x1920, 30 fps)
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "studio"))
import audio  # noqa: E402
from bot import munna, narrate, saga  # noqa: E402,F401  (munna sets the voices)
from bot.narrate import L  # noqa: E402

W, H, FPS = 1080, 1920, 30
CUT = os.path.join(ROOT, "docs", "cast", "cutout")
FONT = os.path.join(ROOT, "fonts", "ArchivoBlack-Regular.ttf")
# eye centres and sizes in the cut-out pictures (measured), for the blinks
EYES = {"munna": [((216, 226), (36, 30)), ((326, 227), (36, 30))], "mama": [((132, 223), (30, 25)), ((232, 220), (30, 25))]}
CHAR_H = 0.47 * H  # both are the same height (owner)

# ------------------------------------------------------------------ the two stories (about 30 s each)
# each scene: plate, who stands where, lines (who, hindi, urdu, roman caption, action), props, effects
STORIES = {
    "udta_gubbara": dict(
        title="Udta Gubbara", plate="cut_park", music="playful",
        scenes=[
            dict(pos={"munna": 0.3, "mama": 0.72}, props=[("balloon", "red", "munna_hand")],
                 lines=[("munna", "मामा देखो! मेरा लाल गुब्बारा!", "ماما دیکھو! میرا لال غبارہ!", "Mama dekho! Mera laal gubbara!", "happy"),
                        ("mama", "वाह मुन्ना! कितना बड़ा है!", "واہ منا! کتنا بڑا ہے!", "Wah Munna! Kitna bara hai!", "happy")]),
            dict(pos={"munna": 0.3, "mama": 0.72}, props=[("balloon", "red", "fly")], sfx=[(0.1, "whoosh")],
                 lines=[("N", "अचानक तेज़ हवा चली...", "اچانک تیز ہوا چلی...", "Achanak tez hawa chali...", None),
                        ("munna", "अरे! मेरा गुब्बारा उड़ गया!", "ارے! میرا غبارہ اڑ گیا!", "Arre! Mera gubbara ur gaya!", "sad")]),
            dict(pos={"munna": 0.28, "mama": 0.68}, props=[("balloon", "red", "high")], sfx=[(0.9, "boing"), (2.2, "boing")],
                 lines=[("mama", "फ़िक्र मत करो मुन्ना! मैं पकड़ता हूँ!", "فکر مت کرو منا! میں پکڑتا ہوں!", "Fikar na karo Munna! Main pakarta hoon!", "jump"),
                        ("mama", "एक, दो, तीन... पकड़ लिया!", "ایک، دو، تین... پکڑ لیا!", "Ek, do, teen... pakar liya!", "jump")]),
            dict(pos={"munna": 0.33, "mama": 0.69}, props=[("balloon", "red", "munna_hand"), ("rainbow", None, "sky")],
                 fx=["hearts", "sparkles"], sfx=[(0.2, "tada")],
                 lines=[("munna", "शुक्रिया मामा! तुम मेरे बेस्ट फ्रेंड हो!", "شکریہ ماما! تم میرے بیسٹ فرینڈ ہو!", "Shukriya Mama! Tum mere best friend ho!", "dance"),
                        ("N", "सच्चा दोस्त हर मुश्किल में साथ देता है!", "سچا دوست ہر مشکل میں ساتھ دیتا ہے!", "Sacha dost har mushkil mein saath deta hai!", None)]),
            dict(pos={"munna": 0.33, "mama": 0.69}, props=[("balloon", "red", "munna_hand")], fx=["sparkles"], sfx=[(0.1, "twinkle")],
                 lines=[("N", "आपका बेस्ट फ्रेंड कौन है? कमेंट में बताओ!", "آپ کا بیسٹ فرینڈ کون ہے؟ کمنٹ میں بتاؤ!", "Aap ka best friend kaun hai? Comment mein batao!", None),
                        ("mama", "बाय बाय दोस्तो! कल फिर मिलेंगे!", "بائے بائے دوستو! کل پھر ملیں گے!", "Bye bye dosto! Kal phir milenge!", "dance")]),
        ]),
    "ice_cream": dict(
        title="Aadhi Aadhi Ice Cream", plate="cut_garden", music="happy",
        scenes=[
            dict(pos={"munna": 0.28, "mama": 0.72}, props=[("ice_cream", "pink", "mama_hand")],
                 lines=[("mama", "वाह! स्ट्रॉबेरी आइसक्रीम!", "واہ! اسٹرابیری آئس کریم!", "Wah! Strawberry ice cream!", "happy"),
                        ("munna", "मेरी आइसक्रीम तो गिर गई...", "میری آئس کریم تو گر گئی...", "Meri ice cream to gir gayi...", "sad")]),
            dict(pos={"munna": 0.28, "mama": 0.72}, props=[("ice_cream", "pink", "mama_hand"), ("ice_cream", "yellow", "ground_munna")],
                 lines=[("N", "मामा ने थोड़ा सोचा...", "ماما نے تھوڑا سوچا...", "Mama ne thora socha...", None),
                        ("mama", "मुन्ना, उदास मत हो! आधी तुम्हारी!", "منا، اداس مت ہو! آدھی تمہاری!", "Munna, udaas mat ho! Aadhi tumhari!", "walk")]),
            dict(pos={"munna": 0.33, "mama": 0.67}, props=[("ice_cream", "pink", "between")], fx=["hearts"], sfx=[(0.3, "ding")],
                 lines=[("munna", "सच्ची? शुक्रिया मामा!", "سچی؟ شکریہ ماما!", "Sachi? Shukriya Mama!", "jump"),
                        ("mama", "दोस्त के साथ खाने का मज़ा ही अलग है!", "دوست کے ساتھ کھانے کا مزہ ہی الگ ہے!", "Dost ke saath khane ka maza hi alag hai!", "dance")]),
            dict(pos={"munna": 0.33, "mama": 0.69}, fx=["sparkles"], sfx=[(0.1, "twinkle")],
                 lines=[("mama", "मुन्ना, कल मेरी बारी, तुम खिलाओगी!", "منا، کل میری باری، تم کھلاؤ گی!", "Munna, kal meri baari, tum khilaogi!", "happy"),
                        ("munna", "पक्का! प्रॉमिस!", "پکا! پرامس!", "Pakka! Promise!", "jump"),
                        ("N", "बाँट के खाने से ख़ुशी दुगनी हो जाती है!", "بانٹ کے کھانے سے خوشی دگنی ہو جاتی ہے!", "Baant ke khane se khushi dugni ho jaati hai!", None),
                        ("munna", "बाय बाय दोस्तो! लाइक और सब्सक्राइब करना!", "بائے بائے دوستو! لائک اور سبسکرائب کرنا!", "Bye bye dosto! Like aur subscribe karna!", "dance")]),
        ]),
}


class StubVoice:
    """Silent lines of the right length (for testing without the internet)."""
    fallbacks = 0

    def __init__(self, d):
        self.d = d
        os.makedirs(d, exist_ok=True)

    def make(self, line, prof=None):
        dur = 0.6 + 0.07 * len(line["hi"])
        p = os.path.join(self.d, f"s{abs(hash(line['hi']))}.wav")
        with wave.open(p, "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
            t = np.arange(int(44100 * dur)) / 44100
            w.writeframes((np.sin(t * 2 * math.pi * 3) * 0.3 * 32767 * (np.sin(t * 2 * math.pi * 220) > 0)).astype(np.int16).tobytes())
        return p, dur


def plan(story, voice):
    """Times every line with its real voice; returns scenes with absolute times and the voice events."""
    t, scenes, events = 0.4, [], []
    for sc in story["scenes"]:
        s0 = t
        lines = []
        for who, hi, ur, roman, act in sc["lines"]:
            prof = saga.VOICES.get("narrator" if who == "N" else who)
            wav, d = voice.make(L(hi, ur), prof)
            lines.append(dict(who=who, t0=t, t1=t + d, roman=roman, act=act))
            events.append([t, "narrator" if who == "N" else who, {"wav": wav, "dur": d}])
            t += d + 0.35
        scenes.append(dict(sc, t0=s0, t1=t + 0.25, lines=lines))
        t += 0.25
    return scenes, events, t + 0.6


# ------------------------------------------------------------------ drawing helpers
def load_rgba(path, h=None):
    im = Image.open(path).convert("RGBA")
    if h:
        im = im.resize((int(im.width * h / im.height), int(h)), Image.LANCZOS)
    return im


def prop_image(kind, color, size):
    import cairo
    import draw
    S = int(size)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S)
    ctx = cairo.Context(surf)
    draw.draw_prop(ctx, kind, S / 2, S * 0.98, S * 0.5, 0.5, color or "red", {"facing": 1})
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(S, S, 4)[:, :, [2, 1, 0, 3]].copy()
    return Image.fromarray(buf, "RGBA")


def skin_near(img, x, y):
    a = np.asarray(img)[max(0, y - 4):y + 4, max(0, x - 4):x + 4, :3].reshape(-1, 3)
    return tuple(int(v) for v in np.median(a, axis=0))


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Puppet:
    def __init__(self, key):
        self.key = key
        self.base = load_rgba(os.path.join(CUT, key + "_cut.png"))
        k = CHAR_H / self.base.height
        self.k = k
        self.img = self.base.resize((int(self.base.width * k), int(CHAR_H)), Image.LANCZOS)
        self.lids = []
        for (cx, cy), (rx, ry) in EYES[key]:
            col = skin_near(self.base, cx, cy + int(ry * 1.6))
            self.lids.append(((cx * k, cy * k), (rx * k, ry * k), col))
        self.blink_img = self.img.copy()
        d = ImageDraw.Draw(self.blink_img)
        for (cx, cy), (rx, ry), col in self.lids:  # closed eyes: skin lid and a soft lash line
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col + (255,))
            d.arc([cx - rx, cy - ry * 1.1, cx + rx, cy + ry * 0.9], 20, 160, fill=(60, 35, 25, 255), width=max(3, int(ry * 0.25)))
        self.blink_img = self.blink_img.filter(ImageFilter.SMOOTH)
        self.ph = sum(map(ord, key)) % 7

    def frame(self, t, act, act_t, talk):
        """-> (image, dx, dy, rotation degrees, scale x, scale y) for this moment."""
        dx = dy = rot = 0.0
        sx = sy = 1.0
        br = math.sin(t * 2.2 + self.ph)
        sy += 0.008 * br; sx -= 0.004 * br
        rot += 1.0 * math.sin(t * 0.9 + self.ph)
        if talk > 0.05:  # a happy bounce on the words
            dy -= 16 * talk * abs(math.sin(t * 8.5))
            rot += 2.2 * talk * math.sin(t * 5.5)
        if act == "jump" and act_t < 0.9:
            p = act_t / 0.9
            dy -= 150 * math.sin(p * math.pi)
            sy *= 1.04 if 0.1 < p < 0.9 else 0.94
        elif act == "happy" and act_t < 1.2:
            dy -= 40 * abs(math.sin(act_t * 7)) * (1 - act_t / 1.2)
        elif act == "dance":
            rot += 7 * math.sin(act_t * 6.5)
            dy -= 22 * abs(math.sin(act_t * 6.5))
        elif act == "sad":
            sy *= 0.97; rot -= 3 * ease(act_t / 0.6); dy += 10
        elif act == "walk":
            dy -= 14 * abs(math.sin(act_t * 9)); rot += 3 * math.sin(act_t * 9)
        blink = ((t + self.ph * 0.41) % 3.6) < 0.13
        return (self.blink_img if blink else self.img), dx, dy, rot, sx, sy


def place(canvas, img, cx, feet_y, rot, sx, sy, shadow=True):
    w, h = int(img.width * sx), int(img.height * sy)
    im = img.resize((w, h), Image.BILINEAR)
    if abs(rot) > 0.05:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True, center=(w / 2, h))
    if shadow:
        sh = Image.new("RGBA", (int(w * 0.8), int(h * 0.06)), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([0, 0, sh.width - 1, sh.height - 1], fill=(20, 40, 20, 90))
        sh = sh.filter(ImageFilter.GaussianBlur(10))
        canvas.alpha_composite(sh, (int(cx - sh.width / 2), int(feet_y - sh.height * 0.55)))
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(feet_y - im.height)))


def caption(canvas, text, alpha):
    if not text or alpha <= 0:
        return
    d = ImageDraw.Draw(canvas)
    f = ImageFont.truetype(FONT, 58)
    words, rows, cur = text.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if d.textlength(test, font=f) > W * 0.86:
            rows.append(cur); cur = w_
        else:
            cur = test
    rows.append(cur)
    y = int(H * 0.12)
    for r in rows:
        tw = d.textlength(r, font=f)
        x = (W - tw) / 2
        a = int(255 * alpha)
        d.text((x, y), r, font=f, fill=(255, 255, 255, a), stroke_width=7, stroke_fill=(40, 20, 60, a))
        y += 74


def sparkles(canvas, kind, t, seed):
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(canvas)
    for i in range(14):
        x = rng.uniform(0.1, 0.9) * W
        y0 = rng.uniform(0.25, 0.6) * H
        y = y0 - (t * 90 + i * 37) % 500
        a = int(200 * (0.5 + 0.5 * math.sin(t * 6 + i)))
        r = 10 + 6 * math.sin(t * 4 + i)
        if kind == "hearts":
            col = (255, 90, 140, a)
            d.ellipse([x - r, y - r, x, y], fill=col); d.ellipse([x, y - r, x + r, y], fill=col)
            d.polygon([(x - r, y - r / 2), (x + r, y - r / 2), (x, y + r)], fill=col)
        else:
            col = (255, 240, 150, a)
            d.polygon([(x, y - r * 1.6), (x + r * 0.4, y), (x, y + r * 1.6), (x - r * 0.4, y)], fill=col)
            d.polygon([(x - r * 1.6, y), (x, y + r * 0.4), (x + r * 1.6, y), (x, y - r * 0.4)], fill=col)


def render(name, voice, out_dir):
    st = STORIES[name]
    scenes, events, total = plan(st, voice)
    total = max(total, 20.0)
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, name + ".wav")
    sfx = [[sc["t0"] + a, k] for sc in scenes for a, k in sc.get("sfx", [])]
    stereo, envs = audio.build_soundtrack(total, st["music"], 2024, events, sfx, music_gain=0.24, duck_amount=0.7)
    from scipy.io import wavfile
    wavfile.write(wav, audio.SR, (stereo * 32767).astype(np.int16))
    puppets = {k: Puppet(k) for k in ("munna", "mama")}
    plate = load_rgba(os.path.join(CUT, st["plate"] + ".jpg"))
    plate = plate.resize((int(W * 1.25), int(H * 1.25)), Image.LANCZOS)
    props = {}
    out = os.path.join(out_dir, name + ".mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.8:level=disabled", "-shortest",
           "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(total * FPS)
    feet = H * 0.93
    for i in range(n):
        t = i / FPS
        sc = next((s for s in scenes if s["t0"] <= t < s["t1"]), scenes[-1])
        ln = next((l_ for l_ in sc["lines"] if l_["t0"] - 0.1 <= t <= l_["t1"] + 0.1), None)
        # camera: a slow push-in on whoever is talking, back out between lines
        spk = ln["who"] if ln and ln["who"] in sc["pos"] else None
        zoom = 1.0 + 0.12 * (ease((t - ln["t0"]) / 0.8) if spk else 0.0)
        fx = sc["pos"][spk] if spk else 0.5
        canvas = Image.new("RGBA", (W, H))
        drift = (t - sc["t0"]) * 6
        canvas.alpha_composite(plate, (int(-(plate.width - W) / 2 - drift + (0.5 - fx) * 60), int(-(plate.height - H) * 0.55)))
        # props behind / in hand
        for kind, color, where in sc.get("props", []):
            key = (kind, color)
            if key not in props:
                props[key] = prop_image(kind, color, {"rainbow": 1500, "ice_cream": 520}.get(kind, 380))
            im = props[key]
            ts = t - sc["t0"]
            if where == "munna_hand":
                x, y = sc["pos"]["munna"] * W - 175, feet - CHAR_H * 0.72 - 20 * math.sin(t * 2)
            elif where == "mama_hand":
                x, y = sc["pos"]["mama"] * W + 125, feet - CHAR_H * 0.24
            elif where == "fly":
                x, y = sc["pos"]["munna"] * W - 175 + ts * 90, feet - CHAR_H * 0.72 - ts * 170
            elif where == "high":
                x, y = W * 0.62, H * 0.2 + min(1.0, max(0.0, (ts - 2.4) / 1.2)) * CHAR_H * 0.35
            elif where == "ground_munna":
                x, y = sc["pos"]["munna"] * W + 120, feet + 10
            elif where == "between":
                x, y = W * 0.5, feet - CHAR_H * 0.5
            else:  # sky
                x, y = W * 0.5, H * 0.32
                im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v, a=min(1.0, ts / 1.2): int(v * a)))
            canvas.alpha_composite(im, (int(x - im.width / 2), int(y - im.height)))
        for who in sorted(sc["pos"], key=lambda w_: 0 if w_ == spk else 1, reverse=True):
            pup = puppets[who]
            mine = [l_ for l_ in sc["lines"] if l_["who"] == who and l_["t0"] <= t]
            act, act_t = ((mine[-1]["act"], t - mine[-1]["t0"]) if mine else (None, 0.0))
            env = envs.get(who)
            talk = float(env[min(len(env) - 1, int(t * audio.SR))]) * 4 if env is not None else 0.0
            img, dx, dy, rot, sx, sy = pup.frame(t, act, act_t, min(1.0, talk))
            x = sc["pos"][who] * W + dx
            if act == "walk":
                x += (0.5 - sc["pos"][who]) * W * 0.25 * ease(act_t / 1.2)
            place(canvas, img, x, feet + dy, rot, sx, sy)
        for k in sc.get("fx", []):
            sparkles(canvas, k, t, hash(k) % 100)
        if ln:
            caption(canvas, ln["roman"], min(1.0, (t - ln["t0"] + 0.1) / 0.2))
        if zoom > 1.001:
            cw, ch = W / zoom, H / zoom
            cx = min(max(fx * W, cw / 2), W - cw / 2)
            cy = min(max(H * 0.6, ch / 2), H - ch / 2)  # never past the picture's edge
            canvas = canvas.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H), Image.BILINEAR)
        if t < 0.3:
            canvas = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), canvas, t / 0.3)
        p.stdin.write(canvas.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    print(f"{out}: {total:.1f} s")
    return out, total, scenes


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out_dir = os.path.join(ROOT, "out", "cutout")
    voice = StubVoice(os.path.join(out_dir, "stub")) if "--stub-voice" in sys.argv else narrate.Voice({"voice": "hi-IN-SwaraNeural", "script": "hi"}, os.path.join(out_dir, "tts"))
    for name in args or list(STORIES):
        render(name, voice, out_dir)
    if getattr(voice, "fallbacks", 0):
        print(f"warning: {voice.fallbacks} lines used the backup robot voice")


if __name__ == "__main__":
    main()
