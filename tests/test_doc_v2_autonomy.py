"""Two years without outside help: subjects, real numbers, the script reserve and the caretaker."""
import json
import tempfile
import time
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from documentary_v2 import auto_producer as A, caretaker as C, everyday, knowledge as K, llm, packs, publisher, script_writer as W, spoken, topic_bank as T

NOW = datetime(2026, 12, 28, 15, tzinfo=timezone.utc)
PACKS = packs.load_all(Path("data/doc_v2/packs"))
topic = lambda t, kind="k", readers=9000, **x: {"title": t, "about": "", "kind": kind, "readers": readers, "languages": 40, **x}



class EverydayVoiceTest(unittest.TestCase):
    """The narrator talks like people talk, and every vowel is written down for the voice."""
    def test_figures_become_words(self):
        for t, w in (("1883", "अठारह सौ तिरासी"), ("36,000", "छत्तीस हज़ार"), ("2012", "दो हज़ार बारह"), ("3.8", "तीन पॉइंट आठ"), ("100000", "एक लाख")): self.assertEqual(spoken.words(t), w)

    def test_a_hindi_translation_is_not_the_same_words(self):
        self.assertGreater(spoken.same_words("یہ آواز سنی، اور جہاز غائب تھا۔", "ये आवाज़ सुनी, और जहाज़ ग़ायब था।"), .85); self.assertLess(spoken.same_words("اس عظیم سلطنت کا آغاز کیسے ہوا؟", "इस विशाल साम्राज्य की शुरुआत कैसे हुई?"), .6)

    def test_stiff_words_and_weak_openings_are_refused(self):
        self.assertIn("شروع", everyday.stiff("اس کا آغاز ہوا۔")); self.assertEqual(everyday.stiff("یہ سب شروع ہوا۔"), "")
        for t in ("In 1883 a mountain exploded.", "It was evening. The sky turned blood red.", "27 August 1883. It is morning.", "This story begins in 1976.", "Stop, do you know how Apple grew?"[6:]): self.assertTrue(everyday.weak_hook({"en": t, "ur": "ایک"}), t)
        self.assertEqual(everyday.weak_hook({"en": "People heard cannon fire. But there was no cannon.", "ur": "لوگوں نے توپ کی آواز سنی۔"}), ""); self.assertEqual(everyday.weak_hook({"en": "He vanished. Nobody saw it.", "ur": "وہ غائب ہو گیا۔"}), ""); self.assertIn("too short", everyday.weak_hook({"en": "Imagine this.", "ur": "ذرا سوچیں۔"}))

    def test_a_chapter_is_spoken_in_one_breath(self):
        from documentary_v2 import storyboard as B, voice as V
        self.assertEqual(V.shares(["एक दो।", "तीन, चार।"], ["एक", "दो", "ती", "न", "चार"]), [0, 2]); self.assertEqual(V.shares(["एक दो।", "तीन।"], ["एक", "बहुतसारे", "तीन"]), [])
        L = [{"ur": u, "hi": "एक"} for u in ("ایک تھا۔", "اور دوسرا۔", "تیسرا کون تھا؟", "پتا نہیں۔", "ختم۔")]; wait = [round(x + B.GAP["main"], 2) for x in B.breath(L, "main")]
        self.assertEqual(wait[:4], [.3, .48, .72, .66])      # carries on, new thought, time to think, before the end
        asked = []
        def say(text, wav, **k): asked.append(text); return {"duration": 5.0, "engine": "x", "marks": []}
        def together(lines, wavs, **k): asked.append(len(lines)); return [{"duration": 5.0, "engine": "x", "marks": []} for _ in lines]
        say.together = together
        with tempfile.TemporaryDirectory() as d: r = B.narrate([{"lines": L}] * 8, "main", Path(d), say)
        self.assertEqual(asked[:8], [5] * 8)      # one narrator, no second voice; self.assertEqual([len(c) for c in r["clips"]], [5] * 8)
        say.together = lambda *a, **k: []; asked.clear()      # the voice could not: every line is said by itself
        with tempfile.TemporaryDirectory() as d: B.narrate([{"lines": L}] * 8, "main", Path(d), say)
        self.assertEqual(len(asked), 40)

    def test_a_film_has_one_voice_and_only_music(self):
        import numpy as np
        from documentary_v2 import sound_mix, voice as V
        self.assertTrue(all(v.startswith(("en-US-", "ur-PK-")) and v in V.SPARE for v, _, _ in V.NARRATORS.values())); self.assertFalse(hasattr(V, "LISTENER"))
        with tempfile.TemporaryDirectory() as d, patch("documentary_v2.composer.play", return_value=np.zeros((48000 * 3, 2), np.float32)), patch.object(sound_mix, "voice_track"), patch.object(sound_mix, "mix"):
            out = Path(d); v = {"id": "main", "mode": "main", "fps": 24, "duration": 3.0, "lines": [], "chapter_starts": [0.0, 1.5], "shots": [{"frames": 36, "scene": "terrain"}, {"frames": 36, "scene": "ocean_ship"}]}
            A.soundtrack({"id": "x", "category_slug": "history-civilizations"}, v, out, out); self.assertEqual(np.abs(sound_mix.read_wav(out / "effects.wav")).max(), 0)      # no whoosh
        x = sound_mix.air(9.0, [(0, 3, "ocean_ship"), (3, 6, "ocean_ship"), (6, 9, "map3d")]); loud = lambda a, b: 20 * np.log10(np.sqrt((x[int(a * 48000):int(b * 48000)] ** 2).mean()) + 1e-9)
        self.assertTrue(-30 < loud(1, 5) < -20 and -30 < loud(2.7, 3.3) < -20); self.assertLess(loud(6.1, 9), -100); self.assertTrue(sound_mix.air(3.0, [(0, 3, "rain")]).any()); self.assertFalse(sound_mix.air(3.0, [(0, 3, "planet")]).any())      # the sea softly and without a gap, silence over a map and in space

    def test_words_the_narrator_says_rightly_only_in_another_spelling(self):
        self.assertEqual(spoken.real_z("एक ज़ोर का ख़त्म"), "एक زور का ختم"); self.assertEqual(spoken.real_z("डेढ़ मिनट, ज़ोरदार"), "डेड़ मिनट, زोरदार")

    def test_scripts_use_the_english_words_people_say(self):
        a = everyday.mixed({"ur": "ایک کاغذ، اور مسافر جہاز کے مسافر۔", "hi": "एक काग़ज़, और मुसाफ़िर जहाज़ के मुसाफ़िर।", "en": "x"})
        self.assertEqual(a["ur"], "ایک paper، اور passenger جہاز کے passengers۔"); self.assertEqual(a["hi"], "एक पेपर, और पैसेंजर जहाज़ के पैसेंजर्स।"); self.assertEqual(everyday.mixed(a), a)
        self.assertEqual(everyday.mixed({"ur": "نہ passport، نہ کاغذ؟", "hi": "न पासपोर्ट, न काग़ज़?"})["ur"], "نہ passport، نہ paper؟")
        apart = {"ur": "یہ کاغذ ہے۔", "hi": "ये किताब है।"}; self.assertIs(everyday.mixed(apart), apart)      # voice and caption never say different words
        ready = json.loads((Path(__file__).parents[1] / "data/doc_v2/packs/thai-cave-thirteen-lives.json").read_text(encoding="utf-8")); self.assertEqual(everyday.mixed_pack(ready)["chapters"], ready["chapters"])

    def test_a_line_with_a_figure_is_not_taken_for_a_translation(self):
        for ur, hi in (("یہ بات 1981 کی ہے۔", "ये बात 1981 की है।"), ("یہ بات 1981 کی ہے۔", "ये बात उन्नीस सौ इक्यासी की है।"), ("3,110 لوگ آئے۔", "3,110 लोग आए।")): self.assertEqual(spoken.foreign(ur, hi), []); self.assertGreater(spoken.same_words(ur, hi), .95)
        self.assertTrue(spoken.foreign("یہ بات 1981 کی ہے۔", "ये बात 1975 की है।"))

    def test_a_voice_for_devanagari_gets_the_same_words_in_devanagari(self):
        from documentary_v2 import voice as V
        got = []
        async def edge(text, raw, voice, rate, pitch): got.append((voice, text)); raw.write_bytes(b"x" * 900); return []
        with tempfile.TemporaryDirectory() as d, patch.object(V, "_edge", edge), patch.object(V.subprocess, "run"), patch.object(V, "wav_seconds", return_value=1.0):
            V.say("یہ 1883 تھا۔", Path(d) / "a.wav", voice="hi-IN-MadhurNeural", hi="ये 1883 था।"); V.say("یہ کہانی ہے۔", Path(d) / "a.wav", voice="ur-PK-AsadNeural", hi="ये कहानी है।")
        self.assertEqual(got, [("hi-IN-MadhurNeural", "ये अठारह सौ तिरासी था।"), ("ur-PK-AsadNeural", "یہ کہانی ہے۔")])


class RetoldTest(unittest.TestCase):
    def test_the_same_statement_in_other_words_is_found(self):
        self.assertTrue(packs.retold("Amazon surpassed Walmart in 2021.", "Amazon surpassed Walmart to become the largest retailer outside of China in 2021."))
        self.assertFalse(packs.retold("Were the workers not treated well?", "The workers were not treated well in the big halls.")); self.assertFalse(packs.retold("The ship sailed in 1912.", "The ship was found in 1985."))

    def test_every_waiting_script_says_each_thing_once(self):
        for p in packs.load_all(A.DATA / "packs"): self.assertEqual([x for x in packs.validate(p) if x.startswith("told twice")], [], p["id"])


class StoryTest(unittest.TestCase):
    """Scripts that said nothing in particular made viewers leave, so they never become films."""
    def test_a_script_of_vague_lines_and_rows_of_questions_is_refused(self):
        good = next(p for p in PACKS if p["id"] == "mary-celeste-ghost-ship"); self.assertEqual(packs.thin_story(good), [])
        weak = json.loads(json.dumps(good)); lines = [x for c in weak["chapters"] for x in c["lines"]]
        for x in lines[1:7]: x["en"] = "Then something strange happened."
        for x in lines[8:20]: x["en"] = "Is there anyone else here?"
        weak["shorts"][0]["lines"] = weak["shorts"][0]["lines"][:3]; why = " ".join(packs.thin_story(weak)); self.assertIn("nothing in particular", why); self.assertIn("questions", why); self.assertIn("Short 1", why); self.assertTrue(packs.validate({**weak, "origin": "local_model"}))

    def test_subjects_are_things_that_happened(self):
        self.assertEqual([T.tells_a_story({"title": t, "about": a}) for t, a in (("Alaska", "U.S. state"), ("Roman Empire", "27 BC–476/1453 AD state and civilization"), ("World War I", "Global conflict from 1914 to 1918"))], [0, 0, 0])
        self.assertGreater(T.tells_a_story({"title": "SS Edmund Fitzgerald", "about": "Great Lakes freighter sunk in Lake Superior"}), T.tells_a_story({"title": "Colosseum", "about": "Ancient amphitheatre"}))



class ComingYearsTest(unittest.TestCase):
    """New happenings become subjects without anybody adding them."""
    ROW = {"title": "Great Quake", "bytes": 30000, "languages": 9, "readers": 9000, "about": "Earthquake in the Pacific", "bad": False}

    def test_the_year_moves_on_by_itself(self):
        asked = []; rows = T.collect_new("real-stories-events", datetime(2031, 5, 1, tzinfo=timezone.utc), lambda q: asked.append(q) or ([self.ROW] if "2031 earthquakes" in q else []))
        self.assertIn('deepcat:"2031 earthquakes"', asked); self.assertIn('deepcat:"2030 earthquakes"', asked); self.assertEqual([(r["title"], r["new"], r["since"]) for r in rows], [("Great Quake", True, "2031-05-01")])

    def test_only_happenings_count_as_new_and_no_politics(self):
        ok = lambda t, a: T.fit({**self.ROW, "title": t, "about": a}, "science-universe", True)
        self.assertTrue(ok("Tianwen-2", "Chinese asteroid mission")); self.assertTrue(ok("Solar eclipse of August 12, 2026", "Total eclipse"))
        for t, a in (("Audi A4", "Compact executive car"), ("Fiat 500 (2007)", "City car"), ("London Irish", "Professional English rugby union club"), ("Russian corvette Merkury", "Ship lost in 2026"), ("United States strikes on ships", "2025 operation")): self.assertFalse(ok(t, a), t)

    def test_a_new_event_waits_until_its_facts_are_settled(self):
        with tempfile.TemporaryDirectory() as d:
            data = Path(d); day = lambda n: (datetime.now(timezone.utc) - timedelta(days=n)).strftime("%Y-%m-%d"); (data / T.BANK).write_text('{"updated": "", "topics": {}}'); base = {"about": "Earthquake", "kind": "earthquakes", "readers": 9000, "languages": 9, "new": True}
            T.add_new(data, "real-stories-events", [{**base, "title": "Fresh", "since": day(3)}, {**base, "title": "Settled", "since": day(60)}]); T.add_new(data, "real-stories-events", [{**base, "title": "Settled", "since": day(0)}])
            self.assertEqual([t["title"] for t in T.next_subjects(data, "real-stories-events")], ["Settled"])

    def test_a_dry_list_opens_related_categories(self):
        page = lambda title, *cs: {"title": title, "categories": [{"title": "Category:" + c} for c in cs]}; rows = [{"title": x, "readers": 1} for x in ("A", "B")]
        self.assertEqual(T.neighbours(rows, ["Volcanoes"], lambda **q: [[page("A", "Calderas", "Volcanoes", "1883 disasters"), page("B", "Calderas", "Volcanoes", "1883 disasters", "Only one")]]), ["Calderas"])


class Folder(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(); self.d = Path(self.tmp.name); (self.d / "packs").mkdir()
    def tearDown(self): self.tmp.cleanup()
    def put(self, name, x): (self.d / name).write_text(json.dumps(x), encoding="utf-8")
    def get(self, name): return json.loads((self.d / name).read_text(encoding="utf-8"))
    def bank(self, **by): self.put(T.BANK, {"updated": "2026-12-20T00:00:00+00:00", "topics": by})


class NoDayWithoutAFilm(Folder):
    def test_after_three_months_the_oldest_film_is_told_again(self):
        good = [p for p in PACKS if not p.get("long") and not packs.validate(p)][:3]
        for p in good: self.put(f"packs/{p['id']}.json", p)
        self.put("weekly_schedule.json", {}); row = lambda p, d: {"production_id": f"doc2-{d}-x", "pack_id": p["id"], "status": "produced", "topic": p["title_en"], "subject": p["subject"]}
        self.put("topics.json", [row(good[1], "20261225"), row(good[0], "20261224"), row(good[2], "20270320")])
        self.assertIsNone(A.told_long_ago(self.d, datetime(2027, 1, 20))); p = A.told_long_ago(self.d, datetime(2027, 4, 1)); self.assertEqual((p["remake_of"], p["id"]), (good[0]["id"], good[0]["id"] + "-again-20270401")); self.assertEqual(packs.validate(p), [])
        self.put(f"packs/{p['id']}.json", p); self.put("topics.json", [*self.get("topics.json"), row(p, "20270401")]); self.assertEqual(A.told_long_ago(self.d, datetime(2027, 4, 2))["remake_of"], good[1]["id"])
        self.put("topics.json", [row(good[2], "20270320")]); self.assertIsNone(A.told_long_ago(self.d, datetime(2027, 4, 2)))


class Subjects(Folder):
    def test_no_subject_comes_twice(self):
        self.bank(mystery=[topic("Mary Celeste"), topic("Voynich manuscript"), topic("Nazca Lines", refused="2026-12-01"), topic("Stonehenge")]); self.put("topics.json", [{"subject": "Mary Celeste", "status": "produced", "production_id": "doc2-20250101-x"}])
        self.put("packs/a.json", {"subject": "Stonehenge"}); self.assertEqual([t["title"] for t in T.next_subjects(self.d, "mystery")], ["Voynich manuscript"])
        (self.d / "set_aside").mkdir(); self.put("set_aside/b.json", {"subject": "Voynich manuscript"}); self.assertEqual(T.next_subjects(self.d, "mystery"), []); (self.d / "set_aside/b.json").unlink()
        T.refuse(self.d, "Voynich manuscript"); self.assertEqual(T.next_subjects(self.d, "mystery"), [])

    def test_kinds_our_viewers_like_come_first(self):
        self.bank(s=[topic(f"Ship {i}", "ships", 5000) for i in range(5)] + [topic(f"Comet {i}", "comets", 9000) for i in range(5)]); self.assertTrue(T.next_subjects(self.d, "s")[0]["title"].startswith("Comet")); self.assertEqual(len(T.next_subjects(self.d, "s")), 4, "two of a kind at most")
        self.put("topics.json", [{"production_id": f"p{i}", "subject": f"{'Ship' if i < 4 else 'Comet'} {i % 4}", "status": "produced"} for i in range(8)]); self.put("performance.json", [{"production_id": f"p{i}", "mode": "main", "views": 900 if i < 4 else 50} for i in range(8)])
        self.assertEqual(T.next_subjects(self.d, "s")[0]["title"], "Ship 4")

    def test_only_fitting_articles_and_nothing_cruel(self):
        ok = {"title": "Lake Vostok", "about": "Lake in Antarctica", "bytes": 60000, "languages": 40, "readers": 20000, "bad": False}; self.assertTrue(T.fit(ok))
        for x in ({"bytes": 900}, {"languages": 3}, {"readers": 10}, {"bad": True}, {"title": "List of lakes"}, {"title": "Titanic (1997 film)"}, {"title": "X massacre"}, {"title": "Muhammad", "about": "Founder of Islam"}, {"about": "Hindu deity"}, {"about": "Capital of France"}, {"about": "Greek philosopher (384–322 BC)"}, {"about": ""}): self.assertFalse(T.fit({**ok, **x}), x)

    def test_people_only_as_business_stories(self):
        d = {"title": "John D. Rockefeller", "about": "American oil magnate (1839–1937)", "bytes": 60000, "languages": 40, "readers": 20000, "bad": False}; self.assertTrue(T.fit(d, "business-billionaires")); self.assertFalse(T.fit(d, "real-stories-events"))

    def test_refill_keeps_what_was_known(self):
        self.bank(**{"mystery-unsolved": [topic("Old", refused="2026-01-01"), topic("Kept")]}); fresh = [topic("Old"), *[topic(f"New {i}") for i in range(30)]]
        with patch.object(T, "collect", return_value=fresh): T.refill(self.d, ["mystery-unsolved"])()
        rows = {t["title"]: t for t in self.get(T.BANK)["topics"]["mystery-unsolved"]}; self.assertEqual((len(rows), rows["Old"].get("refused")), (32, "2026-01-01")); self.assertIn("Kept", rows)
        self.assertNotIn("mystery-unsolved", T.stale(self.d), "collected just now, although it is short"); self.assertIn("science-universe", T.stale(self.d))
        with patch.object(T, "collect", return_value=[]): T.refill(self.d, ["mystery-unsolved"])()      # Wikipedia was down
        self.assertEqual(len(self.get(T.BANK)["topics"]["mystery-unsolved"]), 32)


    def test_the_writer_reads_the_list_before_researching(self):
        art = {"title": "Nazca Lines", "url": "https://en.wikipedia.org/wiki/N", "description": "", "coordinates": (1, 2), "sections": [("I", "x" * 9500)], "links": ["https://whc.unesco.org/x"]}; w = types.SimpleNamespace(json=lambda *a, **k: {"best": [2, 3], "unfit": [1]}); W.REFUSED.clear()
        with patch.object(W.R, "article", side_effect=lambda t: {**art, "title": t}), patch.object(W.R, "second_sources", side_effect=lambda a: [] if a["title"] == "Dull" else [{"title": "t", "url": "u", "text": ""}]): got = W.choose(w, "mystery-unsolved", [], lambda n: False, "", ("India", "Dull", "Nazca Lines"))
        self.assertEqual(([a["title"] for a, _ in got], W.REFUSED), (["Nazca Lines"], ["India", "Dull"])); W.REFUSED.clear()
        now = datetime(2026, 12, 31); self.assertTrue(W.fresh_grief({"title": "Sinking of MV Sewol", "description": "2014 maritime disaster", "sections": [("", "306 people died.")]}, now)); self.assertIn("politics", W.not_for_us({"title": "Huawei", "sections": [("", "A company accused of espionage; sanctions followed.")]}, "business-billionaires")); self.assertIn("all ages", W.not_for_us({"title": "Andes flight disaster", "sections": [("", "They ate human flesh.")]}, "real-stories-events")); self.assertIn("business", W.not_for_us({"title": "A lake", "sections": [("", "It is deep.")]}, "business-billionaires")); self.assertEqual(W.not_for_us({"title": "Kodak", "sections": [("", "A company founded to sell film; its products lost the market.")]}, "business-billionaires"), "")
        film = [{"lines": [{"ur": "لفظ " * 20, "en": f"Line {i}."} for i in range(7)]} for _ in range(7)]; W.shorten(film); self.assertLessEqual(W.packs.words([x for c in film for x in c["lines"]]), W.packs.MOST); self.assertTrue(all(c["lines"][0]["en"] == "Line 0." and c["lines"][-1]["en"] == "Line 6." for c in film))
        self.assertTrue(W.fresh_grief({"title": "Malaysia Airlines Flight 370", "description": "2014 aviation incident", "sections": [("", "The aircraft disappeared from radar.")]}, now)); self.assertFalse(W.fresh_grief({"title": "US Airways Flight 1549", "description": "2009 aviation accident", "sections": [("", "All people aboard were rescued.")]}, now)); self.assertTrue(W.fresh_grief({"title": "Air India Flight 171", "description": "2025 aviation accident in India"}, now)); self.assertFalse(W.fresh_grief({"title": "Gimli Glider", "description": "1983 aviation accident"}, now)); self.assertFalse(W.fresh_grief({"title": "Artemis II", "description": "2026 lunar flight"}, now))


class Numbers(unittest.TestCase):
    ART = {"title": "K2", "sections": [("Introduction", "K2, at 8,611 metres above sea level, is the second-highest mountain.")]}

    def ask(self, q):
        return [{"i": n, "l": n, "t": n, "a": a} for n, a in (("Mount Everest", "8848.86"), ("Kilimanjaro", "5895"), ("Wrong", "4000"), ("Mont Blanc", "4806"))]

    def claims(self, qid):
        st = lambda a, unit="Q11573": {"rank": "normal", "mainsnak": {"datavalue": {"value": {"amount": f"+{a}", "unit": f"http://www.wikidata.org/entity/{unit}"}}}}
        return {"P2044": [st(8611), st(8615)], "P2043": [st(77)], "P2046": [st(500, "Q11573")]}

    def test_a_number_needs_both_sources(self):
        texts = {"Mount Everest": "elevation of 8,848.86 m", "Kilimanjaro": "It is 5,895 m high", "Wrong": "It is 4,999 metres", "Mont Blanc": "4,806 m"}; r = K.look_up(self.ART, item=lambda t: "Q43512", claims=self.claims, ask=self.ask, read=texts.get)
        self.assertEqual([f["claim"] for f in r["facts"]], ["The elevation of K2 is 8,611 m."]); self.assertEqual(r["bars"]["labels"], ["K2", "Mount Everest", "Kilimanjaro", "Mont Blanc"])
        self.assertEqual(r["bars"]["unit"], "m")

    def test_wikidata_may_be_down(self):
        def down(*a): raise OSError("down")
        self.assertEqual(K.look_up(self.ART, item=down), {"qid": "", "facts": [], "bars": None})

    def test_units(self):
        self.assertTrue(K.stated(6650, "km", "about 6,650 km (4,130 mi) long")); self.assertFalse(K.stated(6650, "m", "about 6,650 km long")); self.assertFalse(K.stated(5, "km", "5 km")); self.assertEqual(K.shown("P2046", 31.5e9), (31500.0, "km²"))


class Reserve(Folder):
    def test_answers_survive_the_end_of_a_run(self):
        w = llm.Writer(until=time.time() - 1); body = json.dumps({"choices": [{"message": {"content": '{"a": 1}'}}]}).encode()
        class Reply:
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def read(self, *a): return body
        with patch.object(llm, "ANSWERS", self.d / "answers"):
            with patch.object(llm.urllib.request, "urlopen", return_value=Reply()): self.assertEqual(llm.Writer().json("q", {}), {"a": 1})
            self.assertEqual(w.json("q", {}), {"a": 1}, "known answers cost no time")
            with self.assertRaises(llm.OutOfTime): w.json("another question", {})

    def test_writes_until_a_month_is_ready(self):
        made = []
        def new(data, day, now, episode=None, until=None):
            if not made: made.append("dropped"); W.REFUSED.append("Bad Subject"); raise SystemExit("no facts")
            made.append(day["category_slug"]); return {**PACKS[0], "id": f"p{len(made)}", "subject": f"Subject {'abcdefghijklmnopqrstuvwxyz0123456789'[len(made)] * 4}", "title_en": f"{'abcdefghijklmnopqrstuvwxyz0123456789'[len(made)] * 9} title", "category_slug": day["category_slug"]}
        self.bank(x=[topic("Bad Subject")]); out = {}
        with patch.object(A, "DATA", self.d), patch.object(A, "with_state", lambda f, m: f()), patch.object(W, "write_new_pack", new), patch.object(packs, "similarity", return_value=0), patch.object(A, "output", lambda **k: out.update(k) or 0): A.cmd_write(types.SimpleNamespace(minutes=5))
        self.assertEqual((len(made) - 1, out["more"]), (A.RESERVE_DAYS + 1, "")); self.assertTrue(self.get(T.BANK)["topics"]["x"][0]["refused"])

    def test_three_writers_never_take_the_same_category_and_leave_the_machines_to_the_film(self):
        took = {}
        for lane in range(3):
            made = took.setdefault(lane, [])
            def new(data, day, now, episode=None, until=None): made.append(day["category_slug"]); raise llm.OutOfTime
            for d in range(7):
                class Now(datetime):
                    @classmethod
                    def now(cls, tz=None): return datetime(2027, 3, 1 + d, 2, tzinfo=timezone.utc)
                with patch.object(A, "DATA", self.d), patch.object(A, "datetime", Now), patch.object(W, "write_new_pack", new):
                    try: A.write_one(9e12, lane, 3)
                    except llm.OutOfTime: pass
        self.assertTrue(all(took.values())); self.assertFalse(set(took[0]) & set(took[1]) | set(took[1]) & set(took[2]) | set(took[0]) & set(took[2]))
        at = lambda h: datetime(2027, 3, 1, h, tzinfo=timezone.utc); left = lambda lane, h: (A.lane_until(lane, at(h), 235) - at(h).timestamp()) / 60
        self.assertEqual((left(0, 14), left(1, 2), left(2, 12), left(1, 23)), (235, 235, 50, 235)); self.assertLess(left(1, 15), 0)

    def test_a_half_finished_script_goes_on_in_the_next_run(self):
        out = {}
        with patch.object(A, "DATA", self.d), patch.object(W, "write_new_pack", side_effect=llm.OutOfTime), patch.object(A, "output", lambda **k: out.update(k) or 0): A.cmd_write(types.SimpleNamespace(minutes=5))
        self.assertEqual(out["more"], "true")


class Again(Folder):
    def test_a_slice_can_be_rendered_again_beside_the_old_one(self):
        self.put("production_status.json", [{"production_id": "p", "redo": {"5": 2}}])
        with patch.object(A, "DATA", self.d): self.assertEqual([A.slice_name("p", 5), A.slice_name("p", 6), A.slice_name("other", 5)], ["part_005_v2", "part_006", "part_005"])

    def test_one_shot_can_show_another_picture(self):
        self.put("production_status.json", [{"production_id": "p", "swap": {"main:5-4": {"file": "b.jpg"}}}]); (self.d / "bundle").mkdir(); (self.d / "bundle" / "production.json").write_text(json.dumps({"videos": [{"id": "main", "shots": [{"id": "5-3", "params": {"file": "a.jpg"}}, {"id": "5-4", "params": {"file": "a.jpg", "mood": "x"}}]}]}))
        with patch.object(A, "DATA", self.d): got = A.fetch_bundle("p", self.d)["videos"][0]["shots"]
        self.assertEqual([s["params"] for s in got], [{"file": "a.jpg"}, {"file": "b.jpg", "mood": "x"}])


class Caretaker(Folder):
    def look(self, busy=None, now=NOW): return C.look(self.d, now, busy or {})

    def test_the_owner_hears_two_weeks_before_facebook_stops_its_numbers(self):
        for days, told in ((40, False), (10, True)):
            (self.d / "accounts.json").write_text(json.dumps({"facebook": {"data_until": (NOW + timedelta(days=days)).isoformat()}})); self.assertEqual(any("FACEBOOK_KEY_URDU" in t for t in self.look()["tell"]), told)
    def test_restarts_what_stopped_and_nothing_twice(self):
        self.put("production_status.json", [{"production_id": "p", "status": "running", "started_at": "2026-12-27T13:00:00+00:00"}]); self.assertIn((C.PIPELINE, {"resume": "true"}), self.look()["start"]); self.assertEqual([w for w, _ in self.look({C.PIPELINE: 1})["start"]], [C.WRITER]); self.assertEqual(self.look({C.PIPELINE: 1, C.WRITER: 1})["start"], [])
        self.put("production_status.json", [{"production_id": "p", "status": "completed", "started_at": "2026-12-27T13:00:00+00:00"}]); self.assertIn((C.PIPELINE, {"scheduled": "true"}), self.look()["start"]); self.assertNotIn(C.PIPELINE, [w for w, _ in self.look(now=NOW.replace(hour=8))["start"]])
        self.put("studio_settings.json", {"production": False}); self.assertNotIn(C.PIPELINE, [w for w, _ in self.look()["start"]], "the owner switched it off")

    def test_tells_the_owner_only_what_needs_a_person(self):
        [self.put(f"packs/{p['id']}.json", p) for p in PACKS]; self.assertEqual(self.look()["tell"], []); row = {"key": "a|tiktok", "production_id": "a", "platform": "tiktok", "status": "pending", "title": "T", "error": "", "publish_at": (NOW - timedelta(days=2)).isoformat(), "updated_at": NOW.isoformat()}
        self.put("publish_log.json", [row]); self.assertIn("Post with ChatGPT", self.look()["tell"][0]); self.put("publish_log.json", [{**row, "status": "published"}]); self.assertEqual(self.look()["tell"], [])

    def test_old_videos_leave_the_dashboard_files_but_open_posts_stay(self):
        item = lambda day, x="": {"production_id": f"doc2-{day}-a{x}", "main_production_id": f"doc2-{day}-a", "status": "approved"}; post = lambda day, s: {"production_id": f"doc2-{day}-a", "status": s, "publish_at": "2026-09-02T00:00:00+00:00"}
        self.put("review_queue.json", [item("20260901"), item("20260901", "-short-01"), item("20260902"), item("20261220")]); self.put("publish_log.json", [post("20260901", "published"), post("20260902", "pending"), post("20261220", "published")])
        self.assertEqual(C.archive(self.d, NOW), 2); self.assertEqual([i["production_id"] for i in self.get("review_queue.json")], ["doc2-20260902-a", "doc2-20261220-a"]); a = self.get("archive/2026-09.json"); self.assertEqual((len(a["videos"]), len(a["posts"])), (2, 1)); self.assertEqual(C.archive(self.d, NOW), 0)

    def test_views_of_archived_videos_do_not_break_posting(self):
        with patch.dict("os.environ", {"YT_REFRESH_TOKEN": "x"}): self.assertEqual(publisher.views([{"platform": "youtube", "status": "published", "url": "https://youtu.be/abcdefghijk", "production_id": "gone"}], {}), [])


if __name__ == "__main__":
    unittest.main()
