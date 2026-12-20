"""Dudi Dam Dam audio engine: royalty-free music, baby-babble voices and sound effects.
Everything is synthesized from scratch with numpy/scipy (no samples, no copyright)."""
import math
import re
import numpy as np
from scipy.signal import lfilter, butter, sosfilt

SR = 44100


# ---------------------------------------------------------------- helpers
def env_adsr(n, a=0.01, d=0.05, s=0.7, r=0.08):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = max(0, n - a_n - d_n - r_n)
    e = np.concatenate([
        np.linspace(0, 1, max(a_n, 1)),
        np.linspace(1, s, max(d_n, 1)),
        np.full(s_n, s),
        np.linspace(s, 0, max(r_n, 1)),
    ])
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def resonator(x, f, bw):
    r = np.exp(-np.pi * bw / SR)
    th = 2 * np.pi * f / SR
    b = [1 - r]
    a = [1, -2 * r * np.cos(th), r * r]
    return lfilter(b, a, x)


def bandpass(x, lo, hi, order=2):
    sos = butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], btype="band", output="sos")
    return sosfilt(sos, x)


def lowpass(x, f, order=2):
    sos = butter(order, f / (SR / 2), btype="low", output="sos")
    return sosfilt(sos, x)


def highpass(x, f, order=2):
    sos = butter(order, f / (SR / 2), btype="high", output="sos")
    return sosfilt(sos, x)


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def add_at(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    j = min(len(buf), i + len(sig))
    seg = sig[: j - i]
    # Dec 10: a 3 ms fade in and 6 ms fade out on every sound placed in the mix, so a sound effect or a voice that
    # starts or ends away from zero never clicks
    a, b = min(len(seg) // 2, int(0.003 * SR)), min(len(seg) // 2, int(0.006 * SR))
    if a > 1 or b > 1:
        seg = np.array(seg, dtype=float, copy=True)
        sh = (-1,) + (1,) * (seg.ndim - 1)
        if a > 1:
            seg[:a] *= np.linspace(0.0, 1.0, a).reshape(sh)
        if b > 1:
            seg[-b:] *= np.linspace(1.0, 0.0, b).reshape(sh)
    buf[i:j] += seg


# ---------------------------------------------------------------- babble voice
VOWELS = {  # child-ish formants (Hz)
    "a": (1000, 1700, 3200), "e": (600, 2500, 3400), "i": (420, 2900, 3700),
    "o": (620, 1100, 2900), "u": (420, 1000, 2600), "y": (420, 2900, 3700),
}

VOICES = {
    "dudi": {"f0": 430, "formant": 1.18, "breath": 0.04, "vib": 6.5},
    "damdam": {"f0": 300, "formant": 1.02, "breath": 0.06, "vib": 5.0},
    "mano": {"f0": 560, "formant": 1.3, "breath": 0.05, "vib": 7.5},   # the family cat
    "pet": {"f0": 380, "formant": 1.12, "breath": 0.06, "vib": 6.0},    # visiting animal friends
}


def _source(f0_curve, breath):
    phase = np.cumsum(2 * np.pi * f0_curve / SR)
    # bright glottal-ish source: sum of decaying harmonics
    src = np.zeros_like(phase)
    for h in range(1, 14):
        src += np.sin(h * phase) / (h ** 1.15)
    src += breath * np.random.randn(len(phase))
    return src


def _vowel(f0_curve, vowel, scale, breath):
    src = _source(f0_curve, breath)
    f1, f2, f3 = [f * scale for f in VOWELS.get(vowel, VOWELS["a"])]
    out = (resonator(src, f1, 90) * 1.0 + resonator(src, f2, 130) * 0.55 +
           resonator(src, f3, 200) * 0.25)
    return out


def synth_syllable(cons, vowel, coda, f0a, f0b, dur, voice):
    v = VOICES[voice]
    n = int(dur * SR)
    t = np.arange(n) / SR
    f0 = np.linspace(f0a, f0b, n) * (1 + 0.025 * np.sin(2 * np.pi * v["vib"] * t))
    body = _vowel(f0, vowel[0] if vowel else "a", v["formant"], v["breath"])
    if len(vowel) > 1:  # diphthong / long vowel glide
        body2 = _vowel(f0, vowel[-1], v["formant"], v["breath"])
        mix = np.linspace(0, 1, n)
        body = body * (1 - mix) + body2 * mix
    body *= env_adsr(n, 0.012, 0.04, 0.85, 0.05)
    parts = []
    c = cons[-1] if cons else ""
    if c in "dtk":
        burst = highpass(np.random.randn(int(0.012 * SR)), 2500) * 0.35
        parts += [np.zeros(int(0.018 * SR)), burst]
    elif c in "bp":
        burst = lowpass(np.random.randn(int(0.01 * SR)), 1200) * 0.4
        parts += [np.zeros(int(0.02 * SR)), burst]
    elif c in "mn":
        m_n = int(0.06 * SR)
        hum = resonator(_source(np.full(m_n, f0a), 0.0), 260, 60) * 0.8
        parts += [hum * env_adsr(m_n, 0.01, 0.01, 1, 0.01)]
    elif c == "l":
        l_n = int(0.035 * SR)
        parts += [_vowel(np.full(l_n, f0a), "u", v["formant"], 0) * 0.5 * env_adsr(l_n, 0.008, 0.01, 1, 0.005)]
    elif c == "h":
        h_n = int(0.05 * SR)
        parts += [bandpass(np.random.randn(h_n), 800, 5000) * 0.25 * env_adsr(h_n, 0.01, 0.01, 1, 0.01)]
    elif c in "yw":
        g_n = int(0.04 * SR)
        parts += [_vowel(np.full(g_n, f0a), "i" if c == "y" else "u", v["formant"], 0) * 0.6 * env_adsr(g_n, 0.008, 0.01, 1, 0.002)]
    parts.append(body)
    if coda and coda in "mn":
        m_n = int(0.09 * SR)
        hum = resonator(_source(np.full(m_n, f0b), 0.0), 260, 60) * 0.8
        parts.append(hum * env_adsr(m_n, 0.005, 0.02, 0.9, 0.05))
    sig = np.concatenate(parts)
    return sig / (np.max(np.abs(sig)) + 1e-9)


SYL_RE = re.compile(r"([bcdfghjklmnpqrstvwxz]*)([aeiouy]+)([mn](?![aeiouy]))?")


def synth_babble(text, voice="dudi", speed=1.0):
    """Turn baby-talk like 'dudi dudi dam dam!' or 'hihihi' or 'wooo' into audio."""
    v = VOICES[voice]
    text = text.lower().strip()
    excited = text.endswith("!")
    question = text.endswith("?")
    words = re.findall(r"[a-z]+", text)
    out = []
    for wi, w in enumerate(words):
        syls = SYL_RE.findall(w)
        giggle = w.startswith(("hih", "heh", "hah", "hoh", "teh", "tih")) and len(syls) >= 3
        for si, (cons, vow, coda) in enumerate(syls):
            last_word = wi == len(words) - 1
            last = last_word and si == len(syls) - 1
            base = v["f0"] * (1.12 if excited else 1.0)
            # sing-song melody: alternate up/down for cuteness
            step = [1.0, 1.12, 0.95, 1.18][(wi * 2 + si) % 4]
            f0a = base * step
            f0b = f0a * (0.92 if si == len(syls) - 1 else 1.02)
            dur = 0.15 if len(vow) == 1 else 0.11 + 0.09 * len(vow)
            if giggle:
                dur = 0.09
                f0a = base * (1.2 + 0.06 * si)
                f0b = f0a * 1.05
            if last and question:
                f0b = f0a * 1.45
                dur *= 1.4
            elif last and excited:
                f0a, f0b = f0a * 1.1, f0a * 1.35
                dur *= 1.35
            elif last:
                dur *= 1.3
            dur /= speed
            out.append(synth_syllable(cons, vow, coda, f0a, f0b, dur, voice) * (0.75 if giggle else 1.0))
            out.append(np.zeros(int((0.015 if giggle else 0.03) * SR / speed)))
        out.append(np.zeros(int(0.07 * SR / speed)))
    sig = np.concatenate(out) if out else np.zeros(1)
    return sig / (np.max(np.abs(sig)) + 1e-9) * 0.9


# ---------------------------------------------------------------- sound effects
def footstep(kind):
    """16 Dec: one small shoe on grass, earth or a wooden floor (synthesized): a dull pat plus a little rustle or knock."""
    surface, k = kind.split("_")[1], int(kind.split("_")[2])
    rng = np.random.RandomState(70 + k)
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    noise = rng.randn(n)
    if surface == "floor":
        f = 165 + 14 * k
        body = np.sin(math.tau * f * t) * np.exp(-t / 0.022) + 0.5 * np.sin(math.tau * f * 2.7 * t) * np.exp(-t / 0.010)
        x = 0.55 * body + 0.5 * bandpass(noise, 500, 2600) * np.exp(-t / 0.012)
    elif surface == "earth":
        x = 0.5 * np.sin(math.tau * 110 * t) * np.exp(-t / 0.020) + 0.9 * bandpass(noise, 700, 4200) * np.exp(-t / 0.026)
    else:
        x = 0.35 * np.sin(math.tau * 95 * t) * np.exp(-t / 0.022) + 0.9 * bandpass(noise, 1200, 6500) * np.sin(np.pi * np.minimum(1, t / 0.11)) ** 1.5
    fade = np.minimum(1, t / 0.004) * np.minimum(1, (t[-1] - t) / 0.03)
    return x * fade * 0.5


def sfx(kind):
    if kind.startswith("step_"):
        return footstep(kind)
    n_of = lambda s: int(s * SR)
    if kind == "pop":
        n = n_of(0.12); t = np.arange(n) / SR
        f = np.linspace(900, 250, n)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)
        return s * 0.8
    if kind == "boing":
        n = n_of(0.55); t = np.arange(n) / SR
        f = 180 + 120 * np.exp(-t * 4) * np.sin(2 * np.pi * 11 * t) + 140 * np.exp(-t * 3)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)
        return s * 0.7
    if kind == "whoosh":
        n = n_of(0.45); t = np.arange(n) / SR
        noise = np.random.randn(n)
        s = bandpass(noise, 400, 3000) * np.sin(np.pi * t / t[-1]) ** 2
        return s / (np.abs(s).max() + 1e-9) * 0.5
    if kind == "twinkle":
        out = np.zeros(n_of(0.8))
        for i, m in enumerate([88, 91, 95, 100]):
            n = n_of(0.5); t = np.arange(n) / SR
            note = (np.sin(2 * np.pi * mtof(m) * t) + 0.3 * np.sin(2 * np.pi * mtof(m) * 3 * t)) * np.exp(-t * 7)
            add_at(out, note * 0.3, i * 0.07)
        return out
    if kind == "splash":
        n = n_of(0.6); t = np.arange(n) / SR
        s = bandpass(np.random.randn(n), 300, 6000) * np.exp(-t * 6)
        drops = np.zeros(n)
        for k in range(6):
            dn = n_of(0.06); dt = np.arange(dn) / SR
            add_at(drops, np.sin(2 * np.pi * (1500 + 600 * k) * dt) * np.exp(-dt * 60) * 0.3, 0.05 + 0.06 * k)
        return (s / (np.abs(s).max() + 1e-9) * 0.45 + drops)
    if kind == "ding":
        n = n_of(1.0); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 1320 * t) + 0.4 * np.sin(2 * np.pi * 2640 * t)) * np.exp(-t * 4) * 0.4
    if kind == "clap":  # Dec 15: small hands: two palms a hair apart, the hollow "pock" between them, a bit of room
        n = n_of(0.22); t = np.arange(n) / SR
        out = np.zeros(n)
        for d, g in ((0.0, 1.0), (0.011, 0.7), (0.019, 0.4)):
            m = n - n_of(d); tt = t[:m]
            hit = bandpass(np.random.randn(m), 1100, 5200) * np.exp(-tt * 75) + 0.35 * np.sin(2 * np.pi * 980 * tt) * np.exp(-tt * 90)
            add_at(out, hit * g, d)
        out = out + 0.35 * room(out)
        out[:24] *= np.linspace(0, 1, 24)
        return out / (np.abs(out).max() + 1e-9) * 0.45
    if kind == "slide":
        n = n_of(0.5); t = np.arange(n) / SR
        f = np.linspace(300, 1200, n)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) * 0.35
    if kind == "drop":
        n = n_of(0.5); t = np.arange(n) / SR
        f = np.linspace(1200, 200, n)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]) * 0.35
    if kind == "kiss":  # the hearts. Dec 15: two soft, warm little notes (it was a burst of hiss that began with a hard click)
        out = np.zeros(n_of(0.55))
        for d, m, g in ((0.0, 79, 0.8), (0.09, 86, 1.0)):
            n = n_of(0.42); t = np.arange(n) / SR
            f = mtof(m) * (1 - 0.06 * np.exp(-t * 45))  # a tiny scoop up into the note
            ph = 2 * np.pi * np.cumsum(f) / SR
            add_at(out, (np.sin(ph) + 0.25 * np.sin(2 * ph) * np.exp(-t * 12)) * np.clip(t / 0.008, 0, 1) * np.exp(-t * 10) * np.clip((0.42 - t) / 0.03, 0, 1) * g, d)
        return out * 0.3
    if kind == "snore":
        n = n_of(1.2); t = np.arange(n) / SR
        s = lowpass(np.random.randn(n), 400) * (np.sin(np.pi * t / t[-1]) ** 2)
        return s / (np.abs(s).max() + 1e-9) * 0.35
    if kind == "tada":  # Dec 15: a warm little fanfare (soft brass and bells; it was a buzzing square wave)
        out = np.zeros(n_of(1.7))
        for i, (chord, d) in enumerate((((72,), 0.13), ((76,), 0.13), ((79,), 0.13), ((72, 76, 79, 84), 1.2))):
            n = n_of(d); t = np.arange(n) / SR
            env = np.clip(t / 0.018, 0, 1) * np.exp(-t * (2.2 if i == 3 else 5)) * np.clip((d - t) / 0.03, 0, 1)
            for m in chord:
                f = mtof(m) * (1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t * 3, 0, 1))
                ph = 2 * np.pi * np.cumsum(f) / SR
                bright = np.clip(t / 0.05, 0.3, 1) * np.exp(-t * 1.5)  # brass opens up, then mellows
                tone = sum(np.sin(h * ph) / h ** 1.25 * (1 if h < 3 else bright) for h in range(1, 8))
                bell = np.sin(2 * ph) * np.exp(-t * 6) * 0.35
                add_at(out, (tone * 0.5 + bell) * env / len(chord) ** 0.6, i * 0.115)
        out = lowpass(out, 5200)
        out = out + 0.25 * room(out)
        return out / (np.abs(out).max() + 1e-9) * 0.5
    if kind == "giggle":  # 9 Dec 2026 (owner: funny content, v2 "a real kid's giggle"): two children laughing
        # A laugh is breathy "h" puffs, each followed by a short vowel whose pitch jumps up and falls; the puffs come
        # a little unevenly, get lower and softer, and end on a squeal and a small breath in.
        rng = np.random.default_rng(7)
        out = np.zeros(n_of(1.5))

        def puff(f, d, vow, amp):
            h = n_of(0.035)
            th = np.arange(h) / SR
            noise = bandpass(rng.standard_normal(h), 1200, 6500) * np.sin(np.pi * th / th[-1]) * 0.35
            v = _voiced(f * 1.12, f * 0.86, d, vow, vow, 1.35, 0.32, 0.0, (0.006, 0.02, 0.75, 0.035))
            return np.concatenate([noise, v * (0.6 + 0.4 * np.sin(np.pi * np.arange(len(v)) / len(v)))]) * amp

        for base, start, vows, amp in ((560, 0.0, "eia", 0.5), (470, 0.09, "aae", 0.34)):  # two kids, a bit apart
            t = start
            for k in range(6):
                f = base * (1.0 - 0.045 * k) * (1 + rng.uniform(-0.04, 0.04))
                d = rng.uniform(0.07, 0.1)
                add_at(out, puff(f, d, vows[k % len(vows)], amp * (1.0 - 0.09 * k)), t)
                t += rng.uniform(0.12, 0.16)
            add_at(out, _voiced(base * 1.5, base * 1.25, 0.16, "i", "i", 1.4, 0.3) * amp * 0.45, t + 0.02)  # the squeal
        n = n_of(0.22); tb = np.arange(n) / SR  # a small breath in at the end
        add_at(out, bandpass(rng.standard_normal(n), 800, 4000) * np.sin(np.pi * tb / tb[-1]) * 0.06, 1.2)
        out = lowpass(out, 7000)
        return out / (np.abs(out).max() + 1e-9) * 0.55
    if kind == "shock":  # 9 Dec 2026 (owner): the comic "dun dun DUNNN" when something goes wrong
        out = np.zeros(n_of(1.6))
        for i, (m, d) in enumerate(((50, 0.18), (50, 0.18), (49, 1.1))):
            n = n_of(d); t = np.arange(n) / SR
            f = mtof(m)
            tone = (np.sign(np.sin(2 * np.pi * f * t)) * 0.25 + np.sin(2 * np.pi * f * t) * 0.6 + np.sin(2 * np.pi * f * 1.5 * t) * 0.25)
            tone *= np.exp(-t * (1.6 if i == 2 else 9)) * (1 + (0.25 * np.sin(2 * np.pi * 6 * t) if i == 2 else 0))
            add_at(out, lowpass(tone, 1800) * 0.5, i * 0.24)
        hit = n_of(0.5); th = np.arange(hit) / SR
        add_at(out, bandpass(np.random.randn(hit), 3000, 9000) * np.exp(-th * 7) * 0.12, 0.48)  # a cymbal on the last hit
        return out
    return creature(kind)


SFX_KINDS = ["pop", "boing", "whoosh", "twinkle", "splash", "ding", "clap", "slide", "drop", "kiss", "snore", "tada", "giggle", "shock"]


# ---------------------------------------------------------------- animal & vehicle sounds
def _voiced(f0a, f0b, dur, vowel_a, vowel_b, scale=1.0, breath=0.05, buzz=0.0, env=(0.02, 0.05, 0.85, 0.12)):
    n = int(dur * SR); t = np.arange(n) / SR
    f0 = np.linspace(f0a, f0b, n) * (1 + 0.02 * np.sin(2 * np.pi * 5.5 * t))
    a = _vowel(f0, vowel_a, scale, breath)
    if vowel_b != vowel_a:
        b = _vowel(f0, vowel_b, scale, breath); m = np.linspace(0, 1, n); a = a * (1 - m) + b * m
    if buzz:
        a = a + buzz * np.sign(np.sin(2 * np.pi * np.cumsum(f0) / SR)) * 0.3
    a = a * env_adsr(n, *env)
    return a / (np.abs(a).max() + 1e-9)


def creature(kind):
    if kind == "moo":
        return _voiced(140, 110, 1.1, "u", "o", 0.8, 0.08, 0.2) * 0.8
    if kind == "meow":
        a = _voiced(520, 760, 0.25, "i", "a", 1.2, 0.03); b = _voiced(760, 450, 0.35, "a", "u", 1.2, 0.03)
        return np.concatenate([a, b]) * 0.8
    if kind == "woof":
        one = _voiced(380, 260, 0.16, "a", "u", 0.9, 0.3, 0.3, (0.005, 0.03, 0.8, 0.05))
        return np.concatenate([one, np.zeros(int(0.12 * SR)), one]) * 0.9
    if kind == "quack":
        one = _voiced(420, 360, 0.18, "a", "a", 1.3, 0.1, 0.8, (0.005, 0.03, 0.8, 0.05))
        return np.concatenate([one, np.zeros(int(0.1 * SR)), one]) * 0.7
    if kind == "oink":
        one = _voiced(300, 220, 0.2, "o", "i", 1.0, 0.4, 0.6, (0.005, 0.03, 0.8, 0.05))
        return np.concatenate([one, np.zeros(int(0.08 * SR)), one]) * 0.8
    if kind == "roar":
        n = int(1.0 * SR); t = np.arange(n) / SR
        g = _voiced(110, 80, 1.0, "a", "o", 0.7, 0.6, 0.5)
        return (g * 0.7 + bandpass(np.random.randn(n), 150, 900) * 0.15 * np.sin(np.pi * t / t[-1])) * 0.9
    if kind == "ribbit":
        one = _voiced(180, 160, 0.12, "i", "i", 1.0, 0.2, 1.0, (0.005, 0.02, 0.9, 0.03))
        return np.concatenate([one, np.zeros(int(0.06 * SR)), one]) * 0.7
    if kind in ("tweet", "peep"):
        out = []
        for k in range(3 if kind == "tweet" else 2):
            n = int(0.09 * SR); t = np.arange(n) / SR
            f = np.linspace(3200, 4200, n) if kind == "tweet" else np.linspace(2400, 2800, n)
            out += [np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / t[-1]), np.zeros(int(0.06 * SR))]
        return np.concatenate(out) * 0.5
    if kind == "trumpet":
        n = int(0.9 * SR); t = np.arange(n) / SR
        f = 300 + 250 * np.sin(np.pi * t / t[-1])
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = sum(np.sin(h * ph) / h for h in range(1, 9)) * env_adsr(n, 0.05, 0.1, 0.8, 0.2)
        return lowpass(x, 3000) / 1.8 * 0.7
    if kind == "blub":
        out = np.zeros(int(0.6 * SR))
        for k in range(3):
            n = int(0.08 * SR); t = np.arange(n) / SR
            add_at(out, np.sin(2 * np.pi * np.cumsum(np.linspace(300, 900, n)) / SR) * np.exp(-t * 30) * 0.5, k * 0.15)
        return out
    if kind in ("honk", "beep"):
        n = int(0.22 * SR); t = np.arange(n) / SR
        tone = (np.sign(np.sin(2 * np.pi * 440 * t)) + np.sign(np.sin(2 * np.pi * 554 * t))) * 0.15 * env_adsr(n, 0.01, 0.02, 0.9, 0.03)
        tone = lowpass(tone, 2500)
        return np.concatenate([tone, np.zeros(int(0.1 * SR)), tone])
    if kind == "choochoo":
        n = int(0.7 * SR); t = np.arange(n) / SR
        wh = (np.sin(2 * np.pi * 740 * t) + np.sin(2 * np.pi * 932 * t)) * 0.25 * env_adsr(n, 0.05, 0.05, 0.9, 0.2)
        out = np.zeros(int(1.6 * SR)); add_at(out, wh, 0)
        for k in range(4):
            m = int(0.15 * SR); tt = np.arange(m) / SR
            add_at(out, bandpass(np.random.randn(m), 300, 2500) * np.exp(-tt * 25) * 0.4, 0.75 + k * 0.2)
        return out
    if kind == "vroom":
        n = int(1.0 * SR); t = np.arange(n) / SR
        f = 70 + 60 * np.sin(np.pi * t / t[-1])
        x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + lowpass(np.random.randn(n), 400) * 0.2
        return lowpass(x, 900) * np.sin(np.pi * t / t[-1]) * 0.8
    if kind == "jet":
        n = int(1.2 * SR); t = np.arange(n) / SR
        return bandpass(np.random.randn(n), 600, 5000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.3
    if kind == "brush":
        n = int(0.8 * SR); t = np.arange(n) / SR
        return highpass(np.random.randn(n), 3000) * (0.5 + 0.5 * np.sin(2 * np.pi * 8 * t)) * 0.2
    return np.zeros(1)


CREATURE_SOUNDS = {"cow": "moo", "cat": "meow", "dog": "woof", "duck": "quack", "pig": "oink", "lion": "roar",
                   "frog": "ribbit", "bird": "tweet", "chick": "peep", "elephant": "trumpet", "fish": "blub",
                   "car": "vroom", "bus": "honk", "truck": "honk", "train": "choochoo", "plane": "jet", "boat": "splash"}


# ---------------------------------------------------------------- narrator (espeak-ng, optional)
_SPEAK_CACHE = {}


def speak(text):
    """A friendly narrator voice for single learning words. Returns None when espeak-ng is missing."""
    import shutil, subprocess, tempfile
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    if text in _SPEAK_CACHE:
        return _SPEAK_CACHE[text]
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        return None
    f = tempfile.mktemp(suffix=".wav")
    subprocess.run([exe, "-v", "en-us+f3", "-s", "125", "-p", "75", "-a", "180", "-w", f, text], check=True, capture_output=True)
    sr, x = wavfile.read(f)
    x = x.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    x = resample_poly(x, SR, sr)
    x = lowpass(x, 6000)
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    _SPEAK_CACHE[text] = x
    return x


_WAV_CACHE = {}


def load_voice(path):
    """A pre-made narrator clip (Hindi/Urdu TTS, made by bot/narrate.py) as a mono float array at SR."""
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    if path not in _WAV_CACHE:
        sr, x = wavfile.read(path)
        x = x.astype(np.float64)
        if x.ndim > 1:
            x = x.mean(axis=1)
        if sr != SR:
            x = resample_poly(x, SR, sr)
        # even loudness (RMS of the voiced part), not peak: one loud 'ha!' no longer makes a whole line quiet
        v = np.abs(x); rms = np.sqrt(np.mean(x[v > v.max() * 0.05] ** 2)) + 1e-9
        x = x / rms * 0.16
        pk = np.abs(x).max()
        _WAV_CACHE[path] = x / pk * 0.95 if pk > 0.95 else x
    return _WAV_CACHE[path]


# ---------------------------------------------------------------- music
MOODS = {
    "happy": {"bpm": 116, "lead": "marimba", "drums": True, "key": 60, "prog": [0, 7, 9, 5]},
    "playful": {"bpm": 128, "lead": "pluck", "drums": True, "key": 62, "prog": [0, 5, 7, 0]},
    "sleepy": {"bpm": 70, "lead": "musicbox", "drums": False, "key": 65, "prog": [0, 9, 5, 7]},
    "adventure": {"bpm": 108, "lead": "marimba", "drums": True, "key": 57, "prog": [0, 5, 7, 5]},
    "silly": {"bpm": 124, "lead": "pluck", "drums": True, "key": 60, "prog": [0, 0, 5, 7]},
    "party": {"bpm": 124, "lead": "marimba", "drums": True, "key": 64, "prog": [0, 7, 9, 5]},
}


def _inst(kind, f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == "marimba":
        s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 25)
        return s * np.exp(-t * 6)
    if kind == "musicbox":
        s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.01 * t) + 0.12 * np.sin(2 * np.pi * f * 3 * t)
        return s * np.exp(-t * 3.2)
    if kind == "pluck":
        s = sum(np.sin(2 * np.pi * f * h * t) / h * np.exp(-t * (4 + 3 * h)) for h in range(1, 6))
        return s
    if kind == "pad":
        s = 2 * np.abs(2 * ((f * t) % 1) - 1) - 1  # triangle
        s = s * 0.6 + np.sin(2 * np.pi * f * 1.003 * t) * 0.4
        return s * env_adsr(n, 0.15, 0.2, 0.7, 0.3)
    if kind == "bass":
        s = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * 2 * f * t)
        return s * env_adsr(n, 0.005, 0.1, 0.6, 0.08)
    return np.zeros(n)


def _kick():
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)


def _shaker():
    n = int(0.06 * SR); t = np.arange(n) / SR
    return highpass(np.random.randn(n), 6000) * np.exp(-t * 90) * 0.1


def make_music(duration, mood="happy", seed=1):
    """The Bubu Toons band (studio/music2.py); the old simple synth stays below as a fallback."""
    try:
        import music2
        return music2.make_music(duration, mood, seed)
    except Exception as e:  # never lose a video over the music
        print("music2 failed, simple music:", e)
        return make_music_simple(duration, mood, seed)


def make_music_stereo(duration, mood="happy", seed=1):
    """(middle, side or None) of the song (17 Dec: real places for the instruments instead of a made-up width)."""
    try:
        import music2
        return music2.make_music_stereo(duration, mood, seed)
    except Exception as e:
        print("stereo music failed, mono music:", e)
        return make_music(duration, mood, seed), None


def make_music_simple(duration, mood="happy", seed=1):
    rng = np.random.RandomState(seed)
    m = MOODS.get(mood, MOODS["happy"])
    bpm, key = m["bpm"], m["key"]
    beat = 60.0 / bpm
    bar = beat * 4
    total = int((duration + 2) * SR)
    mus = np.zeros(total); drums = np.zeros(total)
    major = [0, 2, 4, 7, 9, 12, 14, 16]  # pentatonic, two octaves-ish
    # build a catchy 2-bar motif and its answer
    def phrase():
        opts = [[1, 0.5, 0.5, 1, 1], [0.5, 0.5, 1, 0.5, 0.5, 1], [1, 1, 0.5, 0.5, 1], [0.5, 0.5, 0.5, 0.5, 2]]
        rhythm = opts[rng.randint(len(opts))]
        notes = []
        idx = rng.randint(2, 5)
        for d in rhythm:
            idx = int(np.clip(idx + rng.choice([-2, -1, 1, 1, 2, 0]), 0, len(major) - 1))
            notes.append((major[idx], d))
        return notes
    A, B = phrase(), phrase()
    form = [A, A, B, A]
    t = 0.0; bar_i = 0
    while t < duration + bar:
        chord_root = m["prog"][bar_i % 4]
        # pad chord
        for iv in [0, 4, 7] if chord_root not in (9, 2, 4) else [0, 3, 7]:
            add_at(mus, _inst("pad", mtof(key - 12 + chord_root + iv), bar) * 0.07, t)
        # bass
        for b in ([0, 2] if bpm < 90 else [0, 1.5, 2, 3]):
            add_at(mus, _inst("bass", mtof(key - 24 + chord_root), beat * 0.9) * 0.28, t + b * beat)
        # melody (one phrase per bar)
        ph = form[bar_i % 4]
        mt = t
        for semis, d in ph:
            nd = d * beat
            if mt - t >= bar - 1e-6:
                break
            add_at(mus, _inst(m["lead"], mtof(key + 12 + semis), min(nd * 2, 1.2)) * 0.22, mt)
            mt += nd
        if m["drums"]:
            for b in range(4):
                if b in (0, 2):
                    add_at(drums, _kick() * 0.45, t + b * beat)
                if b in (1, 3):
                    add_at(drums, sfx("clap") * 0.18, t + b * beat)
                for h in (0, 0.5):
                    add_at(drums, _shaker(), t + (b + h) * beat)
        t += bar; bar_i += 1
    mix = mus + drums
    mix = mix[: int(duration * SR)]
    fade = int(1.5 * SR)
    if len(mix) > fade:
        mix[-fade:] *= np.linspace(1, 0, fade)
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.8


def jingle():
    """Channel sting: bells + slide whistle + boing, and the friends' happy babble."""
    import music2
    out = music2.sting()
    add_at(out, synth_babble("yay yay!", "dudi", 1.1) * 0.8, 1.45)
    add_at(out, synth_babble("yaaay!", "damdam", 1.0) * 0.8, 1.75)
    return out


# ---------------------------------------------------------------- mixing
def build_soundtrack(duration, music_mood, music_seed, voice_events, sfx_events, music_segments=None, duck_amount=0.55, music_gain=0.33, music_offset=0.0, places=()):
    """voice_events: list of (t, who, text). sfx_events: list of (t, kind[, gain]).
    Returns (stereo float32 array, {who: per-sample envelope})."""
    n = int(duration * SR)
    voice = np.zeros(n)
    voice_by = {"dudi": np.zeros(n), "damdam": np.zeros(n)}

    def env_of(k):
        if k not in voice_by:
            voice_by[k] = np.zeros(n)
        return voice_by[k]
    for ev in voice_events:
        t, who, text = ev[0], ev[1], ev[2]
        if text == "__jingle__":
            add_at(voice, jingle(), t)
            add_at(voice_by["dudi"], np.abs(synth_babble("yay yay!", "dudi", 1.1)), t + 1.45)
            add_at(voice_by["damdam"], np.abs(synth_babble("yaaay!", "damdam", 1.0)), t + 1.75)
            continue
        if who == "narrator":
            s = load_voice(text["wav"]) if isinstance(text, dict) else speak(text)
            if s is not None:
                add_at(voice, s * 0.95, t)
            continue
        if isinstance(text, dict):  # a character's spoken line (its own TTS voice): lips move with it
            s = load_voice(text["wav"]) if text.get("wav") else None
            if s is not None:
                add_at(voice, s * 0.95, t)
                add_at(env_of(who), np.abs(s), t)
            continue
        s = synth_babble(text, who if who in VOICES else "dudi")
        add_at(voice, s * 0.8, t)
        add_at(env_of(who), np.abs(s), t)
    fx = np.zeros(n)
    for ev in sfx_events:
        g = ev[2] if len(ev) > 2 else 1.0
        add_at(fx, sfx(ev[1]) * 0.6 * g, ev[0])
    mus, wide = np.zeros(n), np.zeros(n)  # middle and side of the music
    # music_offset: the song starts after an intro (sung lyrics stay on the beat)
    for (t0, t1, mood, seed) in music_segments or [(max(0.0, music_offset), max(0.0, music_offset) + duration, music_mood, music_seed)]:
        mid, sd = make_music_stereo(t1 - t0, mood, seed)
        add_at(mus, mid, t0)
        add_at(wide, 0.55 * _decorrelate(mid) if sd is None else 1.6 * highpass(sd, 160), t0)
    # Dec 13 (owner: smooth, realistic sound): the music dips smoothly under the voices and comes back slowly
    # (it used to follow every syllable and pump), the voices get a little room around them (dry TTS sounded
    # pasted on), and the stereo width no longer comes from a 12 ms delay on one side (on a phone speaker, which
    # plays both sides as one, that delay made the music sound hollow and phasey).
    talk_env = duck_envelope(voice)
    # 17 Dec: under a voice only the part of the music where words live (above 250 Hz) steps back; the bass goes on softly,
    # so the song no longer seems to be switched down and up
    low = lowpass(mus, 250)
    high = mus - low
    words = bandpass(high, 1200, 4200)
    bed = low * (1 - 0.6 * duck_amount * talk_env) + (high - 0.35 * words * talk_env) * (1 - duck_amount * talk_env)
    voice = voice + 0.07 * room(voice)
    mono = bed * music_gain + voice * 0.95 + fx + ambience_track(n, places) * (1 - 0.45 * talk_env)
    side = music_gain * (1 - 0.8 * duck_amount * talk_env) * wide  # width that cancels out exactly in mono
    mix, right = soft_clip(mono + side), soft_clip(mono - side)
    stereo = np.stack([mix, right], axis=1).astype(np.float32)
    envs = {}
    for k, v in voice_by.items():
        e = lowpass(v, 18)
        envs[k] = np.clip(e / 0.35, 0, 1)
    return stereo, envs


# ------------------------------------------------------------------ the places' own sound (Dec 15)
OUT_PLACES = ("meadow", "park", "garden", "jungle", "street", "snow", "party_outdoor")


def _bird(rng):
    """One little bird phrase: 2-6 quick whistled notes that glide up or down (all synthesized, no recordings)."""
    base = rng.uniform(2600, 4600)
    glide = rng.uniform(-0.28, 0.35)
    k = int(rng.integers(2, 7))
    d, gap = rng.uniform(0.05, 0.13), rng.uniform(0.03, 0.09)
    out = np.zeros(int((k * (d + gap) + 0.1) * SR))
    for i in range(k):
        m = int(d * SR)
        u = np.arange(m) / m
        f = base * (1 + glide * u + 0.05 * np.sin(2 * np.pi * u * rng.uniform(1, 3))) * (1 + 0.04 * (i % 2))
        note = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) ** 1.5
        add_at(out, note * rng.uniform(0.6, 1.0), i * (d + gap))
    return out


def ambience(kind, dur, seed=1):
    """A quiet bed of the place's own sound: a breeze and birds outdoors, crickets at night, rain, waves; indoors
    almost nothing. Without it the voices stood in an empty, dead silence between the notes of the music."""
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    air = lowpass(rng.standard_normal(n), 420)
    air /= np.sqrt(np.mean(air ** 2)) + 1e-9
    swell = 0.65 + 0.35 * np.sin(2 * np.pi * t / 7.3 + seed) * np.sin(2 * np.pi * t / 4.1 + 1.3 * seed)
    if kind in OUT_PLACES:
        out = air * swell * 0.0045
        if kind != "snow":
            far = np.zeros(n)
            x = rng.uniform(0.3, 1.5)
            while x < dur - 0.8:
                add_at(far, _bird(rng) * rng.uniform(0.35, 1.0), x)
                x += rng.uniform(1.4, 4.2)
            out = out + lowpass(0.45 * far + 0.75 * room(far), 6500) * (0.010 if kind == "street" else 0.016)
        return out
    if kind == "night":
        chirp = np.sin(2 * np.pi * 4300 * t) * np.clip(np.sin(2 * np.pi * 26 * t), 0, 1) ** 2 * np.clip(np.sin(2 * np.pi * 0.9 * t) * 3 - 1, 0, 1)
        return air * swell * 0.003 + chirp * 0.006
    if kind == "rain":
        r = bandpass(rng.standard_normal(n), 700, 7000)
        return r / (np.sqrt(np.mean(r ** 2)) + 1e-9) * 0.012
    if kind == "beach":
        w = lowpass(rng.standard_normal(n), 1400)
        return w / (np.sqrt(np.mean(w ** 2)) + 1e-9) * 0.014 * (0.35 + 0.65 * np.sin(np.pi * t / 5.5) ** 4)
    return air * 0.0014


def ambience_track(n, places, fade=0.5):
    """The beds of all scenes one after the other; scenes in the same kind of place run on, changes are cross-faded."""
    out = np.zeros(n)
    runs = []
    for t0, t1, kind in places:
        fam = "out" if kind in OUT_PLACES else ("in" if kind not in ("night", "rain", "beach") else kind)
        if runs and runs[-1][3] == fam:
            runs[-1][1] = t1
        else:
            runs.append([t0, t1, kind, fam])
    for i, (t0, t1, kind, _) in enumerate(runs):
        a = max(0.0, t0 - fade / 2)
        bed = ambience(kind, t1 + fade / 2 - a, seed=11 + i)
        m = min(len(bed) // 2, int(fade * SR))
        if m > 1:
            r = np.sin(np.linspace(0, np.pi / 2, m)) ** 2
            bed[:m] *= r; bed[-m:] *= r[::-1]
        add_at(out, bed, a)
    return out[:n]


# ------------------------------------------------------------------ smooth mixing (Dec 13)
def duck_envelope(voice, attack=0.06, release=0.45, look=0.08, hop=0.01):
    """0..1: how much a voice is speaking. RMS over 10 ms steps, risen in `attack` seconds and fallen in `release`
    seconds (one-pole), shifted `look` seconds earlier so the music has already made room when a line starts.
    Short gaps between words keep the music down instead of letting it jump up and down (pumping)."""
    n = len(voice)
    h = max(1, int(hop * SR))
    m = (n + h - 1) // h
    x = np.pad(np.asarray(voice, dtype=np.float64), (0, m * h - n))
    rms = np.sqrt(np.mean(x.reshape(m, h) ** 2, axis=1))
    gate = np.clip(rms / 0.02, 0, 1)  # about -34 dBFS and up counts as speaking
    ka, kr = math.exp(-hop / attack), math.exp(-hop / release)
    out = np.empty(m)
    e = 0.0
    for i in range(m):
        g = gate[i]
        k = ka if g > e else kr
        e = g + k * (e - g)
        out[i] = e
    sh = int(look / hop)
    if sh:
        out = np.concatenate([out[sh:], np.full(sh, out[-1] if m else 0.0)])
    t = (np.arange(n) + 0.5) / h - 0.5
    return np.clip(np.interp(t, np.arange(m), out), 0, 1)


_ROOM = None


def room(x):
    """A small, soft room (early reflections and a 0.3 s tail, dark): the wet signal only."""
    global _ROOM
    from scipy.signal import fftconvolve
    if _ROOM is None:
        rng = np.random.default_rng(13)
        L = int(0.32 * SR)
        t = np.arange(L) / SR
        ir = rng.standard_normal(L) * np.exp(-t / 0.075)
        ir[: int(0.006 * SR)] = 0.0  # pre-delay: the dry voice stays in front
        for d, g in ((0.011, 0.5), (0.017, 0.38), (0.023, 0.3), (0.031, 0.22)):  # a few early reflections
            ir[int(d * SR)] += g * 6
        ir = lowpass(ir, 4200)
        _ROOM = ir / (np.sqrt(np.sum(ir ** 2)) + 1e-9)
    if not np.any(x):
        return np.zeros_like(x)
    return fftconvolve(x, _ROOM)[: len(x)]


def _decorrelate(x):
    """A side signal for stereo width: the music through a few all-pass filters minus itself (no comb filtering in
    mono, because the side cancels there), kept above 200 Hz so the bass stays centred."""
    y = np.asarray(x, dtype=np.float64)
    for d, g in ((113, 0.6), (337, -0.55), (557, 0.5)):
        b = np.zeros(d + 1); b[0] = -g; b[d] = 1.0
        a = np.zeros(d + 1); a[0] = 1.0; a[d] = -g
        y = lfilter(b, a, y)
    return highpass(y, 200)


def soft_clip(x, knee=0.85):
    """Untouched below the knee, smoothly rounded above it (the old tanh coloured every loud syllable)."""
    x = np.asarray(x)
    a = np.abs(x)
    over = a > knee
    if not np.any(over):
        return x
    y = x.copy()
    r = 1.0 - knee
    y[over] = np.sign(x[over]) * (knee + r * np.tanh((a[over] - knee) / r))
    return y


# ------------------------------------------------------------------ mastering (Dec 10)
MASTER_AF = "aresample=48000"  # the mix is already at its loudness (master_loudness); the encoder only resamples


def _measure_lufs(path):
    import json
    import subprocess
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    j = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    return float(j["input_i"]), float(j["input_tp"])


def master_loudness(path, target=-14.0, ceiling=-2.5):
    """Dec 10: every video at the same, YouTube-level loudness. The single-pass loudnorm at the encoder left the
    finished videos at about -19 LUFS (quieter than other kids' channels, YouTube never turns a quiet video up).
    Here the mix is measured, turned up or down by exactly the difference, peaks are caught by a soft limiter, and it
    is measured and corrected once more. The limiter works at 4x the sample rate, so the peaks between samples
    (which the AAC encoder turns into clipping) are caught too. Rewrites the WAV in place; on any trouble the mix stays as it was."""
    import os
    import subprocess
    try:
        lim = 10 ** (ceiling / 20.0)
        for k in range(2):
            lufs, _tp = _measure_lufs(path)
            if lufs < -60:  # silence
                return None
            gain = target - lufs
            if k and abs(gain) < 0.3:
                break
            tmp = path + ".m.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-af",
                            f"volume={gain:.2f}dB,lowpass=f=16000:p=2,aresample=192000,alimiter=limit={lim:.3f}:attack=4:release=60:level=disabled,aresample=48000",
                            "-c:a", "pcm_s16le", tmp], check=True)
            os.replace(tmp, path)
        return _measure_lufs(path)[0]
    except Exception as e:  # never lose a video over the loudness
        print("master_loudness skipped:", repr(e)[:160])
        return None
