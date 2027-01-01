"""Scripts, storyboard, resume logic, duplicate protection and the automatic writer."""
from __future__ import annotations

import copy
import json
import random
import re
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from documentary_v2 import auto_producer as A, hindustani as H, letters as L, packs, parts as T, research as R, script_writer as W, storyboard as B
from documentary_v2.episode_planner import plan_documentary_episodes
from documentary_v2.weekly_planner import WeeklyPlanner

ROOT = Path(__file__).resolve().parent.parent
PACKS = packs.load_all(ROOT / "data/doc_v2/packs")


def fake_voice(words_per_second):
    def say(text, wav, rate=0, pitch=0, voice=None, hi=""): n = len(text.split()); d = n / words_per_second / (1 + rate / 100); return {"duration": d, "engine": "test", "marks": [(.1 + i * d / n, .1 + (i + 1) * d / n) for i in range(n)]}
    return say


def judged(schema): return "proof" in str(schema.get("properties", {}).get("line1"))
def verdicts(prompt, bad="\0"): return {f"line{i}": {"proof": "", "adds": "nobody of that kind" if bad in x else "none", "right": bad not in x, "fixed": ""} for i, x in enumerate(prompt.split("LINES:\n")[1].split("\n"), 1)}


class Scripts(unittest.TestCase):
    def test_drawn_frames_survive_a_machine_that_runs_out_of_time(self):
        import sys
        import tempfile
        from types import SimpleNamespace as NS
        from unittest import mock
        from documentary_v2 import auto_producer as A, render_shard as R
        store = {}; pid = "doc-x"; drawn = []
        prod = {"pack": {}, "chunks": [{"id": 0, "video": "main", "shard": 0, "shards": 2, "group": "main"}, {"id": 1, "video": "main", "shard": 1, "shards": 2, "group": "main"}], "videos": [{"id": "main", "frames": 40, "fps": 24}]}
        def draw(v, s, e, frames, deadline):          # each machine manages eight frames
            frames.mkdir(parents=True, exist_ok=True); todo = [f for f in range(s, e) if not (frames / f"f_{f:06d}.jpg").exists()]
            for f in todo[:8]: (frames / f"f_{f:06d}.jpg").write_bytes(b"x" * 1600 + b"\xff\xd9"); drawn.append(f)
            return max(0, len(todo) - 8)
        def fetch(tag, pattern, folder): folder.mkdir(parents=True, exist_ok=True); [(folder / n).write_bytes(b) for n, b in store.items() if n.startswith(pattern.split("*")[0])]
        def run(**kw):
            with tempfile.TemporaryDirectory() as t: return A.cmd_render(NS(**{"work": t, "pid": pid, "chunk": 1, "minutes": 1, "piece": 0, "pieces": 1, "again": False, **kw}))
        fake = NS(app=NS(version_string="x"), context=NS(scene=NS(render=NS(engine="x"))))
        with mock.patch.multiple(A, in_actions=lambda: True, assets=lambda tag: {n: 1 for n in store}, fetch_bundle=lambda p, w: prod, download=fetch, upload=lambda tag, *fs: store.update({f.name: f.read_bytes() for f in fs})), mock.patch.object(R, "render", draw), mock.patch.object(R, "encode", lambda fr, a, b, fps, out: out.write_bytes(b"film")), mock.patch.dict(sys.modules, {"bpy": fake, "documentary_v2.scenes_real": NS(ROOT=[None])}), mock.patch.object(sys.modules["documentary_v2"], "scenes_real", NS(ROOT=[None]), create=True):
            self.assertEqual([run(), run()], [75, 75]); self.assertNotIn("part_001.mp4", store); self.assertEqual(run(), 0); self.assertIn("part_001.mp4", store); self.assertEqual(drawn, list(range(20, 40)))          # no frame twice, none missing
            with mock.patch.object(A, "output", lambda **k: k): self.assertEqual(A.cmd_left(NS(work="", pid=pid)), {"chunks": [0]})
            store.clear(); drawn.clear(); self.assertEqual([run(piece=k, pieces=3) for k in range(3)], [0, 0, 0]); self.assertEqual(run(), 0); self.assertEqual(sorted(drawn), [*range(20, 40), 39])          # the joining machine draws one frame itself, as proof of the engine

    def test_every_saved_script_is_valid_and_unique(self):
        self.assertGreaterEqual(len(PACKS), 2)
        for p in PACKS: self.assertEqual(packs.validate(p), [], p["id"]); self.assertEqual(len(p["shorts"]), 2); self.assertIsNone(packs.duplicate_reason(p, PACKS, []))

    def test_duplicates_are_refused(self):
        p = copy.deepcopy(PACKS[0]); p["id"] = "copy"; self.assertIn("same title", packs.duplicate_reason(p, PACKS, [])); p["title_en"] = "Something Else Entirely"; self.assertIn("too similar", packs.duplicate_reason(p, PACKS, []))
        self.assertIn("already produced", packs.duplicate_reason(PACKS[0], [], [{"topic": PACKS[0]["title_en"], "status": "produced"}])); self.assertIsNone(packs.duplicate_reason(PACKS[0], [], [{"topic": PACKS[0]["title_en"], "status": "failed_qc"}]))

    def test_incomplete_scripts_are_refused(self):
        for hurt in (lambda p: p["sources"].clear(), lambda p: p["chapters"].pop(), lambda p: p["chapters"][0]["lines"][0].update(ur="hello world"), lambda p: p["chapters"][0]["lines"][0].update(hi=""), lambda p: p["facts"][0].update(status=""), lambda p: p["shorts"][0]["shots"][0].update(scene="unknown")):
            p = copy.deepcopy(PACKS[0]); hurt(p); self.assertTrue(packs.validate(p))

    def test_long_subjects_become_numbered_parts(self):
        e = plan_documentary_episodes("T", "science-universe", 480, datetime(2026, 12, 25)); self.assertEqual([x["part_number"] for x in e], [1, 2]); self.assertEqual(e[1]["previous_part_id"], e[0]["episode_id"]); self.assertTrue(all(180 <= x["target_duration_seconds"] <= 240 for x in e)); self.assertEqual(len(plan_documentary_episodes("T", "x", 240, datetime(2026, 12, 25))), 1)


class Storyboard(unittest.TestCase):
    def test_every_film_and_short_meets_its_length_at_any_natural_voice_speed(self):
        for speed in (2.7, 2.9, 3.2):
            for p in PACKS:
                with tempfile.TemporaryDirectory() as t: plans = A.storyboard_all(p, Path(t), fake_voice(speed))
                self.assertEqual([v["mode"] for v in plans], ["main"] + ["short"] * 2)
                for v in plans:
                    self.assertTrue(((1080 if p.get("long") else 180) <= v["duration"] <= (1200 if p.get("long") else 240)) if v["mode"] == "main" else (30 <= v["duration"] <= 60), (speed, v["id"], v["duration"])); self.assertEqual(sum(s["frames"] for s in v["shots"]), v["frames"]); self.assertTrue(all(s["frames"] >= 48 for s in v["shots"]))
                    for a, b in zip(v["cues"], v["cues"][1:]): self.assertLessEqual(a["end"], b["start"] + 1e-6)
                    self.assertEqual(" ".join(c["text"] for c in v["cues"]).split(), " ".join(x["en"] for x in v["lines"]).split())

    def test_captions_never_sit_on_the_pause_between_sentences(self):
        ur, en = "اور اگلے سال دنیا تھوڑی ٹھنڈی بھی ہو گئی۔ ایک volcano، اور اثر پوری دنیا پر!", "The next year the world was even a little cooler. One volcano, and the whole planet felt it."
        n = len(ur.split()); marks = [(.1 + i * .4 + (1.2 if i >= 9 else 0), .1 + i * .4 + .38 + (1.2 if i >= 9 else 0)) for i in range(n)]; cues = B.cue_times(en, 10.0, {"duration": marks[-1][1], "marks": marks}, "short", ur); a, b = 10 + marks[8][1] - .1, 10 + marks[9][0] - .1
        self.assertEqual(" ".join(c["text"] for c in cues), en); self.assertTrue(all(c["end"] <= a + .13 or c["start"] >= b - .001 for c in cues), cues); self.assertTrue(all(c["end"] > c["start"] for c in cues))
        self.assertIn("a little cooler.", [c["text"] for c in cues])

    def test_subtitles_in_three_languages(self):
        with tempfile.TemporaryDirectory() as t:
            v = A.storyboard_all(PACKS[0], Path(t), fake_voice(3.1))[1]; f = B.write_subtitles(v, Path(t)); self.assertEqual(set(f), {"ur_srt", "ur_vtt", "en_vtt", "hi_vtt"}); self.assertTrue(f["ur_vtt"].read_text(encoding="utf-8").startswith("WEBVTT\n\n00:00:00.120 --> ")); self.assertIn("1\n00:00:00,120 --> ", f["ur_srt"].read_text(encoding="utf-8"))

    def test_the_film_is_cut_into_six_parts_between_sentences(self):
        for speed in (2.7, 3.2):
            for p in PACKS:
                with tempfile.TemporaryDirectory() as t: v = A.storyboard_all(p, Path(t), fake_voice(speed))[0]
                v["title"] = p["title_en"]; long = p.get("long") is True; at = T.long_points(v) if long else T.cut_points(v); n = len(at) - 1; cut = [T.clip_plan(v, a, b, k, n) for k, (a, b) in enumerate(zip(at, at[1:]), 1)]
                self.assertEqual((len(cut), sum(c["frames"] for c in cut), sum(len(c["lines"]) for c in cut)), (n, v["frames"], len(v["lines"]))); self.assertTrue(n >= 6 if long else n == 6)
                for c in cut: self.assertTrue(15 <= c["duration"] <= 60, c["duration"]); self.assertTrue(all(x["start"] >= 0 and x["end"] <= c["duration"] for x in c["lines"]))

    def test_slices_cover_every_frame_once(self):
        from documentary_v2.render_shard import shard_range
        for total, n in ((5148, 20), (769, 3), (7, 7)): r = [shard_range(total, i, n) for i in range(n)]; self.assertEqual((r[0][0], r[-1][1]), (0, total)); self.assertTrue(all(a[1] == b[0] for a, b in zip(r, r[1:])))


class Autonomy(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name); (self.d / "packs").mkdir(); [(self.d / "packs" / f"{p['id']}.json").write_text(json.dumps(p), encoding="utf-8") for p in PACKS]
    def tearDown(self): self.tmp.cleanup()

    def test_owner_choice_and_avoid_list(self):
        w = WeeklyPlanner(self.d / "weekly_schedule.json"); w.update_day("Friday", manual_topic="Black Holes", status="locked"); day = A.day_plan(self.d, datetime(2026, 12, 24, 13, tzinfo=timezone.utc)); self.assertIn("Black Holes", A.next_ready_pack(self.d, day)["title_en"])
        w.add_avoid_topic("Mohenjo-daro"); self.assertNotIn("Mohenjo", A.next_ready_pack(self.d, {"category_slug": "history-civilizations"})["title_en"])

    def test_production_switch_and_a_chosen_topic_is_used_once(self):
        import types
        now = datetime(2026, 12, 28, 14, tzinfo=timezone.utc); seen = {}; args = types.SimpleNamespace(work=str(self.d / "w"), pack="", scheduled=True); w = WeeklyPlanner(self.d / "weekly_schedule.json")
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None): return now
        with patch.object(A, "DATA", self.d), patch.object(A, "datetime", Clock), patch.object(A, "output", lambda **k: seen.update(k) or 0), patch.object(A, "with_state", lambda f, m: f()), patch.object(A, "generate_production_id", side_effect=RuntimeError("chosen")) as check:
            (self.d / "studio_settings.json").write_text('{"production": false}'); A.cmd_plan(args); self.assertEqual(seen["pid"], ""); check.assert_not_called(); (self.d / "studio_settings.json").unlink()
            for topic, want in (("Black Holes", "Black Hole"), ("Taj Mahal", "")):   # not written yet: the day's own script is made and the choice stays
                w.update_day("Tuesday", manual_topic=topic, status="locked")      # Monday evening makes Tuesday's film
                with self.assertRaises(RuntimeError): A.cmd_plan(args)
                self.assertIn(want, check.call_args[0][1]); self.assertEqual(w.load()["days"]["Tuesday"]["manual_topic"], topic)

    def test_a_refused_film_gets_a_second_try_and_a_restart_never_begins_another(self):
        import types
        now = datetime(2026, 12, 29, 0, 30, tzinfo=timezone.utc); seen = {}; args = types.SimpleNamespace(work=str(self.d / "w"), pack="", scheduled=False, resume=True)
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None): return now
        row = {"production_id": "doc-x", "pack_id": PACKS[0]["id"], "title": "T", "status": "needs_attention", "attempts": 1, "stages": {}, "log": [], "started_at": "2026-12-28T13:00:00+00:00", "updated_at": "2026-12-28T21:00:00+00:00"}
        def plan(**kw):
            (self.d / "production_status.json").write_text(json.dumps([{**row, **kw}])); seen.clear()
            with patch.object(A, "DATA", self.d), patch.object(A, "datetime", Clock), patch.object(A, "output", lambda **k: seen.update(k) or 0), patch.object(A, "with_state", side_effect=RuntimeError("goes on")), patch.object(A, "generate_production_id", side_effect=AssertionError("another film")): A.cmd_plan(args)
        for kw in ({}, {"status": "running", "attempts": 3}):
            with self.assertRaisesRegex(RuntimeError, "goes on"): plan(**kw)
        for kw in ({"attempts": 2}, {"updated_at": "2026-12-26T21:00:00+00:00"}, {"status": "completed"}): plan(**kw); self.assertEqual(seen["pid"], "")

    def test_a_half_that_is_in_review_is_not_put_together_again(self):
        import types
        prod = {"production_id": "doc-x", "pack": {"category_slug": "science-universe", "title_en": "T"}, "videos": [{"id": "main", "mode": "main"}, {"id": "short-01", "mode": "short"}]}; args = types.SimpleNamespace(work=str(self.d / "w"), pid="doc-x", group="shorts", again=False)
        (self.d / "review_queue.json").write_text(json.dumps([{"production_id": "doc-x-short-01"}]))
        with patch.object(A, "DATA", self.d), patch.object(A, "in_actions", lambda: True), patch.object(A, "fetch_bundle", lambda p, w: prod), patch.object(A, "download", side_effect=RuntimeError("drawn slices")), patch.object(A, "with_state"):
            self.assertEqual(A.cmd_finish(args), 0); args.group = "main"
            with self.assertRaisesRegex(RuntimeError, "drawn slices"): A.cmd_finish(args)

    def test_each_evening_makes_its_own_topic_once(self):
        want = [None, "history-civilizations", "mystery-unsolved", "science-universe", "real-stories-events", "business-billionaires", "hidden-world-geography"]; start = datetime(2026, 12, 26, 13, tzinfo=timezone.utc)
        (self.d / "performance.json").write_text(json.dumps([{"category_slug": "science-universe", "views": 900, "published_at": "2026-12-23T12:00:00+00:00"}, {"category_slug": "mystery-unsolved", "views": 90, "published_at": "2026-12-24T12:00:00+00:00"}]))
        for i, slug in enumerate(want): self.assertEqual(A.day_plan(self.d, start + timedelta(days=i))["category_slug"], slug or "science-universe")
        row = lambda s: (self.d / "production_status.json").write_text(json.dumps([{"status": s, "started_at": "2026-12-26T13:05:00+00:00"}])); row("completed"); self.assertTrue(A.started_today(self.d, datetime(2026, 12, 27, 3, tzinfo=timezone.utc))); self.assertFalse(A.started_today(self.d, datetime(2026, 12, 27, 13, tzinfo=timezone.utc))); row("cancelled"); self.assertFalse(A.started_today(self.d, start))

    def test_a_subject_rests_for_months(self):
        p = PACKS[0]; h = [{"production_id": "doc2-20261226-x", "topic": "Something Different", "subject": p["subject"], "status": "produced"}]; self.assertIn("subject used", packs.duplicate_reason(p, [], h, datetime(2027, 4, 1))); self.assertIsNone(packs.duplicate_reason(p, [], h, datetime(2027, 8, 1)))

    def test_a_lost_or_damaged_list_of_films_stops_the_choice(self):
        from documentary_v2.topic_engine import load_topic_history as films
        f = self.d / "topics.json"; f.unlink(missing_ok=True); (self.d / "review_queue.json").write_text("[]"); self.assertEqual(films(f), [])
        (self.d / "review_queue.json").write_text('[{"production_id": "a"}]'); self.assertRaises(RuntimeError, films, f)
        for broken in ('[{"pack_id": ', "{}"): f.write_text(broken); self.assertRaises(RuntimeError, films, f)

    def test_one_event_under_two_names_is_one_film(self):
        page = [{"id": "wiki", "url": "https://en.wikipedia.org/wiki/1883_eruption_of_Krakatoa"}]; old = {**PACKS[0], "id": "old", "title_en": "The Day the Sea Rose", "subject": "Sunda Strait", "sources": page, "chapters": [], "shorts": []}; new = {**PACKS[1], "id": "new", "sources": page}
        h = [{"production_id": "doc2-20261226-x", "pack_id": "old", "topic": old["title_en"], "subject": old["subject"], "status": "produced"}]
        self.assertIn("same article", packs.duplicate_reason(new, [old], h, datetime(2027, 1, 2))); self.assertIsNone(packs.duplicate_reason(new, [old], h, datetime(2027, 9, 1)))

    def test_a_script_is_never_used_twice(self):
        (self.d / "topics.json").write_text(json.dumps([{"pack_id": p["id"], "topic": p["title_en"], "status": "produced"} for p in PACKS])); self.assertIsNone(A.next_ready_pack(self.d, {"category_slug": "science-universe"}))

    def test_later_parts_wait_for_the_earlier_part(self):
        b, q = self.d / "b.json", self.d / "q.json"; eps = [{"episode_id": f"s-p{i}", "part_number": i, "scheduled_date": "2026-12-20", "previous_part_id": f"s-p{i - 1}" if i > 1 else None} for i in (1, 2, 3)]; A._store_continuation_backlog(b, eps); A._store_continuation_backlog(b, eps); self.assertEqual(len(json.loads(b.read_text())), 2)
        self.assertIsNone(A.consume_due_backlog_episode(b, q, "2026-12-24")); q.write_text(json.dumps([{"episode_id": "s-p1", "status": "approved"}])); self.assertIsNone(A.consume_due_backlog_episode(b, q, "2026-12-19")); self.assertEqual(A.consume_due_backlog_episode(b, q, "2026-12-24")["part_number"], 2); self.assertIsNone(A.consume_due_backlog_episode(b, q, "2026-12-24"))

    def test_harmless_from_the_main_branch(self):
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main"}), patch.object(A, "cmd_plan", side_effect=AssertionError): self.assertEqual(A.main(["."]), 0)

    def test_full_production_waits_for_the_style_sample(self):
        self.assertEqual(A.style_gate(self.d), ""); (self.d / "production_hold.json").write_text('{"hold": true}'); q = self.d / "review_queue.json"; self.assertTrue(A.style_gate(self.d))
        for status, waits in (("ready_for_review", True), ("revision_requested", True), ("rejected", True), ("approved", False)): q.write_text(json.dumps([{"mode": "sample", "status": status}])); self.assertEqual(bool(A.style_gate(self.d)), waits, status)

    def test_stage_record_keeps_errors(self):
        with patch.object(A, "DATA", self.d): A.set_stage("p", "voice", "failed", error="no net", status="running"); A.set_stage("p", "voice", "done"); r = json.loads((self.d / "production_status.json").read_text())[0]
        self.assertEqual((r["stages"]["voice"]["status"], r["status"], r["log"][0]["error"]), ("done", "running", "no net"))

    def test_missing_slices_stop_assembly(self):
        v = {"id": "main", "frames": 10}; prod = {"chunks": [{"id": 0, "video": "main", "shard": 0}], "pack": {}}
        with self.assertRaisesRegex(RuntimeError, "incomplete"): A.assemble(prod, v, self.d, self.d / "out")


class Writer(unittest.TestCase):
    """The writer is replaced by a scripted one, so these tests check the guards around it."""
    def test_facts_need_a_real_quote_and_the_same_figures(self):
        t = "The tower was completed in 1889 and stands 330 metres tall above the river."; self.assertTrue(R.quote_holds("It is 330 metres tall", "completed in 1889 and stands 330 metres tall", t)); self.assertFalse(R.quote_holds("It is 340 metres tall", "completed in 1889 and stands 330 metres tall", t)); self.assertFalse(R.quote_holds("It is old", "it is the oldest tower in the world", t))

    def test_lines_with_anything_that_is_not_in_the_facts_are_refused(self):
        source = "the tower in paris is 330 metres tall. eiffel built it"; bad = lambda en: W.line_faults({"en": en}, {"330"}, source)
        for en in ("It is 330 metres tall.", "Eiffel built the tower in Paris.", 'He said: "I will build it."'): self.assertEqual(bad(en), "", en)
        for en in ("It is 500 metres tall.", "Then a man called Robert climbed it.", "My goal was the top.", "And everything changed."): self.assertTrue(bad(en), en)

    def test_what_is_said_has_the_figures_and_words_of_everyday_talk(self):
        en = "It is 330 metres tall."; self.assertEqual(H.fault("ये 330 मीटर ऊँचा है।", en), "")
        for text in ("ये 500 मीटर ऊँचा है।", "It is 330 metres tall.", "یہ 330 میٹر اونچا ہے۔", "ये तीन सौ तीस मीटर ऊँचा है।", "उसका जीवन 330 मीटर है।", "ये 330 मीटर ऊँचा mountain है।"): self.assertTrue(H.fault(text, en), text)
        self.assertEqual(H.simple("यह विश्व का जहाज है किंतु वह गया."), "ये दुनिया का जहाज़ है लेकिन वो गया।")

    def test_both_spellings_are_made_by_rule_and_say_the_same(self):
        x = H.spell("1995 में उसने camera से 23 pictures लीं, 18th century में नहीं।", {"camera": "कैमरा", "pictures": "पिक्चर्स"})
        self.assertEqual(x["hi"], "उन्नीस सौ पचानवे में उसने कैमरा से तेईस पिक्चर्स लीं, अठारहवीं सदी में नहीं।"); self.assertEqual(x["ur"].split()[:6], ["انیس", "سو", "پچانوے", "میں", "اس", "نے"]); self.assertIn("camera", x["ur"]); self.assertEqual(len(H.HINDI), 100)

    def test_urdu_letters_agree_with_the_scripts_written_by_hand(self):
        """Every script is spelt from what the other ones teach, never from itself."""
        right = every = 0
        for p in [p for p in packs.load_all(L.PACKS) if p.get("origin") == "curated"][:6]:
            known = L.learn(leave=p["id"])
            for h, u in (q for c in p["chapters"] for x in c["lines"] for q in L.pairs(x["ur"], x["hi"])):
                if L.WORD.fullmatch(h) and re.search("[\u0600-\u06ff]", u): every += 1; right += L.urdu(h, known) == u
        self.assertGreater(every, 500); self.assertGreater(right / every, .97)

    def test_digits_become_spoken_urdu(self):
        from documentary_v2.urdu_numbers import WORDS, spoken
        self.assertEqual(len(set(WORDS)), 100)
        for a, b in {"1995 میں": "انیس سو پچانوے میں", "2005 میں": "دو ہزار پانچ میں", "$1.65 billion میں": "ایک ارب پینسٹھ کروڑ ڈالر میں", "18,000 لوگ": "اٹھارہ ہزار لوگ", "90% لوگ": "نوے فیصد لوگ", "10-12 سال": "دس سے بارہ سال", "Apollo-11 نے": "Apollo گیارہ نے", "20ویں صدی": "بیسویں صدی", "۱۹۰۰ میں": "انیس سو میں", "3400000 لوگ": "چونتیس لاکھ لوگ", "0.5 meter": "صفر پوائنٹ پانچ meter", "319 million لوگ": "اکتیس کروڑ نوے لاکھ لوگ", "14th century میں": "چودہویں صدی میں", "14 February 2005": "چودہ فروری دو ہزار پانچ"}.items(): self.assertEqual(spoken(a), b)

    def test_the_voice_gets_the_measured_spelling(self):
        from documentary_v2.pronounce import for_voice
        for a, b in {"ایک Company تھی۔": "ایک کم پنی تھی۔", "سولہ سو انیس میں": "سولہ سو اُن نِیس میں", "سترہ سو اسی میں": "سترہ سو assi میں", "راکھ اسی کلومیٹر اوپر": "راکھ assi کلومیٹر اوپر", "اسی جگہ": "اسی جگہ", "Google": "Google"}.items(): self.assertEqual(for_voice(a), b)

    def test_numbers_said_wrongly_or_twice_never_pass(self):
        from documentary_v2.urdu_numbers import differs
        for ur, en in (("اس کے ایک Point پانچ سو ہزار subscribers تھے", "It had 1.5 million subscribers"), ("یہ 2.07 ارب ہیں", "They are 2.7 billion"), ("یہ 2.7 million ہیں", "They are 2.7 billion"), ("یہ چھسی بلین کا تھا", "It cost 1.65 billion"), ("یہ 14 لاکھ ہیں", "They are 14")): self.assertTrue(differs(ur, en), ur)
        for ur, en in (("Google نے 1.65 ارب ڈالر دیے", "Google paid 1.65 billion dollars"), ("دو لوگ آئے", "Two people came"), ("سائنس دانوں نے نئے تجارب کیے", "Scientists did new experiments"), ("14 فروری 2005 کو", "On February 14, 2005")): self.assertEqual(differs(ur, en), "")
        said = [{"ur": "ا", "en": "Google bought YouTube for 1.65 billion dollars in 2006."}]; self.assertTrue(W.told({"ur": "ب", "en": "In 2006 Google purchased YouTube for 1.65 billion dollars."}, said)); self.assertFalse(W.told({"ur": "ج", "en": "Google opened a new office in 2006."}, said))
        self.assertTrue(W.retold({"en": "The new plane measured its fuel in kilograms, unlike every other plane."}, [{"en": "It was a new plane."}, {"en": "It measured fuel in kilograms, but every other plane used pounds, unlike it."}])); self.assertFalse(W.retold({"en": "Two boys on bicycles saw the plane coming down."}, [{"en": "It was a new plane."}]))

    def test_only_refused_lines_are_written_again_and_a_short_part_grows(self):
        line = lambda en: {"en": en, "quote": ""}; asked = []; first, bad, last = line("The city stood right beside a very wide and dangerous river."), line("It had 900 walls."), line("Nobody knows why the people left it in the end.")
        class Fake:
            def json(self, prompt, schema, **kw):
                if judged(schema): return verdicts(prompt)
                n = schema["properties"]["lines"]["minItems"]; asked.append(n); return {"lines": [{**line("Traders arrived there with copper and with cloth.") } if len(asked) == 1 else {**line("Every single house in it had its own deep well."), "after": 2}] * n}
        out = W.mend(Fake(), [first, bad, last], "The city had wells.", [], "The City", 42); self.assertEqual([x["en"] for x in out], [first["en"], "Traders arrived there with copper and with cloth.", "Every single house in it had its own deep well.", last["en"]]); self.assertEqual(asked, [1, 1], "repair one line, add one line")

    def test_a_line_is_never_told_twice_even_when_the_writer_insists(self):
        lines = [{"en": x, "facts": []} for x in ("The city stood beside a wide river.", "Nobody knows why people left.", "Traders arrived with copper and cloth.")]
        class Stubborn:
            def json(self, prompt, schema, **kw): return verdicts(prompt) if judged(schema) else {"lines": [{**lines[0], "after": 1}] * schema["properties"]["lines"]["minItems"]}
        out = [x["en"] for x in W.mend(Stubborn(), [*lines, lines[0]], "The city stood beside a wide river.", [], "The City", 80)]; self.assertEqual(out, [x["en"] for x in lines])
        self.assertTrue(W.answers_nothing({"en": "No, their goal was to grow."}, {"en": "It began in 2015."})); self.assertFalse(W.answers_nothing({"en": "No, it was not."}, {"en": "Was it over?"}))

    def test_a_line_the_checker_refuses_never_reaches_the_film(self):
        class Strict:
            def json(self, prompt, schema, **kw):
                if judged(schema): return verdicts(prompt, "explorer")
                return {"lines": [{"en": "A lone explorer walked in again with a lamp.", "facts": []}] * schema["properties"]["lines"]["minItems"]}
        out = W.mend(Strict(), [{"en": "The cave is wide and very deep.", "facts": []}, {"en": "A lone explorer walked in.", "facts": []}], "The cave is wide.", [], "The Cave", 10); self.assertEqual([x["en"] for x in out], ["The cave is wide and very deep."])

    def test_the_checker_takes_an_invented_word_out_itself(self):
        class Fake:
            def json(self, prompt, schema, **kw):
                self.asked = prompt; r = verdicts(prompt, "frozen"); r["line1"]["fixed"] = "The big plane touched down on the ground in Gimli."; return r if judged(schema) else self.fail()
        w = Fake(); out = W.mend(w, [{"en": "The big plane touched down on the frozen ground in Gimli.", "quote": ""}], "The jet landed on a racetrack in Gimli and touched down hard.", [], "Gimli Glider", 9)
        self.assertEqual([x["en"] for x in out], ["The big plane touched down on the ground in Gimli."]); self.assertIn("frozen", w.asked.split("not words of the source:")[1])

    def test_one_bad_line_never_costs_the_whole_story(self):
        line = lambda *t: [{"en": x} for x in t]; c = [{"lines": line("Pilots landed a jet on a racetrack full of campers.", "Both engines had stopped over the frozen lakes.", "A child on a bicycle looked up.", "Nobody screamed.")}, {"lines": line("The racetrack was full of campers when pilots landed the jet.", "Both engines stopped over the lakes, frozen and wide.", "Quintal knew the old base well.", "The front wheel folded.", "The noise was terrible.")}]
        W.tidy(c); self.assertEqual([x["en"] for x in c[0]["lines"]], ["Pilots landed a jet on a racetrack full of campers.", "A child on a bicycle looked up.", "Nobody screamed."]); self.assertEqual(len(c[1]["lines"]), 4)
        self.assertTrue({"220", "28", "1500"} <= H.spelt("Two hundred and twenty knots, twenty-eight men, one thousand five hundred miles.")); self.assertEqual(H.fault("Captain ने जहाज़ को 220 knots की speed पर उड़ाया।", "The captain flew the jet at two hundred and twenty knots."), "")
        self.assertTrue(H.fault("Captain Pearson ने dripstick से fuel tanks check करवाए।", "Captain Pearson had the fuel tanks measured with a dripstick."))

    def test_a_part_names_its_person_and_a_clock_time_is_said(self):
        parts = [{"lines": [{"en": "A storm came."}]}, {"lines": [{"en": "He told them Hansen was gone."}, {"en": "Rob Hall sat alone on the ridge."}, {"en": "He called his wife."}]}]
        W.tidy(parts); self.assertEqual([x["en"] for x in parts[1]["lines"]], ["Rob Hall sat alone on the ridge.", "He called his wife."])
        self.assertEqual(H.spell(H.simple("15:00 बजे बर्फ़ गिरी"), {})["ur"], "دوپہر تین بجے برف گری"); self.assertNotIn("پر پر", H.spell(H.simple("1:30 पर"), {"minute": "मिनट"})["ur"])

    def test_a_short_story_grows_instead_of_being_thrown_away(self):
        line = lambda *t: [{"en": x} for x in t]; film = [{"lines": line("One jet glided.")}, {"lines": line("The engines stopped above the frozen lakes near Winnipeg.", "Is anybody afraid?", "Pearson remembered his old glider and pulled the nose up.", "Quintal counted the miles on a sheet of paper.")}]
        out = W.longer(line("The engines of a jet stopped above the lakes.", "Would you have stayed calm?"), film, 30); self.assertEqual([x["en"] for x in out], ["The engines of a jet stopped above the lakes.", "Pearson remembered his old glider and pulled the nose up.", "Quintal counted the miles on a sheet of paper.", "Would you have stayed calm?"])
        self.assertEqual(len(W.longer(line("The engines stopped."), [{"lines": []}, {"lines": line("He left the engines tagged.", "Go back to the afternoon.")}], 30)), 1)
        asked = []
        class Years:
            def json(self, prompt, schema, **k): asked.append(prompt); return {"events": [{"year": y, "label": f"Year {y}", "bce": False, "fact": 1000 + i} for i, y in enumerate(("1901", "1911", "1921"))]}
        art = {"title": "X", "coordinates": None, "sections": [("A", "The bank opened its first office in 1901. The bank moved to the river in 1911. The bank burned to the ground in 1921.")]}; self.assertEqual([e["when"] for e in W.data_shots(art, Years(), [])["timeline"]["events"]], ["1901", "1911", "1921"])
        self.assertEqual(L.urdu("मिलेंगे"), "ملیں گے"); self.assertEqual(L.urdu("हवाई जहाज़"), "ہوائی جہاز")

    def test_no_first_line_gives_the_ending_away(self):
        from documentary_v2 import everyday
        self.assertIn("ending", everyday.weak_hook({"en": "Tape and cardboard saved three men in space!", "ur": ""})); self.assertEqual(everyday.weak_hook({"en": "A ship for two men, and three are inside. Will they come home?", "ur": ""}), "")
        for p in packs.load_all(Path(__file__).resolve().parents[1] / "data" / "doc_v2" / "packs"):
            if p["id"].startswith(("apollo", "krakatoa", "dutch")): continue          # already out
            for part in [p["chapters"][0], *p["shorts"]]: self.assertEqual(everyday.weak_hook(part["lines"][0]), "", p["id"])

    def test_only_lines_with_a_real_quote_become_facts(self):
        parts = [{"text": "The jet glided for 17 minutes without engine power. About 60 people were on board.", "lines": [{"en": "The jet glided for 17 minutes.", "quote": "The jet glided for 17 minutes without engine power"}, {"en": "Nearly 60 people sat inside.", "quote": "About 60 people were on board"}, {"en": "It was the longest glide ever.", "quote": "the longest glide in history"}, {"en": "Now think.", "quote": ""}]}]
        self.assertEqual([(f["claim"], f["status"]) for f in W.sourced(parts, [])], [("The jet glided for 17 minutes.", "established"), ("Nearly 60 people sat inside.", "estimate")]); self.assertEqual(parts[0]["sources"], ["wiki"]); self.assertNotIn("text", parts[0])
        text = "One man left. " * 600; cut = W.pieces(text); self.assertTrue(all(x.endswith("left.") and len(x) <= W.SIZE * 1.4 for x in cut)); self.assertEqual(" ".join(cut), text.strip())

    def test_whole_pack_from_verified_facts(self):
        dice = lambda n, k, s: "".join(random.Random(n * 50 + k).choices(s, k=7)); line = lambda n: {"en": "The " + " ".join(dice(n, i, "abcdefghijklmnopqrstuvwxyz") for i in range(13)) + ".", "quote": ""}
        class Fake:
            n = 0
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def json(_, prompt, schema, **kw):
                k = set(schema["properties"]); new = lambda m: [line(Fake.n + i) for i in range(m)]; Fake.n += 20
                if judged(schema): return verdicts(prompt)
                if k == {"order"}: return {"order": [1]}
                if k == {"lines"} and "first sentences" in prompt: return {"lines": [{"en": "Many people built the walls beside the river.", "quote": ""}] * 6}
                if "lead_who" in k: return {"lead_name": "", "lead_who": "none", "title_en": "The Old City", "summary_en": "A city.", "keywords": ["a"] * 6}
                if "passage1" in k: return {x: {"kind": "tells events of the story as they happen", "grips": 5} for x in k}
                if k == {"title_en", "lines"}: return {"title_en": "Chapter", "lines": [{**line(Fake.n + i), "quote": f"wall {Fake.n % 40 + i} was built"} for i in range(6)]}
                if k == {"shorts"}: Fake.n += 400; return {"shorts": [{"title_en": f"Secret {c}", "lines": [line(Fake.n + 40 * c + i) for i in range(8)]} for c in range(2)]}
                if k == {"title"}: return {"title": "पुराना शहर"}
                if "line1" in k: self.assertEqual(schema["properties"]["line1"]["properties"]["en"], {"const": schema["properties"]["line1"]["properties"]["en"]["const"]}); return {x: {"en": "", "say": "ये " + " ".join(dice(Fake.n + i, j, "कगचजतदनपबमरलस") for j in range(13)) + "।"} for i, x in enumerate(schema["properties"])}
                if k == {"lines"}: return {"lines": [line(Fake.n + i) for i in range(schema["properties"]["lines"]["minItems"])]}
                if k == {"parts"}: return {"parts": [["archive", "excavation"]] * schema["properties"]["parts"]["minItems"]}
                if k == {"events"}: return {"events": [{"year": str(1900 + i), "label": "Event", "bce": False, "fact": i} for i in (1, 2, 3)]}
                return {"possible": True, "title": "Length", "unit": "m", "items": [{"label": "One", "value": 999, "fact": 1}, {"label": "Two", "value": 5, "fact": 2}]}
        art = {"title": "Old City", "url": "https://en.wikipedia.org/wiki/Old_City", "coordinates": (10.0, 20.0), "sections": [], "description": "", "links": []}; second = [{"title": "Old City", "url": "https://whc.unesco.org/en/list/1", "text": ""}]
        facts = [{"id": i, "claim": f"Wall {i} was built in {1900 + i}", "quote": f"wall {i} was built in {1900 + i}", "sources": ["wiki"], "status": "established"} for i in range(1, 15)]; art["sections"] = [("Introduction", "The old city.")] + [(f"Part {k}", " ".join(f"Wall {i} was built by many people beside the river." for i in range(k * 20, k * 20 + 20))) for k in range(8)]
        def proved(parts, second):
            for p in parts: p.pop("text"); [x.pop("quote", None) for x in p["lines"]]; p["sources"] = ["wiki"]
            return facts
        with tempfile.TemporaryDirectory() as t, patch.object(W, "choose", return_value=[(art, second)]), patch.object(W, "sourced", side_effect=proved), patch.object(W.knowledge, "look_up", return_value={"qid": "Q1", "facts": [], "bars": {"title": "Height", "values": [9.0, 7.0, 5.0], "labels": ["Old City", "B", "C"], "unit": "m"}}): p = W.write_new_pack(Path(t), {"category_slug": "history-civilizations"}, datetime(2026, 12, 25), writer=Fake())
        shown = {s["scene"] for c in p["chapters"] for s in c["shots"]}; self.assertIn("map3d", shown); self.assertIn("timeline", shown); self.assertEqual([s["params"]["title"] for c in p["chapters"] for s in c["shots"] if s["scene"] == "bars"], ["Height"], "a chart with a figure that is not in the source is refused"); self.assertEqual(packs.validate(p), []); self.assertEqual(p["title_hi"], "पुराना शहर", "the title and the cover open in Hindi")


if __name__ == "__main__":
    unittest.main()
