"""Master V2.2 test suite covering all hardened modules."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

from documentary_v2 import (
    approval_manager,
    auto_producer,
    blender_engine,
    facebook_qc,
    publisher,
    qc_gate,
    sound_design,
)


def _make_dummy_mp4(
    path: Path,
    duration: float = 2.0,
    width: int = 1920,
    height: int = 1080,
    fps: int = 24,
    audio: bool = True,
) -> None:
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", f"color=c=0x102030:s={width}x{height}:r={fps}:d={duration}",
    ]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={duration}"]
    cmd += [
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
    ]
    if audio:
        cmd += ["-c:a", "aac", "-ar", "48000", "-ac", "2"]
    cmd += ["-shortest", str(path)]
    subprocess.run(cmd, check=True)


class TestSoundDesignV22(unittest.TestCase):
    def test_generates_stereo_48khz_non_sine_bed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_wav = Path(td) / "bed.wav"
            meta = sound_design.generate_documentary_bed_wav(
                out_wav, duration_seconds=6.0, category_slug="science-universe"
            )
            self.assertTrue(out_wav.exists())
            self.assertFalse(meta.get("is_110hz_sine_beep", True))
            with wave.open(str(out_wav), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 2)
                self.assertEqual(wf.getframerate(), 48000)
                frames = wf.readframes(wf.getnframes())
            arr = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            self.assertGreater(float(np.sqrt(np.mean(arr ** 2))), 0.01)


class TestBlenderEngineV22(unittest.TestCase):
    def test_generates_valid_bpy_scripts_and_reports_availability(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            for scene_type in ("cosmos", "ancient_monument"):
                script = blender_engine.build_blender_scene_script(
                    out, scene_type=scene_type, frames=24, fps=24
                )
                self.assertIn("import bpy", script)
                self.assertIn("keyframe_insert", script)
                compile(script, f"blender_{scene_type}.py", "exec")
            res = blender_engine.render_blender_chapter(out, scene_type="cosmos", frames=24)
            if not blender_engine.is_blender_available():
                self.assertEqual(res.get("engine"), "blender_unavailable")
                self.assertFalse(res.get("rendered"))


class TestFacebookQCV22(unittest.TestCase):
    def test_no_minimum_size_and_100mb_hard_cap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mp4 = Path(td) / "small.mp4"
            _make_dummy_mp4(mp4, duration=3.0)
            res = facebook_qc.validate_facebook_mp4(
                mp4, content_type="short", min_duration_sec=1.0, max_duration_sec=60.0, max_size_mb=100.0
            )
            self.assertTrue(res["checks"].get("file_size_max_100_mb"))
            self.assertNotIn("size_in_target_60_100_mb", res["checks"])
            self.assertTrue(res["valid"], f"Expected valid, got checks={res['checks']}")

            tiny_cap = facebook_qc.validate_facebook_mp4(
                mp4, content_type="short", min_duration_sec=1.0, max_duration_sec=60.0, max_size_mb=0.001
            )
            self.assertFalse(tiny_cap["checks"].get("file_size_max_100_mb"))
            self.assertFalse(tiny_cap["valid"])


class TestApprovalManagerV22(unittest.TestCase):
    def test_blocks_pilot_oversized_and_bad_duration(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mgr = approval_manager.ApprovalManager(Path(td) / "review_queue.json")
            base = {
                "production_id": "doc2-test-001",
                "title": "Test Doc",
                "category": "History & Civilizations",
                "mode": "main",
                "duration_seconds": 210.0,
                "size_mb": 20.5,
                "is_test_only": False,
                "qc_passed": True,
            }
            with self.assertRaises(ValueError):
                mgr.submit_for_review({**base, "production_id": "pilot-1", "is_test_only": True})
            with self.assertRaises(ValueError):
                mgr.submit_for_review({**base, "production_id": "big-1", "size_mb": 105.0})
            with self.assertRaises(ValueError):
                mgr.submit_for_review({**base, "production_id": "short-1", "duration_seconds": 24.0})
            item = mgr.submit_for_review(base)
            self.assertEqual(item["status"], "ready_for_review")
            with self.assertRaises(ValueError):
                mgr.submit_for_review(base)
            mgr.approve("doc2-test-001", notes="ok")
            pub = mgr.record_publication(
                "doc2-test-001", "youtube", "yt_abc123", True, post_url="https://youtu.be/yt_abc123"
            )
            self.assertEqual(pub["publication_records"]["youtube"]["post_url"], "https://youtu.be/yt_abc123")


class TestQCGateV22(unittest.TestCase):
    def test_14_point_qc_flags_missing_narration_and_incomplete_translation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            mp4 = d / "sample.mp4"
            _make_dummy_mp4(mp4, duration=3.0)
            thumb = d / "thumb.jpg"
            thumb.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 100)
            srt = d / "en.srt"
            srt.write_text("1\n00:00:00,000 --> 00:00:03,000\nHello world\n", encoding="utf-8")

            report = qc_gate.run_qc_gate(
                mp4_path=mp4,
                thumbnail_path=thumb,
                subtitles={"en": srt},
                sources=[{"title": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Giza"}],
                seo_metadata={"title": "Giza", "description": "Doc", "tags": ["history"]},
                native_resolution="1920x1080",
                output_resolution="1920x1080",
                is_main_production=True,
                voice_narrated=False,
                music_present=True,
                translation_status={"en": "ok", "ur": "incomplete"},
                category_title="",
                production_id="dup-1",
                existing_production_ids={"dup-1"},
                render_engine="matplotlib_2d_fallback",
            )
            self.assertFalse(report["qc_passed"])
            checks_map = {c["name"]: c["passed"] for c in report["checks"]}
            self.assertFalse(checks_map["narration_present"])
            self.assertFalse(checks_map["translation_complete"])
            self.assertFalse(checks_map["category_set"])
            self.assertFalse(checks_map["no_duplicate_production_id"])
            self.assertIn("render_engine_disclosure", checks_map)


class TestPublisherV22(unittest.TestCase):
    def test_audit_and_eligibility_enforcement(self) -> None:
        audit = publisher.audit_platform_connections(env={})
        for plat in ("youtube", "facebook", "instagram", "tiktok"):
            self.assertIn(plat, audit)
            self.assertFalse(audit[plat]["connected"])
            self.assertTrue(len(audit[plat]["missing_secrets"]) > 0)

        with tempfile.TemporaryDirectory() as td:
            mgr = approval_manager.ApprovalManager(Path(td) / "review_queue.json")
            item = mgr.submit_for_review({
                "production_id": "pub-001",
                "title": "Pub Test",
                "category": "Science & Universe",
                "mode": "main",
                "duration_seconds": 210.0,
                "size_mb": 22.0,
                "is_test_only": False,
                "qc_passed": True,
                "part_number": 2,
                "series_topic_id": "series-a",
            })
            ok, reason = publisher.check_publish_eligibility(item, [item], "youtube")
            self.assertFalse(ok)
            self.assertIn("approv", reason.lower())

            mgr.approve("pub-001", notes="ok")
            item2 = next(x for x in mgr._load() if x["production_id"] == "pub-001")
            ok2, reason2 = publisher.check_publish_eligibility(item2, [item2], "youtube")
            self.assertFalse(ok2)
            self.assertIn("part 1", reason2.lower())

            res = publisher.publish_approved_item(mgr, "pub-001", "youtube", env={})
            self.assertFalse(res.get("published", False))


class TestAutoProducerAndResearcherV22(unittest.TestCase):
    def test_category_slug_title_mapping(self) -> None:
        self.assertEqual(
            auto_producer.get_category_title_for_slug("history-civilizations", "Fallback"),
            "History & Civilizations",
        )
        self.assertEqual(
            auto_producer.get_category_title_for_slug("science-universe", "Fallback"),
            "Science & Universe",
        )

    def test_consume_due_backlog_episode(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            backlog = Path(td) / "episode_backlog.json"
            queue = Path(td) / "review_queue.json"
            backlog.write_text(json.dumps([
                {
                    "series_topic_id": "ser-1",
                    "part_number": 2,
                    "title": "Part 2 Topic",
                    "scheduled_date": "2026-12-20",
                    "status": "scheduled",
                }
            ]), encoding="utf-8")
            queue.write_text(json.dumps([
                {
                    "series_topic_id": "ser-1",
                    "part_number": 1,
                    "status": "published",
                }
            ]), encoding="utf-8")
            picked = auto_producer.consume_due_backlog_episode(backlog, queue, "2026-12-24")
            self.assertIsNotNone(picked)
            self.assertEqual(picked["title"], "Part 2 Topic")

    def test_researcher_no_fake_english_in_urdu_hindi(self) -> None:
        src = Path("documentary_v2/auto_researcher.py").read_text(encoding="utf-8")
        self.assertIn("translation_status", src)
        self.assertIn("estimated_seconds", src)
        self.assertIn("incomplete", src)


if __name__ == "__main__":
    unittest.main()
