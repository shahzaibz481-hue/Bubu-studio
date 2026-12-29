"""The weekly long film for YouTube, made of five finished documentaries. No network, no rendering."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from documentary_v2 import caretaker, collection as C, publisher as P, standards as S
from documentary_v2.approval_manager import ApprovalManager
from test_doc_v2_rules import video

NOW = datetime(2027, 1, 8, 4, 30, tzinfo=timezone.utc); WAY = {"youtube": "vidiq", "facebook": "api", "tiktok": "vidiq", "instagram": "vidiq"}
CHECKS = [{"name": "x", "passed": True, "severity": "error", "details": ""}]


def film(n, **k):
    pid = f"doc2-2027010{n}-x-{n}"
    return {**video(), "production_id": pid, "mode": "main", "title": f"Subject {n}: What Happened", "status": "approved", "duration_seconds": 220.0, "chapters": [{"start": 0.0, "title": "A"}, {"start": 50.0, "title": "B"}], "render_evidence": {"software": "Blender 5.0.1", "frames": 5280, "machine_minutes": 9}, "audio": {"engine": "e"}, "subtitle_urls": {f"{x}_vtt": f"https://x/main_subtitles_{x}.vtt" for x in ("en", "ur", "hi")}, **k}


class Weekly(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); self.films = [film(n) for n in range(1, 7)]
        self.posts = [{"production_id": f["production_id"], "platform": "youtube", "mode": "main", "status": "published", "url": f"https://youtu.be/abcdefghij{n}", "publish_at": f"2027-01-0{n + 1}T16:00:00+05:00"} for n, f in enumerate(self.films)]; self.save()

    def save(self, made=()):
        for name, x in (("review_queue.json", self.films), ("publish_log.json", self.posts), ("performance.json", [{"production_id": self.films[3]["production_id"], "platform": "youtube", "mode": "main", "views": 90, "published_at": "2027-01-04T16:00:00+05:00"}]), (C.FILE, list(made))): (self.d / name).write_text(json.dumps(x))

    ids = lambda self: [i["production_id"][-1] for i in C.choose(self.d, NOW)]

    def test_the_five_newest_films_the_most_watched_first(self):
        self.assertEqual(self.ids(), ["4", "2", "3", "5", "6"])

    def test_only_approved_films_that_are_public_and_on_the_official_map(self):
        for change in (lambda: self.films[5].update(status="rejected"), lambda: self.posts[4].update(status="scheduled")): change(); self.save()
        self.assertEqual(self.ids(), []); self.setUp(); self.posts[5]["url"] = f"https://youtu.be/{next(iter(P.OLD_MAP))}"; self.films[4]["long"] = True; self.save(); self.assertEqual(self.ids(), [])

    def test_once_a_week_and_no_story_twice(self):
        used = lambda days: {"pid": "c", "at": (NOW - timedelta(days=days)).isoformat(), "films": []}
        self.save([used(3)]); self.assertEqual(self.ids(), []); self.save([used(7)]); self.assertEqual(len(self.ids()), 5); self.save([{**used(7), "films": [f["production_id"] for f in self.films[:2]]}]); self.assertEqual(self.ids(), [])
        self.films.append(film(9, mode="collection", status="ready_for_review")); self.save([used(9)]); self.assertEqual(self.ids(), [], "one is waiting for the owner")

    def record(self): return C.record(self.films[:5], {"seconds": 1090.0, "starts": [9, 226, 443, 660, 877]}, CHECKS, "doc2-20270108-collection-1", "https://github.com/x/", 280.0, {"en_vtt": Path("main_subtitles_en.vtt")}, 1)

    def test_the_owner_approves_it_and_it_goes_to_youtube_only_in_a_shorts_place(self):
        r = self.record(); self.assertEqual(S.blocking_reasons({**r, "status": "ready_for_review"}), []); y = r["seo"]["youtube"]; self.assertRegex(y["title"], r"^5 .*[\u0900-\u097f].* \| Subject 1"); self.assertLessEqual(len(y["title"]), 100); self.assertIn("0:00 Introduction\n0:09 Subject 1", y["description"]); self.assertIn("Sources", y["description"])
        (self.d / "review_queue.json").write_text("[]"); (self.d / "publish_log.json").write_text("[]"); m = ApprovalManager(self.d / "review_queue.json"); m.submit_for_review(r); self.assertEqual(P.plan(self.d, "owner", NOW, WAY), []); m.approve(r["production_id"], "owner"); rows = P.plan(self.d, "owner", NOW, WAY); self.assertEqual([(x["platform"], x["title"], x["style"]) for x in rows], [("youtube", y["title"], "hindi")])
        day = rows[0]["publish_at"][:10]; more = [*rows, {**rows[0], "mode": "short", "publish_at": f"{day}T21:30:00+05:00"}]; self.assertNotEqual(P.next_slot("youtube", more, NOW, mode="short")[0][:10], day, "three uploads a day stay three"); self.assertEqual(P.next_slot("youtube", more, NOW, mode="main")[0][:10], day)

    def test_a_short_without_a_place_on_youtube_still_goes_everywhere_else(self):
        full = [{"key": str(k), "production_id": "x", "platform": "youtube", "mode": "short", "status": "scheduled", "url": "", "error": "", "title": "t", "text": "", "route": "vidiq", "publish_at": f"2027-01-{8 + k // 2:02d}T{(17, 19)[k % 2]}:30:00+05:00"} for k in range(12)]
        (self.d / "review_queue.json").write_text("[]"); (self.d / "publish_log.json").write_text(json.dumps(full)); m = ApprovalManager(self.d / "review_queue.json"); s = video(production_id="s1", mode="short", duration_seconds=40.0, output_resolution="1080x1920"); m.submit_for_review(s); m.approve("s1", "owner")
        self.assertEqual({r["platform"] for r in P.plan(self.d, "owner", NOW, WAY) if r["production_id"] == "s1"}, {"tiktok", "instagram", "facebook"}); self.assertIn("youtube", {r["platform"] for r in P.plan(self.d, "owner", NOW + timedelta(days=3), WAY) if r["production_id"] == "s1"})

    def test_a_broken_film_never_reaches_the_owner(self):
        r = C.record(self.films[:5], {"seconds": 1090.0, "starts": [9, 226, 443, 660, 877]}, [{**CHECKS[0], "passed": False}], "p", "https://github.com/x/", 280.0, {}, 0); self.assertIn("qc_failed", S.blocking_reasons({**r, "status": "ready_for_review"}))
        for k in (dict(size_mb=300), dict(duration_seconds=700)): self.assertTrue(S.blocking_reasons({**self.record(), "status": "ready_for_review", **k}))

    def test_subtitles_follow_their_story(self):
        for i in self.films[:5]: p = self.d / i["production_id"]; p.mkdir(); (p / "main_subtitles_en.vtt").write_text("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nHello\n\n00:03:39.000 --> 00:03:40.000\nEnd card\n")
        t = C.subtitles(self.films[:5], {"spoken": [{"start": .3, "end": 2, "en": "Five", "ur": "u", "hi": "h"}], "starts": [9, 226, 443, 660, 877], "keep": [217] * 5}, self.d, self.d)["en_vtt"].read_text(); self.assertIn("00:14:38.000 --> 00:14:39.000\nHello", t); self.assertNotIn("End card", t)

    def test_the_caretaker_starts_it_in_the_morning(self):
        from unittest import mock
        with mock.patch.object(caretaker, "scripts_ready", lambda d: 20), mock.patch.object(caretaker.topic_bank, "left", lambda d: {"a": 9}), mock.patch.object(caretaker.topic_bank, "stale", lambda d, n: False), mock.patch.object(caretaker.P, "style_gate", lambda d: "waiting"), mock.patch.object(caretaker.P, "long_work", lambda *a: False):
            go = lambda now, busy={}: [w for w, _ in caretaker.look(self.d, now, busy)["start"]]
            self.assertIn(caretaker.COLLECTION, go(NOW)); self.assertNotIn(caretaker.COLLECTION, go(NOW + timedelta(hours=9))); self.assertNotIn(caretaker.COLLECTION, go(NOW, {caretaker.COLLECTION: 1}))


if __name__ == "__main__": unittest.main()
