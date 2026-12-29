"""The team meeting says only what the studio's files say."""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from documentary_v2 import packs, team

NOW = datetime(2026, 12, 28, 9, 0, tzinfo=timezone.utc)
DATA = Path("data/doc_v2")
FACTS = {"running": None, "stage": None, "steps_done": None, "next_topic": "Mohenjo-daro", "next_is_today": True, "scripts_ready": 15, "waiting": 0, "posted_24h": 19, "next_post": "2026-12-28T10:30:00+00:00", "posts_coming": 18, "views": {"youtube": 38}, "best": None, "needs_owner": 0}


class TeamTest(unittest.TestCase):
    def files(self, **given):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); d = Path(tmp.name); (d / "packs").symlink_to((DATA / "packs").resolve())
        for name, rows in given.items(): (d / f"{name}.json").write_text(json.dumps(rows))
        return d

    def text(self, day=1, **change): return " ".join(x[1] for x in team.script({**FACTS, **change}, day))

    def test_the_team_names_the_film_that_will_really_be_made(self):
        f = team.facts(self.files(), NOW)
        self.assertEqual(f["next_topic"], "D. B. Cooper", "Monday evening makes the film for Tuesday, the day of mysteries"); self.assertTrue(f["next_is_today"]); self.assertIsNone(f["running"])

    def test_only_posts_that_went_out_are_counted(self):
        row = lambda status, hours: {"status": status, "platform": "tiktok", "publish_at": (NOW + timedelta(hours=hours)).isoformat()}
        f = team.facts(self.files(publish_log=[row("published", -2), row("published", -30), row("scheduled", -1), row("scheduled", 3), row("withdrawn", 1)]), NOW)
        self.assertEqual((f["posted_24h"], f["posts_coming"], f["next_post"]), (1, 1, (NOW + timedelta(hours=3)).isoformat()))

    def test_a_missing_number_is_never_zero(self):
        f = team.facts(self.files(performance=[{"platform": "youtube", "views": None, "title": "x"}]), NOW); self.assertEqual(f["views"], {}); self.assertIsNone(f["best"])
        said = self.text(views={}); self.assertIn("number abhi mujhe mile nahi", said); self.assertNotRegex(said, r"\b0 views")

    def test_a_film_in_the_making_is_told_with_its_step(self):
        film = {"status": "running", "title": "Angkor: A City", "started_at": NOW.isoformat(), "stages": {"research": {"status": "done"}, "render": {"status": "running"}}}
        f = team.facts(self.files(production_status=[film]), NOW); self.assertEqual((f["running"], f["stage"], f["steps_done"]), ("Angkor", "render", 1))
        self.assertIn("Angkor ki film ban rahi hai. 10 mein se 1", " ".join(x[1] for x in team.script(f, 1)))

    def test_waiting_videos_end_the_meeting(self):
        self.assertIn("9 videos aap ke Approve", self.text(waiting=9)); self.assertIn("1 video aap ke Approve ka intezar kar rahi hai.", self.text(waiting=1)); self.assertIn("koi kaam baqi nahi", self.text())

    def test_every_line_has_a_worker_and_a_voice_text_without_figures(self):
        for day in range(30):
            for who, ro, hi in team.script({**FACTS, "waiting": day % 3, "views": {"youtube": 38, "tiktok": 7061}}, day): self.assertIn(who, team.WORKERS); self.assertTrue(re.search("[ऀ-ॿ]", hi)); self.assertFalse(re.search("[ऀ-ॿ]", ro)); self.assertNotRegex(hi, r"\d")

    def test_times_are_said_as_people_say_them(self):
        t = lambda h, m: team.clock(datetime(2026, 12, 28, h, m, tzinfo=timezone(timedelta(hours=5))))[0]
        self.assertEqual([t(20, 30), t(13, 30), t(18, 0), t(0, 0), t(8, 50)], ["raat sadhe 8 bajay", "dopahar dedh bajay", "shaam 6 bajay", "raat 12 bajay", "subah 9 bajay"])

    def test_a_script_with_an_unknown_category_is_refused(self):
        p = packs.load_all(DATA / "packs")[0]; self.assertEqual(packs.validate(p), []); self.assertIn("unknown category hidden-world", packs.validate({**p, "category_slug": "hidden-world"}))


if __name__ == "__main__":
    unittest.main()
