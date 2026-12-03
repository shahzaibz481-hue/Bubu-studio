"""Bubu Toons band: a fun, bouncy kids' band synthesized from scratch (no samples, no copyright).

Instruments: ukulele, glockenspiel bells, toy piano, kazoo (the funny lead), tuba "oom-pah" bass,
kick/snare/claps/tambourine, slide whistle and boing accents. Songs have an intro, verses and a
big chorus with drum fills; the same seed always gives the same tune (the channel's theme)."""
import numpy as np

from audio import SR, add_at, bandpass, env_adsr, highpass, lowpass, mtof

STYLES = {  # bpm, key, swing, lead, has_drums
    "happy": dict(bpm=118, key=60, swing=0.12, lead="toy", drums=True, prog=[0, 5, 7, 0], bass="tuba"),
    "party": dict(bpm=126, key=62, swing=0.0, lead="kazoo", drums=True, prog=[0, 7, 9, 5], bass="tuba"),
    "playful": dict(bpm=124, key=64, swing=0.15, lead="bell", drums=True, prog=[0, 5, 7, 5], bass="tuba"),
    "silly": dict(bpm=128, key=60, swing=0.18, lead="kazoo", drums=True, prog=[0, 0, 5, 7], bass="tuba"),
    "adventure": dict(bpm=112, key=57, swing=0.0, lead="toy", drums=True, prog=[0, 5, 7, 5], bass="pluck"),
    "sleepy": dict(bpm=72, key=65, swing=0.0, lead="bell", drums=False, prog=[0, 9, 5, 7], bass="soft"),
}
MAJOR = [0, 2, 4, 5, 7, 9, 11]


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def uke(f, dur=0.7):
    t = _t(dur)
    s = sum(np.sin(2 * np.pi * f * h * t) / h ** 1.2 * np.exp(-t * (3.5 + 2.2 * h)) for h in range(1, 9))
    pick = highpass(np.random.RandomState(int(f)).randn(len(t)), 2500) * np.exp(-t * 120) * 0.15
    return (s + pick) * 0.6


def bell(f, dur=1.2):
    t = _t(dur)
    return (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4)
            + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 9)) * np.exp(-t * 3.2) * np.minimum(1, t * 400)


def toy(f, dur=0.5):
    t = _t(dur)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 6) + 0.3 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 10)
    return s * np.exp(-t * 5) * np.minimum(1, t * 300)


def kazoo(f, dur=0.4):
    t = _t(dur)
    vib = 1 + 0.012 * np.sin(2 * np.pi * 6 * t)
    ph = np.cumsum(f * vib) / SR
    saw = 2 * (ph % 1) - 1
    buzz = bandpass(saw, 400, 3200) + 0.5 * bandpass(saw, 900, 1300)
    return buzz * env_adsr(len(t), 0.02, 0.05, 0.75, 0.06) * 0.7


def tuba(f, dur=0.3):
    t = _t(dur)
    ph = np.cumsum(np.full(len(t), f) * (1 + 0.03 * np.exp(-t * 30))) / SR
    s = np.tanh(2.2 * np.sin(2 * np.pi * ph)) + 0.25 * np.sin(4 * np.pi * ph)
    return lowpass(s, 900) * env_adsr(len(t), 0.015, 0.06, 0.7, 0.07)


def pluck_bass(f, dur=0.3):
    t = _t(dur)
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 7)


def soft_bass(f, dur=0.8):
    t = _t(dur)
    return np.sin(2 * np.pi * f * t) * env_adsr(len(t), 0.08, 0.1, 0.7, 0.2)


def kick():
    t = _t(0.28)
    f = 48 + 110 * np.exp(-t * 32)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12) * 1.1


def snare():
    t = _t(0.22)
    n = bandpass(np.random.RandomState(7).randn(len(t)), 1500, 7000) * np.exp(-t * 24)
    return (n * 0.55 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.5)


def clap():
    t = _t(0.18)
    n = bandpass(np.random.RandomState(3).randn(len(t)), 900, 4000)
    env = sum(np.exp(-np.maximum(t - d, 0) * 60) * (t >= d) for d in (0, 0.012, 0.024))
    return n * env * 0.5


def tamb():
    t = _t(0.12)
    return highpass(np.random.RandomState(11).randn(len(t)), 8000) * np.exp(-t * 45) * 0.14


def slide_whistle(up=True, dur=0.5):
    t = _t(dur)
    f = (700 + 900 * (t / dur)) if up else (1600 - 900 * (t / dur))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_adsr(len(t), 0.03, 0.05, 0.8, 0.08) * 0.35


def boing(dur=0.35):
    t = _t(dur)
    f = 180 + 260 * np.exp(-t * 6) * (1 + 0.3 * np.sin(2 * np.pi * 14 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * 0.4


LEAD = {"toy": toy, "kazoo": kazoo, "bell": bell}
BASS = {"tuba": tuba, "pluck": pluck_bass, "soft": soft_bass}


def _melody(rng, prog, bars=2):
    """A catchy 2-bar phrase: chord tones on the strong beats, steps in between. -> [(beat, semitone, beats)]"""
    rhythms = [[1, 0.5, 0.5, 1, 1], [0.5, 0.5, 1, 0.5, 0.5, 1], [1, 1, 0.5, 0.5, 1], [0.75, 0.25, 1, 1, 1], [0.5, 0.5, 0.5, 0.5, 2]]
    out, beat, idx = [], 0.0, rng.randint(2, 5)
    for b in range(bars):
        root = prog[b % len(prog)]
        chord = [(root + i) % 12 for i in (0, 4, 7)]
        for k, d in enumerate(rhythms[rng.randint(len(rhythms))]):
            if k == 0:  # land on a chord tone
                tgt = min(range(len(MAJOR) * 2), key=lambda i: abs(i - idx) + (0 if (MAJOR[i % 7] % 12) in chord else 5))
                idx = tgt
            else:
                idx = int(np.clip(idx + rng.choice([-2, -1, 1, 1, 2, 0]), 0, 11))
            semi = MAJOR[idx % 7] + 12 * (idx // 7)
            out.append((beat, semi, d))
            beat += d
    return out


def make_music(duration, mood="happy", seed=1):
    st = STYLES.get(mood, STYLES["happy"])
    rng = np.random.RandomState(seed)
    bpm, key, prog = st["bpm"], st["key"], st["prog"]
    beat = 60.0 / bpm
    bar = beat * 4
    n = int((duration + 2) * SR)
    mel, harm, bass, drum, fx = (np.zeros(n) for _ in range(5))
    lead = LEAD[st["lead"]]
    verse_a, verse_b = _melody(rng, prog), _melody(rng, prog[2:] + prog[:2])
    chorus = _melody(rng, prog)
    form = ["intro"] * 2 + ["verse"] * 8 + ["chorus"] * 8  # 18-bar song, repeated
    sw = st["swing"] * beat

    def at(b, x):  # beat -> seconds inside the bar, with swing on the off-beats
        return b * beat + (sw if (b % 1) > 0.4 else 0)

    t, i = 0.0, 0
    while t < duration + bar:
        sec = form[i % len(form)]
        bi = i % len(form)
        root = prog[i % len(prog)]
        chord = [root, root + 4, root + 7] if root not in (9, 2, 4) else [root, root + 3, root + 7]
        # bass: oom-pah (1 and 3) + walk on 4 in the chorus
        if st["drums"]:
            for b in (0, 2):
                add_at(bass, BASS[st["bass"]](mtof(key - 24 + root + (7 if b == 2 and sec == "chorus" else 0)), beat * 0.8) * 0.5, t + at(b, 0))
            if sec == "chorus":
                add_at(bass, BASS[st["bass"]](mtof(key - 24 + root + 5), beat * 0.4) * 0.35, t + at(3.5, 0))
        else:
            add_at(bass, soft_bass(mtof(key - 24 + root), bar * 0.95) * 0.4, t)
        # ukulele "pah" chords on 2 and 4 (and off-beats in the chorus)
        if sec != "intro" or not st["drums"]:
            hits = (1, 3) if sec == "verse" else (0.5, 1, 1.5, 2.5, 3, 3.5)
            for b in hits:
                for k, iv in enumerate(chord):
                    add_at(harm, uke(mtof(key + iv), beat * 0.9) * (0.16 if st["drums"] else 0.1), t + at(b, 0) + k * 0.012)
        # melody: intro = bells, verse = lead, chorus = lead + bells an octave up
        phrase = chorus if sec == "chorus" else (verse_a if (bi // 2) % 2 == 0 else verse_b)
        half = (bi % 2) * 4
        for b0, semi, d in phrase:
            if half <= b0 < half + 4:
                b = b0 - half
                f = mtof(key + 12 + semi)
                if sec == "intro":
                    add_at(mel, bell(f * 2, 1.0) * 0.16, t + at(b, 0))
                else:
                    add_at(mel, lead(f, min(d * beat * 1.1, 0.9)) * (0.3 if st["lead"] == "kazoo" else 0.42), t + at(b, 0))
                    if sec == "chorus":
                        add_at(mel, bell(f * 2, 0.8) * 0.1, t + at(b, 0))
        # drums
        if st["drums"] and sec != "intro":
            for b in range(4):
                if b in (0, 2):
                    add_at(drum, kick() * 0.55, t + b * beat)
                if b in (1, 3):
                    add_at(drum, (snare() * 0.35 if sec == "chorus" else clap() * 0.5), t + b * beat)
                for h in (0, 0.5):
                    add_at(drum, tamb() * (1.0 if sec == "chorus" else 0.6), t + at(b + h, 0))
            if bi in (9, 17):  # fill into the next section + a funny accent
                for k in range(4):
                    add_at(drum, snare() * (0.2 + 0.08 * k), t + 3 * beat + k * beat / 4)
                add_at(fx, slide_whistle(up=(bi == 9), dur=beat * 1.2), t + 2.8 * beat)
            if sec == "chorus" and bi % 4 == 3:
                add_at(fx, boing(), t + 3.5 * beat)
        elif st["drums"] and bi == 1:
            add_at(fx, slide_whistle(True, beat * 1.5), t + 2.5 * beat)
        t += bar; i += 1

    mix = mel * 1.0 + harm * 0.9 + bass * 0.9 + drum * 0.8 + fx * 0.8
    # a little room reverb so it sounds like a real band, not beeps
    ir_t = _t(0.9)
    ir = np.random.RandomState(5).randn(len(ir_t)) * np.exp(-ir_t * 6) * 0.03
    from scipy.signal import fftconvolve
    wet = fftconvolve(mel + harm * 0.7, ir)[: len(mix)]
    mix = mix + wet * 0.5
    mix = mix[: int(duration * SR)]
    fade = int(1.5 * SR)
    if len(mix) > fade:
        mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.tanh(mix / (np.max(np.abs(mix)) + 1e-9) * 1.3) / np.tanh(1.3)
    return mix * 0.85


def sting():
    """Channel intro sting: bells run up, slide whistle, boing."""
    out = np.zeros(int(2.6 * SR))
    for k, semi in enumerate((0, 4, 7, 12, 16)):
        add_at(out, bell(mtof(84 + semi), 1.0) * 0.3, 0.05 + k * 0.11)
    add_at(out, slide_whistle(True, 0.45), 0.6)
    add_at(out, boing() * 1.2, 1.1)
    add_at(out, kick() * 0.5, 1.1)
    return out
