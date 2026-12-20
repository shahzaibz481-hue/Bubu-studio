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


def synth_make_music(duration, mood="happy", seed=1):
    """The old numpy-synth band (fallback when FluidSynth or the SoundFont is missing)."""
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
    chorus2 = _melody(rng, prog)  # Dec 14: a second chorus tune for every other pass (drawn last: the theme stays the same)
    form = ["intro"] * 2 + ["verse"] * 8 + ["chorus"] * 8  # 18-bar song, repeated
    sw = st["swing"] * beat

    def at(b, x):  # beat -> seconds inside the bar, with swing on the off-beats
        return b * beat + (sw if (b % 1) > 0.4 else 0)

    t, i = 0.0, 0
    while t < duration + bar:
        bi = i if i < len(form) else 2 + (i - 2) % (len(form) - 2)  # Dec 14: the intro plays once (see compose_midi)
        sec = form[bi]
        cyc = 0 if i < len(form) else 1 + (i - len(form)) // (len(form) - 2)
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
        phrase = (chorus2 if cyc % 2 else chorus) if sec == "chorus" else (verse_a if (bi // 2) % 2 == 0 else verse_b)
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


def synth_sting():
    """Old numpy-synth channel sting (fallback)."""
    out = np.zeros(int(2.6 * SR))
    for k, semi in enumerate((0, 4, 7, 12, 16)):
        add_at(out, bell(mtof(84 + semi), 1.0) * 0.3, 0.05 + k * 0.11)
    add_at(out, slide_whistle(True, 0.45), 0.6)
    add_at(out, boing() * 1.2, 1.1)
    add_at(out, kick() * 0.5, 1.1)
    return out


# ================================================================ real instruments: MIDI + FluidSynth
# The same song ideas as above (intro / verse / chorus, the mood's tempo, key and chords) are written
# as a General MIDI file and played by FluidSynth with the free FluidR3 GM SoundFont (MIT licence,
# Ubuntu package fluid-soundfont-gm). If fluidsynth or the SoundFont is missing, the numpy band above
# is used instead, so a video never fails because of the music.
import os
import shutil
import struct
import subprocess
import tempfile

SF2_PATHS = [os.environ.get("BUBU_SF2", ""), "/usr/share/sounds/sf2/FluidR3_GM.sf2",
             "/usr/share/soundfonts/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2"]
TPB = 480  # MIDI ticks per beat

# General MIDI programs per mood: lead, lead double (octave, program or None), chords (+ how they are
# played), bass, bells, pad, and the loudness the old synth band had (RMS), so the mix with voices stays.
GM = {
    "happy": dict(lead=13, dbl=(0, 0), chords=24, play="strum", bass=58, bells=9, pad=None, rms=0.16),
    "party": dict(lead=56, dbl=(0, 71), chords=25, play="strum", bass=58, bells=9, pad=None, rms=0.20),
    "playful": dict(lead=12, dbl=(1, 9), chords=45, play="pizz", bass=58, bells=9, pad=None, rms=0.19),
    "silly": dict(lead=71, dbl=(-1, 70), chords=45, play="pizz", bass=58, bells=9, pad=None, rms=0.19),
    "adventure": dict(lead=73, dbl=(0, 48), chords=25, play="strum", bass=32, bells=9, pad=48, rms=0.17),
    "sleepy": dict(lead=10, dbl=(0, 74), chords=46, play="arp", bass=32, bells=8, pad=49, rms=0.17),
}
CH_LEAD, CH_DBL, CH_CHORD, CH_BASS, CH_BELL, CH_PAD, CH_FX, CH_DRUM = 0, 1, 2, 3, 4, 5, 6, 9
KICK, STICK, SNARE, CLAP, HAT, CRASH, TAMB, VIBRA, TOM_HI, TOM_MID, TOM_LO, CUICA, TRI, SHAKER = \
    36, 37, 38, 39, 42, 49, 54, 58, 50, 47, 45, 79, 81, 70


def find_sf2():
    for p in SF2_PATHS:
        if p and os.path.isfile(p) and os.path.getsize(p) > 1_000_000:
            return p
    return None


def fluid_ok():
    return bool(shutil.which("fluidsynth") and find_sf2())


class _Midi:
    """Tiny type-0 MIDI writer (no dependencies). Times are in beats."""

    def __init__(self, bpm):
        self.ev = []  # (tick, order, bytes)
        self.ev.append((0, 0, b"\xff\x51\x03" + struct.pack(">I", int(60_000_000 / bpm))[1:]))

    def _add(self, beat, order, data):
        self.ev.append((max(0, int(round(beat * TPB))), order, bytes(data)))

    def setup(self, ch, program, vol=100, pan=64, reverb=40, chorus=0):
        if ch != CH_DRUM:
            self._add(0, 1, [0xC0 | ch, program])
        for cc, v in ((7, vol), (10, pan), (91, reverb), (93, chorus)):
            self._add(0, 1, [0xB0 | ch, cc, int(np.clip(v, 0, 127))])

    def note(self, ch, beat, beats, pitch, vel):
        pitch, vel = int(np.clip(pitch, 0, 127)), int(np.clip(vel, 1, 127))
        self._add(beat, 3, [0x90 | ch, pitch, vel])
        self._add(beat + max(beats, 0.05), 2, [0x80 | ch, pitch, 0])  # note-offs sort before note-ons

    def bend_range(self, ch, semis):
        for cc, v in ((101, 0), (100, 0), (6, semis), (38, 0)):
            self._add(0, 1, [0xB0 | ch, cc, v])

    def bend(self, ch, beat, amount):  # amount -1..1
        v = int(np.clip(8192 + amount * 8191, 0, 16383))
        self._add(beat, 2, [0xE0 | ch, v & 0x7F, v >> 7])

    def save(self, path, end_beat):
        self._add(end_beat, 9, [0xFF, 0x2F, 0x00])
        out, last = bytearray(), 0
        for tick, _, data in sorted(self.ev, key=lambda e: (e[0], e[1])):
            if data[:2] == b"\xff\x2f" and tick < last:
                tick = last
            d = tick - last
            last = tick
            vlq = [d & 0x7F]
            d >>= 7
            while d:
                vlq.insert(0, (d & 0x7F) | 0x80)
                d >>= 7
            out += bytes(vlq) + data
        with open(path, "wb") as f:
            f.write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, TPB))
            f.write(b"MTrk" + struct.pack(">I", len(out)) + bytes(out))


def compose_midi(path, duration, mood="happy", seed=1):
    """Write the song as a MIDI file. Returns the song length in seconds."""
    st = STYLES.get(mood, STYLES["happy"])
    gm = GM.get(mood, GM["happy"])
    rng = np.random.RandomState(seed)
    hum = np.random.RandomState(seed * 7919 + 17)  # humanize (velocities / tiny timing), separate stream
    bpm, key, prog = st["bpm"], st["key"], st["prog"]
    drums = st["drums"]
    m = _Midi(bpm)
    sleepy = not drums
    m.setup(CH_LEAD, gm["lead"], vol=104, pan=64, reverb=45)
    oct_dbl, prog_dbl = gm["dbl"]
    m.setup(CH_DBL, prog_dbl, vol=62, pan=90, reverb=50)
    m.setup(CH_CHORD, gm["chords"], vol=88, pan=34, reverb=40, chorus=20)
    m.setup(CH_BASS, gm["bass"], vol=100, pan=64, reverb=15)
    m.setup(CH_BELL, gm["bells"], vol=70, pan=98, reverb=60)
    if gm["pad"] is not None:
        m.setup(CH_PAD, gm["pad"], vol=50 if sleepy else 40, pan=64, reverb=70)
    m.setup(CH_FX, 78, vol=70, pan=72, reverb=40)  # whistle -> slide whistle with pitch bend
    m.bend_range(CH_FX, 12)
    m.setup(CH_DRUM, 0, vol=92, pan=64, reverb=25)

    verse_a, verse_b = _melody(rng, prog), _melody(rng, prog[2:] + prog[:2])
    chorus = _melody(rng, prog)
    chorus2 = _melody(rng, prog)  # Dec 14: a second chorus tune for every other pass (drawn last: the theme stays the same)
    form = ["intro"] * 2 + ["verse"] * 8 + ["chorus"] * 8
    sw = st["swing"]

    def at(b):  # beat inside the bar -> beat, with swing on the off-beats
        return b + (sw if (b % 1) > 0.4 else 0)

    def v(base, spread=6):
        return base + hum.randint(-spread, spread + 1)

    def jit():
        return hum.uniform(-0.008, 0.008)

    beat_s = 60.0 / bpm
    n_bars = int(np.ceil((duration + 1.0) / (beat_s * 4))) + 1
    for i in range(n_bars):
        t = i * 4.0  # bar start in beats
        # Dec 14: the 2-bar bells-only intro plays once. It used to come back every 18 bars (about every 35 s): with
        # the voices ducking the music, those bars sounded like the music dropping out (near silence in the videos).
        bi = i if i < len(form) else 2 + (i - 2) % (len(form) - 2)
        cyc = 0 if i < len(form) else 1 + (i - len(form)) // (len(form) - 2)
        sec = form[bi]
        root = prog[i % len(prog)]
        minor = root in (9, 2, 4)
        chord = [root, root + (3 if minor else 4), root + 7]
        # bass
        bass_note = key - 24 + root
        if drums:
            if sec != "intro" or bi == 1:
                for b in (0, 2):
                    m.note(CH_BASS, t + at(b), 0.8, bass_note + (7 if b == 2 and sec == "chorus" else 0), v(96))
                if sec == "chorus":
                    m.note(CH_BASS, t + at(3.5), 0.4, bass_note + 5, v(80))
        else:
            m.note(CH_BASS, t, 3.8, bass_note, v(70, 4))
        # pad (adventure / sleepy): soft held chord
        if gm["pad"] is not None and (sec != "intro" or sleepy):
            for iv in chord:
                m.note(CH_PAD, t, 3.9, key - 12 + iv, v(52 if sec == "chorus" else 44, 3))
        # chords
        voicing = sorted((key + iv) if (key + iv) < key + 8 else (key + iv - 12) for iv in chord) + [key + chord[0] + 12]
        if sec != "intro" or sleepy:
            if gm["play"] == "arp":  # harp: gentle broken chord
                for k in range(8):
                    m.note(CH_CHORD, t + k * 0.5, 1.2, voicing[[0, 1, 2, 3, 2, 1, 2, 3][k]], v(58 if k % 2 == 0 else 50, 4))
            else:
                hits = (1, 3) if sec == "verse" else (0.5, 1, 1.5, 2.5, 3, 3.5)
                for b in hits:
                    down = (b % 1) < 0.4
                    notes = voicing if down else voicing[::-1]
                    for k, p in enumerate(notes):
                        gap = 0.022 if gm["play"] == "strum" else 0.0
                        dur = 0.45 if gm["play"] == "strum" else 0.3
                        m.note(CH_CHORD, t + at(b) + k * gap + jit(), dur, p, v((74 if down else 62) - k * 2))
        # melody: intro = bells, verse = lead, chorus = lead + double + bells
        phrase = (chorus2 if cyc % 2 else chorus) if sec == "chorus" else (verse_a if (bi // 2) % 2 == 0 else verse_b)
        half = (bi % 2) * 4
        for b0, semi, d in phrase:
            if not (half <= b0 < half + 4):
                continue
            b = t + at(b0 - half) + jit()
            p = key + 12 + semi
            accent = 8 if (b0 % 1) < 0.01 else 0
            if sec == "intro":
                m.note(CH_BELL, b, 1.0, p + 12, v(80 + accent))
            else:
                m.note(CH_LEAD, b, d * 0.92, p, v(88 + accent))
                if sec == "chorus" or sleepy:
                    m.note(CH_DBL, b, d * 0.92, p + 12 * oct_dbl, v(70 + accent))
                if sec == "chorus":
                    m.note(CH_BELL, b, 0.8, p + 12, v(62))
        # drums
        if drums and sec != "intro":
            if bi in (2, 10):
                m.note(CH_DRUM, t, 1.0, CRASH, v(70))
            for b in range(4):
                if b in (0, 2):
                    m.note(CH_DRUM, t + b, 0.2, KICK, v(92))
                if b in (1, 3):
                    if sec == "chorus":
                        m.note(CH_DRUM, t + b, 0.2, SNARE, v(78))
                        m.note(CH_DRUM, t + b, 0.2, CLAP, v(60))
                    else:
                        m.note(CH_DRUM, t + b, 0.2, STICK, v(74))
                for h in (0, 0.5):
                    inst = TAMB if sec == "chorus" else SHAKER
                    m.note(CH_DRUM, t + at(b + h), 0.15, inst, v(62 if h == 0 else 50))
            if bi in (9, 17):  # fill into the next section + a slide whistle
                for k, tom in enumerate((TOM_HI, TOM_HI, TOM_MID, TOM_LO)):
                    m.note(CH_DRUM, t + 3 + k * 0.25, 0.2, tom, v(70 + 6 * k))
                up = bi == 9
                start = t + 2.8
                m.bend(CH_FX, start - 0.05, -1 if up else 1)
                m.note(CH_FX, start, 1.15, key + 19, v(70))
                for k in range(13):
                    a = k / 12
                    m.bend(CH_FX, start + a * 1.1, (-1 + 2 * a) if up else (1 - 2 * a))
                m.bend(CH_FX, start + 1.25, 0)
            if sec == "chorus" and bi % 4 == 3:  # the funny "boing"
                m.note(CH_DRUM, t + 3.5, 0.4, CUICA if mood in ("silly", "party") else VIBRA, v(70))
        elif drums and bi == 1:
            m.note(CH_DRUM, t + 2.5, 0.3, TRI, v(60))
        elif sleepy and bi % 4 == 0:
            m.note(CH_DRUM, t, 1.0, TRI, v(34, 3))
    end = n_bars * 4.0
    m.save(path, end)
    return end * beat_s


def _render(midi_path, wav_path, gain=0.5, stereo=False):
    """stereo=True -> (middle, side): the instruments where the band sits (L = middle + side, R = middle - side)."""
    sf2 = find_sf2()
    cmd = ["fluidsynth", "-ni", "-q", "-g", str(gain), "-r", str(SR), "-R", "1", "-C", "0",
           "-o", "synth.cpu-cores=1", "-T", "wav", "-O", "float", "-F", wav_path, sf2, midi_path]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=300)
    import warnings
    from scipy.io import wavfile
    with warnings.catch_warnings():  # fluidsynth writes a LIST chunk scipy does not know
        warnings.simplefilter("ignore")
        sr, x = wavfile.read(wav_path)
    if x.dtype.kind in "iu":
        x = x.astype(np.float64) / float(np.iinfo(x.dtype).max + 1)
    x = np.asarray(x, dtype=np.float64)
    side = (x[:, 0] - x[:, 1]) / 2 if x.ndim == 2 else np.zeros(len(x))
    if x.ndim == 2:
        x = x.mean(axis=1)
    if sr != SR:
        from scipy.signal import resample_poly
        x, side = resample_poly(x, SR, sr), resample_poly(side, SR, sr)
    return (x, side) if stereo else x


def _level(x, target_rms, peak=0.85):
    """Match the old band's loudness: set the RMS, then a soft limiter keeps peaks under `peak`."""
    body = x[: max(len(x) - int(1.5 * SR), len(x) // 2)]
    r = np.sqrt(np.mean(body ** 2)) if len(body) else 0.0
    if r < 1e-6:
        raise RuntimeError("fluidsynth rendered silence")
    y = x * (target_rms / r)
    knee = 0.6 * peak
    over = np.abs(y) > knee
    y[over] = np.sign(y[over]) * (knee + (peak - knee) * np.tanh((np.abs(y[over]) - knee) / (peak - knee)))
    return y


def fluid_make_music(duration, mood="happy", seed=1, stereo=False):
    n = int(duration * SR)
    with tempfile.TemporaryDirectory(prefix="bubu_music_") as d:
        mid, wav = os.path.join(d, "song.mid"), os.path.join(d, "song.wav")
        compose_midi(mid, duration, mood, seed)
        x, side = _render(mid, wav, stereo=True)
    x, side = (np.pad(k[:n], (0, max(0, n - len(k)))) for k in (x, side))
    raw = x
    x = _level(x, GM.get(mood, GM["happy"])["rms"])
    body = slice(0, max(1, n - int(1.5 * SR)))
    side = side * np.sqrt(np.mean(x[body] ** 2) / (np.mean(raw[body] ** 2) + 1e-12))  # as much louder as the middle became
    fi = min(int(0.01 * SR), len(x))
    x[:fi] *= np.linspace(0, 1, fi)
    fade = int(1.5 * SR)
    if len(x) > fade:
        x[-fade:] *= np.linspace(1, 0, fade)
        side[-fade:] *= np.linspace(1, 0, fade)
    side[:fi] *= np.linspace(0, 1, fi)
    return (x, side) if stereo else x


def make_music_stereo(duration, mood="happy", seed=1):
    """17 Dec: (middle, side) of the song, each instrument at its own place between the speakers; side is None when only
    the synth band is there."""
    if fluid_ok():
        try:
            return fluid_make_music(duration, mood, seed, stereo=True)
        except Exception as e:
            print("music2: fluidsynth render failed, synth band instead:", e)
    return make_music(duration, mood, seed), None


def make_music(duration, mood="happy", seed=1):
    """Background song for `duration` seconds: mono float array at SR, exactly int(duration*SR) samples.
    Real instruments (FluidSynth + FluidR3 GM) when available, else the numpy synth band."""
    if fluid_ok():
        try:
            return fluid_make_music(duration, mood, seed)
        except Exception as e:  # never lose a video over the music
            print("music2: fluidsynth render failed, synth band instead:", e)
    else:
        print("music2: fluidsynth or FluidR3_GM.sf2 not found (apt-get install fluidsynth fluid-soundfont-gm), synth band instead")
    return synth_make_music(duration, mood, seed)


def sting():
    """Channel intro sting (2.6 s): glockenspiel run up, slide whistle, a 'boing' and a cymbal."""
    if fluid_ok():
        try:
            with tempfile.TemporaryDirectory(prefix="bubu_sting_") as d:
                mid, wav = os.path.join(d, "sting.mid"), os.path.join(d, "sting.wav")
                bpm = 120  # 1 beat = 0.5 s
                m = _Midi(bpm)
                m.setup(CH_BELL, 9, vol=110, reverb=60)
                m.setup(CH_LEAD, 13, vol=90, reverb=50)
                m.setup(CH_FX, 78, vol=90, reverb=40)
                m.bend_range(CH_FX, 12)
                m.setup(CH_DRUM, 0, vol=100, reverb=40)
                for k, semi in enumerate((0, 4, 7, 12, 16)):
                    b = (0.05 + k * 0.11) / 0.5
                    m.note(CH_BELL, b, 1.5, 72 + semi, 100)
                    m.note(CH_LEAD, b, 0.4, 72 + semi, 80)
                m.bend(CH_FX, 1.15, -1)
                m.note(CH_FX, 1.2, 0.9, 79, 90)
                for k in range(11):
                    m.bend(CH_FX, 1.2 + k * 0.08, -1 + 0.2 * k)
                m.note(CH_DRUM, 2.2, 0.5, CUICA, 95)
                m.note(CH_DRUM, 2.2, 0.5, KICK, 90)
                m.note(CH_DRUM, 2.2, 2.0, CRASH, 70)
                m.save(mid, 5.2)
                x = _render(mid, wav)
            n = int(2.6 * SR)
            x = np.pad(x, (0, max(0, n - len(x))))[:n]
            x = x / (np.max(np.abs(x)) + 1e-9) * 0.9
            x[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))
            return x
        except Exception as e:
            print("music2: fluidsynth sting failed, synth sting instead:", e)
    return synth_sting()
