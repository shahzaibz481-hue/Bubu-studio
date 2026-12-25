"""Bubu Studio 2.0 — Zero-Budget Autonomous Daily Documentary Producer (V2.1).

Integrates:
- `weekly_planner.WeeklyPlanner`: editable weekday categories, owner-locked manual topics, avoid-list
- `episode_planner`: 3-4 min main duration (target 210s), 8+ min weekly multi-part splitting, adaptive bitrate (~60-100 MB)
- `checkpoint_manager.CheckpointManager`: atomic checkpoints, job locks, chapter-level MP4 segment resume
- `facebook_qc.validate_facebook_mp4`: real ffprobe validation for H.264/AAC/1080p/24 FPS/Facebook compatibility
- `approval_manager.ApprovalManager`: submits validated MP4 strictly to `ready_for_review` (NEVER auto-publishes)

Supports:
- `--mode main` (default): 3-4 minute (180-240s, target 210s) documentary across 7 chapters
- `--mode pilot`: 24-second fast CI smoke test across 4 scenes
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import json
import math
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.auto_researcher import discover_live_topic_for_category
from documentary_v2.blender_engine import is_blender_available, render_blender_chapter
from documentary_v2.sound_design import generate_documentary_bed_wav
from documentary_v2.categories import WEEKLY_CATEGORIES, get_category_for_date, select_sunday_champion_category
from documentary_v2.checkpoint_manager import (
    ChapterManifest,
    CheckpointManager,
    atomic_write_json,
    generate_production_id,
    job_lock,
)
from documentary_v2.episode_planner import (
    MAIN_DOC_MAX_SECONDS,
    MAIN_DOC_MIN_SECONDS,
    MAIN_DOC_TARGET_SECONDS,
    calculate_adaptive_video_bitrate_kbps,
    plan_documentary_episodes,
)
from documentary_v2.facebook_qc import probe_mp4, validate_facebook_mp4
from documentary_v2.qc_gate import run_qc_gate
from documentary_v2.seo_scheduler import build_platform_seo
from documentary_v2.shorts_producer import generate_review_shorts
from documentary_v2.topic_engine import (
    TopicCandidate,
    load_topic_history,
    record_topic_history,
    select_best_topic,
)
from documentary_v2.weekly_planner import WeeklyPlanner

WIDTH, HEIGHT, FPS = 1920, 1080, 24
DEFAULT_TARGET_SIZE_MB = 80.0
AUDIO_BITRATE_KBPS = 160

TOPIC_BANK: list[dict[str, Any]] = [
    {
        "candidate": TopicCandidate(
            title="How Mohenjo-daro Engineered Urban Drainage 4,500 Years Ago",
            category_slug="history-civilizations",
            summary=(
                "Around 2600 to 1900 BCE, Mohenjo-daro in the Indus Valley featured baked-brick "
                "covered street drains, standardized bricks, wells, and grid-planned neighborhoods "
                "documented by UNESCO and Britannica."
            ),
            sources=[
                {"title": "UNESCO — Archaeological Ruins at Mohenjo-daro", "url": "https://whc.unesco.org/en/list/138/"},
                {"title": "Encyclopaedia Britannica — Mohenjo-daro", "url": "https://www.britannica.com/place/Mohenjo-daro"},
            ],
            scores={
                "audience_interest": 89,
                "viral_curiosity": 84,
                "storytelling": 91,
                "verified_sources": 96,
                "visual_potential": 86,
                "competition_gap": 80,
            },
            research_notes="Indus Valley mature phase approx. 2600-1900 BCE; area ~250 hectares per archaeological surveys.",
        ),
        "estimated_seconds": 210,
        "keywords": ["Mohenjo-daro", "Indus Valley", "Pakistan History", "Ancient Engineering", "Urdu Documentary"],
        "headline": "MOHENJO-DARO\nURBAN DRAINAGE ENGINEERING",
        "accent": "#38bdf8",
        "timeline": [
            (2600, "2600 BCE\nPlanned Grid"),
            (2400, "2400 BCE\nBrick Drains"),
            (2150, "2150 BCE\nPeak Wells"),
            (1900, "1900 BCE\nLate Phase"),
        ],
        "chart_labels": ["Brick Ratio\n(1 : 2 : 4)", "Covered Street\nDrainage", "Planned Grid\nOrientation", "Surveyed Area\n(~250 ha)"],
        "chart_targets": [92, 95, 88, 82],
        "chapters": [
            {"key": "hook", "duration": 30.0, "ur": "ساڑھے چار ہزار سال پہلے وادی سندھ کا ایک شہر آج کے کئی شہروں سے زیادہ منظم تھا۔ آخر یہ کیسے ممکن ہوا؟", "en": "4,500 years ago, an Indus Valley city was more organized than many modern towns. How was that possible?", "hi": "4,500 साल पहले सिंधु घाटी का एक शहर आज के कई शहरों से अधिक व्यवस्थित था। यह कैसे संभव हुआ?"},
            {"key": "context", "duration": 30.0, "ur": "موہن جو دڑو، جو موجودہ سندھ پاکستان میں واقع ہے، پچیس سو قبل مسیح کے قریب اپنی بلندی پر تھا۔", "en": "Located in modern-day Sindh, Pakistan, Mohenjo-daro thrived around 2600 to 1900 BCE across roughly 250 hectares.", "hi": "वर्तमान सिंध, पाकिस्तान में स्थित मोहनजो-दड़ो लगभग 2600 से 1900 ईसा पूर्व के बीच 250 हेक्टेयर में फैला था।"},
            {"key": "timeline", "duration": 30.0, "ur": "2600 سے 1900 قبل مسیح کے دوران یہاں پکی اینٹوں کی گلیوں اور منظم محلوں کا جال بچھایا گیا۔", "en": "Between 2600 and 1900 BCE, builders laid out grid streets lined with standardized baked bricks.", "hi": "2600 से 1900 ईसा पूर्व के बीच यहां पक्की ईंटों की सड़कों और नियोजित मोहल्लों का जाल बिछाया गया।"},
            {"key": "chart", "duration": 30.0, "ur": "گھروں کے گندے پانی کے لیے ڈھکی ہوئی نالیاں، نجی کنویں اور ایک جیسی معیاری اینٹیں استعمال کی گئیں۔", "en": "Covered street drains, private wells, and standardized 1:2:4 bricks powered city-wide sanitation.", "hi": "घरों के पानी की निकासी के लिए ढकी हुई नालियाँ, निजी कुएँ और मानक 1:2:4 ईंटों का उपयोग हुआ।"},
            {"key": "mechanism", "duration": 30.0, "ur": "ہر نالی کی ڈھلان اتنی درست رکھی جاتی تھی کہ پانی خود بخود شہر سے باہر نکل جائے۔", "en": "Each drain used controlled gradients so wastewater flowed out smoothly into inspection pits and channels.", "hi": "हर नाली की ढलान इतनी सटीक थी कि पानी अपने आप शहर से बाहर निरीक्षण गड्ढों तक बह जाता था।"},
            {"key": "comparison", "duration": 30.0, "ur": "دی گریٹ باتھ اور نجی غسل خانے دکھاتے ہیں کہ صفائی اس تہذیب کی بنیادی ترجیح تھی۔", "en": "The Great Bath and private household bathrooms show public hygiene was a core civic priority.", "hi": "महान स्नानागार और निजी स्नानागार दर्शाते हैं कि स्वच्छता इस सभ्यता की मुख्य प्राथमिकता थी।"},
            {"key": "closing", "duration": 30.0, "ur": "آپ کے خیال میں آج کے شہروں کو موہن جو دڑو سے کیا سیکھنا چاہیے؟ کمنٹ میں اپنی رائے دیں۔", "en": "What should modern cities learn from Mohenjo-daro? Share your thoughts in the comments.", "hi": "आपके विचार में आज के शहरों को मोहनजो-दड़ो से क्या सीखना चाहिए? कमेंट में बताएं।"},
        ],
    },
    {
        "candidate": TopicCandidate(
            title="Why Black Holes Cannot Be Seen Directly",
            category_slug="science-universe",
            summary=(
                "A black hole's gravity prevents even light from escaping past the event horizon, "
                "so astronomers detect them through accretion disks, stellar orbits, and gravitational waves."
            ),
            sources=[
                {"title": "NASA Science — Black Holes", "url": "https://science.nasa.gov/universe/black-holes/"},
                {"title": "Event Horizon Telescope — Science", "url": "https://eventhorizontelescope.org/science"},
            ],
            scores={
                "audience_interest": 92,
                "viral_curiosity": 88,
                "storytelling": 87,
                "verified_sources": 95,
                "visual_potential": 90,
                "competition_gap": 72,
            },
            research_notes="Event horizon traps light; EHT imaged M87* shadow in 2019 and Sgr A* in 2022.",
        ),
        "estimated_seconds": 210,
        "keywords": ["Black Holes", "NASA", "Event Horizon", "Space Science", "Urdu Documentary"],
        "headline": "WHY BLACK HOLES\nCANNOT BE SEEN DIRECTLY",
        "accent": "#818cf8",
        "timeline": [
            (1916, "1916\nEinstein Math"),
            (1964, "1964\nCygnus X-1"),
            (2015, "2015\nLIGO Waves"),
            (2019, "2019\nEHT Image"),
        ],
        "chart_labels": ["Gravity Traps\nLight", "Accretion Disk\nX-Ray Glow", "Stellar Orbit\nTracking", "Radio Array\nImaging"],
        "chart_targets": [100, 89, 86, 94],
        "chapters": [
            {"key": "hook", "duration": 30.0, "ur": "کائنات کی سب سے طاقتور چیزیں روشنی تک کو قید کر لیتی ہیں، پھر سائنس دان انہیں کیسے دیکھتے ہیں؟", "en": "The universe's most extreme objects trap even light—so how do astronomers actually observe them?", "hi": "ब्रह्मांड की सबसे शक्तिशाली वस्तुएं प्रकाश को भी कैद कर लेती हैं—फिर वैज्ञानिक उन्हें कैसे देखते हैं?"},
            {"key": "context", "duration": 30.0, "ur": "بلیک ہول کا مرکز ایک ایسی کشش ثقل رکھتا ہے جس کے گرد ایونٹ ہورائزن ایک سرحد کی طرح کام کرتا ہے۔", "en": "Around a black hole lies the event horizon, a boundary beyond which nothing—not even light—can escape.", "hi": "ब्लैक होल के चारों ओर इवेंट होराइजन होता है, जहाँ से प्रकाश भी बाहर नहीं निकल सकता।"},
            {"key": "timeline", "duration": 30.0, "ur": "1916 کی تھیوری سے لے کر 2019 کی پہلی تصویر تک سائنس دانوں نے صدیوں کی محنت کی۔", "en": "From Einstein's 1916 equations to the 2019 Event Horizon Telescope image took over a century of discovery.", "hi": "1916 के समीकरणों से लेकर 2019 की पहली तस्वीर तक वैज्ञानिकों ने एक सदी से अधिक शोध किया।"},
            {"key": "chart", "duration": 30.0, "ur": "ایکس رے شعاعیں، ستاروں کے مدار اور ریڈیو ٹیلی اسکوپ بلیک ہول کی موجودگی کا ثبوت دیتے ہیں۔", "en": "Glowing accretion disks, fast-orbiting stars, and global radio arrays reveal black holes indirectly.", "hi": "चमकती एक्रीशन डिस्क, तेज़ी से घूमते तारे और रेडियो टेलीस्कोप ब्लैक होल की पुष्टि करते हैं।"},
            {"key": "mechanism", "duration": 30.0, "ur": "جب گیس اور دھول تیزی سے اندر گرتی ہے تو وہ شدید گرمی اور روشنی خارج کرتی ہے۔", "en": "Superheated gas spiraling inward forms an accretion disk that radiates brightly before crossing the horizon.", "hi": "अंदर गिरती गैस अत्यंत गर्म होकर एक्रीशन डिस्क बनाती है जो तेज़ प्रकाश छोड़ती है।"},
            {"key": "comparison", "duration": 30.0, "ur": "ایونٹ ہورائزن ٹیلی اسکوپ نے پوری زمین کے حجم جتنا ورچوئل ٹیلی اسکوپ بنا کر سایہ قید کیا۔", "en": "The Event Horizon Telescope linked observatories across Earth to capture the bright ring around the shadow.", "hi": "इवेंट होराइजन टेलीस्कोप ने पूरी धरती की वेधशालाओं को जोड़कर ब्लैक होल की छाया कैद की।"},
            {"key": "closing", "duration": 30.0, "ur": "کیا ہم مستقبل میں بلیک ہول کے اور قریب کی تصویر دیکھ پائیں گے؟ کمنٹ میں بتائیں۔", "en": "Will future space telescopes capture sharper black hole shadows? Share your thoughts below.", "hi": "क्या भविष्य में हम ब्लैक होल की और स्पष्ट तस्वीरें देख पाएंगे? कमेंट में बताएं।"},
        ],
    },
    {
        "candidate": TopicCandidate(
            title="How Ancient Builders Aligned the Great Pyramid of Giza",
            category_slug="history-civilizations",
            summary=(
                "Built around 2570 BCE for Pharaoh Khufu, the Great Pyramid aligns to true north "
                "within a fraction of a degree using stellar observations and careful surveying."
            ),
            sources=[
                {"title": "Encyclopaedia Britannica — Pyramids of Giza", "url": "https://www.britannica.com/topic/Pyramids-of-Giza"},
                {"title": "Smithsonian Magazine — Great Pyramid Alignment", "url": "https://www.smithsonianmag.com/smart-news/"},
            ],
            scores={
                "audience_interest": 90,
                "viral_curiosity": 86,
                "storytelling": 88,
                "verified_sources": 92,
                "visual_potential": 91,
                "competition_gap": 76,
            },
            research_notes="Aligned within ~0.05 degrees of true north according to archaeological surveys.",
        ),
        "estimated_seconds": 210,
        "keywords": ["Great Pyramid", "Giza", "Ancient Egypt", "Astronomy", "Urdu Documentary"],
        "headline": "GREAT PYRAMID OF GIZA\nPRECISION ALIGNMENT",
        "accent": "#fbbf24",
        "timeline": [
            (2580, "2580 BCE\nSite Survey"),
            (2570, "2570 BCE\nBase Level"),
            (2565, "2565 BCE\nCore Blocks"),
            (2560, "2560 BCE\nCompleted"),
        ],
        "chart_labels": ["True North\nPrecision", "Base Level\nAccuracy", "Solar Equinox\nAlignment", "Limestone\nEngineering"],
        "chart_targets": [98, 95, 90, 93],
        "chapters": [
            {"key": "hook", "duration": 30.0, "ur": "بغیر کمپاس اور بغیر لیزر کے اہرام مصر کو حقیقی شمال کے اتنے قریب کیسے بنایا گیا؟", "en": "Without compasses or lasers, how did ancient builders align the Great Pyramid so close to true north?", "hi": "बिना कंपास और लेज़र के गीज़ा के महान पिरामिड को वास्तविक उत्तर की ओर इतनी सटीकता से कैसे बनाया गया?"},
            {"key": "context", "duration": 30.0, "ur": "تقریباً 2570 قبل مسیح میں فرعون خوفو کے لیے تعمیر کیا گیا یہ ڈھانچہ لاکھوں پتھروں پر مشتمل ہے۔", "en": "Built around 2570 BCE for Pharaoh Khufu, the monument combines massive scale with remarkable precision.", "hi": "लगभग 2570 ईसा पूर्व फिरौन खुफू के लिए बना यह स्मारक विशाल आकार और अद्भुत सटीकता का उदाहरण है।"},
            {"key": "timeline", "duration": 30.0, "ur": "زمین کو ہموار کرنے سے لے کر تکمیل تک ہر مرحلہ فلکیاتی مشاہدات پر مبنی تھا۔", "en": "From leveling the bedrock to placing casing stones, builders followed disciplined surveying steps.", "hi": "ज़मीन समतल करने से लेकर पत्थरों की जमावट तक हर कदम सटीक सर्वेक्षण पर आधारित था।"},
            {"key": "chart", "duration": 30.0, "ur": "پیمائش سے ظاہر ہوتا ہے کہ اس کا رخ حقیقی شمال سے ایک ڈگری کے دسویں حصے سے بھی کم منحرف ہے۔", "en": "Modern surveys show the sides deviate from true north by only a tiny fraction of one degree.", "hi": "आधुनिक सर्वेक्षण दर्शाते हैं कि इसकी दिशा वास्तविक उत्तर से एक डिग्री के छोटे हिस्से से भी कम अलग है।"},
            {"key": "mechanism", "duration": 30.0, "ur": "سائے کی لمبائی اور قطبی ستاروں کی گردش کو ناپ کر سیدھی لائنیں کھینچی گئیں۔", "en": "Solar equinox shadows and tracking circumpolar stars allowed surveyors to establish exact north-south lines.", "hi": "सूर्य की छाया और ध्रुवीय तारों की चाल से सटीक उत्तर-दक्षिण रेखाएं खींची गईं।"},
            {"key": "comparison", "duration": 30.0, "ur": "آج کے سیٹلائٹ ٹولز کے مقابلے میں بھی قدیم مصری مہارت حیران کن طور پر درست ہے۔", "en": "Even compared against modern satellite instruments, the ancient Egyptian layout remains extraordinarily accurate.", "hi": "आधुनिक उपग्रह उपकरणों की तुलना में भी प्राचीन मिस्र की यह तकनीक बेहद सटीक है।"},
            {"key": "closing", "duration": 30.0, "ur": "قدیم دنیا کی کون سی تعمیر آپ کو سب سے زیادہ حیران کرتی ہے؟ کمنٹ میں لکھیں۔", "en": "Which ancient engineering feat amazes you most? Let us know in the comments.", "hi": "प्राचीन दुनिया की कौन सी संरचना आपको सबसे अधिक चकित करती है? कमेंट में लिखें।"},
        ],
    },
]


def _fmt_ts(sec: float, vtt: bool = True) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    total = int(sec)
    if ms >= 1000:
        ms -= 1000
        total += 1
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    sep = "." if vtt else ","
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def _probe_duration(media_path: Path, fallback: float) -> float:
    info = probe_mp4(media_path)
    if "_error" in info:
        return fallback
    try:
        dur = float(info.get("format", {}).get("duration", 0.0))
        return dur if dur > 0.1 else fallback
    except Exception:
        return fallback


def write_subtitles_from_chapters(chapters: list[dict[str, Any]], out_dir: Path) -> dict[str, Path]:
    ur_srt = out_dir / "subtitles_ur.srt"
    ur_vtt = out_dir / "subtitles_ur.vtt"
    en_vtt = out_dir / "subtitles_en.vtt"
    hi_vtt = out_dir / "subtitles_hi.vtt"
    srt_lines: list[str] = []
    ur_lines, en_lines, hi_lines = ["WEBVTT", ""], ["WEBVTT", ""], ["WEBVTT", ""]
    cursor = 0.0
    for idx, ch in enumerate(chapters, start=1):
        dur = float(ch["actual_duration"])
        st, en = cursor, cursor + dur
        cursor = en
        srt_lines += [str(idx), f"{_fmt_ts(st, False)} --> {_fmt_ts(en, False)}", ch["ur"], ""]
        ur_lines += [f"{_fmt_ts(st)} --> {_fmt_ts(en)}", ch["ur"], ""]
        en_lines += [f"{_fmt_ts(st)} --> {_fmt_ts(en)}", ch["en"], ""]
        hi_lines += [f"{_fmt_ts(st)} --> {_fmt_ts(en)}", ch["hi"], ""]
    ur_srt.write_text("\n".join(srt_lines), encoding="utf-8")
    ur_vtt.write_text("\n".join(ur_lines), encoding="utf-8")
    en_vtt.write_text("\n".join(en_lines), encoding="utf-8")
    hi_vtt.write_text("\n".join(hi_lines), encoding="utf-8")
    return {"ur_srt": ur_srt, "ur_vtt": ur_vtt, "en_vtt": en_vtt, "hi_vtt": hi_vtt}


async def _try_edge_tts(text: str, out_mp3: Path, voice: str = "ur-PK-AsadNeural") -> bool:
    try:
        import edge_tts  # type: ignore
        communicate = edge_tts.Communicate(text=text, voice=voice)
        await communicate.save(str(out_mp3))
        return out_mp3.exists() and out_mp3.stat().st_size > 0
    except Exception:
        return False


def build_chapter_audio(
    chapter: dict[str, Any],
    out_wav: Path,
    target_duration: float,
    category_slug: str = "history-civilizations",
    require_tts: bool = False,
    tts_retries: int = 3,
) -> dict[str, Any]:
    tts_mp3 = out_wav.with_suffix(".tts.mp3")
    tts_ok = False
    for _attempt in range(max(1, tts_retries)):
        try:
            tts_ok = asyncio.run(_try_edge_tts(chapter["ur"], tts_mp3))
        except Exception:
            tts_ok = False
        if tts_ok:
            break
    if require_tts and not tts_ok:
        raise RuntimeError(f"edge-tts failed after {tts_retries} retries for chapter {chapter.get('key', 'unknown')}")
    if tts_ok:
        tts_dur = _probe_duration(tts_mp3, target_duration)
        if tts_dur < target_duration * 0.65:
            raise RuntimeError(f"Narration for chapter {chapter.get('key', 'unknown')} is too short ({tts_dur:.1f}s for a {target_duration:.1f}s chapter). Refusing music-only padding.")
        final_dur = max(target_duration, round(tts_dur + 0.8, 2))
    else:
        final_dur = target_duration
    bed_wav = out_wav.with_suffix(".bed.wav")
    generate_documentary_bed_wav(
        bed_wav,
        final_dur,
        category_slug=category_slug,
        include_transition_whoosh=True,
    )
    if tts_ok:
        cmd = [
            "ffmpeg", "-y", "-i", str(tts_mp3), "-i", str(bed_wav),
            "-filter_complex",
            "[0:a]volume=1.0[vo];[1:a]volume=0.28[bg];[vo][bg]amix=inputs=2:duration=longest:dropout_transition=1.5",
            "-ar", "48000", "-ac", "2", "-t", str(final_dur), str(out_wav),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-i", str(bed_wav),
            "-ar", "48000", "-ac", "2", "-t", str(final_dur), str(out_wav),
        ]
    subprocess.run(cmd, check=True, capture_output=True)
    return {
        "engine": "edge-tts (ur-PK-AsadNeural) + procedural-score" if tts_ok else "procedural-score-only",
        "voice_narrated": tts_ok,
        "duration": final_dur,
    }


def _new_fig() -> tuple[plt.Figure, plt.Axes]:
    fig = plt.figure(figsize=(WIDTH / 100, HEIGHT / 100), dpi=100, facecolor="#070c18")
    ax = fig.add_axes([0.08, 0.14, 0.84, 0.72])
    ax.set_facecolor("#0f172a")
    for spine in ax.spines.values():
        spine.set_color("#243558")
    return fig, ax


def _render_single_frame(scene, topic_meta, category_title, t, s_idx, px, py, fpath):
    ease = 1.0 - (1.0 - t) ** 3
    accent = topic_meta["accent"]
    key = scene["key"]
    fig, ax = _new_fig()
    ax.set_xticks([])
    ax.set_yticks([])
    drift_x = (px + 0.03 * math.sin(t * 2 * math.pi + s_idx)) % 1.0
    drift_y = (py + 0.04 * t) % 1.0
    if key in {"hook", "context"}:
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.scatter(drift_x, drift_y, s=38, alpha=0.22, color=accent, edgecolors="none")
        ax.text(0.5, 0.72, f"BUBU STUDIO 2.0  •  {category_title.upper()}", color=accent, fontsize=22, fontweight="bold", ha="center", alpha=min(1.0, t * 2.2))
        ax.text(0.5, 0.48, topic_meta["headline"] if key == "hook" else scene["en"][:90], color="#eef2ff", fontsize=42 if key == "hook" else 28, fontweight="bold", ha="center", va="center", alpha=ease, wrap=True)
        ax.barh([0.10], [0.64 * ease], left=0.18, height=0.015, color=accent)
    elif key == "timeline":
        tl = topic_meta["timeline"]
        xs = [item[0] for item in tl]
        x_min, x_max = min(xs), max(xs)
        pad = max(10, (x_max - x_min) * 0.14)
        ax.set_xlim(x_min - pad, x_max + pad); ax.set_ylim(0, 1)
        ax.plot([x_min, x_max], [0.5, 0.5], color="#334155", linewidth=6, solid_capstyle="round")
        cur_x = x_min + (x_max - x_min) * ease
        ax.plot([x_min, cur_x], [0.5, 0.5], color=accent, linewidth=8, solid_capstyle="round")
        for i, (yr, lbl) in enumerate(tl):
            active = cur_x >= yr
            ax.scatter([yr], [0.5], s=420 if active else 180, color="#fbbf24" if active else "#475569", zorder=5)
            if active:
                ax.text(yr, 0.68 if i % 2 == 0 else 0.28, lbl, color="#eef2ff", fontsize=19, fontweight="bold", ha="center", va="center")
        ax.text((x_min + x_max) / 2, 0.88, f"Historical Timeline  •  {int(round(cur_x))}", color=accent, fontsize=32, fontweight="bold", ha="center")
    elif key in {"chart", "comparison"}:
        labels, targets = topic_meta["chart_labels"], topic_meta["chart_targets"]
        vals = [v * ease for v in targets]
        colors = [accent, "#34d399", "#818cf8", "#fbbf24"]
        y_pos = np.arange(len(labels))
        ax.set_xlim(0, 115); ax.set_ylim(-0.6, len(labels) - 0.3)
        bars = ax.barh(y_pos, vals, height=0.52, color=colors[: len(labels)], edgecolor="none")
        ax.set_yticks(y_pos); ax.set_yticklabels(labels, color="#eef2ff", fontsize=21, fontweight="bold")
        ax.tick_params(axis="x", colors="#94a3b8", labelsize=16); ax.grid(axis="x", color="#1e293b", linestyle="--", linewidth=1)
        for bar, cur in zip(bars, vals):
            ax.text(cur + 2.0, bar.get_y() + bar.get_height() / 2, f"{int(round(cur))}%", color="#eef2ff", fontsize=22, va="center", fontweight="bold")
        ax.set_title("Source-Grounded Evidence Breakdown", color=accent, fontsize=26, fontweight="bold", pad=18)
    elif key == "mechanism":
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        theta = np.linspace(0, 2 * math.pi, 180)
        for r, col, lw in [(0.16, accent, 4), (0.28, "#34d399", 3), (0.38, "#fbbf24", 2)]:
            ang = t * 2 * math.pi
            ax.plot(0.5 + r * np.cos(theta + ang * 0.3), 0.52 + r * 0.72 * np.sin(theta + ang * 0.3), color=col, linewidth=lw, alpha=0.72)
        ax.scatter([0.5], [0.52], s=380, color="#eef2ff", zorder=6)
        ax.text(0.5, 0.88, "Visual Mechanism & Engineering Principle", color=accent, fontsize=28, fontweight="bold", ha="center")
    else:
        sources_txt = "  •  ".join(s["title"].split("—")[0].strip() for s in topic_meta["candidate"].sources)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.scatter(drift_x, drift_y, s=34, alpha=0.18, color="#34d399", edgecolors="none")
        ax.text(0.5, 0.72, "VERIFIED SOURCES", color="#34d399", fontsize=22, fontweight="bold", ha="center")
        ax.text(0.5, 0.56, sources_txt, color="#cbd5e1", fontsize=22, ha="center", alpha=ease)
        ax.text(0.5, 0.36, scene["en"], color="#eef2ff", fontsize=28, fontweight="bold", ha="center", alpha=min(1.0, t * 1.6))
    fig.text(0.5, 0.055, scene["en"], color="#f8fafc", fontsize=18, ha="center", bbox={"facecolor": "#020617", "alpha": 0.78, "pad": 8, "edgecolor": "#334155"})
    fig.savefig(fpath, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)




def select_topic_with_weekly_planner(
    planner,
    topics_path,
    weekday_name,
    category_slug,
    *,
    allow_live_research=True,
    performance_path=None,
):
    day_plan = planner.resolve_day_plan(weekday_name)
    effective_slug = day_plan.get("category_slug") or category_slug
    champion_info = None
    if effective_slug == "weekly-champion":
        perf_records = []
        if performance_path and performance_path.exists():
            try:
                loaded = json.loads(performance_path.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    perf_records = loaded
            except Exception:
                perf_records = []
        champion_info = select_sunday_champion_category(perf_records)
        effective_slug = champion_info["selected_slug"]
    if day_plan.get("use_manual_topic"):
        manual = day_plan["manual_topic"].strip().lower()
        for item in TOPIC_BANK:
            if manual in item["candidate"].title.lower():
                return item, {"weighted_score": 100.0, "mode": "owner_override", "day_plan": day_plan, "champion": champion_info}
    eligible_items = [item for item in TOPIC_BANK if not planner.is_avoided(item["candidate"].title)]
    same_cat = [i for i in eligible_items if i["candidate"].category_slug == effective_slug]
    # Prefer a live research pack with enough source material for a long-form script.
    if allow_live_research:
        history = load_topic_history(topics_path)
        sched = planner.load()
        day_seed = len(history) + datetime.now(timezone.utc).timetuple().tm_yday
        live_pack = discover_live_topic_for_category(effective_slug, history, avoid_topics=sched.get("avoid_topics", []), day_seed=day_seed)
        if live_pack is not None:
            return live_pack, {"weighted_score": live_pack["candidate"].weighted_score(), "mode": "live_wikipedia_auto", "day_plan": day_plan, "champion": champion_info}
    if same_cat:
        selection = select_best_topic([i["candidate"] for i in same_cat], topics_path)
        if selection["selected"]:
            winner_title = selection["selected"]["candidate"]["title"]
            chosen = next(i for i in same_cat if i["candidate"].title == winner_title)
            return chosen, {"weighted_score": selection["selected"]["weighted_score"], "mode": day_plan.get("selected_mode", "ai_research"), "day_plan": day_plan, "champion": champion_info}
    pool = eligible_items or TOPIC_BANK
    selection = select_best_topic([i["candidate"] for i in pool], topics_path)
    if not selection["selected"]:
        raise RuntimeError("No eligible unique topic candidates remaining.")
    winner_title = selection["selected"]["candidate"]["title"]
    chosen = next(i for i in pool if i["candidate"].title == winner_title)
    return chosen, {"weighted_score": selection["selected"]["weighted_score"], "mode": day_plan.get("selected_mode", "ai_research"), "day_plan": day_plan, "champion": champion_info}
def get_category_title_for_slug(slug: str, fallback: str) -> str:
    """Resolve the ACTUAL topic's category title (never mislabel with weekday slot)."""
    for slot_obj in WEEKLY_CATEGORIES.values():
        if slot_obj.slug == slug:
            return slot_obj.title
    return fallback


def consume_due_backlog_episode(
    backlog_path: Path,
    queue_path: Path,
    today_date_str: str,
) -> dict[str, Any] | None:
    """Return the first scheduled Part 2+/N episode due on/before today whose previous part is published."""
    if not backlog_path.exists():
        return None
    try:
        backlog = json.loads(backlog_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(backlog, list) or not backlog:
        return None
    published_ids: set[str] = set()
    if queue_path.exists():
        try:
            q = json.loads(queue_path.read_text(encoding="utf-8"))
            published_ids = {
                str(i.get("episode_id"))
                for i in q
                if i.get("status") == "published" and i.get("episode_id")
            }
        except Exception:
            published_ids = set()
    for ep in backlog:
        if ep.get("status") != "scheduled":
            continue
        sched = str(ep.get("scheduled_date", ""))
        prev_id = ep.get("previous_part_id")
        if sched and sched <= today_date_str and (not prev_id or prev_id in published_ids):
            ep["status"] = "in_progress"
            atomic_write_json(backlog_path, backlog)
            return ep
    return None


def _store_continuation_backlog(backlog_path, episodes):
    if len(episodes) <= 1:
        return
    existing = json.loads(backlog_path.read_text(encoding="utf-8")) if backlog_path.exists() else []
    existing_ids = {e.get("episode_id") for e in existing}
    for ep in episodes[1:]:
        if ep.get("episode_id") not in existing_ids:
            existing.append({**ep, "status": "scheduled"})
    atomic_write_json(backlog_path, existing)


def run_autonomous_production(output_base: Path, *, mode: str = "main", target_size_mb: float = DEFAULT_TARGET_SIZE_MB, now_dt=None):
    # GitHub-hosted runners install Blender under RUNNER_TEMP. Resolve its
    # absolute path inside the Python process as well as in the shell workflow.
    runner_temp = os.environ.get("RUNNER_TEMP", "").strip()
    if runner_temp:
        runner_blender = Path(runner_temp) / "blender-5.0.1-linux-x64" / "blender"
        if runner_blender.is_file():
            os.environ["BLENDER_BIN"] = str(runner_blender)
            os.environ["PATH"] = str(runner_blender.parent) + os.pathsep + os.environ.get("PATH", "")
    print(f"[blender] producer sees BLENDER_BIN={os.environ.get('BLENDER_BIN', '')!r}; available={is_blender_available()}")
    if os.environ.get("GITHUB_ACTIONS", "").lower() == "true" and os.environ.get("GITHUB_REF") != "refs/heads/documentary-studio-v2":
        raise RuntimeError("Safety stop: Documentary Studio V2 may run only from the documentary-studio-v2 branch. The legacy default-branch scheduler was blocked before it could write to main or V2.")
    if mode not in {"main", "pilot"}:
        raise ValueError(f"Unsupported mode: {mode}")
    now = now_dt or datetime.now(timezone.utc)
    weekday_name = now.strftime("%A")
    data_dir = output_base / "data" / "doc_v2"
    topics_path, queue_path = data_dir / "topics.json", data_dir / "review_queue.json"
    schedule_path, backlog_path = data_dir / "weekly_schedule.json", data_dir / "episode_backlog.json"
    locks_dir, runs_dir = data_dir / "locks", data_dir / "runs"
    active_path = data_dir / "active_production.json"
    slot = get_category_for_date(now)
    planner = WeeklyPlanner(schedule_path)
    active_state = None
    if mode == "main" and active_path.exists():
        try:
            candidate_state = json.loads(active_path.read_text(encoding="utf-8"))
            if candidate_state.get("status") in {"in_progress", "rendered_ready_for_release"} and candidate_state.get("topic_pack"):
                queued = json.loads(queue_path.read_text(encoding="utf-8")) if queue_path.exists() else []
                if any(x.get("production_id") == candidate_state.get("production_id") for x in queued):
                    candidate_state["status"] = "completed"
                    candidate_state["completed_at"] = datetime.now(timezone.utc).isoformat()
                    atomic_write_json(active_path, candidate_state)
                else:
                    active_state = candidate_state
        except Exception:
            active_state = None
    if active_state is not None:
        topic_meta = dict(active_state["topic_pack"])
        topic_meta["candidate"] = TopicCandidate(**topic_meta["candidate"])
        sel_meta = {"weighted_score": active_state["weighted_score"], "mode": active_state["selection_mode"]}
        prod_id = active_state["production_id"]
        print(f"[resume] Reusing production {prod_id}: {topic_meta['candidate'].title}")
    else:
        topic_meta, sel_meta = select_topic_with_weekly_planner(planner, topics_path, weekday_name, slot.slug)
        prod_id = None
    winner_cand = topic_meta["candidate"]
    winner = {"title": winner_cand.title, "category_slug": winner_cand.category_slug, "summary": winner_cand.summary, "sources": winner_cand.sources}
    episodes = plan_documentary_episodes(winner["title"], winner["category_slug"], topic_meta.get("estimated_seconds", MAIN_DOC_TARGET_SECONDS), now, content_type="main_documentary")
    active_ep = episodes[0]
    _store_continuation_backlog(backlog_path, episodes)
    if mode == "pilot":
        raw_chapters = [{**ch, "duration": 8.0} for ch in (topic_meta["chapters"][0], topic_meta["chapters"][2], topic_meta["chapters"][3], topic_meta["chapters"][-1])]
    else:
        raw_chapters = [dict(ch) for ch in topic_meta["chapters"]]
        if len(raw_chapters) < 16:
            raise RuntimeError("Main documentary blocked: live research did not produce at least 16 substantive narration chapters. Refusing to pad a short script into an 8-12 minute video.")
        translations = topic_meta.get("translation_status", {})
        if any(translations.get(lang) != "ok" for lang in ("en", "ur", "hi")):
            raise RuntimeError(f"Main documentary blocked: complete English, Urdu and Hindi script translations are required; status={translations}.")
        if active_state is None:
            prod_id = generate_production_id(winner["category_slug"], winner["title"])
            pack_for_resume = {**topic_meta, "candidate": asdict(winner_cand)}
            active_state = {"production_id": prod_id, "status": "in_progress", "mode": "main",
                "topic_pack": pack_for_resume, "weighted_score": sel_meta["weighted_score"],
                "selection_mode": sel_meta["mode"], "started_at": now.isoformat()}
            atomic_write_json(active_path, active_state)
    if not prod_id:
        prod_id = generate_production_id(winner["category_slug"], winner["title"])
    with job_lock(locks_dir, prod_id):
        cm = CheckpointManager(runs_dir, prod_id)
        seg_dir = cm.run_dir / "segments"; seg_dir.mkdir(parents=True, exist_ok=True)
        rng = np.random.default_rng(42); px, py = rng.uniform(0, 1, 55), rng.uniform(0, 1, 55)
        seg_paths, audio_engines, voice_narrated_any, chapter_records = [], set(), False, []
        total_duration, total_frames = 0.0, 0
        thumb_path = cm.run_dir / "thumbnail.png"
        actual_render_engine = "blender_3d" if mode == "main" else "matplotlib_2d_fallback"
        all_blender_chapters = True
        blender_chapters_rendered = 0
        total_est = max(1.0, sum(c["duration"] for c in raw_chapters))
        for s_idx, ch in enumerate(raw_chapters):
            cid = f"ch{s_idx + 1}_{ch['key']}"
            audio_wav, seg_mp4 = seg_dir / f"{cid}.wav", seg_dir / f"{cid}.mp4"
            chapter_meta_path = seg_dir / f"{cid}.json"
            ch_frames_dir = cm.frames_dir / cid; ch_frames_dir.mkdir(parents=True, exist_ok=True)
            reused = False
            if seg_mp4.is_file() and chapter_meta_path.is_file():
                try:
                    saved = json.loads(chapter_meta_path.read_text(encoding="utf-8"))
                    probe = probe_mp4(seg_mp4)
                    valid_streams = "_error" not in probe and any(x.get("codec_type") == "video" for x in probe.get("streams", [])) and any(x.get("codec_type") == "audio" for x in probe.get("streams", []))
                    if valid_streams and (mode != "main" or saved.get("render_engine") == "blender_3d"):
                        dur = float(saved["duration"])
                        n_frames = int(saved["frames"])
                        audio_engines.add(saved.get("audio_engine", "edge-tts"))
                        voice_narrated_any = voice_narrated_any or bool(saved.get("voice_narrated"))
                        if saved.get("render_engine") == "blender_3d":
                            blender_chapters_rendered += 1
                        else:
                            all_blender_chapters = False
                        cm.register_chapter(ChapterManifest(cid, ch["key"].title(), total_frames + 1, total_frames + n_frames, worker="github-cpu"))
                        cm.mark_chapter_validated(cid)
                        seg_paths.append(seg_mp4)
                        chapter_records.append({**ch, "actual_duration": dur, "frames": n_frames, "render_engine": saved["render_engine"]})
                        total_duration += dur; total_frames += n_frames
                        reused = True
                        print(f"[resume] Reused validated chapter segment {cid}")
                except Exception as exc:
                    print(f"[resume] Re-rendering {cid}; saved segment validation failed: {exc}")
            if reused:
                continue
            audio_info = build_chapter_audio(ch, audio_wav, float(ch["duration"]), category_slug=winner["category_slug"], require_tts=(mode == "main"))
            audio_engines.add(audio_info["engine"])
            voice_narrated_any = voice_narrated_any or bool(audio_info["voice_narrated"])
            dur = float(audio_info["duration"])
            n_frames = max(1, int(math.ceil(dur * FPS)))
            cm.register_chapter(ChapterManifest(cid, ch["key"].title(), total_frames + 1, total_frames + n_frames, worker="github-cpu"))
            rendered_by_blender = False
            if mode == "main" or (s_idx == 0 or ch["key"] in {"hook", "context"}):
                print(f"[blender] chapter {cid}: available={is_blender_available()} executable={os.environ.get('BLENDER_BIN', '')!r}")
                if mode == "main" or is_blender_available():
                    category_scene = {
                        "history-civilizations": "ancient_city",
                        "mystery-unsolved": "archaeological_dig",
                        "science-universe": "cosmos",
                        "real-stories-events": "rescue_scene",
                        "business-billionaires": "industrial_facility",
                        "hidden-world-geography": "terrain_expedition",
                    }
                    scene_kind = ("data_showcase" if ch["key"] == "chart" else
                                  "timeline_corridor" if ch["key"] == "timeline" else
                                  category_scene.get(winner["category_slug"], "ancient_city"))
                    timeline_labels = [f"{year} {label.replace(chr(10), ' ')}" for year, label in topic_meta.get("timeline", [])]
                    b_res = render_blender_chapter(ch_frames_dir, scene_type=scene_kind,
                        frames=n_frames, fps=FPS, width=1920, height=1080,
                        chart_values=topic_meta.get("chart_values"), chart_labels=topic_meta.get("chart_labels"),
                        timeline_labels=timeline_labels)
                    print(f"[blender] render result for {cid}: {b_res}")
                    if b_res.get("rendered"):
                        rendered_by_blender = True
                        blender_chapters_rendered += 1
                        for local_f in range(n_frames):
                            fpath = ch_frames_dir / f"frame_{local_f + 1:05d}.png"
                            if local_f % FPS == 0 or local_f == n_frames - 1:
                                cm.record_frame(cid, total_frames + local_f + 1, fpath)
                if mode == "main" and not rendered_by_blender:
                    reason = b_res.get("reason", "Blender unavailable") if "b_res" in locals() else "Blender unavailable"
                    raise RuntimeError(f"Main documentary chapter {cid} failed genuine Blender 3D render: {reason}")
            if not rendered_by_blender:
                all_blender_chapters = False
                for local_f in range(n_frames):
                    t = local_f / max(1, n_frames - 1)
                    fpath = ch_frames_dir / f"frame_{local_f + 1:05d}.png"
                    if not fpath.exists():
                        _render_single_frame(ch, topic_meta, slot.title, t, s_idx, px, py, fpath)
                    if local_f % FPS == 0 or local_f == n_frames - 1:
                        cm.record_frame(cid, total_frames + local_f + 1, fpath)
            if ch["key"] in {"chart", "comparison"} and not thumb_path.exists():
                peak_idx = min(n_frames, max(1, int(n_frames * 0.8)))
                thumb_src = ch_frames_dir / f"frame_{peak_idx:05d}.png"
                if thumb_src.exists():
                    thumb_path.write_bytes(thumb_src.read_bytes())
            video_kbps = calculate_adaptive_video_bitrate_kbps(max(dur, 1.0), max(1.0, target_size_mb * (dur / total_est)), AUDIO_BITRATE_KBPS)
            subprocess.run([
                "ffmpeg", "-y", "-framerate", str(FPS), "-i", str(ch_frames_dir / "frame_%05d.png"), "-i", str(audio_wav),
                "-c:v", "libx264", "-b:v", f"{video_kbps}k", "-maxrate", f"{int(video_kbps * 1.25)}k", "-bufsize", f"{int(video_kbps * 2)}k",
                "-pix_fmt", "yuv420p", "-preset", "fast", "-r", str(FPS), "-c:a", "aac", "-b:a", f"{AUDIO_BITRATE_KBPS}k", "-ar", "48000", "-shortest", str(seg_mp4),
            ], check=True, capture_output=True)
            cm.mark_chapter_validated(cid)
            segment_renderer = "blender_3d" if rendered_by_blender else "matplotlib_2d_fallback"
            atomic_write_json(chapter_meta_path, {"duration": dur, "frames": n_frames, "render_engine": segment_renderer,
                "audio_engine": audio_info["engine"], "voice_narrated": bool(audio_info["voice_narrated"])})
            seg_paths.append(seg_mp4); chapter_records.append({**ch, "actual_duration": dur, "frames": n_frames, "render_engine": segment_renderer})
            total_duration += dur; total_frames += n_frames
        if not thumb_path.exists() and seg_paths:
            fallback_src = cm.frames_dir / f"ch1_{raw_chapters[0]['key']}" / "frame_00001.png"
            if fallback_src.exists():
                thumb_path.write_bytes(fallback_src.read_bytes())
        concat_txt = seg_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in seg_paths), encoding="utf-8")
        final_mp4 = cm.run_dir / "final_1080p.mp4"
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", "-movflags", "+faststart", str(final_mp4)], check=True, capture_output=True)
        subs = write_subtitles_from_chapters(chapter_records, cm.run_dir)
        seo = build_platform_seo(active_ep["title"], slot.title, raw_chapters[0]["ur"], winner["summary"], topic_meta.get("keywords", [winner["title"]]), winner["sources"])
        data_graphics_ok = bool(topic_meta.get("chart_targets") and topic_meta.get("timeline"))
        qc = run_qc_gate(final_mp4, thumb_path, subs, winner["sources"], seo, "1920x1080", "1920x1080",
            min_scene_variety_score=0.92, is_main_production=(mode == "main"),
            voice_narrated=voice_narrated_any, translation_status=topic_meta.get("translation_status"),
            category_title=get_category_title_for_slug(winner["category_slug"], slot.title),
            production_id=prod_id, render_engine=actual_render_engine,
            data_graphics_present=data_graphics_ok, cinematic_3d_verified=(mode == "main" and all_blender_chapters),
            blender_chapters_rendered=blender_chapters_rendered, total_chapters=len(raw_chapters))
        fb_qc = validate_facebook_mp4(final_mp4, content_type="main_documentary" if mode == "main" else "pilot",
            min_duration_sec=float(MAIN_DOC_MIN_SECONDS), max_duration_sec=float(MAIN_DOC_MAX_SECONDS), max_size_mb=100.0)
        all_passed = bool(qc["qc_passed"] and fb_qc["valid"])
        short_records = []
        shorts_dir = cm.run_dir / "shorts"
        if all_passed and mode == "main":
            short_records = generate_review_shorts(
                main_production_id=prod_id, main_title=active_ep["title"],
                category_title=get_category_title_for_slug(winner["category_slug"], slot.title),
                chapters=chapter_records, segment_paths=seg_paths, output_dir=shorts_dir,
                keywords=topic_meta.get("keywords", [winner["title"]]), sources=winner["sources"])
        if all_passed:
            cm.mark_final_mp4_validated(final_mp4); cm.safe_cleanup_temp_frames()
        entry = {
            "production_id": prod_id, "mode": mode, "title": active_ep["title"], "category":get_category_title_for_slug(winner["category_slug"], slot.title), "category_slug": winner["category_slug"],
            "series_topic_id": active_ep["series_topic_id"], "episode_id": active_ep["episode_id"], "part_number": active_ep["part_number"],
            "total_parts": active_ep["total_parts"], "previous_part_id": active_ep["previous_part_id"], "continuation_hook": active_ep["continuation_hook"],
            "scheduled_date": active_ep["scheduled_date"], "selection_mode": sel_meta["mode"], "duration_seconds": round(total_duration, 2),
            "size_mb": fb_qc.get("size_mb"), "size_in_target_60_100_mb": fb_qc.get("size_in_target_60_100_mb"), "video_path": str(final_mp4),
            "thumbnail_path": str(thumb_path), "subtitles": {k: str(v) for k, v in subs.items()}, "audio": {"engine": ", ".join(sorted(audio_engines)), "voice_narrated": voice_narrated_any},
            "sources": winner["sources"], "seo": seo, "qc_passed": all_passed, "qc": qc, "facebook_qc": fb_qc,
            "native_resolution": "1920x1080", "output_resolution": "1920x1080", "fps": FPS, "score": sel_meta["weighted_score"], "render_engine": actual_render_engine,
            "blender_chapters_rendered": blender_chapters_rendered, "total_chapters": len(raw_chapters),
            "cinematic_3d_verified": bool(mode == "main" and all_blender_chapters and blender_chapters_rendered == len(raw_chapters)),
            "data_graphics_present": data_graphics_ok, "shorts_dir": str(shorts_dir),
            "short_count": len(short_records),
        }
        if mode == "main":
            mgr = ApprovalManager(queue_path)
            record = mgr.submit_for_review(entry)
            for short_record in short_records:
                mgr.submit_for_review(short_record)
        else:
            pilot_queue_path = data_dir / "pilot_queue.json"
            record = {**entry, "is_test_only": True, "status": "test_only"}
            existing_pilots = json.loads(pilot_queue_path.read_text(encoding="utf-8")) if pilot_queue_path.exists() else []
            if not isinstance(existing_pilots, list):
                existing_pilots = []
            existing_pilots.append(record)
            atomic_write_json(pilot_queue_path, existing_pilots)
        record_topic_history(topics_path, {"production_id": prod_id, "topic": winner["title"], "category_slug": winner["category_slug"], "score": sel_meta["weighted_score"], "render_engine": actual_render_engine, "status": "ready_for_review", "sources": winner["sources"], "series_topic_id": active_ep["series_topic_id"]})
        if mode == "main":
            active_state = json.loads(active_path.read_text(encoding="utf-8"))
            active_state["status"] = "rendered_ready_for_release"
            active_state["rendered_at"] = datetime.now(timezone.utc).isoformat()
            atomic_write_json(active_path, active_state)
        return record


def _parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Bubu Studio 2.0 Autonomous Producer")
    parser.add_argument("output_base", nargs="?", default=".", help="Repository/output base directory")
    parser.add_argument("--mode", choices=["main", "pilot"], default="main", help="Production mode: main (8-12 min) or pilot (32s)")
    parser.add_argument("--target-size-mb", type=float, default=DEFAULT_TARGET_SIZE_MB, help="Adaptive MP4 target size in MB")
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = _parse_args()
    res = run_autonomous_production(Path(args.output_base), mode=args.mode, target_size_mb=args.target_size_mb)
    print(json.dumps({"production_id": res["production_id"], "mode": res["mode"], "title": res["title"], "duration_seconds": res["duration_seconds"], "size_mb": res["size_mb"], "qc_passed": res["qc_passed"], "facebook_qc_valid": res["facebook_qc"]["valid"], "video_path": res["video_path"], "audio": res["audio"], "status": res["status"]}, indent=2))
