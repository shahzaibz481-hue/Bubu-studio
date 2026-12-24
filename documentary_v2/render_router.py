"""Bubu Studio 2.0 — Zero-Budget Free Render Worker Registry."""
from __future__ import annotations

FREE_RENDER_WORKERS = {
    "github_actions_cpu": {"cost": "Free repo quota", "best_for": "2D charts, maps, Edge-TTS, FFmpeg assembly, QC", "limits": "CPU-only, 6h job limit"},
    "sheepit": {"cost": "Free community points", "best_for": "Blender 3D scenes", "limits": "Blender-only, ~2GB cap, no fixed deadline"},
    "colab_free": {"cost": "$0 (no card)", "best_for": "Manual T4 GPU bursts", "limits": "12h max, no guaranteed GPU, no scheduled notebooks"},
}

def route_chapter_worker(chapter_type: str, deadline_urgent: bool = False) -> dict[str, str]:
    if chapter_type in {"3d_scene", "historical_reconstruction", "space_3d"}:
        key = "colab_free" if deadline_urgent else "sheepit"
    else:
        key = "github_actions_cpu"
    return {"worker_id": key, **FREE_RENDER_WORKERS[key]}
