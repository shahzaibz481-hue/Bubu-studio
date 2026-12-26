#!/usr/bin/env python3
# Pipeline verification trigger: includes fixes 9db9c30, babf6a7, 435dc4c
"""Translate the existing, narration-timed Urdu SRT into English and Hindi WebVTT.

The Urdu SRT is created by build_documentary.py from measured TTS paragraph
durations. This script never invents cue timing or silently labels Urdu fallback
text as a successful translation.
"""
import json
import re
import subprocess
import time
from pathlib import Path

from deep_translator import GoogleTranslator

ROOT = Path("docs/rendered")
VIDEO = ROOT / "great-pyramid-new-documentary.mp4"
UR_SRT = ROOT / "great-pyramid-new-ur.srt"
UR_VTT = ROOT / "great-pyramid-new-ur.vtt"
EN_VTT = ROOT / "great-pyramid-new-en.vtt"
HI_VTT = ROOT / "great-pyramid-new-hi.vtt"
CHECK_JSON = ROOT / "new-documentary-technical-check.json"

TIME_RE = re.compile(
    r"^(\d{2}:\d{2}:\d{2}[,.]\d{3})\s+-->\s+"
    r"(\d{2}:\d{2}:\d{2}[,.]\d{3})$"
)


def probe_duration(path: Path) -> float:
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"Required video is missing or empty: {path}")
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    duration = float(raw)
    if duration <= 0:
        raise RuntimeError("Final video duration is invalid")
    return duration


def to_seconds(value: str) -> float:
    h, m, tail = value.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(tail)


def parse_srt(path: Path):
    if not path.is_file():
        raise RuntimeError(f"Urdu subtitle source missing: {path}")
    raw = path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        raise RuntimeError("Urdu SRT is empty")
    cues = []
    for block in re.split(r"\n\s*\n", raw):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        time_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if time_index is None or time_index + 1 >= len(lines):
            continue
        match = TIME_RE.match(lines[time_index])
        if not match:
            raise RuntimeError(f"Invalid SRT timing line: {lines[time_index]}")
        start, end = match.groups()
        text = " ".join(lines[time_index + 1:]).strip()
        if not text:
            raise RuntimeError("Urdu SRT contains an empty subtitle cue")
        start_s, end_s = to_seconds(start), to_seconds(end)
        if start_s < 0 or end_s <= start_s:
            raise RuntimeError(f"Invalid subtitle interval: {start} --> {end}")
        cues.append((start.replace(",", "."), end.replace(",", "."), start_s, end_s, text))
    if not cues:
        raise RuntimeError("No valid Urdu subtitle cues were found")
    return cues


def translate_cue(translator, text: str, language: str) -> str:
    last_error = None
    for attempt in range(1, 6):
        try:
            result = translator.translate(text)
            if result and result.strip() and result.strip() != text.strip():
                return result.strip()
            last_error = "Translation endpoint returned empty or unchanged text"
        except Exception as exc:
            last_error = str(exc)
        if attempt < 5:
            # Google Translate unofficial endpoint throttles aggregate requests across languages.
            wait = min(90, 15 * (2 ** (attempt - 1)))
            print(f"{language} translation retry {attempt}/5; waiting {wait}s: {last_error}", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"{language} translation failed after 5 attempts: {last_error}")


def write_urdu_vtt(path: Path, cues) -> int:
    lines = ["WEBVTT", ""]
    for start, end, _, _, ur_text in cues:
        lines.extend([f"{start} --> {end}", ur_text, ""])
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    written = path.read_text(encoding="utf-8")
    count = len(re.findall(r"^\d{2}:\d{2}:\d{2}\.\d{3} --> ", written, re.M))
    if not written.startswith("WEBVTT\n") or count != len(cues):
        raise RuntimeError("Generated Urdu WebVTT failed validation")
    return count


def write_vtt(path: Path, cues, translator, language: str) -> int:
    # Persist each completed cue so a later rerun can reuse verified translations.
    lines = ["WEBVTT", ""]
    if path.is_file():
        existing = path.read_text(encoding="utf-8").splitlines()
        if existing and existing[0] == "WEBVTT":
            lines = existing
    completed = len(re.findall(r"^\\d{2}:\\d{2}:\\d{2}\\.\\d{3} --> ", "\\n".join(lines), re.M))
    for index, (start, end, _, _, ur_text) in enumerate(cues):
        if index < completed:
            continue
        translated = translate_cue(translator, ur_text, language)
        lines.extend([f"{start} --> {end}", translated, ""])
        path.write_text("\\n".join(lines).rstrip() + "\\n", encoding="utf-8")
        # Stay comfortably below the public endpoint request ceiling.
        time.sleep(1.25)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    # Re-open and verify a complete WebVTT header and one cue per source cue.
    written = path.read_text(encoding="utf-8")
    count = len(re.findall(r"^\d{2}:\d{2}:\d{2}\.\d{3} --> ", written, re.M))
    if not written.startswith("WEBVTT\n") or count != len(cues):
        raise RuntimeError(f"Generated {language} WebVTT failed validation")
    return count


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    duration = probe_duration(VIDEO)
    cues = parse_srt(UR_SRT)
    latest_end = max(cue[3] for cue in cues)
    if latest_end > duration + 0.75:
        raise RuntimeError(
            f"Subtitle timing exceeds final video duration: {latest_end:.3f}s > {duration:.3f}s"
        )

    ur_count = write_urdu_vtt(UR_VTT, cues)
    en_count = write_vtt(
        EN_VTT, cues, GoogleTranslator(source="ur", target="en"), "English"
    )
    hi_count = write_vtt(
        HI_VTT, cues, GoogleTranslator(source="ur", target="hi"), "Hindi"
    )

    # Backward-compatible filenames used by the currently published dashboard page.
    (ROOT / "great-pyramid-ur.vtt").write_text(UR_VTT.read_text(encoding="utf-8"), encoding="utf-8")
    (ROOT / "great-pyramid-en.vtt").write_text(EN_VTT.read_text(encoding="utf-8"), encoding="utf-8")
    (ROOT / "great-pyramid-hi.vtt").write_text(HI_VTT.read_text(encoding="utf-8"), encoding="utf-8")

    check = {}
    if CHECK_JSON.is_file():
        try:
            check = json.loads(CHECK_JSON.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            check = {}
    check.update({
        "duration_seconds": round(duration, 3),
        "subtitle_cue_count": len(cues),
        "subtitle_translation": "complete",
        "subtitle_tracks": {
            "ur": str(UR_VTT),
            "en": str(EN_VTT),
            "hi": str(HI_VTT),
        },
        "subtitle_timing_source": "measured Urdu narration paragraph timings",
    })
    CHECK_JSON.write_text(
        json.dumps(check, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        "SUBTITLE_TRACKS_READY",
        f"ur={ur_count} en={en_count} hi={hi_count}",
        f"video_duration={duration:.3f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
