"""Sunday's long film: length, parts, and drawing by day without touching the daily film."""
import json
import re
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from documentary_v2 import auto_producer as A, caretaker as C, packs, parts, storyboard as B
from tests.test_doc_v2_production import PACKS, fake_voice

DAY = [p for p in PACKS if not p.get("long")]; at = lambda d, h: datetime(2026, 12, d, h, tzinfo=timezone.utc)
LONG = {**DAY[0], "id": "long-test", "long": True, "subject": "A Long Test", "title_en": "A Long Test Film", "chapters": [c for p in DAY[:2] for c in p["chapters"]] + DAY[2]["chapters"][:4], "sources": [s for p in DAY[:3] for s in p["sources"]], "facts": DAY[0]["facts"]}


class Long(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); (self.d / "packs").mkdir(); self.addCleanup(self.t.cleanup)
        for p in [DAY[0], LONG]: (self.d / "packs" / f"{p['id']}.json").write_text(json.dumps(p))
    def rows(self, *r): (self.d / "production_status.json").write_text(json.dumps(list(r)))
    row = staticmethod(lambda status, when, long=True: {"production_id": "x", "pack_id": "long-test", "status": status, "started_at": when.isoformat(), "updated_at": when.isoformat(), "attempts": 1, "stages": {}, "log": [], **({"long": True} if long else {})})

    def test_ten_minutes_and_parts_of_a_natural_length(self):
        with tempfile.TemporaryDirectory() as t: v = A.storyboard_all(LONG, Path(t), fake_voice(3.0))[0]
        self.assertTrue(480 <= v["duration"] <= 720, v["duration"]); cut = parts.long_points(v); self.assertTrue(all(16 <= b - a <= 59 for a, b in zip(cut, cut[1:])), cut); self.assertEqual(cut[-1], v["duration"])
        self.assertIn("YouTube", B.end_card({"mode": "clip", "part": 6, "parts": 6, "whole": True, "next": ""})[0])

    def test_the_daily_film_never_takes_the_long_script(self):
        day = {"category_slug": LONG["category_slug"]}; self.assertFalse(A.next_ready_pack(self.d, day).get("long")); self.assertEqual(A.next_ready_pack(self.d, day, long=True)["id"], "long-test")

    def test_one_long_film_a_week_and_it_is_sundays_film(self):
        self.assertTrue(A.long_work(self.d, at(29, 5))); self.rows(self.row("running", at(29, 5))); self.assertTrue(A.long_work(self.d, at(30, 5))); self.assertFalse(A.started_today(self.d, at(29, 14)))
        self.rows(self.row("completed", at(31, 5))); self.assertFalse(A.long_work(self.d, at(31, 9))); sunday = datetime(2027, 1, 3, 14, tzinfo=timezone.utc)
        self.assertTrue(A.started_today(self.d, sunday)); self.assertFalse(A.started_today(self.d, sunday - timedelta(days=1)))

    def test_it_is_drawn_by_day_only(self):
        self.assertGreater(A.slices_today(self.d, at(29, 3)), 0); self.assertEqual(A.slices_today(self.d, at(29, 12)), 0); self.assertEqual(A.slices_today(self.d, at(29, 3)) % 18, 0)
        look = lambda h, busy=None: [i for w, i in C.look(self.d, at(29, h), busy or {})["start"] if w == C.PIPELINE]
        self.assertIn({"long": "true"}, look(4)); self.assertNotIn({"long": "true"}, look(12)); self.assertEqual(look(4, {C.PIPELINE: 1}), [])
        self.rows(self.row("running", at(29, 4))); self.assertEqual(look(15), [{"scheduled": "true"}], "a waiting long film must not start in place of the daily one")

    def test_the_plan_keeps_the_two_apart(self):
        self.rows(self.row("running", at(29, 4))); out = {}
        class Now(datetime):
            @classmethod
            def now(cls, tz=None): return at(29, 14)
        with patch.object(A, "DATA", self.d), patch.object(A, "datetime", Now), patch.object(A, "with_state", lambda f, m: f()), patch.object(A, "output", lambda **k: out.update(k) or 0), patch.object(A.packs, "validate", side_effect=lambda p: ["stop here"]), self.assertRaises(SystemExit): A.cmd_plan(types.SimpleNamespace(work=str(self.d / "w"), pack="", scheduled=True, long=True))
        flow = Path(".github/workflows/doc-v2-daily-pipeline.yml").read_text(); self.assertIn("--long", flow); self.assertRegex(flow, re.compile(r"resume:.*long != 'true'", re.S))


if __name__ == "__main__": unittest.main()
