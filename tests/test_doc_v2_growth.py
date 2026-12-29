"""The numbers of every posted video: nothing guessed, nothing missing shown as 0, no judgement from too little."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from documentary_v2 import growth as G

NOW = datetime(2027, 1, 10, 12, tzinfo=timezone.utc)


def row(n, platform="youtube", mode="short", age=72, **numbers):
    return {"key": f"p{n}|{platform}", "production_id": f"p{n}", "platform": platform, "video_id": f"v{n}", "mode": mode, "title": f"T{n}", "url": f"https://x/{n}", "published_at": (NOW - timedelta(hours=age)).isoformat(), "age_hours": age, "duration_seconds": 40, "topic": "Science", "part": None, "hook": "", "hook_kind": "scene", "style": "search", "slot": "20:00", "slot_reason": "test", "thumbnail": "", "numbers": numbers, "missing": {}}


class Call:
    """A small stand-in for Google's client: records the questions and gives prepared answers."""
    def __init__(self, answers): self.answers, self.asked = answers, []
    def reports(self): return self
    def jobs(self): return self
    def query(self, **k): self.asked.append(k); return Reply(self.answers(k))
    def list(self, **k): self.asked.append(k); return Reply(self.answers("reports" if "jobId" in k else "jobs"))
    def create(self, body): self.asked.append(body); return Reply({"id": "new", "createTime": "now"})
class Reply:
    def __init__(self, x): self.x = x
    def execute(self): return self.x


class Collecting(unittest.TestCase):
    def test_retention_is_read_from_the_curve(self):
        curve = [(i / 100, 1.2 - i / 100) for i in range(1, 101)]; self.assertEqual(G.kept(curve, 30, 60), 70.0); self.assertIsNone(G.kept(curve, 30, 25)); self.assertIsNone(G.kept([], 3, 60))

    def test_youtube_answers_become_numbers_and_silence_stays_silence(self):
        def answer(q): return {"rows": [[i / 100, 1 - i / 200] for i in range(1, 101)]} if q["dimensions"] == "elapsedVideoTimeRatio" else {"columnHeaders": [{"name": n} for n in ("video", "views", "averageViewPercentage", "subscribersGained")], "rows": [["aaaaaaaaaaa", 40, 61.234, 2]]}
        api = Call(answer); got = G.youtube_videos({"aaaaaaaaaaa": {"duration_seconds": 60}, "bbbbbbbbbbb": {"duration_seconds": 60}}, NOW, api); self.assertEqual({k: got["aaaaaaaaaaa"][k] for k in ("views", "avg_percent", "subs_gained", "keep_30s")}, {"views": 40, "avg_percent": 61.23, "subs_gained": 2, "keep_30s": 75.0}); self.assertNotIn("bbbbbbbbbbb", got); self.assertIn("video==aaaaaaaaaaa,bbbbbbbbbbb", api.asked[0]["filters"])

    def test_impressions_are_ordered_once_and_added_up(self):
        api = Call(lambda q: {}); self.assertEqual(G.youtube_reach({}, api, lambda u: "")["videos"], {}); self.assertEqual(api.asked[1]["reportTypeId"], G.REPORT)
        text = "date,channel_id,video_id,video_thumbnail_impressions,video_thumbnail_impressions_ctr\n20270101,c,v1,200,0.05\n20270102,c,v1,100,0.02\n20270102,c,,7,0\n"
        api = Call(lambda q: {"jobs": [{"id": "j", "reportTypeId": G.REPORT}]} if q == "jobs" else {"reports": [{"id": "r1", "downloadUrl": "u"}]}); got = G.youtube_reach({}, api, lambda u: text); self.assertEqual(got["videos"]["v1"], {"20270101": [200, 10], "20270102": [100, 2]}); self.assertEqual(len(api.asked), 2, "an existing order is used again")
        self.assertEqual(G.youtube_reach(got, api, lambda u: self.fail("read twice"))["videos"], got["videos"]); self.assertEqual(G.reach_rows(text.replace("0.05", "5").replace("0.02", "2"))["v1"]["20270101"], [200, 10])

    def test_facebook_without_permission_gives_the_reason(self):
        self.assertEqual(G.facebook_followers(lambda **p: {"followers_count": 12}), 12); self.assertIsNone(G.facebook_followers(lambda **p: {"error": {"message": "x"}}))
        r = {"platform": "facebook", "url": "https://facebook.com/77"}; got, why = G.facebook_videos([r], lambda path, **p: {"error": {"message": "(#200) read_insights"}} if "insights" in path else {"likes": {"summary": {"total_count": 3}}, "comments": {"summary": {"total_count": 0}}}); self.assertEqual(got, {"77": {"likes": 3, "comments": 0}}); self.assertIn("read_insights", why)
        got, why = G.facebook_videos([r], lambda path, **p: {"data": [{"name": "fb_reels_total_plays", "values": [{"value": 90}]}, {"name": "post_video_view_time", "values": [{"value": 120000}]}, {"name": "post_video_retention_graph", "values": [{"value": {"0": 1, "3": .25}}]}]} if "insights" in path else {}); self.assertEqual((got["77"]["views"], got["77"]["watch_minutes"], got["77"]["keep_3s"], why), (90, 2.0, 25.0, ""))

    def test_a_missing_number_has_a_reason_and_is_never_0(self):
        r = row(1, "instagram"); G.fill([r], {}, {"instagram": {"*": "not connected"}}); self.assertEqual(r["numbers"], {}); self.assertEqual(set(r["missing"]), set(G.METRICS["instagram"])); self.assertEqual(r["missing"]["views"], "not connected"); self.assertIsNone(G.summary([r])["instagram"]["views"])
        r = row(2); G.fill([r], {"youtube": {"v2": {"views": 50, "likes": 1, "impressions": None}}}, {"youtube": {"impressions": "ordered"}}); self.assertEqual(r["missing"]["impressions"], "ordered"); self.assertEqual(r["numbers"]["engagement"], 2.0); self.assertNotIn("views", r["missing"])

    def test_counts_are_kept_at_fixed_ages(self):
        h = G.remember({}, [row(1, age=50, views=20), row(2, age=100, views=30)], {"youtube": 37}, NOW); self.assertEqual(h["videos"]["p1|youtube"]["48"]["views"], 20); self.assertEqual(set(h["videos"]["p2|youtube"]), {"72"}); self.assertEqual(G.remember(h, [row(1, age=60, views=99)], {}, NOW)["videos"]["p1|youtube"]["48"]["views"], 20)
        self.assertEqual(h["days"]["2027-01-10"]["youtube"]["views"], 50); self.assertIsNone(h["days"]["2027-01-10"]["facebook"]["views"])


class Judging(unittest.TestCase):
    def code(self, r, peers=(), now=None): return G.diagnose(r, list(peers), now)["code"]
    def test_the_first_gate_that_fails_is_named(self):
        for want, r in (("too_young", row(1, age=20, views=0)), ("no_numbers", row(1)), ("not_shown", row(1, views=20)), ("not_shown", row(1, views=90, impressions=200, ctr=9)), ("not_clicked", row(1, mode="main", views=60, impressions=4000, ctr=1.5)), ("left_early", row(1, mode="main", views=600, impressions=9000, ctr=7, avg_percent=18, keep_3s=60)), ("no_reaction", row(1, views=500, avg_percent=90, engagement=.2)), ("no_followers", row(1, views=500, avg_percent=90, engagement=4, subs_gained=0)), ("fine", row(1, views=500, avg_percent=90, engagement=4, subs_gained=3))):
            with self.subTest(want): self.assertEqual(self.code(r), want)
        good = row(1, views=500, avg_percent=90, engagement=4, subs_gained=3); self.assertEqual(self.code(good, [900, 1000, 1100], 200), "below_usual"); self.assertEqual(self.code(good, [900, 1000], 200), "fine", "two videos are not enough to compare")

    def test_groups_need_three_videos_of_the_same_age(self):
        rows = [row(i, views=9) for i in range(8)]; h = {"videos": {r["key"]: {"48": {"views": 100 if i < 3 else 10}} for i, r in enumerate(rows)}}
        for i, r in enumerate(rows): r["hook_kind"] = "number" if i < 3 else "scene"
        g = G.groups(rows, h, lambda r: r["hook_kind"]); self.assertEqual((g[0]["name"], G.winner(g)["name"]), ("number", "number")); self.assertIsNone(G.winner(G.groups(rows[2:], h, lambda r: r["hook_kind"]))); self.assertEqual(G.next_hook(rows, h, 0)[1], "test"); self.assertEqual({G.next_hook([], {}, t)[0] for t in range(3)}, {"number", "question", "scene"})

    def test_the_region_of_an_account_is_compared(self):
        rows = [row(i, "tiktok", "clip", views=v) for i, v in enumerate((100, 200, 150, 3, 4, 2))]; place = {f"v{i}": "SA" if i < 3 else "PK" for i in range(6)}; G.study(rows, {}, {}, {}, place, {}, NOW); a = G.advise(rows, {}, {}, {}, place); self.assertIn("PK", a[0]["text"]); self.assertEqual(a[0]["by"], "owner"); self.assertFalse([x for x in G.advise(rows[1:], {}, {}, {}, place) if "region" in x["text"]])
        rows.append(row(6, "tiktok", "clip", views=208)); G.study(rows, {}, {}, {}, {**place, "v6": "PK"}, {}, NOW); self.assertFalse([x for x in G.advise(rows, {}, {}, {}, {**place, "v6": "PK"}) if "region" in x["text"]])          # Lake Vostok, 28 Dec 2026

    def test_a_whole_run_goes_on_when_every_platform_is_silent(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t); at = (NOW - timedelta(hours=50)).isoformat(); (d / "publish_log.json").write_text(json.dumps([{"key": "a|youtube", "production_id": "a", "platform": "youtube", "mode": "main", "status": "published", "url": "https://www.youtube.com/watch?v=aaaaaaaaaaa", "publish_at": at, "title": "A", "duration_seconds": 200}, {"key": "a|tiktok", "production_id": "a", "platform": "tiktok", "mode": "clip", "status": "pending", "url": "", "publish_at": at, "title": "A"}]))
            with patch.dict("os.environ", {}, clear=True), patch.object(G, "from_main", return_value={}): out, history, _ = G.run(d, NOW, [{"production_id": "a", "platform": "youtube", "views": 7, "likes": 0, "comments": 0}], {}, {})
        self.assertEqual(len(out["videos"]), 1, "a waiting video is no posted video"); v = out["videos"][0]; self.assertEqual((v["numbers"]["views"], v["diagnosis"]["code"]), (7, "not_shown")); self.assertIn("ctr", v["missing"]); self.assertEqual(out["sources"]["YouTube Analytics"]["state"], "unavailable"); self.assertEqual(history["videos"]["a|youtube"]["48"]["views"], 7); json.dumps(out)


class PlainReasonsTest(unittest.TestCase):
    def test_a_refusal_is_told_in_plain_words_without_keys(self):
        self.assertIn("YouTube Analytics reports", G.clean("HttpError 403 insufficient authentication scopes ACCESS_TOKEN_SCOPE_INSUFFICIENT"))
        self.assertIn("read_insights", G.clean("(#200) read_insights permission missing (https://x)"))
        self.assertNotIn("SECRET", G.clean(ValueError("bad https://g/x?access_token=SECRET&b=1 access_token=SECRET")))

    def test_the_next_script_opens_the_way_the_numbers_chose(self):
        from documentary_v2 import script_writer
        self.assertIn(script_writer.opening(), ("", *script_writer.OPENINGS.values())); self.assertEqual(set(script_writer.OPENINGS), {"number", "question", "scene"})


if __name__ == "__main__": unittest.main()
