"""Original score, scene ambience and effects, mixed under the narration (NumPy + FFmpeg, no samples)."""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np

SR = 48000
AMBIENCE = {"secret_base": "wind", "salt_mine": "water", "salt_horses": "wind", "drying_sea": "wind", "lahore_fort": "wind", "bone_lake": "wind", "terrain": "wind", "drain": "water", "great_bath": "water", "ocean_ship": "sea", "mountains": "wind", "excavation": "wind", "desert_pyramid": "wind", "ancient_city": "wind", "radio_dishes": "night", "modern_city": "hum", "factory": "hum",
    "lighthouse": "sea", "ship_deck": "sea", "lifeboat": "sea", "ice_ship": "wind", "ice_camp": "wind", "castle": "wind", "clay_army": "wind", "desert_drive": "wind", "tulip_field": "wind", "canal_town": "water", "river_city": "water", "cave": "water",
    "deep_sea": "deep", "under_ice": "deep", "diving_ball": "deep", "cave_jungle": "night", "jungle_temple": "night", "night_village": "night", "airplane": "hum", "train": "hum", "rocket": "hum", "mission_control": "hum"}      # space, maps, charts and photographs have no sound of their own
AIR = -25.0      # the surroundings against the narrator, in dB: heard, never in the way (the music lies at -17 while he speaks)
BEDS = {"water": (350, 2600, 2.6, -1), "sea": (120, 900, .22, 1), "wind": (180, 700, .13, 0), "night": (2500, 5200, 5, -8), "hum": (70, 260, .4, 1), "deep": (45, 170, .1, 3), "rain": (1100, 7000, .3, -3)}      # band in Hz, swell, dB
SCALES = {  # root Hz and mode, chosen per category mood
    "history-civilizations": (146.83, (0, 1, 4, 5, 7, 8, 10)), "mystery-unsolved": (130.81, (0, 2, 3, 5, 7, 8, 11)), "science-universe": (110.0, (0, 2, 4, 6, 7, 9, 11)),
    "real-stories-events": (146.83, (0, 2, 3, 5, 7, 8, 10)), "business-billionaires": (130.81, (0, 2, 4, 5, 7, 9, 10)), "hidden-world-geography": (123.47, (0, 2, 3, 5, 7, 9, 10))}


def _band(n: int, lo: float, hi: float, rng) -> np.ndarray:
    f = np.fft.rfft(rng.standard_normal(n).astype(np.float32)); q = np.fft.rfftfreq(n, 1 / SR)
    f *= np.exp(-((np.log(np.maximum(q, 1) / np.sqrt(lo * hi)) / np.log(hi / lo)) ** 2) * 3); x = np.fft.irfft(f, n).astype(np.float32); return x / (np.abs(x).max() + 1e-6)


def _pluck(freq: float, sec: float) -> np.ndarray:
    t = np.arange(int(SR * sec), dtype=np.float32) / SR
    return sum(np.sin(2 * np.pi * freq * k * t * (1 + .0004 * k * k)) * np.exp(-t * (1.5 + 1.3 * k)) / k ** 1.25 for k in range(1, 7)).astype(np.float32) * np.minimum(1, t * 300)


def score(seconds: float, category: str, cuts: list[float], chapters: list[float], ambience: list[tuple[float, float, str]], energy: float = 1.0, seed: int = 11, notes: bool = True) -> np.ndarray:
    """Scene ambience and transition effects, with a synthesised score under them unless `notes` is off (the film then has its own composed music)."""
    n = int(seconds * SR); t = np.arange(n, dtype=np.float32) / SR; L, R = np.zeros(n, np.float32), np.zeros(n, np.float32); rng = np.random.default_rng(seed)
    root, mode = SCALES.get(category, SCALES["history-civilizations"]); hz = lambda d, o=0: root * 2 ** ((mode[d % 7] + 12 * (d // 7) + 12 * o) / 12); prog = (0, 5, 3, 4, 0, 2, 5, 4); bar = 6.0 if energy <= 1 else 4.0
    for b in range(int(seconds / bar) + 1 if notes else 0):
        a, z = int(b * bar * SR), min(n, int((b + 1.35) * bar * SR))
        if a >= n: break
        x = t[:z - a]; env = np.minimum(1, x / 1.6) * np.minimum(1, (len(x) / SR - x) / 1.9); d = prog[b % 8]
        for k, deg in enumerate((d, d + 2, d + 4)):
            f = hz(deg); L[a:z] += env * .085 * (np.sin(2 * np.pi * f * x) + .30 * np.sin(4 * np.pi * f * x + k)); R[a:z] += env * .085 * (np.sin(2 * np.pi * f * 1.003 * x + .4) + .30 * np.sin(4 * np.pi * f * .998 * x))
        L[a:z] += env * .12 * np.sin(np.pi * hz(d) * x); R[a:z] += env * .12 * np.sin(np.pi * hz(d) * x)
        for q in range(int(4 * energy)):
            if rng.random() < .72:
                p = _pluck(hz(int(rng.choice((d, d + 2, d + 4, d + 1))), 1), 2.6) * rng.uniform(.05, .10); s = a + int((q + (.5 if rng.random() < .2 else 0)) * bar / (4 * energy) * SR); e = min(n, s + len(p)); pan = rng.uniform(.3, .7)
                if s < n: L[s:e] += p[:e - s] * (1 - pan) * 2; R[s:e] += p[:e - s] * pan * 2
    beat = bar / 4; hit = np.exp(-t[:SR // 2] * 11) * np.sin(2 * np.pi * (46 * t[:SR // 2] + 7 * (1 - np.exp(-t[:SR // 2] * 26)))) * .30
    for i in range(int(seconds / beat) if notes else 0):
        s = int(i * beat * SR); e = min(n, s + len(hit)); g = (1 if i % 4 == 0 else .45) * (.55 if energy <= 1 else 1.0); L[s:e] += hit[:e - s] * g; R[s:e] += hit[:e - s] * g
    whoosh = _band(int(1.1 * SR), 300, 3500, rng) * np.sin(np.linspace(0, np.pi, int(1.1 * SR))) ** 3; boom = np.exp(-t[:2 * SR] * 2.2) * np.sin(2 * np.pi * 41 * t[:2 * SR])
    for c in cuts:
        s = int((c - .55) * SR); big = any(abs(c - x) < .1 for x in chapters)
        if s <= 0: continue
        e = min(n, s + len(whoosh)); L[s:e] += whoosh[:e - s] * (.22 if big else .09); R[s:e] += whoosh[:e - s] * (.20 if big else .10)
        if big: s = int(c * SR); e = min(n, s + len(boom)); L[s:e] += boom[:e - s] * .34; R[s:e] += boom[:e - s] * .34
    beds = {"water": (350, 2600, .11, 2.6), "sea": (120, 900, .20, .22), "wind": (180, 700, .10, .13), "night": (2500, 5200, .012, 5), "hum": (70, 260, .10, .4)}
    for a, z, scene in ambience:
        kind = AMBIENCE.get(scene)
        if not kind: continue
        lo, hi, g, lfo = beds[kind]; s, e = int(a * SR), min(n, int(z * SR)); m = e - s
        if m < SR: continue
        x = t[:m]; env = np.minimum(1, np.minimum(x, m / SR - x) / .5) * g * (.72 + .28 * np.sin(2 * np.pi * lfo * x + rng.random() * 6)); L[s:e] += _band(m, lo, hi, rng) * env; R[s:e] += _band(m, lo, hi, rng) * env
    f = min(n, SR * 2); ramp = np.linspace(1, 0, f, dtype=np.float32); L[-f:] *= ramp; R[-f:] *= ramp; st = np.stack([L, R], 1); return st / max(1e-6, np.abs(st).max()) * .8 if notes else st


def air(seconds: float, ambience: list[tuple[float, float, str]], seed: int = 11) -> np.ndarray:
    """The sound of the place itself, softly, only where the scene has one: wind, sea, water, rain, crickets. Loudness 1 is the narrator's; neighbouring scenes with the same sound run through without a gap."""
    n = int(seconds * SR); out = np.zeros((n, 2), np.float32); rng = np.random.default_rng(seed); runs: list[list[Any]] = []
    for a, z, scene in ambience:
        kind = scene if scene in BEDS else AMBIENCE.get(scene)
        if not kind: continue
        if runs and runs[-1][2] == kind and a - runs[-1][1] < .1: runs[-1][1] = z
        else: runs.append([a, z, kind])
    for a, z, kind in runs:
        lo, hi, swell, db = BEDS[kind]; s, e = int(a * SR), min(n, int(z * SR)); m = e - s
        if m < SR: continue
        x = np.arange(m, dtype=np.float32) / SR; soft = np.clip(np.minimum(x, m / SR - x) / .8, 0, 1) * (.8 + .2 * np.sin(2 * np.pi * swell * x))
        for c in (0, 1): b = _band(m, lo, hi, rng); out[s:e, c] = b / (np.sqrt((b ** 2).mean()) + 1e-9) * soft * 10 ** ((AIR + db) / 20)
    return out


def write_wav(path: Path, x: np.ndarray) -> None:
    with wave.open(str(path), "wb") as w: w.setnchannels(x.shape[1] if x.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def voice_track(items: list[tuple[float, Path]], seconds: float, out: Path) -> None:
    buf = np.zeros(int(seconds * SR), np.float32)
    for start, p in items:
        with wave.open(str(p)) as w: a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        s = int(start * SR); e = min(len(buf), s + len(a)); buf[s:e] += a[:e - s]
    write_wav(out, buf)


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(np.float32) / 32768


STEP = SR // 50   # the volume is decided 50 times a second


def _loudness(x: np.ndarray, count: int) -> np.ndarray:
    m = (x ** 2).mean(1) if x.ndim > 1 else x ** 2; m = m[:count * STEP]; m = np.pad(m, (0, count * STEP - len(m))); return np.sqrt(m.reshape(count, STEP).mean(1)) + 1e-9


def _smooth(x: np.ndarray, seconds: float) -> np.ndarray:
    k = np.hanning(max(3, int(seconds * 50) | 1)); k /= k.sum(); r = len(k) // 2; return np.convolve(np.pad(x, r, mode="edge"), k, "valid")


UNDER, BETWEEN = -17.0, -8.5   # music level against the narrator, in dB: while speaking, and when the narrator rests


def follow(voice: np.ndarray, music: np.ndarray) -> np.ndarray:
    """Turn the music down softly just before every sentence and let it rise again in the pauses, chapter breaks and the ending."""
    count = min(len(voice), len(music)) // STEP; v, m = _loudness(voice, count), _loudness(music, count); talk = v > 10 ** (-42 / 20); level = float(np.sqrt((v[talk] ** 2).mean())) if talk.any() else .1
    busy, last = talk.copy(), -10 ** 9
    for i in range(count):   # breaths and commas do not lift the music, only real pauses
        if talk[i]:
            if i - last < 23: busy[max(0, last):i] = True
            last = i
    wide = _smooth(busy.astype(float), .5); wide = np.maximum(wide, np.concatenate([wide[8:], np.full(8, wide[-1])])); speak = np.clip(wide, 0, 1)
    even = _smooth(m ** 2, 6) ** .5; usual = float(np.sqrt((m ** 2).mean())); even = np.maximum(even, usual * .12)
    gain = level / usual * 10 ** ((UNDER * speak + BETWEEN * (1 - speak)) / 20) * (usual / even) ** .7   # quiet passages stay audible, the big ones stay under the voice
    n = min(len(voice), len(music)); at = np.arange(n) / STEP; g = np.interp(at, np.arange(count) + .5, gain).astype(np.float32); s = np.interp(at, np.arange(count) + .5, speak).astype(np.float32); out = music[:n].copy()
    f = np.fft.rfftfreq(n, 1 / SR); band = np.exp(-((np.log(np.maximum(f, 1) / 2200) / .75) ** 2)).astype(np.float32)
    for c in range(out.shape[1]): out[:, c] -= .5 * s * np.fft.irfft(np.fft.rfft(out[:, c]) * band, n).astype(np.float32)   # leave the place where words are understood to the voice
    return out * g[:, None]


def mix(voice: Path, effects: Path, out: Path, music: np.ndarray | None = None, place: np.ndarray | None = None) -> None:
    """Narration on top; the music follows it; then +6 dB (twice the level), as the owner asked."""
    clean, bed = out.with_name("narration.wav"), out.with_name("bed.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice), "-af", "highpass=f=75,acompressor=threshold=-20dB:ratio=2.6:attack=8:release=140,volume=3dB", str(clean)], check=True)
    v, x = read_wav(clean)[:, 0], read_wav(effects); n = min(len(v), len(x))
    write_wav(bed, follow(v, x) if music is None else follow(v, music)[:n] + x[:n] * .4)
    if place is not None and place.any():
        count = n // STEP; w = _loudness(v[:n], count); talk = w > 10 ** (-42 / 20); level = float(np.sqrt((w[talk] ** 2).mean())) if talk.any() else .1; m = min(n, len(place)); b = read_wav(bed); b[:m] += place[:m] * level; write_wav(bed, b)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clean), "-i", str(bed), "-filter_complex",
        "[0:a]aformat=channel_layouts=stereo[v];[v][1:a]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9,volume=6dB,alimiter=limit=0.84:attack=4:release=60:level=0,aresample=48000[a]",
        "-map", "[a]", "-ac", "2", str(out)], check=True)
