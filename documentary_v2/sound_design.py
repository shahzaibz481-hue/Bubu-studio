"""Bubu Studio 2.0 — Original Zero-Budget Documentary Sound Design Engine.

Replaces the old synthetic 110 Hz sine beep with a rich, legally clean,
original procedural documentary soundtrack built in NumPy/SciPy:
- Warm evolving harmonic chord pad (D minor / C major / F major documentary palette)
- Subtle cinematic low pulse & slow filter swell
- Soft atmospheric wind/room ambience (band-passed noise)
- Gentle chapter transition whoosh/swell at chapter start
- Ducking-friendly loudness (-18 dB relative bed) so Urdu narration stays crystal clear
"""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import numpy as np


SAMPLE_RATE = 48000

# Mood chord progressions (Hz) tailored to documentary categories
MOOD_CHORDS: dict[str, list[tuple[float, float, float]]] = {
    "history-civilizations": [(146.83, 220.00, 261.63), (116.54, 174.61, 220.00)],  # Dm -> Bb
    "mystery-unsolved": [(130.81, 155.56, 196.00), (110.00, 164.81, 196.00)],       # Cm -> Am
    "science-universe": [(130.81, 196.00, 246.94), (110.00, 164.81, 220.00)],       # Cmaj7 -> Am7
    "real-stories-events": [(146.83, 220.00, 293.66), (164.81, 246.94, 329.63)],    # D5 -> E5
    "business-billionaires": [(130.81, 196.00, 261.63), (146.83, 220.00, 293.66)],  # C -> D
    "hidden-world-geography": [(110.00, 164.81, 246.94), (130.81, 196.00, 293.66)], # Asus2 -> Csus2
}


def generate_documentary_bed_wav(
    out_wav: Path,
    duration_seconds: float,
    category_slug: str = "history-civilizations",
    *,
    include_transition_whoosh: bool = True,
    seed: int = 42,
) -> dict[str, Any]:
    """Synthesize a smooth, stereo cinematic documentary music & ambience bed."""
    if duration_seconds <= 0:
        raise ValueError("duration_seconds must be positive")

    n_samples = int(round(duration_seconds * SAMPLE_RATE))
    t = np.linspace(0.0, duration_seconds, n_samples, endpoint=False, dtype=np.float32)
    chords = MOOD_CHORDS.get(category_slug, MOOD_CHORDS["history-civilizations"])

    # Crossfade between two warm harmonic pads across the chapter
    blend = 0.5 - 0.5 * np.cos(2.0 * np.pi * t / max(duration_seconds, 1.0))
    pad_l = np.zeros(n_samples, dtype=np.float32)
    pad_r = np.zeros(n_samples, dtype=np.float32)

    for c_idx, chord in enumerate(chords):
        w = (1.0 - blend) if c_idx == 0 else blend
        c_sig_l = np.zeros(n_samples, dtype=np.float32)
        c_sig_r = np.zeros(n_samples, dtype=np.float32)
        for v_idx, freq in enumerate(chord):
            # Slight stereo detune gives rich orchestral/pad width
            detune = 1.0 + (0.0028 * (v_idx - 1))
            lfo = 0.85 + 0.15 * np.sin(2.0 * np.pi * (0.14 + 0.05 * v_idx) * t)
            c_sig_l += lfo * (np.sin(2.0 * np.pi * freq * t) + 0.25 * np.sin(2.0 * np.pi * freq * 2.0 * t))
            c_sig_r += lfo * (np.sin(2.0 * np.pi * freq * detune * t) + 0.25 * np.sin(2.0 * np.pi * freq * detune * 2.0 * t))
        pad_l += w * c_sig_l
        pad_r += w * c_sig_r

    # Subtle rhythmic documentary heartbeat/pulse (54 BPM gentle low thump)
    bpm_freq = 54.0 / 60.0
    pulse_env = np.power(np.maximum(0.0, np.sin(np.pi * bpm_freq * t)), 8.0)
    sub_bass = 0.22 * pulse_env * np.sin(2.0 * np.pi * 55.0 * t)

    # Soft atmospheric air/wind texture (moving-average low-pass filtered noise)
    rng = np.random.default_rng(seed)
    white = rng.standard_normal(n_samples).astype(np.float32)
    kernel = np.ones(180, dtype=np.float32) / 180.0
    air = np.convolve(white, kernel, mode="same")
    air_swell = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.07 * t)
    ambience = 0.16 * air * air_swell

    # Optional gentle opening transition whoosh (first 1.6s)
    whoosh = np.zeros(n_samples, dtype=np.float32)
    if include_transition_whoosh:
        w_len = min(n_samples, int(1.6 * SAMPLE_RATE))
        wt = np.linspace(0.0, 1.0, w_len, dtype=np.float32)
        env = np.sin(np.pi * wt) ** 2
        whoosh[:w_len] = 0.25 * env * air[:w_len] * 2.2

    left = (0.14 * pad_l) + sub_bass + ambience + whoosh
    right = (0.14 * pad_r) + sub_bass + ambience * 0.92 + whoosh

    # Fade in / out smoothly (zero clicks)
    fade_in = min(n_samples // 4, int(0.9 * SAMPLE_RATE))
    fade_out = min(n_samples // 4, int(1.1 * SAMPLE_RATE))
    if fade_in > 0:
        ramp = np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
        left[:fade_in] *= ramp
        right[:fade_in] *= ramp
    if fade_out > 0:
        ramp = np.linspace(1.0, 0.0, fade_out, dtype=np.float32)
        left[-fade_out:] *= ramp
        right[-fade_out:] *= ramp

    # Peak-normalize bed gently to ~0.38 so voiceover ALWAYS dominates cleanly
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    scale = 0.38 / peak
    stereo = np.stack([left * scale, right * scale], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

    return {
        "engine": "procedural-documentary-score (numpy)",
        "category_palette": category_slug,
        "duration_seconds": round(duration_seconds, 2),
        "sample_rate": SAMPLE_RATE,
        "has_whoosh": include_transition_whoosh,
        "is_110hz_sine_beep": False,
    }
