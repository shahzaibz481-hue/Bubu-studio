"""Unit tests for auto_producer.py V2.1 integration (WeeklyPlanner, EpisodePlanner, Subtitles, CLI)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from documentary_v2.auto_producer import (
    TOPIC_BANK,
    _parse_args,
    _store_continuation_backlog,
    select_topic_with_weekly_planner,
    write_subtitles_from_chapters,
)
from documentary_v2.weekly_planner import WeeklyPlanner


class TestAutoProducerV21(unittest.TestCase):
    def test_legacy_topic_bank_is_not_longform_eligible(self) -> None:
        self.assertGreaterEqual(len(TOPIC_BANK), 3)
        for item in TOPIC_BANK:
            cand = item["candidate"]
            self.assertGreaterEqual(len(cand.sources), 2)
            for src in cand.sources:
                self.assertTrue(src["url"].startswith("https://"))
            chapters = item["chapters"]
            self.assertEqual(len(chapters), 7)
            total_sec = sum(c["duration"] for c in chapters)
            self.assertEqual(total_sec, 210.0)
            for ch in chapters:
                self.assertTrue(ch["ur"].strip())
                self.assertTrue(ch["en"].strip())
                self.assertTrue(ch["hi"].strip())

    def test_weekly_planner_owner_override_takes_precedence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            sched_path = td / "weekly_schedule.json"
            topics_path = td / "topics.json"
            planner = WeeklyPlanner(sched_path)
            planner.update_day(
                "Wednesday",
                manual_topic="Great Pyramid",
                status="locked",
            )
            chosen, meta = select_topic_with_weekly_planner(
                planner, topics_path, "Wednesday", "science-universe"
            )
            self.assertEqual(meta["mode"], "owner_override")
            self.assertIn("Great Pyramid", chosen["candidate"].title)

    def test_weekly_planner_avoid_list_excludes_topic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            sched_path = td / "weekly_schedule.json"
            topics_path = td / "topics.json"
            planner = WeeklyPlanner(sched_path)
            planner.add_avoid_topic("Mohenjo-daro")
            chosen, meta = select_topic_with_weekly_planner(
                planner, topics_path, "Monday", "history-civilizations", allow_live_research=False
            )
            self.assertNotIn("Mohenjo-daro", chosen["candidate"].title)
            self.assertIn("Great Pyramid", chosen["candidate"].title)
            self.assertEqual(meta["mode"], "ai_research")

    def test_store_continuation_backlog_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bp = Path(tmp) / "episode_backlog.json"
            episodes = [
                {"episode_id": "s1-p1", "part_number": 1},
                {"episode_id": "s1-p2", "part_number": 2},
                {"episode_id": "s1-p3", "part_number": 3},
            ]
            _store_continuation_backlog(bp, episodes)
            _store_continuation_backlog(bp, episodes)
            saved = json.loads(bp.read_text(encoding="utf-8"))
            self.assertEqual(len(saved), 2)
            self.assertEqual([e["episode_id"] for e in saved], ["s1-p2", "s1-p3"])
            self.assertEqual(saved[0]["status"], "scheduled")

    def test_write_subtitles_from_chapters_exact_timestamps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            chapters = [
                {"actual_duration": 30.0, "ur": "پہلا باب", "en": "Chapter one", "hi": "अध्याय एक"},
                {"actual_duration": 32.5, "ur": "دوسرا باب", "en": "Chapter two", "hi": "अध्याय दो"},
            ]
            subs = write_subtitles_from_chapters(chapters, out)
            for key in ("ur_srt", "ur_vtt", "en_vtt", "hi_vtt"):
                self.assertTrue(subs[key].exists())
            ur_vtt = subs["ur_vtt"].read_text(encoding="utf-8")
            self.assertIn("00:00:00.000 --> 00:00:30.000", ur_vtt)
            self.assertIn("00:00:30.000 --> 00:01:02.500", ur_vtt)
            self.assertIn("دوسرا باب", ur_vtt)

    def test_cli_parse_args_modes(self) -> None:
        default_args = _parse_args([])
        self.assertEqual(default_args.mode, "main")
        self.assertEqual(default_args.target_size_mb, 80.0)

        pilot_args = _parse_args([".", "--mode", "pilot", "--target-size-mb", "15"])
        self.assertEqual(pilot_args.mode, "pilot")
        self.assertEqual(pilot_args.target_size_mb, 15.0)


if __name__ == "__main__":
    unittest.main()
