#!/usr/bin/env python3
"""Create documentary Urdu/Hindi narration and timed subtitles using free Edge neural TTS.

Quality-gate compile target: Python 3.11.

Input JSON:
{"language":"ur","voice":"ur-PK-AsadNeural","rate":"+4%","lines":[{"text":"...","pause_after":0.45}]}

No paid API key is used. If Edge TTS is unavailable, bot.narrate.Voice falls back
to eSpeak and the output summary explicitly reports that fallback.
"""
from __future__ import annotations

import argparse
import json
import os
import wave
from pathlib import Path

from .narrate import Voice

VOICES = {
    "ur": "ur-PK-AsadNeural",
    "hi": "hi-IN-MadhurNeural",
}


def srt_time(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


def render(script_path: Path, output: Path, cache_dir: Path) -> dict:
    data = json.loads(script_path.read_text(encoding="utf-8"))
    language = data.get("language", "ur").lower()
    if language not in VOICES:
        raise ValueError("language must be 'ur' or 'hi'")
    lines = data.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ValueError("script must contain a non-empty lines array")

    voice_name = data.get("voice", VOICES[language])
    rate = data.get("rate", "+4%")
    pitch = data.get("pitch", "+0Hz")
    narrator = Voice(
        {"voice": voice_name, "script": language, "rate": rate,
         "pitch": pitch, "kid_shift": 1.0},
        str(cache_dir),
    )

    rendered = []
    for index, item in enumerate(lines, 1):
        text = str(item.get("text", "")).strip()
        if not text:
            raise ValueError(f"line {index} is empty")
        wav_path, duration = narrator.make({"hi": text, "ur": text})
        rendered.append((Path(wav_path), text, duration, max(0.0, float(item.get("pause_after", 0.35)))))

    output.parent.mkdir(parents=True, exist_ok=True)
    subtitle_rows = []
    cursor = 0.0
    params = None
    with wave.open(str(output), "wb") as out:
        for wav_path, text, duration, pause in rendered:
            with wave.open(str(wav_path), "rb") as src:
                current = src.getparams()
                if params is None:
                    params = current
                    out.setparams(wave._wave_params(
                        current.nchannels, current.sampwidth, current.framerate,
                        0, current.comptype, current.compname
                    ))
                elif (current.nchannels, current.sampwidth, current.framerate) != (params.nchannels, params.sampwidth, params.framerate):
                    raise ValueError("Narration lines have incompatible audio formats")
                frames = src.readframes(src.getnframes())
                out.writeframes(frames)
            start, end = cursor, cursor + duration
            subtitle_rows.append((start, end, text))
            silence_frames = int(params.framerate * pause)
            out.writeframes(b"\x00" * silence_frames * params.nchannels * params.sampwidth)
            cursor = end + pause

    srt_path = output.with_suffix(".srt")
    blocks = []
    for number, (start, end, text) in enumerate(subtitle_rows, 1):
        blocks.append(f"{number}\n{srt_time(start)} --> {srt_time(end)}\n{text}")
    srt_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return {
        "audio": str(output),
        "subtitles": str(srt_path),
        "voice": voice_name,
        "language": language,
        "lines": len(rendered),
        "duration_seconds": round(cursor, 2),
        "fallback_lines": narrator.fallbacks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--output", type=Path, default=Path("documentary-voice.wav"))
    parser.add_argument("--cache", type=Path, default=Path(".cache/documentary-voice"))
    args = parser.parse_args()
    result = render(args.script, args.output, args.cache)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
