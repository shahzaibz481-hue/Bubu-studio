"""Search rules: real searches only about the subject, a complete text for every platform, posting times learnt from views. No network."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from documentary_v2 import seo_scheduler as Q

PACKS = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((Path(__file__).resolve().parent.parent / "data/doc_v2/packs").glob("*.json"))]


class Search(unittest.TestCase):
    def test_only_searches_about_the_subject_are_used(self):
        got = Q.relevant_phrases(["Krakatoa eruption 1883", "krakatoa documentary in urdu", "krakatoa song", "some creator krakatoa", "volcano documentary", "krakatoa", "krakatoa <b>x</b>", "krakatoa eruption 1883"], "Krakatoa", ["1883 eruption"])
        self.assertEqual(got, ["krakatoa eruption 1883", "krakatoa documentary in urdu"])
        def broken(q): raise OSError("down")
        self.assertEqual(Q.search_phrases("Krakatoa", ["volcano"], broken), []); self.assertEqual(Q.search_phrases("Krakatoa", [], lambda q: ["krakatoa volcano history", "krakatoa history"]), ["krakatoa history"])

    def test_every_saved_script_meets_every_search_rule(self):
        for p in PACKS:
            chapters = [(i * 30.0 + (2 if i else 0), c.get("title_en", "")) for i, c in enumerate(p["chapters"])]
            for mode, title in [("main", p["title_en"]), *(("short", s["title_en"]) for s in p["shorts"]), ("clip", p["title_en"])]:
                with self.subTest(p["id"], mode=mode, title=title):
                    seo = Q.build_platform_seo(title, "Science", "A first line.", p["summary_en"], p["keywords"], p["sources"], chapters=chapters if mode == "main" else None, mode=mode, part=(2, 6) if mode == "clip" else (0, 0), subject=p["subject"], searches=[f"{p['subject'].lower()} explained"])
                    self.assertEqual([c["name"] for c in seo["checks"] if not c["passed"]], []); self.assertIn(f"{p['subject'].lower()} explained", [t.lower() for t in seo["youtube"]["tags"]])

    def test_posting_times_are_tested_in_turn_until_real_views_decide(self):
        slots, day = ("12:30", "18:00", "20:30"), datetime(2027, 1, 1, tzinfo=timezone(timedelta(hours=5))); post = lambda s, v, d=0, early=True: {"platform": "youtube", "views": v, "early_views": v if early else None, "published_at": (day + timedelta(days=d, hours=int(s[:2]), minutes=int(s[3:]))).isoformat()}
        self.assertEqual(Q.windows(slots, [post("20:30", 900)], 0), (slots, "test")); self.assertEqual(Q.windows(slots, [], 1), (("18:00", "20:30", "12:30"), "test"))
        full = lambda early: [post(s, v, d, early) for d in range(3) for s, v in (("12:30", 10), ("18:00", 50), ("20:30", 90))]
        self.assertEqual(Q.windows(slots, full(True), 0), (("20:30", "18:00", "12:30"), "measured")); self.assertEqual(Q.windows(slots, full(False), 0)[1], "test", "views of videos younger than two days decide nothing"); self.assertEqual(Q.windows(slots, full(True), 9)[1], "test", "one day in four goes on testing")

    def test_captions_ask_and_lead_on(self):
        lines = [{"en": "Was nobody afraid? But what would you do?"}, {"en": "Then who was there?"}]; ask = Q.comment_question(lines); self.assertEqual(ask, "But what would you do?"); self.assertEqual(Q.comment_question(lines[1:]), "")
        self.assertEqual(Q.comment_question([{"en": "Who lived cleaner? Them, or us?"}]), "")          # a scrap of the narration is no question for a post
        p = PACKS[0]; seo = Q.build_platform_seo(p["title_en"], "Science", "A first line.", p["summary_en"], p["keywords"], p["sources"], mode="clip", part=(2, 6), subject=p["subject"], scene="The Warning", question=ask, after="The Night")
        for name in ("tiktok", "instagram"):
            text = seo[name]["caption"]; self.assertTrue(text.startswith(f"{p['subject']}: The Warning | Part 2/6")); self.assertIn("But what would you do? Tell us in the comments.", text); self.assertIn("Part 3: The Night.", text)

    def test_generated_hashtags_are_unique_without_case_sensitivity(self):
        p = PACKS[0]; seo = Q.build_platform_seo(p["title_en"], "Science", "A first line.", p["summary_en"], [p["subject"], p["subject"].lower(), "Science"], p["sources"], subject=p["subject"])
        for text in [seo["youtube"]["description"], seo["tiktok"]["caption"], seo["instagram"]["caption"], seo["facebook"]["caption"]]:
            tags = [x.casefold() for x in __import__("re").findall(r"#\\w+", text)]
            self.assertEqual(len(tags), len(set(tags)))

    def test_a_post_opens_on_its_most_striking_line(self):
        line = lambda en: {"en": en, "ur": "ایک", "hi": "एक"}; date, dull, strong, end = line("27 August 1883. It is morning."), line("Ships sailed past the mountain every day."), line("A black cloud of ash climbed twenty-seven kilometres high. The sun disappeared."), line("The most terrible of all.")
        self.assertIs(Q.striking_line([date, dull, strong, end]), strong); self.assertIs(Q.striking_line([dull, strong, end], "short"), dull); self.assertIs(Q.striking_line([date, dull, strong, end], "main"), strong); self.assertIs(Q.striking_line([dull]), dull)

    def test_the_channel_is_named_once_and_only_on_youtube(self):
        p = PACKS[0]; seo = Q.build_platform_seo(p["title_en"], "Science", "A first line.", p["summary_en"], p["keywords"], p["sources"], subject=p["subject"])
        for k in ("youtube", "youtube_shorts"): text = seo[k]["description"]; self.assertEqual(text.count("Subscribe to Bubu Noir"), 1); self.assertEqual(Q.with_channel(text), text); self.assertLess(text.index("Bubu Noir"), text.index("Sources"))
        for k in ("tiktok", "instagram", "facebook"): self.assertNotIn("Bubu Noir", seo[k]["caption"])

    def test_the_picture_ends_with_the_next_step(self):
        from documentary_v2.storyboard import end_card
        self.assertEqual(end_card({"mode": "clip", "part": 2, "next": "The Night"})[0], "Part 3: The Night"); self.assertEqual(end_card({"mode": "clip", "part": 6, "next": ""})[0], "A new story every day"); self.assertIn("Subscribe", end_card({"mode": "main"})[1])


if __name__ == "__main__": unittest.main()
