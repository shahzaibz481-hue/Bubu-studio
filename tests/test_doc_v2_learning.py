"""What improves by itself: title patterns, platform limits, second titles, and the first seconds of a video. No network."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from documentary_v2 import pace, publisher as P, seo_learning as L, seo_scheduler as Q

NOW = datetime(2027, 2, 1, 12, tzinfo=timezone.utc)
film = lambda n, style, views, mode="main", days=10: {"production_id": f"p{n}", "platform": "youtube", "mode": mode, "style": style, "published_at": (NOW - timedelta(days=days)).isoformat(), "views": views, "early_views": views}


class Learning(unittest.TestCase):
    def test_every_pattern_is_tried_then_the_better_one_leads_and_testing_goes_on(self):
        self.assertEqual({L.pick_style([], "main", t) for t in range(4)}, {"hindi"}, "the owner chose Hindi titles for the films first"); weak = [film(100 + i, "hindi", 1) for i in range(L.HINDI_FIRST["main"])]; self.assertEqual([L.pick_style(weak, "main", t) for t in range(1, 4)], ["search", "plain", "question"])
        rows = [film(i * 3 + k, s, v + i) for i in range(3) for k, (s, v) in enumerate((("search", 40), ("plain", 10), ("question", 90)))] + weak; picks = [L.pick_style(rows, "main", t) for t in range(9, 25)]
        self.assertGreater(picks.count("question"), 10); self.assertLess(picks.count("hindi"), 4)
        self.assertEqual(L.pick_style([*rows[:-1], {**rows[-1], "early_views": 99999}], "short", 1), "hindi", "Shorts and films learn separately; two weeks of Shorts open in Hindi letters first")
        after = [{**film(i, "hindi", 5), "mode": "short"} for i in range(L.HINDI_FIRST["short"])] + [{**film(40 + i, s, 50), "mode": "short"} for s in ("search", "plain", "question") for i in range(3)]; self.assertNotEqual(L.pick_style(after, "short", 0), "hindi", "then real views decide")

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

    def test_a_quick_opening_changes_the_view_inside_the_first_sentence(self):
        one = [{"frames": 480, "scene": "great_bath"}]; self.assertEqual(pace.views(one, [0, 7], 24, 0, 480), [(168, 480)]); self.assertEqual(pace.views(one, [0, 7], 24, 0, 480, True)[:2], [(48, 96), (144, 480)])
        two = [{"frames": 100, "scene": "airplane"}, {"frames": 300, "scene": "coins"}]; self.assertEqual([pace.dark_frames(two, 24, f, 400) for f in (0, 80, 95, 99, 100)], [0, 0, 5, 1, 0]); self.assertIn("trim=start_frame=5", pace.bright_start(two, 24, 95, 400)); self.assertEqual(pace.sweeps(two, 95, 400), []); self.assertEqual(len(pace.sweeps(two, 0, 400)), 1)
        fast = pace.views(one, [0, 7], 24, 0, 480, True, True); self.assertEqual([b - a for a, b in fast[:2]], [33, 33]); self.assertIn("0.10*lt(on,144)*mod(on,33.6)", pace.moves(one, [0, 7], 24, 0, 480, (1080, 1920), True, True)); self.assertNotIn("0.10*", pace.moves(one, [0, 7], 24, 0, 480, (1080, 1920), True))
        size = (1080, 1920); self.assertIn("0.16*(between(on,48,95)", pace.moves(one, [0, 7], 24, 0, 480, size, True)); self.assertNotIn("0.16*", pace.moves(one, [0, 7], 24, 0, 480, size)); self.assertEqual(pace.moves([{"frames": 240, "scene": "map3d"}], [0], 24, 0, 240, size, True), "")

    def test_a_part_begins_with_a_sentence_that_stands_alone(self):
        from documentary_v2 import parts
        cost = lambda en: parts.opening_cost({"en": en}); self.assertGreater(cost("Then satellites said the same."), cost("The city stood near the river.")); self.assertLess(cost("Imagine standing on the shore."), cost("How many people lived here?")); self.assertEqual(cost("What was it built for?"), 4)
        lines = [{"start": k * 5 + .5, "end": k * 5 + 4.5, "en": "Then it went on." if k % 2 else "The city had seven hundred wells."} for k in range(44)]; v = {"lines": lines, "duration": 220.0, "chapter_starts": [0.0]}; at = parts.cut_points(v)
        self.assertEqual(len(at), 7); self.assertTrue(all(any(abs(t + .15 - x["start"]) < .01 and x["en"][:3] == "The" and x["en"][:4] != "Then" for x in lines) for t in at[1:-1]), at); self.assertEqual(parts.cut_points(v, pid="doc2-20261227-x-1"), parts.even_points(v))
        self.assertEqual((parts.badge({"subject": "Mohenjo-daro"}, 3, 6, True), parts.badge({"subject": "Mohenjo-daro"}, 3, 6, False), parts.badge({}, 3, 6, True)), ("Mohenjo-daro  |  Part 3/6", "Part 3/6", "Part 3/6"))

    def test_a_part_does_not_begin_on_a_chart(self):
        from documentary_v2 import parts
        v = {"fps": 24, "shots": [{"frames": 240, "scene": "great_bath"}, {"frames": 240, "scene": "map3d"}, {"frames": 240, "scene": "great_bath"}]}
        self.assertEqual([parts.on_paper(v, t) for t in (0, 9.5, 15, 19.5)], [0, 5, 5, 0]); self.assertEqual(parts.on_paper({}, 3), 0)

    def test_a_part_shows_its_own_question_first(self):
        from documentary_v2 import storyboard as B
        said = [{"ur": "ذرا سوچیں۔", "hi": "ज़रा सोचें।", "start": .1, "end": 1.0}, {"ur": "یہاں کتنے لوگ رہتے تھے؟", "hi": "यहाँ कितने लोग रहते थे?", "start": 2, "end": 4}]
        self.assertIn("kitne log", B.first_words({"mode": "clip", "quick": True, "lines": said})[0]); self.assertIn("ochen", B.first_words({"mode": "clip", "lines": said})[0]); self.assertIn("ochen", B.first_words({"mode": "short", "quick": True, "lines": said})[0])


class RealZ(unittest.TestCase):
    def test_the_narrator_is_given_a_letter_it_says_as_z(self):
        from documentary_v2 import spoken
        self.assertEqual(spoken.real_z("ज़रा"), "\u0632\u064eरा"); self.assertEqual(spoken.real_z("ज़िंदगी राज़"), "\u0632िंदगी रा\u0632"); self.assertEqual(spoken.real_z("\u095bरा जगह"), "\u0632\u064eरा जगह")

    def test_an_older_film_gets_the_right_z_before_it_is_finished(self):
        from unittest import mock
        from documentary_v2 import auto_producer as A, revoice
        said = [{"ur": "ذرا سوچیں۔", "hi": "ज़रा सोचें।"}, {"ur": "یہ شہر ہے۔", "hi": "ये शहर है।"}, {"ur": "ایک راز ہے۔", "hi": "एक राज़ है।"}]
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "bundle" / "audio" / "main"; f.mkdir(parents=True); v = {"id": "main", "mode": "main", "lines": [{**x, "wav": f"00_{j:02d}.wav", "start": j * 2.0, "end": j * 2 + 1.5} for j, x in enumerate(said)]}; [(f / x["wav"]).write_text("old") for x in v["lines"]]; prod = {"pack": {"chapters": [{"lines": said}]}, "videos": [v]}
            def fit(text, wav, seconds, how):
                if "راز" in text: raise RuntimeError("does not fit")
                self.assertEqual(seconds, 1.5); wav.write_text("new")
            with mock.patch.object(revoice, "fit", fit), mock.patch.dict(sys.modules, {"edge_tts": mock.MagicMock()}):
                self.assertEqual(A.correct_voice(prod, Path(t), [v]), 1); self.assertEqual([(f / x["wav"]).read_text() for x in v["lines"]], ["new", "old", "old"]); self.assertEqual(A.correct_voice({**prod, "voice_spelling": 2}, Path(t), [v]), 0)


if __name__ == "__main__": unittest.main()
