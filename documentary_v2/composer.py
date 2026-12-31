"""Our own background music: every film gets a new piece, written by this code and played on free recorded instruments.

The notes are composed here, so nobody else owns them. The instruments are the MIT-licensed FluidR3 sound bank, played by
FluidSynth (Ubuntu packages `fluidsynth` and `fluid-soundfont-gm`). Without them `play` returns None and the older synthesised
score is used, so a film is never held up by its music.
"""
from __future__ import annotations

import random
import shutil
import struct
import subprocess
import wave
from pathlib import Path

import numpy as np

SR, TICKS = 48000, 480   # one MIDI beat is written as one second, so ticks are plain time
BANKS = ("/usr/share/sounds/sf2/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2")
MINOR, DORIAN, HARMONIC, MAJOR = (0, 2, 3, 5, 7, 8, 10), (0, 2, 3, 5, 7, 9, 10), (0, 2, 3, 5, 7, 8, 11), (0, 2, 4, 5, 7, 9, 11)
# key note, scale, seconds per bar, chord roads (scale steps), and General MIDI instruments: pad, second pad, melody, answer, pulse
MOODS = {
    "history-civilizations": (50, HARMONIC, 3.4, ((0, 5, 3, 4), (0, 3, 5, 4), (0, 3, 0, 4)), (48, 52, 42, 68, 46)),   # strings, choir, cello, oboe, harp
    "mystery-unsolved": (48, HARMONIC, 3.8, ((0, 0, 5, 4), (0, 3, 0, 4), (0, 5, 3, 4)), (44, 52, 0, 10, 45)),         # tremolo strings, choir, piano, music box, pizzicato
    "science-universe": (45, DORIAN, 3.2, ((0, 3, 6, 0), (0, 2, 3, 6), (0, 6, 3, 4)), (89, 48, 0, 11, 11)),           # warm pad, strings, piano, vibraphone
    "real-stories-events": (50, MINOR, 3.6, ((0, 5, 2, 6), (0, 3, 5, 6), (5, 6, 0, 0)), (48, 49, 0, 42, 45)),         # strings, piano, cello, pizzicato
    "business-billionaires": (48, DORIAN, 2.8, ((0, 3, 0, 6), (0, 2, 3, 6), (0, 6, 3, 3)), (48, 89, 0, 42, 45)),      # strings, warm pad, piano, cello, pizzicato
    "hidden-world-geography": (47, MINOR, 3.4, ((0, 6, 5, 6), (0, 3, 6, 2), (0, 5, 6, 0)), (89, 48, 73, 42, 108)),    # warm pad, strings, flute, cello, kalimba
}
RHYTHMS = (((0, 1.5), (1.5, .5), (2, 2)), ((0, 1), (1, 1), (2, 2)), ((0, 3), (3, 1)), ((.5, .5), (1, 1), (2, 2)), ((0, 2), (2, 1), (3, 1)))
Note = tuple[float, float, int, int, int]   # start, length, channel, key, loudness


def arc(n: int, short: bool) -> list[int]:
    """How full the music is in each chapter (0-3): a tense opening, a slow climb, the peak just before a calm end."""
    if short: return ([2] * max(0, n - 1) + [3])[:n]
    if n < 3: return [1, 3][:n]
    return [1, *[min(3, 1 + round(2 * k / max(1, n - 3))) for k in range(n - 2)], 1]


def compose(seconds: float, category: str, chapters: list[float], seed: str, short: bool = False) -> tuple[list[Note], tuple[int, ...]]:
    """Write the piece. Bars start exactly where chapters start, so the harmony turns with the story."""
    rng = random.Random(f"music:{seed}"); key, scale, bar, roads, band = MOODS.get(category, MOODS["history-civilizations"]); key += rng.choice((-2, -1, 0, 1, 2)); bar *= .78 if short else 1
    pitch = lambda step, octave=0: key + scale[step % 7] + 12 * (step // 7 + octave)
    marks = [0.0, *sorted(c for c in chapters if 4 < c < seconds - 4), seconds]; marks = [marks[0], *[b for a, b in zip(marks, marks[1:]) if b - a > 2 or b == seconds]]
    level, notes = arc(len(marks) - 1, short), []
    tune = [(rng.choice(RHYTHMS), [rng.choice((0, 2, 4)), rng.choice((1, 2, 3, 4)), rng.choice((0, 2, 4))]) for _ in range(2)]   # the film's own melody, heard again and again
    pattern = rng.choice(((0, 2, 4, 7, 4, 2), (0, 4, 2, 7, 2, 4), (0, 2, 4, 2, 7, 4))); before: list[int] = []
    def add(at: float, long: float, ch: int, k: int, loud: float) -> None:
        if at < seconds - .05 and 20 < k < 100: notes.append((max(0, at + rng.uniform(-.012, .012)), max(.08, min(long, seconds - at)), ch, k, int(max(12, min(118, loud * rng.uniform(.92, 1.08))))))
    for part, (a, z) in enumerate(zip(marks, marks[1:])):
        full, count = level[part], max(1, round((z - a) / bar)); b = (z - a) / count; beat = b / 4; road = roads[part % len(roads)]
        for i in range(count):
            t, step = a + i * b, road[i % len(road)] if i < count - 1 or part < len(marks) - 2 else 0; lift = 1 + .12 * (i / count)
            chord = []
            for s in (step, step + 2, step + 4):   # each voice moves to the nearest note of the new chord
                around = before[len(chord)] if before else 60; chord.append(min((pitch(s, o) for o in range(-1, 4)), key=lambda k: abs(k - around)))
            chord = [k if 52 <= k <= 74 else k + (12 if k < 52 else -12) for k in chord]; before = chord
            for k in chord: add(t, b * 1.08, 0, k, (50 + 7 * full) * lift)
            add(t, b * 1.02, 5, pitch(step, -1), (58 + 7 * full) * lift)
            if full >= 2 or (full and i % 2):
                for k in chord[:2]: add(t, b * 1.05, 1, k + (12 if k < 60 else 0), 34 + 8 * full)
            if full >= 1 and (i % 4 < 2 or full == 3):   # the melody speaks for two bars, then leaves room
                rhythm, steps = tune[i % 2]
                for (s, long), move in zip(rhythm, steps): add(t + s * beat, long * beat * .95, 2, pitch(step + move, 1), (62 + 6 * full) * lift)
            if full >= 2 and i % 4 == 2: add(t, b * 1.6, 3, pitch(step + 4, 1 if band[3] != 42 else 0), 58 + 6 * full)
            if full >= 2 or short:
                for q in range(8): add(t + q * beat / 2, beat * .45, 4, pitch(step + pattern[q % 6], 0 if q % 4 else -1), (44 if q % 2 else 56) + 6 * full)
            if full == 3 or short:
                for q, loud in ((0, 84), (2.5, 46), (3, 62)): add(t + q * beat, beat, 6, 38 if q else 33, loud)
            if i == count - 1 and full and part < len(marks) - 2:   # a soft roll carries the listener into the next chapter
                for q in range(8): add(z - (8 - q) * beat / 6, .3, 6, 36, 26 + 7 * q)
        if part: add(a, 3.5, 6, 29, 92); add(a, 5, 7, pitch(0, 2), 40)
    return sorted(notes), (*band, 43, 116, 14)   # and a double bass, a big drum, a bell


def midi(notes: list[Note], band: tuple[int, ...]) -> bytes:
    size = lambda v: bytes([(v >> s & 127) | (128 if s else 0) for s in (21, 14, 7, 0) if v >> s or not s])
    space = (64, 48, 72, 40, 88, 64, 60, 76); room = (90, 100, 70, 90, 80, 40, 85, 110); loud = (78, 62, 96, 74, 72, 84, 92, 60)
    events = [(0, bytes(x)) for c, p in enumerate(band) for x in ((0xC0 | c, p), (0xB0 | c, 7, loud[c]), (0xB0 | c, 10, space[c]), (0xB0 | c, 91, room[c]))]
    for at, long, c, k, v in notes: events += [(round(at * TICKS), bytes((0x90 | c, k, v))), (round((at + long) * TICKS), bytes((0x80 | c, k, 0)))]
    events.sort(key=lambda e: (e[0], e[1][0] >> 4 == 9)); body, last = b"\x00\xff\x51\x03" + (1_000_000).to_bytes(3, "big"), 0
    for at, e in events: body += size(at - last) + e; last = at
    body += b"\x00\xff\x2f\x00"; return b"MThd" + struct.pack(">IHHH", 6, 0, 1, TICKS) + b"MTrk" + struct.pack(">I", len(body)) + body


def play(seconds: float, category: str, chapters: list[float], seed: str, short: bool, folder: Path) -> np.ndarray | None:
    """The finished piece as stereo sound, or None when this machine has no FluidSynth."""
    bank = next((b for b in BANKS if Path(b).exists()), "")
    if not bank or not shutil.which("fluidsynth"): print("[music] FluidSynth is not installed; using the synthesised score"); return None
    notes, band = compose(seconds, category, chapters, seed, short); m, w = folder / "music.mid", folder / "played.wav"; m.write_bytes(midi(notes, band))
    try: subprocess.run(["fluidsynth", "-ni", "-g", "0.5", "-r", str(SR), "-o", "synth.reverb.room-size=0.75", "-o", "synth.reverb.level=0.6", "-o", "synth.chorus.active=0", "-F", str(w), bank, str(m)], check=True, capture_output=True, timeout=600)
    except (subprocess.SubprocessError, OSError) as exc: print(f"[music] FluidSynth failed ({exc}); using the synthesised score"); return None
    with wave.open(str(w)) as f: x = np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1, 2).astype(np.float32) / 32768
    n = int(seconds * SR); x = x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))
    if np.abs(x).max() < .01: print("[music] FluidSynth played silence; using the synthesised score"); return None
    return x
