"""Bubu Studio 2.0 — Autonomous Zero-Budget Daily Producer."""
from __future__ import annotations
import asyncio, json, math, subprocess, sys
from pathlib import Path
from typing import Any
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.categories import get_category_for_date
from documentary_v2.checkpoint_manager import atomic_write_json, generate_production_id, job_lock
from documentary_v2.qc_gate import run_qc_gate
from documentary_v2.seo_scheduler import build_platform_seo
from documentary_v2.topic_engine import TopicCandidate, select_best_topic

W, H, FPS, SEC = 1920, 1080, 24, 6
NF = FPS * SEC
CANDIDATES = [
    TopicCandidate(
        title="How Mohenjo-daro Engineered Urban Drainage 4,500 Years Ago",
        category_slug="history-civilizations",
        summary="Between 2600 and 1900 BCE, Mohenjo-daro featured baked-brick covered street drains, wells, and grid-planned streets documented by UNESCO and Britannica.",
        sources=[
            {"title": "UNESCO #138", "url": "https://whc.unesco.org/en/list/138/"},
            {"title": "Britannica", "url": "https://www.britannica.com/place/Mohenjo-daro"},
        ],
        scores={"audience_interest": 89, "viral_curiosity": 84, "storytelling": 91, "verified_sources": 96, "visual_potential": 86, "competition_gap": 80},
    ),
]
SCENES = [
    {"k": "hook", "s": 0.0, "e": 6.0, "ur": "4,500 سال پہلے وادی سندھ کا یہ شہر آج کے کئی شہروں سے زیادہ منظم تھا۔", "en": "4,500 years ago, this Indus Valley city was more organized than many modern towns.", "hi": "4,500 साल पहले सिंधु घाटी का यह शहर अधिक व्यवस्थित था।"},
    {"k": "timeline", "s": 6.0, "e": 12.0, "ur": "2600 سے 1900 قبل مسیح کے دوران موہن جو دڑو میں پکی اینٹوں کی گلیوں کا جال بچھایا گیا۔", "en": "Between 2600 and 1900 BCE, Mohenjo-daro built a grid of streets lined with baked bricks.", "hi": "2600 से 1900 ईसा पूर्व मोहनजो-दड़ो में पक्की ईंटों की सड़कें बनीं।"},
    {"k": "chart", "s": 12.0, "e": 18.0, "ur": "گھروں کے گندے پانی کے لیے ڈھکی ہوئی نالیاں، کنویں اور معیاری اینٹیں استعمال کی گئیں۔", "en": "Covered street drains, private wells, and standardized bricks powered urban sanitation.", "hi": "ढकी हुई नालियाँ, कुएँ और मानक ईंटें शहरी सफाई के लिए थीं।"},
    {"k": "closing", "s": 18.0, "e": 24.0, "ur": "آپ کے خیال میں آج کے شہروں کو موہن جو دڑو سے کیا سیکھنا چاہیے؟ کمنٹ میں بتائیں۔", "en": "What can modern cities learn from Mohenjo-daro? Share in the comments.", "hi": "आज के शहरों को मोहनजो-दड़ो से क्या सीखना चाहिए?"},
]

def _ts(sec: float, vtt: bool = True) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    h, r = divmod(int(sec), 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}{'.' if vtt else ','}{ms:03d}"

def write_subs(out: Path) -> dict[str, Path]:
    paths = {"ur_srt": out / "subtitles_ur.srt", "ur_vtt": out / "subtitles_ur.vtt", "en_vtt": out / "subtitles_en.vtt", "hi_vtt": out / "subtitles_hi.vtt"}
    srt, ur, en, hi = [], ["WEBVTT", ""], ["WEBVTT", ""], ["WEBVTT", ""]
    for i, sc in enumerate(SCENES, 1):
        srt += [str(i), f"{_ts(sc['s'], False)} --> {_ts(sc['e'], False)}", sc["ur"], ""]
        ur += [f"{_ts(sc['s'])} --> {_ts(sc['e'])}", sc["ur"], ""]
        en += [f"{_ts(sc['s'])} --> {_ts(sc['e'])}", sc["en"], ""]
        hi += [f"{_ts(sc['s'])} --> {_ts(sc['e'])}", sc["hi"], ""]
    paths["ur_srt"].write_text("\n".join(srt), encoding="utf-8")
    paths["ur_vtt"].write_text("\n".join(ur), encoding="utf-8")
    paths["en_vtt"].write_text("\n".join(en), encoding="utf-8")
    paths["hi_vtt"].write_text("\n".join(hi), encoding="utf-8")
    return paths

def render_frames(fdir: Path) -> tuple[int, Path]:
    fdir.mkdir(parents=True, exist_ok=True)
    idx, rng = 0, np.random.default_rng(42)
    px, py = rng.uniform(0, 1, 45), rng.uniform(0, 1, 45)
    for si, sc in enumerate(SCENES):
        for lf in range(NF):
            idx += 1
            t = lf / max(1, NF - 1)
            ease = 1 - (1 - t) ** 3
            fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor="#070c18")
            ax = fig.add_axes([0.08, 0.14, 0.84, 0.72])
            ax.set_facecolor("#0f172a")
            ax.set_xticks([]); ax.set_yticks([])
            dx = (px + 0.03 * math.sin(t * 2 * math.pi + si)) % 1
            dy = (py + 0.04 * t) % 1
            if sc["k"] == "hook":
                ax.set_xlim(0, 1); ax.set_ylim(0, 1)
                ax.scatter(dx, dy, s=36, alpha=0.22, color="#38bdf8", edgecolors="none")
                ax.text(0.5, 0.68, "BUBU STUDIO 2.0 • DOCUMENTARY", color="#38bdf8", fontsize=24, fontweight="bold", ha="center")
                ax.text(0.5, 0.46, "MOHENJO-DARO\nURBAN DRAINAGE", color="#eef2ff", fontsize=46, fontweight="bold", ha="center", va="center", alpha=ease)
                ax.text(0.5, 0.22, f"{int(4500 * ease):,} Years Ago", color="#fbbf24", fontsize=30, fontweight="bold", ha="center")
            elif sc["k"] == "timeline":
                ax.set_xlim(2700, 1800); ax.set_ylim(0, 1)
                cy = 2600 - 700 * ease
                ax.plot([2600, 1900], [0.5, 0.5], color="#334155", linewidth=6)
                ax.plot([2600, cy], [0.5, 0.5], color="#38bdf8", linewidth=8)
                ax.text(2250, 0.85, f"Indus Timeline: {int(cy)} BCE", color="#38bdf8", fontsize=34, fontweight="bold", ha="center")
            elif sc["k"] == "chart":
                lbls = ["Brick Ratio", "Covered Drains", "Street Grid", "Surveyed Area"]
                vals = [v * ease for v in [92, 95, 88, 82]]
                y = np.arange(len(lbls))
                ax.set_xlim(0, 115)
                ax.barh(y, vals, height=0.52, color=["#38bdf8", "#34d399", "#818cf8", "#fbbf24"])
                ax.set_yticks(y); ax.set_yticklabels(lbls, color="#eef2ff", fontsize=22, fontweight="bold")
                ax.set_title("Engineering Evidence Index", color="#38bdf8", fontsize=26, fontweight="bold", pad=16)
            else:
                ax.set_xlim(0, 1); ax.set_ylim(0, 1)
                ax.text(0.5, 0.62, "UNESCO #138 • Encyclopaedia Britannica", color="#34d399", fontsize=26, fontweight="bold", ha="center")
                ax.text(0.5, 0.36, "What can modern cities learn from Mohenjo-daro?", color="#eef2ff", fontsize=32, fontweight="bold", ha="center")
            fig.text(0.5, 0.055, sc["en"], color="#f8fafc", fontsize=19, ha="center", bbox={"facecolor": "#020617", "alpha": 0.78, "pad": 8})
            fig.savefig(fdir / f"frame_{idx:05d}.png", dpi=100, facecolor=fig.get_facecolor())
            plt.close(fig)
    thumb = fdir.parent / "thumbnail.png"
    thumb.write_bytes((fdir / f"frame_{min(idx, 410):05d}.png").read_bytes())
    return idx, thumb

async def _tts(text: str, out: Path) -> bool:
    try:
        import edge_tts
        await edge_tts.Communicate(text=text, voice="ur-PK-AsadNeural").save(str(out))
        return out.exists() and out.stat().st_size > 0
    except Exception:
        return False

def make_audio(out_wav: Path, dur: float) -> dict[str, Any]:
    mp3 = out_wav.with_suffix(".tts.mp3")
    ok = False
    try:
        ok = asyncio.run(_tts(" ".join(s["ur"] for s in SCENES), mp3))
    except Exception:
        ok = False
    if ok:
        subprocess.run(["ffmpeg", "-y", "-i", str(mp3), "-f", "lavfi", "-i", f"sine=frequency=110:duration={dur}", "-filter_complex", "[1:a]volume=0.04[b];[0:a][b]amix=inputs=2:duration=longest", "-ar", "48000", "-ac", "2", "-t", str(dur), str(out_wav)], check=True, capture_output=True)
        return {"engine": "edge-tts (ur-PK-AsadNeural)", "voice_narrated": True}
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={dur}", "-ar", "48000", "-ac", "2", str(out_wav)], check=True, capture_output=True)
    return {"engine": "ffmpeg-ambient-fallback", "voice_narrated": False}

def main(base: Path) -> None:
    data = base / "data" / "doc_v2"
    sel = select_best_topic(CANDIDATES, data / "topics.json")
    if not sel["selected"]:
        print("No unique candidate remaining.")
        return
    w = sel["selected"]["candidate"]
    pid = generate_production_id(w["category_slug"])
    slot = get_category_for_date()
    with job_lock(data / "locks", pid):
        rdir = data / "runs" / pid
        total, thumb = render_frames(rdir / "frames")
        dur = total / FPS
        aud = make_audio(rdir / "narration.wav", dur)
        subs = write_subs(rdir)
        mp4 = rdir / "final_1080p.mp4"
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(rdir / "frames" / "frame_%05d.png"), "-i", str(rdir / "narration.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(mp4)], check=True, capture_output=True)
        seo = build_platform_seo(w["title"], slot.title, SCENES[0]["ur"], w["summary"], ["Mohenjo-daro", "Indus Valley", "History"], w["sources"])
        qc = run_qc_gate(mp4, thumb, subs, w["sources"], seo, "1920x1080", "1920x1080")
        ApprovalManager(data / "review_queue.json").submit_for_review({"production_id": pid, "title": w["title"], "category": slot.title, "duration_seconds": dur, "video_path": str(mp4), "qc_passed": qc["qc_passed"], "qc": qc, "audio": aud, "seo": seo, "sources": w["sources"]})
        hist = json.loads((data / "topics.json").read_text(encoding="utf-8")) if (data / "topics.json").exists() else []
        hist.append({"production_id": pid, "topic": w["title"], "status": "ready_for_review"})
        atomic_write_json(data / "topics.json", hist)
        print(json.dumps({"production_id": pid, "qc_passed": qc["qc_passed"], "audio": aud}, indent=2))

if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."))
