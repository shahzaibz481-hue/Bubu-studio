from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from documentary_v2.qc_gate import run_qc_gate
from documentary_v2.approval_manager import ApprovalManager
from documentary_v2.auto_researcher import build_topic_pack_from_article, _related_title_matches_topic


class StrictQCAndApprovalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mp4 = self.root / "final.mp4"
        self.mp4.write_bytes(b"x" * 4096)
        self.thumb = self.root / "thumb.png"
        self.thumb.write_bytes(b"png")
        self.subs = {}
        for key in ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt"):
            p = self.root / key
            p.write_text("subtitle", encoding="utf-8")
            self.subs[key] = p
        self.sources = [
            {"title": "NASA", "url": "https://www.nasa.gov/"},
            {"title": "Britannica", "url": "https://www.britannica.com/"},
        ]
        self.seo = {"youtube": {"title": "Documentary", "description": "Verified description"}}
        self.probe = {"format": {"duration": "540.0"}, "streams": [
            {"codec_type": "video", "width": 1920, "height": 1080, "r_frame_rate": "24/1"},
            {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000"},
        ]}

    def tearDown(self):
        self.tmp.cleanup()

    def run_qc(self, duration="540.0", renderer="blender_3d", chapters=18, total=18, verified=True, graphics=True):
        probe = dict(self.probe)
        probe["format"] = {"duration": duration}
        with patch("documentary_v2.qc_gate.probe_media", return_value=probe):
            return run_qc_gate(
                self.mp4, self.thumb, self.subs, self.sources, self.seo,
                "1920x1080", "1920x1080", is_main_production=True,
                voice_narrated=True, music_present=True, category_title="Science",
                production_id="doc-test-1", render_engine=renderer,
                data_graphics_present=graphics, cinematic_3d_verified=verified,
                blender_chapters_rendered=chapters, total_chapters=total,
            )

    def test_research_pack_builds_longform_chapters_from_article_facts(self):
        sentences = []
        years = ["1200 BCE", "800 BCE", "400 BCE", "100 CE"]
        for i in range(36):
            year = years[i] if i < 4 else f"{1500 + i} CE"
            sentences.append(
                f"In {year}, the documented project recorded {20 + i} measured units and a major engineering change. "
                f"Researchers describe the process, its materials, the regional context, and the evidence preserved in the historical record."
            )
        article = {
            "title": "Test Historical Engineering",
            "url": "https://en.wikipedia.org/wiki/Test_Historical_Engineering",
            "sources": [
                {"title": "Wikipedia", "url": "https://en.wikipedia.org/wiki/Test_Historical_Engineering"},
                {"title": "UNESCO", "url": "https://whc.unesco.org/en/list/123/"},
            ],
            "extract": " ".join(sentences),
        }
        pack = build_topic_pack_from_article(article, "history-civilizations", translate_online=False)
        self.assertIsNotNone(pack)
        self.assertGreaterEqual(len(pack["chapters"]), 16)
        self.assertEqual(pack["estimated_seconds"], 540)
        self.assertGreaterEqual(len(pack["timeline"]), 4)
        self.assertGreaterEqual(len(pack["chart_values"]), 4)

    def test_related_research_rejects_unrelated_articles(self):
        primary = "The Cola wars are the rivalry between Coca-Cola and PepsiCo in soft drink marketing."
        self.assertTrue(_related_title_matches_topic("Cola wars", primary, "Pepsi Challenge"))
        self.assertTrue(_related_title_matches_topic("Cola wars", primary, "New Coke"))
        self.assertFalse(_related_title_matches_topic("Cola wars", primary, "History of Georgia (U.S. state)"))
        self.assertFalse(_related_title_matches_topic("Cola wars", primary, "Gaza war protests"))

    def test_210_second_main_is_blocked(self):
        result = self.run_qc(duration="210.0")
        self.assertFalse(result["qc_passed"])
        self.assertIn("duration_8_to_12_min", [c["name"] for c in result["checks"] if not c["passed"]])

    def test_2d_fallback_is_blocked(self):
        result = self.run_qc(renderer="matplotlib_2d_fallback")
        self.assertFalse(result["qc_passed"])

    def test_incomplete_blender_chapters_are_blocked(self):
        result = self.run_qc(chapters=17, total=18)
        self.assertFalse(result["qc_passed"])

    def test_complete_longform_3d_qc_passes(self):
        result = self.run_qc()
        self.assertTrue(result["qc_passed"], result["checks"])

    def test_approval_persists_and_never_enables_publishing(self):
        queue = self.root / "review_queue.json"
        mgr = ApprovalManager(queue)
        item = {
            "production_id": "doc-test-2", "mode": "main", "qc_passed": True,
            "duration_seconds": 540, "size_mb": 20, "render_engine": "blender_3d",
            "qc": {"cinematic_3d_verified": True, "data_graphics_present": True},
        }
        mgr.submit_for_review(item)
        approved = mgr.approve("doc-test-2", reviewer="owner")
        self.assertEqual(approved["status"], "approved")
        self.assertTrue(approved["locked"])
        self.assertFalse(approved["publishing_enabled"])
        self.assertFalse(approved["publishing_triggered"])
        log = json.loads((self.root / "decision_log.json").read_text(encoding="utf-8"))
        self.assertEqual(log[0]["action"], "approve")

    def test_short_or_2d_submission_is_rejected(self):
        mgr = ApprovalManager(self.root / "review_queue.json")
        bad = {"production_id": "bad", "mode": "main", "qc_passed": True,
               "duration_seconds": 210, "size_mb": 20, "render_engine": "blender_3d",
               "qc": {"cinematic_3d_verified": True, "data_graphics_present": True}}
        with self.assertRaises(ValueError):
            mgr.submit_for_review(bad)

    def test_vertical_short_can_be_approved_without_publishing(self):
        mgr = ApprovalManager(self.root / "review_queue.json")
        item = {
            "production_id": "doc-test-short-1", "mode": "short", "qc_passed": True,
            "duration_seconds": 32, "size_mb": 5, "render_engine": "blender_3d",
            "output_resolution": "1080x1920", "qc": {},
        }
        mgr.submit_for_review(item)
        approved = mgr.approve("doc-test-short-1", reviewer="owner")
        self.assertEqual(approved["status"], "approved")
        self.assertFalse(approved["publishing_enabled"])
        self.assertFalse(approved["publishing_triggered"])

    def test_revision_creates_traceable_task(self):
        mgr = ApprovalManager(self.root / "review_queue.json")
        item = {"production_id": "doc-test-3", "mode": "main", "qc_passed": True,
                "duration_seconds": 540, "size_mb": 20, "render_engine": "blender_3d",
                "qc": {"cinematic_3d_verified": True, "data_graphics_present": True}}
        mgr.submit_for_review(item)
        result = mgr.request_revision("doc-test-3", reviewer="owner", feedback="Improve the data scene.")
        self.assertEqual(result["status"], "revision_requested")
        tasks = json.loads((self.root / "revision_tasks.json").read_text(encoding="utf-8"))
        self.assertEqual(tasks[0]["production_id"], "doc-test-3")


if __name__ == "__main__":
    unittest.main()
