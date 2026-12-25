"""Quality checks measured from the finished file itself (never from declared values)."""
from __future__ import annotations

import json
import re
import subprocess
import wave
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import numpy as np


def _run(*args: str) -> str:
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, timeout=1500).stderr


def analyse(mp4: Path, fps: int = 24) -> dict[str, Any]:
    """Decode everything once: damage, black, frozen picture, silence and loudness."""
    log = _run("-i", str(mp4), "-vf", "scale=480:-2,blackdetect=d=0.5:pix_th=0.06:pic_th=0.985,freezedetect=n=0.0004:d=2.5", "-af", "silencedetect=n=-45dB:d=2.5,ebur128", "-f", "null", "-")
    errs = [x for x in _run("-v", "error", "-i", str(mp4), "-f", "null", "-").splitlines() if x.strip()]
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_streams", "-show_format", "-of", "json", str(mp4)], capture_output=True, text=True).stdout or "{}")
    v = next((s for s in p.get("streams", []) if s["codec_type"] == "video"), {}); a = next((s for s in p.get("streams", []) if s["codec_type"] == "audio"), {}); dur = float(p.get("format", {}).get("duration", 0))
    loud = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    return {"decode_errors": errs[:5], "black": [float(x) for x in re.findall(r"black_duration:([\d.]+)", log)], "freeze": [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", log)],
            "silence": [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", log)], "lufs": float(loud[-1]) if loud else -99.0, "frames": int(v.get("nb_read_packets", 0)), "expected_frames": round(dur * fps), "av_gap": abs(float(v.get("duration", 0)) - float(a.get("duration", 0))) if a else 99.0}


def scene_changes(mp4: Path) -> int:
    """Number of clearly different pictures, from one small sample per second."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "fps=1,scale=32:18,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.uint8).reshape(-1, 576).astype(np.int16); return int((np.abs(np.diff(x, axis=0)).mean(1) > 9).sum()) + 1 if len(x) else 0


def caption_sync(voice_wav: Path, cues: list[dict[str, Any]]) -> tuple[bool, str]:
    """Every caption must sit on real speech, and speech must not run on without a caption."""
    with wave.open(str(voice_wav)) as w: sr = w.getframerate(); x = np.abs(np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32)) / 32768
    hop = sr // 50; e = x[:len(x) // hop * hop].reshape(-1, hop).max(1) > .02; cover = np.zeros(len(e), bool); weak = 0
    for c in cues:
        a, b = int(c["start"] * 50), max(int(c["start"] * 50) + 1, int(c["end"] * 50)); cover[a:b + 12] = True; weak += e[a:b].mean() < .45
    stray = float((e & ~cover).sum() / max(1, e.sum())); return weak == 0 and stray < .02, f"{len(cues)} captions, {weak} without speech, {stray:.1%} of speech uncaptioned"


def _plain(t: str) -> str:
    t = re.sub(r"[\u064b-\u065f\u0670]", "", t).translate(str.maketrans("يىكةۂۓأإآ", "ییکہہےااا")); return re.sub(r"[^\u0600-\u06ff]", "", re.sub(r"[،۔؟!:؛]", "", t))


def narration_clarity(voice_wav: Path, script: str) -> tuple[bool | None, str]:
    """Free speech recognition (Whisper, local) must recognise the narration as the written script."""
    try:
        from faster_whisper import WhisperModel
        audio = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(voice_wav), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
        segs, _ = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8").transcribe(audio, language="ur", beam_size=2, vad_filter=True); heard = " ".join(s.text for s in segs)
    except Exception as exc:
        return None, f"speech recogniser unavailable: {exc!r}"[:240]
    k = SequenceMatcher(None, _plain(script), _plain(heard), autojunk=False).ratio(); return k >= .62, f"{k:.0%} of the script recognised by independent speech recognition"
