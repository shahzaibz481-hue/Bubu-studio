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

TOPIC_BANK = [
    {
        "candidate": TopicCandidate(
            title="Why Black Holes Cannot Be Seen Directly",
            category_slug="science-universe",
            summary="A black hole traps even light past its event horizon, so astronomers detect them via accretion disks, stellar orbits, and gravitational waves documented by NASA and the Event Horizon Telescope.",
            sources=[
                {"title": "NASA Science — Black Holes", "url": "https://science.nasa.gov/universe/black-holes/"},
                {"title": "Event Horizon Telescope", "url": "https://eventhorizontelescope.org/science"},
            ],
            scores={"audience_interest": 93, "viral_curiosity": 89, "storytelling": 88, "verified_sources": 96, "visual_potential": 91, "competition_gap": 78},
        ),
        "headline": "BLACK HOLES\nINVISIBLE GIANTS",
        "timeline": (1916, 2022, "Einstein GR → EHT M87* → Sgr A*"),
        "chart_labels": ["Gravity Escape", "Accretion Glow", "Orbit Proof", "Wave Proof"],
        "chart_vals": [99, 92, 88, 90],
        "scenes": [
            {"k": "hook", "s": 0.0, "e": 6.0, "ur": "کائنات میں ایک ایسی جگہ ہے جہاں سے روشنی بھی واپس نہیں آ سکتی — بلیک ہول۔", "en": "There is a place in space where not even light can escape: a black hole.", "hi": "ब्रह्मांड में ऐसी जगह है जहाँ से प्रकाश भी नहीं लौट सकता: ब्लैक होल।"},
            {"k": "timeline", "s": 6.0, "e": 12.0, "ur": "1916 میں آئن اسٹائن کی تھیوری سے لے کر 2022 کی اصلی تصاویر تک سائنس نے ناممکن کو دیکھا۔", "en": "From Einstein's 1916 theory to 2022 real imagery, science revealed the unseen.", "hi": "1916 के सिद्धांत से 2022 की असली तस्वीरों तक विज्ञान ने अनदेखा देखा।"},
            {"k": "chart", "s": 12.0, "e": 18.0, "ur": "سائنس دان بلیک ہول کے گرد گرم گیس، ستاروں کی حرکت اور کششِ ثقل کی لہروں سے اسے پہچانتے ہیں۔", "en": "Astronomers detect black holes through glowing gas, star orbits, and gravity waves.", "hi": "वैज्ञानिक गैस, तारों की गति और गुरुत्वाकर्षण तरंगों से इन्हें पहचानते हैं।"},
            {"k": "closing", "s": 18.0, "e": 24.0, "ur": "کیا انسان کبھی بلیک ہول کا راز مکمل سمجھ پائے گا؟ اپنی رائے کمنٹ میں لکھیں۔", "en": "Will humanity ever fully understand black holes? Share your thoughts below.", "hi": "क्या इंसान ब्लैक होल का रहस्य पूरी तरह समझ पाएगा?"},
        ],
    },
    {
        "candidate": TopicCandidate(
            title="How Ancient Builders Aligned the Great Pyramid of Giza",
            category_slug="history-civilizations",
            summary="Constructed around 2570 BCE for Pharaoh Khufu, the Great Pyramid aligns closely with true north using an estimated 2.3 million stone blocks documented by Britannica and Smithsonian.",
            sources=[
                {"title": "Encyclopaedia Britannica — Great Pyramid", "url": "https://www.britannica.com/topic/Great-Pyramid-of-Giza"},
                {"title": "Smithsonian — Giza Pyramids", "url": "https://www.smithsonianmag.com/history/"},
            ],
            scores={"audience_interest": 90, "viral_curiosity": 86, "storytelling": 90, "verified_sources": 94, "visual_potential": 89, "competition_gap": 74},
        ),
        "headline": "GREAT PYRAMID\nGIZA PRECISION",
        "timeline": (2570, 2550, "Approx. 20-Year Old Kingdom Construction"),
        "chart_labels": ["True North", "Stone Blocks", "Base Level", "Slope Ratio"],
        "chart_vals": [96, 91, 94, 89],
        "scenes": [
            {"k": "hook", "s": 0.0, "e": 6.0, "ur": "4,500 سال پہلے بغیر جدید مشینوں کے یہ اہرام شمال کی طرف حیرت انگیز درستگی سے بنایا گیا۔", "en": "4,500 years ago, builders aligned the Great Pyramid to true north with precision.", "hi": "4,500 साल पहले इसे उत्तर दिशा के साथ सटीकता से बनाया गया।"},
            {"k": "timeline", "s": 6.0, "e": 12.0, "ur": "2570 سے 2550 قبل مسیح کے دوران تقریباً بیس برس میں یہ عظیم ڈھانچہ مکمل ہوا۔", "en": "Between about 2570 and 2550 BCE, construction spanned roughly two decades.", "hi": "लगभग 2570 से 2550 ईसा पूर्व के बीच यह निर्माण पूरा हुआ।"},
            {"k": "chart", "s": 12.0, "e": 18.0, "ur": "اندازاً تئیس لاکھ پتھر کے بلاکس اور ہموار بنیاد نے صدیوں تک اسے مضبوط رکھا۔", "en": "An estimated 2.3 million blocks and a leveled base kept it standing for millennia.", "hi": "लगभग 23 लाख पत्थरों और समतल आधार ने इसे टिकाए रखा।"},
            {"k": "closing", "s": 18.0, "e": 24.0, "ur": "قدیم انجینئرنگ کا کون سا کارنامہ آپ کو سب سے زیادہ حیران کرتا ہے؟ کمنٹ میں بتائیں۔", "en": "Which ancient engineering feat amazes you most? Let us know below.", "hi": "प्राचीन इंजीनियरिंग का कौन सा काम आपको सबसे ज़्यादा हैरान करता है?"},
        ],
    },
]

def _ts(sec: float, vtt: bool = True) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    h, r = divmod(int(sec), 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}{'.' if vtt else ','}{ms:03d}"

def write_subs(out: Path, scenes: list[dict[str, Any]]) -> dict[str, Path]:
    paths = {"ur_srt": out / "subtitles_ur.srt", "ur_vtt": out / "subtitles_ur.vtt", "en_vtt": out / "subtitles_en.vtt", "hi_vtt": out / "subtitles_hi.vtt"}
    srt, ur, en, hi = [], ["WEBVTT", ""], ["WEBVTT", ""], ["WEBVTT", ""]
    for i, sc in enumerate(scenes, 1):
        srt += [str(i), f"{_ts(sc['s'], False)} --> {_ts(sc['e'], False)}", sc["ur"], ""]
        ur += [f"{_ts(sc['s'])} --> {_ts(sc['e'])}", sc["ur"], ""]
        en += [f"{_ts(sc['s'])} --> {_ts(sc['e'])}", sc["en"], ""]
        hi += [f"{_ts(sc['s'])} --> {_ts(sc['e'])}", sc["hi"], ""]
    paths["ur_srt"].write_text("\n".join(srt), encoding="utf-8")
    paths["ur_vtt"].write_text("\n".join(ur), encoding="utf-8")
    paths["en_vtt"].write_text("\n".join(en), encoding="utf-8")
    paths["hi_vtt"].write_text("\n".join(hi), encoding="utf-8")
    return paths

def render_frames(fdir: Path, entry: dict[str, Any]) -> tuple[int, Path]:
    fdir.mkdir(parents=True, exist_ok=True)
    scenes = entry["scenes"]
    y0, y1, tlbl = entry["timeline"]
    idx, rng = 0, np.random.default_rng(42)
    px, py = rng.uniform(0, 1, 45), rng.uniform(0, 1, 45)
    for si, sc in enumerate(scenes):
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
                ax.text(0.5, 0.45, entry["headline"], color="#eef2ff", fontsize=46, fontweight="bold", ha="center", va="center", alpha=ease)
            elif sc["k"] == "timeline":
                ax.set_xlim(min(y0, y1) - 10, max(y0, y1) + 10); ax.set_ylim(0, 1)
                cur = y0 + (y1 - y0) * ease
                ax.plot([y0, y1], [0.5, 0.5], color="#334155", linewidth=6)
                ax.plot([y0, cur], [0.5, 0.5], color="#38bdf8", linewidth=8)
                ax.text((y0 + y1) / 2, 0.84, tlbl, color="#38bdf8", fontsize=28, fontweight="bold", ha="center")
            elif sc["k"] == "chart":
                lbls = entry["chart_labels"]
                vals = [v * ease for v in entry["chart_vals"]]
                y = np.arange(len(lbls))
                ax.set_xlim(0, 115)
                ax.barh(y, vals, height=0.52, color=["#38bdf8", "#34d399", "#818cf8", "#fbbf24"])
                ax.set_yticks(y); ax.set_yticklabels(lbls, color="#eef2ff", fontsize=22, fontweight="bold")
                ax.set_title("Verified Evidence Breakdown", color="#38bdf8", fontsize=26, fontweight="bold", pad=16)
            else:
                ax.set_xlim(0, 1); ax.set_ylim(0, 1)
                src_str = " • ".join(s["title"] for s in entry["candidate"].sources)
                ax.text(0.5, 0.62, src_str, color="#34d399", fontsize=22, fontweight="bold", ha="center")
                ax.text(0.5, 0.36, "Share your thoughts in the comments below", color="#eef2ff", fontsize=30, fontweight="bold", ha="center")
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

def make_audio(out_wav: Path, scenes: list[dict[str, Any]], dur: float) -> dict[str, Any]:
    mp3 = out_wav.with_suffix(".tts.mp3")
    ok = False
    try:
        ok = asyncio.run(_tts(" ".join(s["ur"] for s in scenes), mp3))
    except Exception:
        ok = False
    if ok:
        subprocess.run(["ffmpeg", "-y", "-i", str(mp3), "-f", "lavfi", "-i", f"sine=frequency=110:duration={dur}", "-filter_complex", "[1:a]volume=0.04[b];[0:a][b]amix=inputs=2:duration=longest", "-ar", "48000", "-ac", "2", "-t", str(dur), str(out_wav)], check=True, capture_output=True)
        return {"engine": "edge-tts (ur-PK-AsadNeural)", "voice_narrated": True}
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=146.83:duration={dur}", "-ar", "48000", "-ac", "2", str(out_wav)], check=True, capture_output=True)
    return {"engine": "ffmpeg-ambient-fallback", "voice_narrated": False}

def main(base: Path) -> None:
    data = base / "data" / "doc_v2"
    sel = select_best_topic([e["candidate"] for e in TOPIC_BANK], data / "topics.json")
    if not sel["selected"]:
        print("No unique candidate remaining.")
        return
    w = sel["selected"]["candidate"]
    entry = next(e for e in TOPIC_BANK if e["candidate"].title == w["title"])
    pid = generate_production_id(w["category_slug"])
    slot = get_category_for_date()
    with job_lock(data / "locks", pid):
        rdir = data / "runs" / pid
        total, thumb = render_frames(rdir / "frames", entry)
        dur = total / FPS
        aud = make_audio(rdir / "narration.wav", entry["scenes"], dur)
        subs = write_subs(rdir, entry["scenes"])
        mp4 = rdir / "final_1080p.mp4"
        subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(rdir / "frames" / "frame_%05d.png"), "-i", str(rdir / "narration.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "21", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(mp4)], check=True, capture_output=True)
        seo = build_platform_seo(w["title"], slot.title, entry["scenes"][0]["ur"], w["summary"], [w["category_slug"], "Urdu Documentary", "Facts"], w["sources"])
        qc = run_qc_gate(mp4, thumb, subs, w["sources"], seo, "1920x1080", "1920x1080")
        ApprovalManager(data / "review_queue.json").submit_for_review({"production_id": pid, "title": w["title"], "category": slot.title, "duration_seconds": dur, "video_path": str(mp4), "qc_passed": qc["qc_passed"], "qc": qc, "audio": aud, "seo": seo, "sources": w["sources"]})
        hist = json.loads((data / "topics.json").read_text(encoding="utf-8")) if (data / "topics.json").exists() else []
        hist.append({"production_id": pid, "topic": w["title"], "status": "ready_for_review"})
        atomic_write_json(data / "topics.json", hist)
        print(json.dumps({"production_id": pid, "title": w["title"], "qc_passed": qc["qc_passed"], "audio": aud}, indent=2))

if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("."))
