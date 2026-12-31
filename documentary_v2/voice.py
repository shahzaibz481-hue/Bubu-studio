"""Free Urdu narration, one audio file per sentence, with real word timings.

Primary: Microsoft Edge's free neural voice (edge-tts, no key). Fallback: Piper `ur_PK-fasih`,
an open-source voice that runs locally. If both fail the production stops; there is no silent video.
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
import time
import urllib.request
import wave
from pathlib import Path
from typing import Any

from documentary_v2 import spoken
from documentary_v2.pronounce import for_voice

# Measured on 100 real lines (27 Dec 2026): a phoneme recogniser wrote down what each free voice said. Reading Devanagari, Brian came
# closest to the right sounds (.83, Madhur .83, Asad from Urdu script .80), without English r, t or vowels.
NARRATORS = {"brian": ("en-US-BrianMultilingualNeural", -2, -8), "asad": ("ur-PK-AsadNeural", -9, -6)}      # name, pace and pitch of a storyteller; the owner chooses by ear, "narrator" in data/doc_v2/new_look.json


def narrator() -> tuple[str, int, int]:
    p = Path("data/doc_v2/new_look.json"); return NARRATORS.get(json.loads(p.read_text(encoding="utf-8")).get("narrator", "") if p.exists() else "", NARRATORS["brian"])


VOICE, PACE, PITCH = narrator()
SPARE = {"ur-PK-AsadNeural": "ur-IN-SalmanNeural", "en-US-BrianMultilingualNeural": "hi-IN-MadhurNeural", "hi-IN-SwaraNeural": "ur-PK-UzmaNeural"}      # when a voice does not answer
READS_URDU = re.compile(r"^ur-")      # every other voice is given the same words in Devanagari, where no vowel is missing
PIPER = "https://huggingface.co/rhasspy/piper-voices/resolve/main/ur/ur_PK/fasih/medium/ur_PK-fasih-medium.onnx"


async def _edge(text: str, out: Path, voice: str, rate: int, pitch: int = 0, words: list[str] | None = None) -> list[tuple[float, float]]:
    import edge_tts
    marks: list[tuple[float, float]] = []
    with out.open("wb") as fh:
        async for c in edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz", boundary="WordBoundary").stream():
            if c["type"] == "audio": fh.write(c["data"])
            elif c["type"] == "WordBoundary": marks.append((c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7)); words is None or words.append(c.get("text", ""))
    return marks


def _piper(text: str, out: Path, rate: int) -> list:
    model = Path.home() / ".cache" / "piper" / "ur.onnx"
    if not model.exists():
        model.parent.mkdir(parents=True, exist_ok=True)
        for suffix in (".json", ""): urllib.request.urlretrieve(PIPER + suffix, str(model) + suffix)
    subprocess.run([sys.executable, "-m", "piper", "-m", str(model), "--length-scale", f"{1.12 / (1 + rate / 100):.3f}", "-f", str(out)], input=text.encode(), check=True, capture_output=True)
    return []


def say(text: str, wav: Path, *, rate: int = 0, pitch: int = 0, voice: str = "", hi: str = "") -> dict[str, Any]:
    """Speak one sentence to a trimmed 48 kHz mono WAV and return its duration, engine and word marks."""
    raw, engine, marks, errors = wav.with_suffix(".src"), "", [], []; urdu = for_voice(text); voice = voice or VOICE; written = lambda v: urdu if READS_URDU.match(v) or not hi else spoken.real_z(spoken.words(hi)) if v.startswith("en-") else spoken.words(hi); text = written(voice)
    if text != urdu and spoken.same_words(urdu, hi) < .6: print(f"[voice] Hindi and Urdu differ: {urdu} | {hi}")
    for attempt in range(5):
        if attempt == 3 and voice in SPARE: voice = SPARE[voice]; text = written(voice)
        try:
            marks = asyncio.run(_edge(text, raw, voice, rate, pitch)); engine = f"edge-tts {voice}"
            if raw.stat().st_size > 800: break
            engine = ""
        except Exception as exc:
            errors.append(repr(exc)); time.sleep(2 * 2 ** attempt)
    if not engine:
        try:
            _piper(urdu, raw, rate); engine = "piper ur_PK-fasih"
        except Exception as exc:
            raise RuntimeError(f"Urdu narration failed on every free voice: {errors[-1:]} / {exc!r}") from exc
    trim = "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.03"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"areverse,{trim},areverse", "-ar", "48000", "-ac", "1", str(wav)], check=True)
    raw.unlink(missing_ok=True)
    return {"duration": wav_seconds(wav), "engine": engine, "marks": marks, "said": text}


def shares(lines: list[str], heard: list[str]) -> list[int]:
    """The first word mark of every line, found by the letters themselves: the voice counts some words twice. Empty when the letters do not add up."""
    letters = lambda s: len(re.findall(r"\w", s)); ends, n = [0], 0; full = [letters(x) for x in lines]; k = 0; out = [0]
    for goal in full[:-1]:
        n += goal
        while k < len(heard) and ends[-1] < n: ends.append(ends[-1] + letters(heard[k])); k += 1
        if abs(ends[-1] - n) > 1 or k >= len(heard): return []
        out.append(k)
    return out if out == sorted(set(out)) else []


def together(lines: list[dict[str, str]], wavs: list[Path], *, rate: int = 0, pitch: int = 0) -> list[dict[str, Any]]:
    """Speak neighbouring lines in one breath, the way a storyteller does, and cut them apart in the pauses. Said one by one, every line starts and falls like the last line of a story.
    Empty when that is not possible; the caller then says the lines one by one."""
    import numpy as np
    text = [for_voice(x["ur"]) if READS_URDU.match(VOICE) else (spoken.real_z if VOICE.startswith("en-") else str)(spoken.words(x["hi"])) if x.get("hi") else "" for x in lines]
    if len(lines) < 2 or not all(text): return []
    raw = wavs[0].with_suffix(".all"); heard: list[str] = []; marks: list[tuple[float, float]] = []
    for attempt in range(3):
        heard.clear()
        try: marks = asyncio.run(_edge(" ".join(text), raw, VOICE, rate, pitch, heard)); break
        except Exception: time.sleep(2 * 2 ** attempt)
    at = shares(text, heard) if marks else []
    if not at: raw.unlink(missing_ok=True); print("[voice] these lines are said one by one:", lines[0]["ur"][:60]); return []
    pcm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(raw), "-ar", "48000", "-ac", "1", "-f", "s16le", "-"], check=True, capture_output=True).stdout, np.int16); raw.unlink(missing_ok=True)
    step = 480; loud = np.array([np.abs(pcm[i:i + step].astype(float)).mean() for i in range(0, len(pcm), step)]); quiet = max(40.0, loud.max() * .012); cuts = [0]
    for k in at[1:]:      # the middle of the longest quiet stretch around the end of the line
        a, b = int((marks[k - 1][1] - .25) * 100), int((marks[k][0] + .3) * 100); best, run = (0, 0), 0
        for i in range(max(a, cuts[-1] // step), min(b, len(loud))): run = run + 1 if loud[i] < quiet else 0; best = max(best, (run, i))
        if best[0] < 8: return []
        cuts.append(int((best[1] - best[0] / 2) * step))
    out = []
    for j, (a, b) in enumerate(zip(cuts, [*cuts[1:], len(pcm)])):
        on = [i for i in range(a // step, min(b // step, len(loud))) if loud[i] >= quiet]
        if not on: return []
        a, b = max(a, on[0] * step - 2880), min(b, (on[-1] + 1) * step + 2880); part = pcm[a:b].astype(float); part[:480] *= np.linspace(0, 1, 480); part[-960:] *= np.linspace(1, 0, 960)
        with wave.open(str(wavs[j]), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(part.astype(np.int16).tobytes())
        out.append({"duration": (b - a) / 48000, "engine": f"edge-tts {VOICE}", "marks": marks[at[j]:at[j + 1] if j + 1 < len(at) else None], "said": text[j]})
    return out


say.together = together      # the storyboard asks the voice it is given whether it can do this


def wav_seconds(path: Path) -> float:
    with wave.open(str(path)) as w: return w.getnframes() / w.getframerate()
