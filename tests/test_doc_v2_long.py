"""Sunday's long film: length, parts, and drawing by day without touching the daily film."""
import json
import re
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from documentary_v2 import auto_producer as A, caretaker as C, longer, packs, parts, storyboard as B
from documentary_v2.slicing import span
from tests.test_doc_v2_production import PACKS, fake_voice

DAY = [p for p in PACKS if not p.get("long")]; jan = lambda d, h: datetime(2027, 1, d, h, tzinfo=timezone.utc); at = lambda d, h: datetime(2026, 12, d, h, tzinfo=timezone.utc)
LONG = {**DAY[0], "id": "long-test", "long": True, "subject": "A Long Test", "title_en": "A Long Test Film", "chapters": [c for p in DAY[:4] for c in p["chapters"]], "sources": [s for p in DAY[:4] for s in p["sources"]], "facts": DAY[0]["facts"]}


class Long(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name); (self.d / "packs").mkdir(); self.addCleanup(self.t.cleanup)
        for p in [DAY[0], LONG]: (self.d / "packs" / f"{p['id']}.json").write_text(json.dumps(p))
    def rows(self, *r): (self.d / "production_status.json").write_text(json.dumps(list(r)))
    row = staticmethod(lambda status, when, long=True: {"production_id": "x", "pack_id": "long-test", "status": status, "started_at": when.isoformat(), "updated_at": when.isoformat(), "attempts": 1, "stages": {}, "log": [], **({"long": True} if long else {})})

    def test_eighteen_to_twenty_minutes_and_parts_of_a_natural_length(self):
        with tempfile.TemporaryDirectory() as t: v = A.storyboard_all(LONG, Path(t), fake_voice(2.2))[0]
        self.assertTrue(1080 <= v["duration"] <= 1200, v["duration"]); cut = parts.long_points(v); self.assertTrue(all(16 <= b - a <= 59 for a, b in zip(cut, cut[1:])), cut); self.assertEqual(cut[-1], v["duration"])
        self.assertIn("YouTube", B.end_card({"mode": "clip", "part": 6, "parts": 6, "whole": True, "next": ""})[0])

    def test_a_long_film_in_the_old_look_is_planned_anew_once(self):
        with patch.object(A, "load", lambda p, d: {"approved": True}):
            self.assertTrue(A.old_look({"pack": {"look": {"palette": "silver"}}})); self.assertFalse(A.old_look({"pack": {"look": {"palette": "silver", "fine": True}}}))
        with patch.object(A, "load", lambda p, d: d): self.assertFalse(A.old_look({"pack": {"look": {}}}))

    def test_a_film_in_work_gets_longer_and_keeps_what_is_drawn(self):
        def say(text, wav, **k): wav.parent.mkdir(parents=True, exist_ok=True); wav.write_bytes(b"x"); return fake_voice(3.0)(text, wav, **k)
        less = {**LONG, "chapters": LONG["chapters"][:14] + LONG["chapters"][-2:]}
        with tempfile.TemporaryDirectory() as t, patch.object(B, "LONG", (400.0, 1300.0, 900.0)):
            b = Path(t) / "bundle"; v = A.storyboard_all(less, b, say); prod = {"production_id": "x", "pack": {**less, "look": {"palette": "silver"}, "pictures": []}, "videos": v, "chunks": A.make_chunks(v, 130)}; drawn = set(range(20)); self.assertTrue(longer.grown(prod, LONG)); self.assertFalse(longer.grown(prod, less))
            new, row = longer.grow(prod, LONG, b, say, drawn, 130, [], collect=lambda *a: []); w = new["videos"][0]; self.assertGreater(w["duration"], v[0]["duration"] + 200); self.assertEqual(w["lines"][:60], v[0]["lines"][:60]); self.assertTrue(all((b / "audio" / "main" / x["wav"]).exists() for x in w["lines"]))
            old = [span(v[0], c) for c in prod["chunks"] if c["group"] == "main"][:20]; now = [span(w, c) for c in new["chunks"] if c["group"] == "main"]; self.assertEqual(now[:20], old); self.assertTrue(all(a[1] == c[0] for a, c in zip(now, now[1:]))); self.assertEqual(now[-1][1], w["frames"]); self.assertEqual([c["id"] for c in new["chunks"]], list(range(len(new["chunks"])))); self.assertEqual(sum(s["frames"] for s in w["shots"]), w["frames"])
            self.assertEqual([x["title_en"] for x in new["pack"]["chapters"]], [x["title_en"] for x in LONG["chapters"]]); self.assertEqual(row["pid"], "x")
            with self.assertRaises(RuntimeError): longer.grow(prod, LONG, b, say, {len(prod["chunks"]) - 1}, 130, [], collect=lambda *a: [])

    def test_it_is_posted_on_sunday(self):
        from documentary_v2 import publisher as P
        self.assertTrue(P.next_slot("youtube", [], jan(2, 5), [], "main", True)[0].startswith("2027-01-03")); self.assertTrue(P.next_slot("youtube", [], jan(4, 5), [], "main", True)[0].startswith("2027-01-04"), "a late one does not wait a week")
        self.assertTrue(P.next_slot("youtube", [], at(30, 5), [], "main")[0].startswith("2026-12-30"))

    def test_the_daily_film_never_takes_the_long_script(self):
        day = {"category_slug": LONG["category_slug"]}; self.assertFalse(A.next_ready_pack(self.d, day).get("long")); self.assertEqual(A.next_ready_pack(self.d, day, long=True)["id"], "long-test")

    def views(self, *r): (self.d / "performance.json").write_text(json.dumps([{"production_id": p, "category_slug": c, "mode": m, "views": v, "published_at": w.isoformat()} for p, c, m, v, w in r]))

    def test_the_topic_with_the_most_views_of_the_week_gets_sunday(self):
        self.views(("a", "business-billionaires", "main", 90, at(30, 9)), ("b-short-01", "history-civilizations", "short", 60, at(31, 9)), ("b-part-02", "history-civilizations", "clip", 50, at(31, 9)), ("c", "mystery-unsolved", "main", 900, at(20, 9)), ("d", "true-events-survival", "main", None, at(31, 9)))
        self.assertEqual(A.sunday_category(self.d, jan(2, 1)), "history-civilizations", "all posts of a film count together, older weeks and missing numbers do not")

    def test_no_topic_is_chosen_before_the_week_is_over(self):
        self.views(("a", LONG["category_slug"], "main", 90, at(31, 9)))
        for now in (at(29, 5), at(30, 5), at(31, 5), jan(1, 5), jan(1, 22), jan(2, 14), jan(3, 9), jan(4, 5)): self.assertFalse(A.long_work(self.d, now), now)
        for now in (jan(1, 23), jan(2, 5), jan(2, 21), jan(3, 3)): self.assertTrue(A.long_work(self.d, now), now)
        self.views(("a", next(c for c in ("history-civilizations", "mystery-unsolved") if c != LONG["category_slug"]), "main", 90, at(31, 9))); self.assertFalse(A.long_work(self.d, jan(2, 5)), "a script of another topic never takes the winner's place")

    def test_one_long_film_a_week_and_it_is_sundays_film(self):
        self.views(("a", LONG["category_slug"], "main", 90, jan(8, 9))); self.rows(self.row("running", jan(2, 5))); self.assertTrue(A.long_work(self.d, jan(3, 15))); self.assertTrue(A.long_work(self.d, jan(5, 5)), "a late one goes on by day"); self.assertFalse(A.long_work(self.d, jan(5, 14)))
        self.assertTrue(A.started_today(self.d, jan(3, 14))); self.assertFalse(A.started_today(self.d, jan(2, 14))); self.assertFalse(A.started_today(self.d, jan(4, 14)))
        self.rows(self.row("completed", jan(3, 5))); self.assertFalse(A.long_work(self.d, jan(3, 5))); self.assertTrue(A.started_today(self.d, jan(3, 14))); self.assertFalse(A.started_today(self.d, jan(10, 14))); self.assertTrue(A.long_work(self.d, jan(9, 5)))

    def test_it_leaves_the_machines_to_the_daily_film(self):
        self.assertGreater(A.slices_today(self.d, jan(2, 3)), 0); self.assertEqual(A.slices_today(self.d, jan(2, 14)), 0); self.assertEqual(A.slices_today(self.d, jan(2, 3)) % 18, 0); self.assertGreater(A.slices_today(self.d, jan(3, 5)), A.slices_today(self.d, jan(2, 3)))
        look = lambda now, busy=None: [i for w, i in C.look(self.d, now, busy or {})["start"] if w == C.PIPELINE]; self.views(("a", LONG["category_slug"], "main", 90, at(31, 9)))
        self.assertIn({"long": "true"}, look(jan(2, 4))); self.assertNotIn({"long": "true"}, look(at(30, 4))); self.assertEqual(look(jan(2, 4), {C.PIPELINE: 1}), [])
        self.rows(self.row("running", jan(2, 4))); self.assertEqual(look(jan(2, 15)), [{"scheduled": "true"}], "a waiting long film must not start in place of the daily one"); self.assertEqual(look(jan(3, 15)), [{"long": "true"}])

    def test_the_plan_keeps_the_two_apart(self):
        self.rows(self.row("running", at(29, 4))); out = {}
        class Now(datetime):
            @classmethod
            def now(cls, tz=None): return at(29, 14)
        with patch.object(A, "DATA", self.d), patch.object(A, "datetime", Now), patch.object(A, "with_state", lambda f, m: f()), patch.object(A, "output", lambda **k: out.update(k) or 0), patch.object(A.packs, "validate", side_effect=lambda p: ["stop here"]), self.assertRaises(SystemExit): A.cmd_plan(types.SimpleNamespace(work=str(self.d / "w"), pack="", scheduled=True, long=True))
        flow = Path(".github/workflows/doc-v2-daily-pipeline.yml").read_text(); self.assertIn("--long", flow); self.assertRegex(flow, re.compile(r"resume:.*long != 'true'", re.S))


if __name__ == "__main__": unittest.main()
