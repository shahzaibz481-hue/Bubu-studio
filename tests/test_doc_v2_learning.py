"""What improves by itself: title patterns, platform limits, second titles, and the first seconds of a video. No network."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from documentary_v2 import pace, publisher as P, seo_learning as L, seo_scheduler as Q

NOW = datetime(2027, 2, 1, 12, tzinfo=timezone.utc)
film = lambda n, style, views, mode="main", days=10: {"production_id": f"p{n}", "platform": "youtube", "mode": mode, "style": style, "published_at": (NOW - timedelta(days=days)).isoformat(), "views": views, "early_views": views}


class Learning(unittest.TestCase):
    def test_every_pattern_is_tried_then_the_better_one_leads_and_testing_goes_on(self):
        self.assertEqual([L.pick_style([], "main", t) for t in range(4)], ["search", "plain", "question", "search"])
        rows = [film(i * 3 + k, s, v + i) for i in range(3) for k, (s, v) in enumerate((("search", 40), ("plain", 10), ("question", 90)))]; picks = [L.pick_style(rows, "main", t) for t in range(9, 25)]
        self.assertGreater(picks.count("question"), 10); self.assertEqual(set(picks), {"search", "plain", "question"})
        self.assertEqual(L.pick_style([*rows[:-1], {**rows[-1], "early_views": 99999}], "short", 1), "hindi", "Shorts and films learn separately; two weeks of Shorts open in Hindi letters first")
        after = [{**film(i, "hindi", 5), "mode": "short"} for i in range(L.HINDI_FIRST)] + [{**film(40 + i, s, 50), "mode": "short"} for s in ("search", "plain", "question") for i in range(3)]; self.assertNotEqual(L.pick_style(after, "short", 0), "hindi", "then real views decide")

    def test_views_are_compared_after_the_same_time(self):
        row = {"production_id": "a", "platform": "youtube", "published_at": (NOW - timedelta(hours=50)).isoformat(), "views": 12}
        first = L.remember([dict(row)], [], NOW); self.assertEqual(first[0]["early_views"], 12); later = L.remember([{**row, "views": 500}], first, NOW + timedelta(days=5)); self.assertEqual((later[0]["views"], later[0]["early_views"]), (500, 12))
        self.assertIsNone(L.remember([{**row, "published_at": NOW.isoformat()}], [], NOW)[0]["early_views"])

    def test_limits_come_from_the_file_and_nonsense_is_ignored(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t); self.assertEqual(L.rules(d), L.RULES); (d / "seo_rules.json").write_text("{broken"); self.assertEqual(L.rules(d), L.RULES)
            (d / "seo_rules.json").write_text(json.dumps({"tiktok": {"hashtags": 3, "caption": -5}, "youtube": {"title": 70}, "other": 1})); r = L.rules(d); self.assertEqual((r["tiktok"]["hashtags"], r["tiktok"]["caption"], r["youtube"]["title"]), (3, 2200, 70))
        seo = Q.build_platform_seo("The Loudest Sound in History", "Hidden World", "People heard cannon fire.", "One. Two.", ["volcano", "Java", "1883"], [{"title": "W", "url": "https://w.org"}], subject="Krakatoa", native=("اردو " * 30,), opening="How loud can a sound be?", style="question", limits={**r, "tiktok": {"hashtags": 3, "caption": 260}})
        self.assertLessEqual(len(seo["youtube"]["title"]), 70); self.assertTrue(seo["youtube"]["title"].startswith("How loud can a sound be? | Krakatoa")); self.assertEqual(seo["tiktok"]["caption"].count("#"), 3); self.assertLessEqual(len(seo["tiktok"]["caption"]), 260); self.assertNotIn("اردو", seo["tiktok"]["caption"]); self.assertEqual([c["name"] for c in seo["checks"][:3] if not c["passed"]], [])

    def test_a_question_title_stands_alone(self):
        self.assertEqual(Q.opening_question([{"en": "Can a company start a war? One could."}]), "Can a company start a war?"); self.assertEqual(Q.opening_question([{"en": "But why did they leave it?"}]), "")

    def test_a_film_nobody_found_gets_a_second_title_once(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t); titles = {"search": "A | X Urdu Hindi Documentary", "plain": "A | X", "question": "Why? | X"}; usual = [film(i, "search", 100) for i in range(6)]
            (d / "performance.json").write_text(json.dumps([*usual, film(9, "search", 5, days=4)])); (d / "review_queue.json").write_text(json.dumps([{"production_id": "p9", "seo": {"youtube": {"titles": titles}}}]))
            (d / "publish_log.json").write_text(json.dumps([{"key": f"p{i}|youtube", "production_id": f"p{i}", "platform": "youtube", "mode": "main", "status": "published", "url": "https://youtu.be/aaaaaaaaaaa", "title": titles["search"]} for i in (0, 9)]))
            self.assertEqual(P.retitle(d, NOW), ["p9|youtube"]); row = json.loads((d / "publish_log.json").read_text())[1]; self.assertEqual((row["title"], row["style"], row["edit"]), (titles["plain"], "plain", True)); self.assertEqual(P.retitle(d, NOW), [])


class Pace(unittest.TestCase):
    SHOTS = [{"frames": 240, "scene": "ocean_ship", "fade_in": .7}, {"frames": 240, "scene": "map3d", "fade_out": .35}, {"frames": 240, "scene": "archive", "fade_in": .5}]
    def test_no_video_opens_dark(self):
        self.assertEqual(pace.dark_frames(self.SHOTS, 24, 0, 720), 17); self.assertEqual(pace.dark_frames(self.SHOTS, 24, 475, 720), 17); self.assertEqual(pace.dark_frames(self.SHOTS, 24, 100, 720), 0); self.assertIn("tpad=start=17", pace.bright_start(self.SHOTS, 24, 0, 720)); self.assertEqual(pace.bright_start(self.SHOTS, 24, 100, 720), "")

    def test_maps_are_never_cut_and_views_change(self):
        close = pace.views(self.SHOTS, [k * 2.5 for k in range(12)], 24, 0, 720); self.assertGreaterEqual(len(close), 3)
        for a, b in close: self.assertFalse(a < 480 and b > 240, (a, b))
        self.assertIn("zoompan", pace.moves(self.SHOTS, [0, 3, 6], 24, 0, 720, (1080, 1920))); self.assertEqual(pace.moves(self.SHOTS[1:2], [0], 24, 0, 240, (1080, 1920)), "")


if __name__ == "__main__": unittest.main()
