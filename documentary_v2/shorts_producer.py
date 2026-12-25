"""Create review-only vertical Shorts from fully QC-passed Blender documentary chapters."""
from __future__ import annotations
import math
import subprocess
from pathlib import Path
from typing import Any

from documentary_v2.facebook_qc import validate_facebook_mp4
from documentary_v2.qc_gate import run_qc_gate
from documentary_v2.seo_scheduler import build_platform_seo


def _stamp(seconds: float, comma: bool = True) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    sec, milli = divmod(rem, 1000)
    sep = "," if comma else "."
    return f"{h:02d}:{m:02d}:{sec:02d}{sep}{milli:03d}"


def _subtitle_files(text: str, duration: float, output_dir: Path, stem: str) -> tuple[Path, Path]:
    words = (text or "").split()
    if not words:
        raise ValueError("Urdu subtitle text is empty.")
    chunks = [" ".join(words[i:i + 12]) for i in range(0, len(words), 12)]
    total = max(1, len(chunks))
    srt_lines, vtt_lines = [], ["WEBVTT", ""]
    for idx, chunk in enumerate(chunks, 1):
        start = duration * (idx - 1) / total
        end = duration * idx / total
        srt_lines.extend([str(idx), f"{_stamp(start)} --> {_stamp(end)}", chunk, ""])
        vtt_lines.extend([f"{_stamp(start, False)} --> {_stamp(end, False)}", chunk, ""])
    srt = output_dir / f"{stem}_ur.srt"
    vtt = output_dir / f"{stem}_ur.vtt"
    srt.write_text("\n".join(srt_lines), encoding="utf-8")
    vtt.write_text("\n".join(vtt_lines), encoding="utf-8")
    return srt, vtt


def _concat_inputs(inputs: list[Path], output: Path) -> Path:
    if len(inputs) == 1:
        return inputs[0]
    output.parent.mkdir(parents=True, exist_ok=True)
    listing = output.with_suffix(".txt")
    listing.write_text("\n".join(f"file '{p.resolve()}'" for p in inputs), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(output)], check=True, capture_output=True)
    return output


def _vertical_render(source: Path, target: Path, srt: Path, duration: float) -> None:
    style = "FontName=Noto Naskh Arabic,FontSize=48,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=1,Alignment=2,MarginV=150"
    vf = ("[0:v]split=2[bg][fg];"
          "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=22:10[bg];"
          "[fg]scale=1080:608:force_original_aspect_ratio=decrease[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2,subtitles='{srt.as_posix()}':force_style='{style}',setsar=1[v]")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(source), "-filter_complex", vf, "-map", "[v]", "-map", "0:a?",
        "-t", f"{duration:.2f}", "-r", "24", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart",
        str(target),
    ], check=True, capture_output=True)


def generate_review_shorts(
    *, main_production_id: str, main_title: str, category_title: str,
    chapters: list[dict[str, Any]], segment_paths: list[Path], output_dir: Path,
    keywords: list[str], sources: list[dict[str, str]],
) -> list[dict[str, Any]]:
    """Create 18 chapter shorts plus two 60-second highlight combinations (20 total)."""
    if len(chapters) != len(segment_paths) or len(chapters) < 16:
        raise ValueError("Shorts require the complete long-form chapter and segment set.")
    output_dir.mkdir(parents=True, exist_ok=True)
    combos = [(0, 1), (len(chapters) - 2, len(chapters) - 1)]
    plans: list[tuple[list[int], str]] = [([i], (chapters[i].get("en", "").split(".")[0][:58].strip() or chapters[i]["key"].replace("_", " ").title())) for i in range(len(chapters))]
    plans.extend([(list(pair), "Opening Highlights" if pair[0] == 0 else "Final Insights") for pair in combos])
    records: list[dict[str, Any]] = []
    for index, (chapter_indices, label) in enumerate(plans, 1):
        stem = f"short-{index:02d}"
        chosen = [chapters[i] for i in chapter_indices]
        source_list = [Path(segment_paths[i]) for i in chapter_indices]
        source = _concat_inputs(source_list, output_dir / "_source" / f"{stem}_source.mp4")
        duration = min(60.0, sum(float(ch.get("actual_duration", 30.0)) for ch in chosen))
        duration = max(30.0, duration)
        ur_text = " ".join(ch.get("ur", "") for ch in chosen).strip()
        en_text = " ".join(ch.get("en", "") for ch in chosen).strip()
        if not ur_text or not en_text:
            raise ValueError(f"Short {stem} has missing narration text.")
        srt, vtt = _subtitle_files(ur_text, duration, output_dir, stem)
        mp4 = output_dir / f"{stem}.mp4"
        _vertical_render(source, mp4, srt, duration)
        thumb = output_dir / f"{stem}_thumbnail.jpg"
        subprocess.run(["ffmpeg", "-y", "-ss", "1", "-i", str(mp4), "-frames:v", "1",
                        "-vf", "scale=540:960", str(thumb)], check=True, capture_output=True)
        short_title = f"{main_title}: {label}"
        seo = build_platform_seo(short_title, category_title, ur_text[:500], en_text[:1200],
                                 keywords, sources)
        report = run_qc_gate(
            mp4, thumb, {"ur_vtt": vtt}, sources, seo, "1920x1080", "1080x1920",
            is_main_production=False, voice_narrated=True, music_present=True,
            category_title=category_title, production_id=f"{main_production_id}-{stem}",
            render_engine="blender_3d",
        )
        platform_qc = validate_facebook_mp4(mp4, content_type="short", min_duration_sec=30,
                                             max_duration_sec=60, max_size_mb=100)
        if not report["qc_passed"] or not platform_qc["valid"]:
            failed = [x["name"] for x in report["checks"] if not x["passed"]]
            raise RuntimeError(f"Short {stem} failed QC: {failed}; platform={platform_qc.get('checks')}")
        records.append({
            "production_id": f"{main_production_id}-{stem}", "main_production_id": main_production_id,
            "mode": "short", "title": short_title, "category": category_title,
            "duration_seconds": report["duration_seconds"], "size_mb": platform_qc["size_mb"],
            "video_path": str(mp4), "thumbnail_path": str(thumb),
            "subtitles": {"ur_srt": str(srt), "ur_vtt": str(vtt)},
            "sources": sources, "seo": seo, "qc_passed": True, "qc": report,
            "facebook_qc": platform_qc, "native_resolution": "1920x1080",
            "output_resolution": "1080x1920", "fps": 24, "render_engine": "blender_3d",
            "is_test_only": False, "publishing_enabled": False, "publishing_triggered": False,
            "platform_targets": ["youtube_shorts", "tiktok", "instagram", "facebook"],
            "short_sequence": index, "shorts_dir": str(output_dir),
        })
    if len(records) != 20:
        raise RuntimeError(f"Expected 20 short-form review records, generated {len(records)}.")
    return records
