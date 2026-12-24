"""Bubu Studio 2.0 — Automatic Quality Control Gate."""
from __future__ import annotations
import json, subprocess
from pathlib import Path
from typing import Any

TARGET_W, TARGET_H, TARGET_FPS = 1920, 1080, 24.0

def probe_media(mp4_path: Path) -> dict[str, Any]:
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)],
            capture_output=True, text=True, check=False, timeout=20,
        )
        return json.loads(p.stdout) if p.returncode == 0 else {"_error": p.stderr.strip()}
    except Exception as exc:
        return {"_error": str(exc)}

def run_qc_gate(
    mp4_path: Path,
    thumbnail_path: Path | None,
    subtitles: dict[str, Path],
    sources: list[dict[str, str]],
    seo_metadata: dict[str, Any],
    native_resolution: str,
    output_resolution: str = "1920x1080",
) -> dict[str, Any]:
    checks = []
    checks.append({"name": "mp4_exists", "passed": mp4_path.exists() and mp4_path.stat().st_size > 1024})
    probe = probe_media(mp4_path) if mp4_path.exists() else {"_error": "missing"}
    if "_error" not in probe:
        streams = probe.get("streams", [])
        vs = next((s for s in streams if s.get("codec_type") == "video"), None)
        aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if vs:
            w, h = int(vs.get("width", 0)), int(vs.get("height", 0))
            n, d = (vs.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
            fps = float(n) / (float(d) or 1.0)
            checks.append({"name": "resolution_1080p", "passed": w == TARGET_W and h == TARGET_H})
            checks.append({"name": "fps_24", "passed": abs(fps - TARGET_FPS) <= 0.5})
        checks.append({"name": "audio_stream", "passed": aus is not None})
    else:
        checks.append({"name": "media_probe", "passed": False})
    checks.append({"name": "thumbnail", "passed": bool(thumbnail_path and thumbnail_path.exists())})
    for k in ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt"):
        p = subtitles.get(k)
        checks.append({"name": f"sub_{k}", "passed": bool(p and p.exists() and p.stat().st_size > 0)})
    checks.append({"name": "sources", "passed": len([s for s in sources if s.get("url", "").startswith(("http://", "https://"))]) >= 2})
    checks.append({"name": "seo", "passed": bool(seo_metadata.get("youtube", {}).get("title"))})
    return {
        "qc_passed": all(c["passed"] for c in checks),
        "native_resolution": native_resolution,
        "output_resolution": output_resolution,
        "is_upscaled": native_resolution != output_resolution,
        "checks": checks,
    }
