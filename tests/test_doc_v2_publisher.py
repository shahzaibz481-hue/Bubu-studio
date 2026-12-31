"""Posting rules: owner approval only, once per platform, nothing repeated after a crash. No network."""
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests"))
from documentary_v2 import publisher as P
from documentary_v2.approval_manager import ApprovalManager
from test_doc_v2_rules import video

NOW, WAY = datetime(2027, 1, 4, 4, 0, tzinfo=timezone.utc), {"youtube": "vidiq", "facebook": "api", "tiktok": "vidiq", "instagram": "vidiq"}


class FacebookKey(unittest.TestCase):
    def test_the_log_tells_what_the_key_may_do_and_never_the_key(self):
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            line = P.facebook_key("12", "SECRET9", {"error": {"message": "bad key SECRET9"}}, lambda path, **p: {"data": {"type": "PAGE", "is_valid": True, "profile_id": "12", "expires_at": 0, "scopes": ["read_insights"]}})
            P.facebook_key("12", "SECRET9", {}, lambda path, **p: {"error": {"message": "no SECRET9"}})
        self.assertIn("for this page True", line); self.assertIn("read_insights", line); self.assertNotIn("SECRET9", out.getvalue())


class Covers(unittest.TestCase):
    def test_a_new_cover_is_set_once_on_the_right_film(self):
        yt, saved = mock.MagicMock(), []; row = {"key": "a|youtube", "platform": "youtube", "status": "published", "url": "https://youtu.be/abcdefghijk", "cover": "voc.jpg"}
        rows = [row, {**row, "key": "b", "cover_set": "voc.jpg"}, {**row, "key": "c", "cover": ""}, {**row, "key": "d", "platform": "facebook"}]
        fake = mock.MagicMock(_yt=lambda: yt); web = mock.MagicMock()
        with mock.patch.dict(sys.modules, {"bot.publish": fake, "googleapiclient": web, "googleapiclient.http": web.http}), mock.patch("bot.publish", fake, create=True), mock.patch.dict("os.environ", {"YT_REFRESH_TOKEN": "x"}): P.new_covers(rows, lambda k, c: saved.append((k, c)))
        self.assertEqual(saved, [("a|youtube", "voc.jpg")]); yt.thumbnails().set.assert_called_once(); self.assertEqual(yt.thumbnails().set.call_args.kwargs["videoId"], "abcdefghijk")

    def test_every_cover_named_in_the_log_exists(self):
        for r in json.loads((ROOT / "data/doc_v2/publish_log.json").read_text(encoding="utf-8")):
            if r.get("cover"): self.assertTrue((ROOT / "data/doc_v2/covers" / r["cover"]).exists(), r["cover"])


class Posting(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name); self.m = ApprovalManager(self.d / "review_queue.json")
        for i in "abc": self.m.submit_for_review(video(production_id=f"doc-{i}"))
        self.m.submit_for_review(video(production_id="doc-a-short-01", mode="short", duration_seconds=40, output_resolution="1080x1920"))
    def tearDown(self): self.tmp.cleanup()
    def plan(self): return {r["key"]: r for r in P.plan(self.d, "owner", NOW, WAY)}
    def change(self, pid, **kw):
        rows = json.loads((self.d / "review_queue.json").read_text()); next(r for r in rows if r["production_id"] == pid).update(kw); (self.d / "review_queue.json").write_text(json.dumps(rows))

    def test_nothing_is_posted_without_the_owners_approval(self):
        self.assertEqual(self.plan(), {}); self.m.approve("doc-a", "stranger"); self.m.reject("doc-b", "owner"); self.m.request_revision("doc-c", "owner", "x"); self.assertEqual(self.plan(), {})

    def test_failed_quality_old_approvals_and_samples_are_never_posted(self):
        for kw in (dict(qc_passed=False), dict(approved_at="2026-12-25T15:00:00+00:00"), dict(is_test_only=True), dict(mode="sample"), dict(duration_seconds=20)):
            with self.subTest(kw):
                self.setUp(); self.m.approve("doc-a", "owner"); self.change("doc-a", **kw); self.assertEqual(self.plan(), {})

    def test_one_row_per_platform_and_no_duplicates(self):
        self.m.approve("doc-a", "Owner"); self.m.approve("doc-a-short-01", "owner"); first = self.plan()
        self.assertEqual(set(first), {"doc-a|youtube", "doc-a|facebook", "doc-a-short-01|youtube", "doc-a-short-01|tiktok", "doc-a-short-01|instagram", "doc-a-short-01|facebook"}); self.assertEqual(self.plan(), first)
        for p in ("youtube", "facebook"): self.assertNotEqual(first[f"doc-a|{p}"]["publish_at"], first[f"doc-a-short-01|{p}"]["publish_at"])
        self.assertTrue(all(datetime.fromisoformat(r["publish_at"]) >= NOW + timedelta(minutes=40) for r in first.values()))

    def test_youtube_gets_one_documentary_and_two_shorts_a_day(self):
        at = {}; day = datetime(2027, 1, 4, 5, 0, tzinfo=timezone.utc)          # a Monday, 10 AM in Pakistan
        for d in range(14):
            for n, mode in (("", "main"), ("-short-01", "short"), ("-short-02", "short")):
                pid = f"film-{d:02d}{n}"; self.m.submit_for_review(video(production_id=pid, **({} if mode == "main" else {"mode": "short", "duration_seconds": 40, "output_resolution": "1080x1920"}))); self.m.approve(pid, "owner")
            at = {r["key"]: r for r in P.plan(self.d, "owner", day + timedelta(days=d), WAY)}
        yt = [r for r in at.values() if r["platform"] == "youtube" and r["status"] == "pending"]; days = lambda mode: [datetime.fromisoformat(r["publish_at"]).date() for r in yt if r["mode"] == mode]
        mains, shorts = days("main"), days("short"); self.assertEqual((len(mains), len(set(mains))), (14, 14)); self.assertEqual(len(shorts), 28); self.assertTrue(all(shorts.count(d) == 2 for d in set(shorts))); self.assertFalse([k for k, r in at.items() if r["status"] != "pending"])

    def test_tiktok_videos_go_out_in_order_and_never_at_night(self):
        for n in range(1, 9): self.m.submit_for_review(video(production_id=f"f-part-{n:02d}", mode="clip", duration_seconds=40, output_resolution="1080x1920")); self.m.approve(f"f-part-{n:02d}", "owner")
        t = [datetime.fromisoformat(r["publish_at"]) for r in self.plan().values() if r["platform"] == "tiktok"]; self.assertEqual(t, sorted(t)); self.assertEqual(len(t), 8); self.assertTrue(all(b - a >= timedelta(minutes=60) for a, b in zip(t, t[1:]))); self.assertTrue(all(14 <= x.hour <= 23 for x in t))

    def test_a_row_is_claimed_once_and_a_later_rejection_stops_it(self):
        self.m.approve("doc-a", "owner"); self.m.approve("doc-b", "owner"); self.plan(); self.assertEqual(P.claim(self.d, "doc-a|facebook", "owner")["status"], "posting"); self.assertIsNone(P.claim(self.d, "doc-a|facebook", "owner"))
        self.m.reject("doc-b", "owner"); self.assertIsNone(P.claim(self.d, "doc-b|facebook", "owner")); rows = self.plan(); self.assertEqual(rows["doc-b|facebook"]["status"], "withdrawn"); self.assertEqual(rows["doc-a|facebook"]["status"], "posting")

    def test_a_row_whose_time_is_almost_up_gets_a_new_time_when_it_is_claimed(self):
        self.m.approve("doc-a", "owner"); self.plan(); soon = datetime.now(timezone.utc) + timedelta(minutes=5); rows = json.loads((self.d / P.LOG).read_text())
        for r in rows: r["publish_at"] = soon.isoformat()
        (self.d / P.LOG).write_text(json.dumps(rows)); got = P.claim(self.d, "doc-a|facebook", "owner"); self.assertEqual(got["status"], "posting"); self.assertGreaterEqual(datetime.fromisoformat(got["publish_at"]), soon + timedelta(minutes=30))

    def test_posts_on_one_platform_stand_apart(self):
        rows = []; day = datetime(2027, 1, 4, 8, 20, tzinfo=timezone.utc)          # 1:20 PM in Pakistan
        for d in range(14):
            for platform in ("youtube", "facebook"):
                for mode in ("main", "short", "short"): rows.append({"platform": platform, "mode": mode, "status": "pending", "publish_at": P.next_slot(platform, rows, day + timedelta(days=d), [], mode)[0]})
        for platform in ("youtube", "facebook"):
            t = sorted(datetime.fromisoformat(r["publish_at"]) for r in rows if r["platform"] == platform); self.assertEqual(len(set(t)), 42); self.assertGreaterEqual(min(b - a for a, b in zip(t, t[1:])), timedelta(minutes=60))

    def test_a_day_of_eight_posts_stays_on_its_day_for_months(self):
        for platform in ("tiktok", "instagram"):
            for d in range(90):
                now = datetime(2027, 1, 4, 13, 20, tzinfo=P.PKT) + timedelta(days=d); rows = []
                for m in ["short"] * 2 + ["clip"] * 6: rows.append({"platform": platform, "mode": m, "status": "pending", "publish_at": P.next_slot(platform, rows, now, [], m)[0]})
                t = [datetime.fromisoformat(r["publish_at"]) for r in rows]; self.assertEqual({x.date() for x in t}, {now.date()}); self.assertGreaterEqual(min(b - a for a, b in zip(t, t[1:])), timedelta(minutes=60))

    def test_every_day_has_its_own_times_inside_the_good_hours(self):
        day = datetime(2027, 1, 4, tzinfo=P.PKT)
        for p, slots in P.SLOTS.items():
            days = [[P.moment(p, day + timedelta(days=d), s) for s in slots] for d in range(120)]
            self.assertGreater(len({x[0].strftime("%H:%M") for x in days}), 20); self.assertEqual(days[0], [P.moment(p, day, s) for s in slots])      # it changes, but asking twice gives the same answer
            for d, x in enumerate(days):
                self.assertEqual(x, sorted(x)); self.assertTrue(all(t.minute % 5 for t in x)); self.assertTrue(all(abs(t - (day + timedelta(days=d, hours=int(s[:2]), minutes=int(s[3:])))) <= timedelta(minutes=30) for t, s in zip(x, slots)))
        rows = []; run = datetime(2027, 1, 4, 8, 20, tzinfo=timezone.utc)      # the one run of the day, 1:20 PM: everything approved gets a time on the same day
        for p, n in (("tiktok", 8), ("instagram", 8), ("facebook", 3), ("youtube", 3)):
            for k in range(n): mode = "main" if k == 0 and n == 3 else "short"; rows.append({"platform": p, "mode": mode, "status": "pending", "publish_at": P.next_slot(p, rows, run, [], mode)[0]})
        self.assertEqual({r["publish_at"][:10] for r in rows}, {"2027-01-04"}); self.assertEqual(len({(r["platform"], r["publish_at"]) for r in rows}), 22)

    def test_views_count_for_the_nearest_time_of_day(self):
        from documentary_v2.seo_scheduler import windows
        post = lambda t, v: {"published_at": f"2027-01-0{1 + v % 5}T{t}:00+05:00", "early_views": v}
        got = windows(("17:30", "21:30"), [post("17:18", 5), post("17:44", 6), post("17:31", 7), post("21:12", 50), post("21:39", 60), post("21:28", 70)], 0); self.assertEqual(got, (("21:30", "17:30"), "measured"))

    def test_posting_switch(self):
        sw = lambda on: (self.d / "studio_settings.json").write_text(json.dumps({"posting": on})); self.m.approve("doc-a", "owner"); self.plan(); sw(False); self.m.approve("doc-b", "owner")
        self.assertEqual({r["status"] for r in self.plan().values()}, {"paused"}); self.assertIsNone(P.claim(self.d, "doc-a|facebook", "owner"))
        self.m.reject("doc-a", "owner"); self.assertEqual(self.plan()["doc-a|facebook"]["status"], "withdrawn"); self.change("doc-a", status="ready_for_review"); self.m.approve("doc-a", "owner"); self.assertEqual(self.plan()["doc-a|facebook"]["status"], "paused")
        sw(True); self.assertEqual({r["status"] for r in self.plan().values()}, {"pending"})

    def test_one_platform_rests_and_the_others_go_on(self):
        self.m.approve("doc-a", "owner"); self.plan(); f = self.d / "studio_settings.json"; f.write_text(json.dumps({"off": ["facebook"]})); rows = self.plan()
        self.assertEqual({r["platform"]: r["status"] for r in rows.values()}["facebook"], "paused"); self.assertEqual({r["status"] for r in rows.values() if r["platform"] != "facebook"}, {"pending"}); self.assertIsNone(P.claim(self.d, "doc-a|facebook", "owner"))
        f.write_text("{}"); self.assertEqual({r["status"] for r in self.plan().values()}, {"pending"})

    def test_a_post_made_with_chatgpt_is_never_posted_again(self):
        self.m.approve("doc-a", "owner"); self.plan(); P.posted_by_owner(self.d, "doc-a", {"youtube": "https://youtu.be/abcdefghijk"}); rows = self.plan()
        self.assertEqual((rows["doc-a|youtube"]["status"], rows["doc-a|youtube"]["url"]), ("published", "https://youtu.be/abcdefghijk")); self.assertIsNone(P.claim(self.d, "doc-a|youtube", "owner"))
        for pid in ("doc-a", "doc-b"):
            with self.assertRaises(ValueError): P.posted_by_owner(self.d, pid, {"youtube": ""})
        self.m.approve("doc-b", "owner"); row = self.plan()["doc-b|youtube"]; on = lambda **k: P.find_posted([row], [{"id": "abcdefghijk", "title": row["title"].upper() + "!", **k}])
        self.assertEqual(on(privacy="public"), {"doc-b|youtube": "https://youtu.be/abcdefghijk"}); self.assertEqual(on(privacy="private"), {}); self.assertEqual(P.find_posted([row], [{"id": "x", "title": "Other", "privacy": "public"}]), {})

    def test_a_waiting_short_links_to_the_full_film(self):
        self.m.approve("doc-a", "owner"); self.m.approve("doc-a-short-01", "owner"); self.plan(); P.mark(self.d, "doc-a|youtube", status="scheduled", url="https://youtu.be/abcdefghijk")
        rows = self.plan(); rows = self.plan(); self.assertEqual(rows["doc-a-short-01|youtube"]["text"].count("https://youtu.be/abcdefghijk"), 1); self.assertNotIn("youtu.be", rows["doc-a-short-01|tiktok"]["text"])

    def test_worker_results_are_checked(self):
        self.m.approve("doc-a", "owner"); self.plan(); box = self.d / "publish_results"; box.mkdir()
        (box / "1.json").write_text(json.dumps([{"key": "doc-a|youtube", "status": "scheduled", "url": "https://youtu.be/abcdefghijk"}, {"key": "doc-a|facebook", "status": "published"}, {"key": "x", "status": "published"}, {"key": "doc-a|youtube", "status": "published", "url": "javascript:1"}])); (box / "2.json").write_text("broken")
        self.assertEqual(P.apply_results(self.d), 1); rows = self.plan(); self.assertEqual((rows["doc-a|youtube"]["status"], rows["doc-a|facebook"]["status"]), ("scheduled", "pending")); self.assertFalse(list(box.glob("*")))

    def test_upload_failures(self):
        for exc, want in ((RuntimeError("400 refused"), "pending"), (ConnectionResetError("lost access_token=abc"), "check"), (json.JSONDecodeError("x", "", 0), "check")):
            with self.subTest(want), mock.patch.object(P, "DATA", self.d), mock.patch.object(P, "routes", lambda: WAY), mock.patch.object(P, "channel_videos", lambda: []), mock.patch.object(P, "upload", side_effect=exc):
                self.setUp(); P.DATA = self.d; self.m.approve("doc-a", "owner"); self.assertEqual(P.cmd_run("owner"), 1); r = next(r for r in json.loads((self.d / P.LOG).read_text()) if r["key"] == "doc-a|facebook"); self.assertEqual(r["status"], want); self.assertNotIn("abc", r["error"])

    def test_instagram_is_posted_by_github_once_the_owner_has_connected_it(self):
        self.m.approve("doc-a-short-01", "owner"); rows = self.plan(); self.assertEqual(rows["doc-a-short-01|instagram"]["route"], "vidiq"); P.mark(self.d, "doc-a-short-01|instagram", status="pending")
        P.plan(self.d, "owner", NOW, {**WAY, "instagram": "api"}); r = next(x for x in json.loads((self.d / P.LOG).read_text()) if x["key"] == "doc-a-short-01|instagram"); self.assertEqual(r["route"], "api"); at = datetime.fromisoformat(r["publish_at"])
        self.assertNotIn(r["key"], [x["key"] for x in P.to_post_now([r], at - timedelta(minutes=1))], "Instagram cannot take a future time"); self.assertEqual(P.to_post_now([r, {**r, "key": "later", "publish_at": (at + timedelta(minutes=1)).isoformat()}], at + timedelta(hours=3)), [r], "one in each run")
        P.mark(self.d, r["key"], publish_at="2020-01-01T09:00:00+05:00"); got = P.claim(self.d, r["key"], "owner"); self.assertEqual((got["status"], got["publish_at"][:4]), ("posting", "2020"), "it goes out now, not at the next free time"); self.assertIsNone(P.claim(self.d, r["key"], "owner"), "never twice")

    def test_the_newest_instagram_key_is_used_and_nothing_happens_without_one(self):
        import io, os
        from cryptography.fernet import Fernet
        from bot import instagram as ig
        with mock.patch.dict(os.environ, {"IG_APP_ID": "", "IG_APP_SECRET": ""}): self.assertFalse(P.instagram_ready())
        with mock.patch.dict(os.environ, {"IG_APP_ID": "1", "IG_APP_SECRET": "s"}), mock.patch.object(P, "DATA", self.d), mock.patch.object(ig, "TOKEN_FILE", ig.TOKEN_FILE):
            key = lambda n: ig._fernet().encrypt(json.dumps({"access_token": f"t{n}", "saved": n}).encode()); (self.d / "instagram_token.enc").write_bytes(key(1))
            with mock.patch.object(P.urllib.request, "urlopen", return_value=io.BytesIO(key(2))): self.assertTrue(P.instagram_ready()); self.assertEqual(ig._load()["access_token"], "t2")
            P.keep_instagram_key(); self.assertEqual(json.loads(ig._fernet().decrypt((self.d / "instagram_token.enc").read_bytes()))["saved"], 2); (self.d / "instagram_token.enc").write_bytes(Fernet(Fernet.generate_key()).encrypt(b"{}"))
            with mock.patch.object(P.urllib.request, "urlopen", side_effect=OSError): self.assertFalse(P.instagram_ready(), "a key of another app is no key")

    def test_only_this_repositorys_files_are_fetched(self):
        with self.assertRaises(ValueError): P.fetch("https://example.com/x.mp4", self.d / "x")


    def test_a_corrected_voice_needs_a_new_approval_and_posts_the_new_file(self):
        from unittest.mock import patch
        from documentary_v2 import auto_producer as A, revoice
        self.m.approve("doc-a", "owner"); old = self.plan(); P.mark(self.d, "doc-a|facebook", status="scheduled", url="https://facebook.com/1")
        with patch.object(A, "DATA", self.d), patch.object(A, "with_state", lambda f, m: f()): revoice.apply("doc-a", 2)
        rows = self.plan(); self.assertEqual((rows["doc-a|youtube"]["status"], rows["doc-a|facebook"]["status"]), ("withdrawn", "cancel"))
        P.mark(self.d, "doc-a|facebook", status="withdrawn", url=""); self.m.approve("doc-a", "owner"); rows = self.plan()
        for k in ("doc-a|youtube", "doc-a|facebook"): self.assertEqual(rows[k]["status"], "pending"); self.assertTrue(rows[k]["video_url"].endswith("main_v2.mp4")); self.assertEqual(rows[k]["publish_at"], old[k]["publish_at"])   # its own time is free again

    def test_a_daily_limit_only_delays_a_post(self):
        self.m.approve("doc-a", "owner"); self.plan(); P.mark(self.d, "doc-a|youtube", status="failed", error="daily limit"); P.mark(self.d, "doc-a|facebook", status="failed", error="refused"); rows = self.plan()
        self.assertEqual((rows["doc-a|youtube"]["status"], rows["doc-a|facebook"]["status"]), ("pending", "failed"))

    def test_a_film_whose_time_has_come_is_opened_once_and_nothing_else_is(self):
        row = lambda key, vid, at, **kw: {"key": key, "platform": "youtube", "status": "scheduled", "url": f"https://youtu.be/{vid}", "publish_at": at.isoformat(), **kw}; past, later = NOW - timedelta(hours=1), NOW + timedelta(hours=1)
        rows = [row("late", "aaaaaaaaaaa", past), row("open", "bbbbbbbbbbb", past), row("waits", "ccccccccccc", later), row("hidden", "ddddddddddd", past, seen_public=True), row("back", "eeeeeeeeeee", past) | {"status": "withdrawn"}]
        yt = mock.MagicMock(); yt.videos().list().execute.return_value = {"items": [{"id": "aaaaaaaaaaa", "status": {"privacyStatus": "private", "publishAt": "x", "selfDeclaredMadeForKids": False}}, {"id": "bbbbbbbbbbb", "status": {"privacyStatus": "public"}}]}; yt.videos().update().execute.return_value = {"status": {"privacyStatus": "public"}}; yt.reset_mock(); saved = []
        with mock.patch.dict(sys.modules, {"bot.publish": mock.MagicMock(_yt=lambda: yt)}), mock.patch("bot.publish", mock.MagicMock(_yt=lambda: yt), create=True), mock.patch.dict("os.environ", {"YT_REFRESH_TOKEN": "x"}): P.make_public(rows, NOW, saved.append)
        self.assertEqual(yt.videos().list.call_args.kwargs["id"], "aaaaaaaaaaa,bbbbbbbbbbb"); self.assertEqual(yt.videos().update.call_count, 1); self.assertEqual(yt.videos().update.call_args.kwargs["body"], {"id": "aaaaaaaaaaa", "status": {"selfDeclaredMadeForKids": False, "privacyStatus": "public"}}); self.assertEqual(saved, ["late", "open"])

    def test_tiktok_numbers_are_read_and_never_guessed(self):
        base = "https://www.tiktok.com/@bubutoonss/video/"; rows = [{"production_id": "doc-a", "platform": "tiktok", "mode": "clip", "title": "T", "url": base + n, "status": "published", "publish_at": NOW.isoformat()} for n in ("111", "222")]; old = {"checked_at": "x", "followers": 5, "videos": {"222": {"views": 7, "likes": 0, "comments": 0, "shares": 0}}}
        page = lambda u: {"followerCount": 162} if "/video/" not in u else {"playCount": 34, "diggCount": 1} if u.endswith("111") else {}
        c = P.tiktok_counts(rows, old, NOW, page, 0); self.assertEqual((c["followers"], c["videos"]["111"]["views"], c["videos"]["222"]["views"], list(c["days"].values())[0]["views_total"]), (162, 34, 7, 41))
        self.assertEqual(P.tiktok_counts(rows, old, NOW, lambda u: {}, 0), old); seen = P.tiktok_views(rows, {"doc-a": {"category_slug": "s"}}, c); self.assertEqual([x["views"] for x in seen], [34, 7])
        kept = P.seo_learning.remember([{"production_id": "a", "platform": "youtube", "published_at": NOW.isoformat(), "views": 1}], seen, NOW); self.assertEqual([x["platform"] for x in kept], ["tiktok", "tiktok", "youtube"])

    def test_an_old_film_shown_again_does_not_delay_the_film_of_the_day(self):
        now = datetime(2026, 12, 30, 8, 10, tzinfo=P.PKT); again = {"platform": "facebook", "mode": "main", "status": "scheduled", "publish_at": "2026-12-30T10:00:00+05:00"}
        self.assertTrue(P.next_slot("facebook", [again | {"swapped_from": "x"}], now, [], "main")[0].startswith("2026-12-30")); self.assertTrue(P.next_slot("facebook", [again], now, [], "main")[0].startswith("2026-12-31"))

    def test_zero_followers_from_tiktok_are_no_number(self):
        rows = [{"platform": "tiktok", "url": "https://www.tiktok.com/@bubutoonss/video/111", "status": "published"}]
        self.assertEqual(P.tiktok_counts(rows, {"followers": 168}, NOW, lambda u: {"playCount": 3} if "/video/" in u else {"followerCount": 0}, 0)["followers"], 168)

    def test_a_tiktok_post_finds_its_own_link(self):
        vid = lambda t: str((int(t.timestamp()) << 32) + 7); base = NOW - timedelta(hours=5); row = lambda k, t, **x: {"key": k, "platform": "tiktok", "status": "scheduled", "url": "", "publish_at": t.isoformat(), **x}
        rows = [row("a", base), row("b", base + timedelta(hours=1)), row("c", NOW + timedelta(hours=1)), row("d", base - timedelta(hours=3), url=f"{P.TIKTOK}/video/{vid(base - timedelta(hours=3))}")]
        ids = [vid(base + timedelta(seconds=110)), vid(base + timedelta(hours=1, minutes=8)), vid(base - timedelta(hours=3)), vid(base + timedelta(hours=3))]
        self.assertEqual(P.tiktok_links(rows, ids, NOW), {"a": f"{P.TIKTOK}/video/{ids[0]}", "b": f"{P.TIKTOK}/video/{ids[1]}"})
        self.assertEqual(P.tiktok_links(rows[:1], [ids[0], vid(base + timedelta(seconds=300))], NOW), {})          # two could be it: nothing is guessed

    def test_tiktok_views_are_kept_at_the_same_age(self):
        v = str(int((NOW - timedelta(hours=7)).timestamp()) << 32); one = P.by_age({}, v, 3, NOW); self.assertEqual(one, {"6": 3}); self.assertEqual(P.by_age({"by_age": one}, v, 90, NOW + timedelta(hours=18)), {"6": 3, "24": 90})

    def test_facebook_posts_count_only_when_public(self):
        row = {"key": "k", "platform": "facebook", "status": "scheduled", "url": "https://facebook.com/1", "publish_at": (NOW - timedelta(hours=1)).isoformat()}
        for answer, want in (({"published": True}, ["k"]), ({"published": False}, []), ({"error": {"message": "no"}}, [])):
            saved = []; web = mock.MagicMock(); web.get.return_value.json.return_value = answer
            with mock.patch.dict(sys.modules, {"requests": web, "bot.publish": mock.MagicMock()}), mock.patch("bot.publish", mock.MagicMock(), create=True), mock.patch.dict("os.environ", {"FB_PAGE_TOKEN": "x", "FB_PAGE_ID": "1"}): P.facebook_live([row, {**row, "publish_at": (NOW + timedelta(hours=1)).isoformat()}], NOW, saved.append)
            self.assertEqual(saved, want)

    def test_a_better_facebook_file_goes_up_before_the_old_post_goes(self):
        row = {"key": "k", "mode": "main", "url": "https://facebook.com/1", "swap": "tall.mp4", "video_url": "wide.mp4"}
        for refuses in (False, True):
            steps = []; web = mock.MagicMock(); web.delete.side_effect = lambda u, **k: steps.append("delete " + u[-1]) or mock.MagicMock(ok=True)
            up = mock.MagicMock(side_effect=RuntimeError("no") if refuses else lambda r, f: steps.append("upload " + r["video_url"]) or "https://facebook.com/2")
            with mock.patch.dict(sys.modules, {"requests": web, "bot.publish": mock.MagicMock()}), mock.patch("bot.publish", mock.MagicMock(), create=True), mock.patch.dict("os.environ", {"FB_PAGE_TOKEN": "x", "FB_PAGE_ID": "1"}), mock.patch.object(P, "upload", up):
                now = dict(row); go = lambda: P.swap_facebook(row, self.d, lambda **f: now.update(f), NOW)
                if refuses: self.assertRaises(RuntimeError, go); self.assertEqual((now["url"], now["swap"], steps), ("https://facebook.com/1", "", []))
                else: go(); self.assertEqual((now["url"], now["video_url"], now["swap"], steps), ("https://facebook.com/2", "tall.mp4", "", ["upload tall.mp4", "delete 1"]))
                if not refuses:
                    self.assertEqual(datetime.fromisoformat(now["publish_at"]), NOW.replace(microsecond=0) + timedelta(minutes=25)); steps.clear(); row["swap_at"] = (NOW + timedelta(days=2)).isoformat(); go(); del row["swap_at"]
                    self.assertEqual(datetime.fromisoformat(now["publish_at"]), NOW.replace(microsecond=0) + timedelta(days=2))

    def test_a_big_film_goes_to_facebook_in_pieces(self):
        f = self.d / "film.mp4"; f.write_bytes(bytes(range(250))); got, last = [], {}
        def post(u, data, files=None, timeout=0):
            k = data["upload_phase"]; a = {"start": {"upload_session_id": "s", "video_id": "9", "start_offset": "0", "end_offset": "100"}, "finish": {"success": True}}.get(k)
            if k == "transfer": piece = files["video_file_chunk"][1]; got.append(piece); at = data["start_offset"] + len(piece); a = {"start_offset": str(at), "end_offset": str(min(250, at + 100))}
            if k == "finish": last.update(data)
            return mock.MagicMock(ok=True, status_code=200, json=lambda: a)
        web = mock.MagicMock(); web.post = post; later = datetime.now(timezone.utc) + timedelta(hours=1)
        with mock.patch.dict(sys.modules, {"requests": web, "bot.publish": mock.MagicMock()}), mock.patch("bot.publish", mock.MagicMock(), create=True), mock.patch.dict("os.environ", {"FB_PAGE_TOKEN": "x", "FB_PAGE_ID": "1"}):
            self.assertEqual(P.facebook_film(f, "T", "Words", later), "https://facebook.com/9"); self.assertEqual((b"".join(got), len(got)), (f.read_bytes(), 3)); self.assertEqual((last["published"], last["scheduled_publish_time"], last["description"]), ("false", int(later.timestamp()), "Words"))
            web.post = lambda *a, **k: mock.MagicMock(ok=False, status_code=413, json=lambda: {"error": {"message": "no"}}); self.assertRaises(RuntimeError, P.facebook_film, f, "T", "x", later)

    def test_facebook_gets_the_tall_film_and_no_outside_links(self):
        self.change("doc-a", tall_video_url="https://github.com/x/facebook.mp4", seo={"facebook": {"title": "T", "caption": "Hook.\n\nSources\n- NOAA: The day: https://noaa.gov/a\n\n#Krakatoa"}}); item = next(i for i in json.loads((self.d / "review_queue.json").read_text()) if i["production_id"] == "doc-a")
        self.assertEqual((P.file_for(item, "facebook"), P.file_for(item, "youtube")), ("https://github.com/x/facebook.mp4", item["video_url"])); self.assertEqual(P.file_for({**item, "mode": "short"}, "facebook"), item["video_url"])
        self.assertEqual(P.text_for(item, "facebook")["text"], "Hook.\n\nSources\n- NOAA: The day\n\n#Krakatoa"); self.assertEqual(P.without_links("Full documentary: https://youtu.be/x\n\nHook."), "Hook.")

    def test_tall_film_reads_the_subtitles_of_the_parts(self):
        from documentary_v2.tall import cues_of
        self.assertEqual(cues_of("WEBVTT\n\n00:00:00.700 --> 00:00:03.036\n27 August\n1883.\n\n00:01:03.500 --> 00:01:05.000\nIt is morning.\n"), [{"start": .7, "end": 3.036, "text": "27 August 1883."}, {"start": 63.5, "end": 65.0, "text": "It is morning."}])


if __name__ == "__main__":
    unittest.main()
