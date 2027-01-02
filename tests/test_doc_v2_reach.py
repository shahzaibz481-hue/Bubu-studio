"""What was added for reach: Roman Urdu hooks, titles in Hindi and Urdu, topics near home, and the layout that waits for the owner."""
import json
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock
from documentary_v2 import graphics, parts, publisher, rivals, roman, seo_learning, seo_scheduler, storyboard

HI, UR = "डाइवर डरा हुआ ऊपर आया। नीचे लाशें ही लाशें हैं!", "diver ڈرا ہوا اوپر آیا۔ نیچے لاشیں ہی لاشیں ہیں!"


class Reach(unittest.TestCase):
    def test_roman_urdu_reads_like_people_write(self):
        self.assertEqual(roman.line(HI, UR), "Diver dara hua upar aaya. Neeche laashen hi laashen hain!")
        self.assertEqual(roman.line("शेयर बाज़ार की कहानी लौंग से शुरू होती है।", "Share بازار کی کہانی لونگ سے شروع ہوتی ہے۔"), "Share bazaar ki kahani laung se shuru hoti hai.")

    def test_every_ready_hook_can_be_written_in_english_letters(self):
        for f in Path("data/doc_v2/packs").glob("*.json"):
            d = json.loads(f.read_text(encoding="utf-8"))
            for x in [d["chapters"][0]["lines"][0], *(s["lines"][0] for s in d["shorts"])]:
                if x.get("hi"): self.assertRegex(roman.line(x["hi"], x["ur"]), r"^[\x20-\x7e’]+$")

    def test_feeds_open_with_the_hook_and_tiktok_gets_no_urdu_letters(self):
        seo = seo_scheduler.build_platform_seo("He Saw Dead People Under the Sea", "Science", "The diver came up in fear.", "s", ["Antikythera mechanism", "ancient computer", "shipwreck", "Greek history"], [{"title": "W", "url": "https://x"}], mode="short", subject="Antikythera Mechanism", native=(UR, HI), roman=roman.line(HI, UR))
        for p in ("tiktok", "instagram"): self.assertTrue(seo[p]["caption"].startswith("Diver dara hua")); self.assertIn("Antikythera", seo[p]["caption"].split("\n")[0])
        self.assertNotIn("The diver came up in fear.", seo["tiktok"]["caption"]); self.assertIn("Comment mein batao", seo["tiktok"]["caption"]); self.assertIn("The diver came up in fear.", seo["instagram"]["caption"])
        self.assertNotRegex(seo["tiktok"]["caption"], r"[\u0600-\u06ff\u0900-\u097f]"); self.assertTrue(seo["facebook"]["caption"].startswith("Diver dara hua")); self.assertTrue(all(c["passed"] for c in seo["checks"]), seo["checks"])

    def test_the_feeds_ask_the_films_own_question_in_everyday_urdu(self):
        lines = [{"en": "The door was sealed.", "hi": "दरवाज़ा बंद था।", "ur": "دروازہ بند تھا۔"}, {"en": "Would you open it, or leave it closed?", "hi": "आप उसे खोलते, या बंद रहने देते?", "ur": "آپ اسے کھولتے، یا بند رہنے دیتے؟"}]
        asked = seo_scheduler.comment_question_roman(lines); self.assertEqual(asked, "Aap use kholte, ya band rahne dete?"); self.assertEqual(seo_scheduler.comment_question_roman(lines[:1]), "")
        make = lambda n, q: seo_scheduler.build_platform_seo("The Sealed Tomb", "History", "The door was sealed.", "s", ["Qin tomb", "emperor", "China", "history"], [{"title": "W", "url": "https://x"}], mode="clip", part=(n, 6), subject="Qin Tomb", roman="Darwaza band tha.", asked=q)
        for p in ("tiktok", "instagram", "facebook"): self.assertIn(f"{asked} Comment mein batao.", make(1, asked)[p]["caption"])
        self.assertEqual(len({make(n, "")["tiktok"]["caption"].split("Comment mein")[0].strip().split("\n")[-1] for n in (1, 2, 3)}), 3)          # parts without a question do not all ask the same

    def test_parts_begin_with_different_pictures_and_strong_sentences(self):
        fps, plain, strong = 24, "The people walked along the road.", "A bomb killed two thousand people."; lines = [{"start": k * 5 + .5, "end": k * 5 + 4.5, "en": strong if k % 4 == 1 else plain} for k in range(48)]; scenes = ["airplane", "coins", "airplane", "mountains", "airplane", "harbour", "airplane", "cave", "airplane", "desert", "airplane", "river"]
        v = {"lines": lines, "duration": 240.0, "fps": fps, "chapter_starts": [0.0], "shots": [{"frames": 20 * fps, "scene": s} for s in scenes]}; at = parts.cut_points(v); first = [parts.scene_at(v, t) for t in at[:-1]]
        self.assertEqual(len(set(first)), 6, first); self.assertTrue(all(parts.S.CLIP_MIN_SECONDS < b - a < parts.S.CLIP_MAX_SECONDS for a, b in zip(at, at[1:]))); self.assertLess(parts.opening_cost({"en": strong}), parts.opening_cost({"en": plain})); self.assertGreater(parts.opening_cost({"en": "How long was the trip?"}), 0)

    def test_the_whole_hook_is_read_in_two_glances(self):
        B = storyboard; self.assertEqual(B.glances("Chaar minute ki khamoshi aam baat thi. Lekin chhay minute ho gaye, aur koi awaz nahi!"), ["Chaar minute ki khamoshi aam baat thi.", "Lekin chhay minute ho gaye, aur koi awaz nahi!"])
        self.assertEqual(B.glances("Zameen ke neeche baadal? Haan, is ghaar ke andar baadal bante hain!")[0], "Zameen ke neeche baadal?"); self.assertEqual(len(B.glances("Teen aadmi ghayab hue, lekin coat sirf do ghayab the!")), 1)
        plan = {"mode": "short", "quick": True, "lines": [{"hi": HI, "ur": UR, "start": .1, "end": 6.0}]}; self.assertEqual(B.second_words(plan), ("", 0.0, 0.0))
        plan["lines"][0].update(hi="चार मिनट की ख़ामोशी आम बात थी। लेकिन छह मिनट हो गए, और कोई आवाज़ नहीं!", ur=""); text, since, until = B.second_words(plan); self.assertTrue(text.startswith("Lekin")); self.assertTrue(1.2 < since < until <= 6.0)

    def test_names_keep_their_english_spelling(self):
        self.assertEqual(roman.line("क्या कोई एक भी कूपर निकला?", "", "Did any one of them turn out to be Cooper?"), "Kya koi ek bhi Cooper nikla?"); self.assertEqual(roman.line("कूपर ने कहा", "", "Cooper said it."), "Cooper ne kaha"); self.assertEqual(roman.names("Kahani khatam", "The boy Khanh came back."), "Kahani khatam")

    def test_tiktok_captions_take_turns_until_the_views_decide(self):
        make = lambda k: seo_scheduler.build_platform_seo("The Sealed Tomb", "History", "The door was sealed.", "s", ["Qin tomb", "emperor", "China", "history"], [{"title": "W", "url": "https://x"}], mode="clip", part=(1, 6), subject="Qin Tomb", roman="Darwaza band tha.", tiktok=k)
        self.assertTrue(make("english")["tiktok"]["caption"].startswith("Qin Tomb: ")); self.assertTrue(make("roman")["tiktok"]["caption"].startswith("Darwaza band tha.")); self.assertTrue(make("english")["instagram"]["caption"].startswith("Darwaza")); self.assertTrue(all(c["passed"] for c in make("english")["checks"]))
        L = seo_learning; self.assertEqual([L.tiktok_opening([], {}, n) for n in (1, 2, 3, 4)], ["english", "english", "english", "roman"])
        def seen(films, e, r): return [{"platform": "tiktok", "mode": "clip", "production_id": f"f{f}-part-0{n}", "url": f"https://t/video/{f}{n}", "text": "Poori kahani" if n % 2 == 0 else "Qin"} for f in range(films) for n in range(1, 7)], {"videos": {f"{f}{n}": {"by_age": {"24": e if n % 2 else r}} for f in range(films) for n in range(1, 7)}}
        self.assertEqual([L.tiktok_opening(*seen(3, 200, 5), n) for n in (1, 2, 3, 4)], ["english"] * 3 + ["roman"]); self.assertEqual(L.tiktok_opening(*seen(3, 5, 200), 1), "roman")
        self.assertEqual(L.tiktok_opening(*seen(2, 5, 200), 1), "english"); self.assertEqual(L.tiktok_opening(*seen(3, 5, 6), 1), "english")          # too few films, or no clear difference

    def test_every_film_leads_to_the_list_of_full_films_once(self):
        calls, saved = [], []
        class Api:
            def __init__(self, name=""): self.name = name
            def __getattr__(self, name): return lambda **k: Api(f"{self.name}.{name}") if not k else Done(f"{self.name}.{name}", k)
        class Done:
            def __init__(self, name, k): self.name, self.k = name, k
            def execute(self):
                calls.append((self.name, self.k))
                if self.name == ".playlists.list": return {"items": [{"snippet": {"title": publisher.FULL_FILMS}, "id": "PL1"}]}
                if self.name == ".videos.list": return {"items": [{"id": i, "snippet": {"title": "T", "description": "Hook\nabout\n\nmore", "categoryId": "27"}} for i in self.k["id"].split(",")]}
                return {}
        row = lambda key, vid, mode, **f: {"key": key, "platform": "youtube", "status": "published", "finished": True, "mode": mode, "url": f"https://www.youtube.com/watch?v={vid}", **f}
        rows = [row("film", "aaaaaaaaaaa", "main"), row("short", "bbbbbbbbbbb", "short"), row("old", "sVqzNPgOsdU", "main"), row("done", "ccccccccccc", "main", listed=True)]
        with mock.patch.dict("os.environ", {"YT_REFRESH_TOKEN": "x"}), mock.patch.dict("sys.modules", {"bot": types.SimpleNamespace(publish=types.SimpleNamespace(_yt=Api))}): publisher.full_films(rows, saved.append)
        self.assertEqual(saved, ["film", "short", "old"]); put = [k["body"]["snippet"]["resourceId"]["videoId"] for n, k in calls if n == ".playlistItems.insert"]; self.assertEqual(put, ["aaaaaaaaaaa"])
        texts = [k["body"]["snippet"]["description"] for n, k in calls if n == ".videos.update"]; self.assertEqual(texts, ["Hook\nabout\n\nAll full films: https://www.youtube.com/playlist?list=PL1\n\nmore"] * 3)

    def test_youtube_titles_in_the_viewers_language(self):
        out = publisher.in_their_letters(f"The diver came up.\n\n{UR}\n{HI}\n\nSources", "Antikythera Mechanism"); self.assertEqual(set(out), {"hi", "ur"})
        self.assertEqual(out["hi"]["title"], f"{HI} | Antikythera Mechanism"); self.assertTrue(all(len(x["title"]) <= 100 and "Sources" in x["description"] for x in out.values()))
        self.assertEqual(publisher.in_their_letters("Only English here.", "X"), {})

    def test_shorts_open_with_the_hindi_hook_and_keep_the_english_name(self):
        for f in sorted(Path("data/doc_v2/packs").glob("*.json")):
            p = json.loads(f.read_text(encoding="utf-8"))
            for sec in p["shorts"]:
                x = sec["lines"][0]; seo = seo_scheduler.build_platform_seo(sec["title_en"], "History", x["en"], "s", p["keywords"], p["sources"], mode="short", subject=p["subject"], native=(x["ur"], x["hi"]), style="hindi"); y = seo["youtube_shorts"]; self.assertLessEqual(len(y["title"]), 100)
                if "hindi" in y["titles"]: self.assertRegex(y["title"], r"^[^|]*[\u0900-\u097f][^|]* \| [^|]*[A-Za-z]"); self.assertEqual(seo["style"], "hindi"); self.assertTrue(seo["checks"][0]["passed"], y["title"])

    def test_films_have_a_hindi_title_with_the_english_name(self):
        """The owner's choice of 29 Dec 2026."""
        for f in sorted(Path("data/doc_v2/packs").glob("*.json")):
            p = json.loads(f.read_text(encoding="utf-8"))
            if p.get("origin") != "curated" and not p.get("title_hi"): continue          # the writer found no good Hindi title: the first Hindi line stands there
            y = seo_scheduler.build_platform_seo(p["title_en"], "History", "h", "s", p["keywords"], p["sources"], subject=p["subject"], title_hi=p["title_hi"], style="hindi"); t = y["youtube"]["title"]
            self.assertTrue(t.startswith(p["title_hi"] + " | ")); self.assertRegex(t, r"\| [A-Z0-9]"); self.assertLessEqual(len(t), 100); self.assertTrue(y["checks"][0]["passed"], t); self.assertNotRegex(y["facebook"]["title"], r"[\u0900-\u097f]")
        film = seo_scheduler.build_platform_seo("A Title of the Film", "History", "h", "s", ["a", "b"], [], subject="Film", native=("", "यह एक कहानी है।"), style="hindi"); self.assertRegex(film["youtube"]["title"], r"^यह एक कहानी है")          # a script without its own title opens with its first line
        self.assertEqual(publisher.in_their_letters("अ" * 20, "X", "हिंदी नाम | X")["hi"]["title"], "हिंदी नाम | X")

    def test_titles_in_other_languages_are_added_once_and_nothing_else_changes(self):
        sent, saved = [], []; yt = mock.MagicMock(); yt.videos().list().execute.return_value = {"items": [{"id": "abcdefghijk", "snippet": {"description": f"A\n{HI}", "defaultLanguage": "en"}, "localizations": {"en": {"title": "T"}}}]}
        yt.videos().update.side_effect = lambda **q: sent.append(q) or mock.MagicMock(); row = {"key": "k", "platform": "youtube", "status": "published", "finished": True, "url": "https://youtu.be/abcdefghijk", "production_id": "p", "title": "T"}
        with mock.patch.dict("os.environ", {"YT_REFRESH_TOKEN": "x"}), mock.patch.dict("sys.modules", {"bot": types.SimpleNamespace(publish=types.SimpleNamespace(_yt=lambda: yt))}): publisher.localise([row, {**row, "localized": True, "key": "done", "url": "https://youtu.be/zzzzzzzzzzz"}], {"p": {"title": "T"}}, saved.append)
        self.assertEqual((saved, len(sent), sent[0]["part"], set(sent[0]["body"]["localizations"])), (["k"], 1, "localizations", {"en", "hi"}))

    def test_topics_near_home_count_more_only_when_the_numbers_say_so(self):
        with tempfile.TemporaryDirectory() as t:
            v = lambda title, s: {"title": title, "strength": s, "views": 50000, "language": "hi"}; save = lambda rows: (Path(t) / rivals.FILE).write_text(json.dumps({"videos": rows}))
            self.assertEqual(rivals.home_pull(Path(t)), 1.0); save([v("Lahore Fort", 9)] * 20 + [v("Moon", 1)] * 20); self.assertEqual(rivals.home_pull(Path(t)), 1.4)
            save([v("Lahore Fort", 9)] * 3 + [v("Moon", 1)] * 20); self.assertEqual(rivals.home_pull(Path(t)), 1.0)
            save([v("11 days, a true survival story", 9)] * 20 + [v("Unsolved mystery", 1)] * 20); pull = rivals.story_pull(Path(t)); self.assertEqual((pull["survival"], pull["unsolved"]), (1.25, .8)); from documentary_v2 import topic_bank as T
            self.assertEqual([T.story_factor({"title": x, "about": "", "kind": "k"}, pull) for x in ("Rescue in the Andes", "Missing aircraft", "K2")], [1.25, .8, 1.0])

    def test_only_stories_about_people_are_called_true_stories(self):
        from documentary_v2.seo_scheduler import build_platform_seo as seo
        make = lambda category, mode: seo("Endurance: 28 Men Against Antarctica", category, "A ship.", "S.", ["Endurance"], [], mode=mode, subject="Endurance", native=("x", "28 आदमी बर्फ़ में फँस गए।"), title_hi="28 आदमी कैसे बचे?", style="hindi")
        self.assertIn("True Story", make("Real Stories & Events", "main")["youtube"]["title"]); self.assertTrue(make("Real Stories & Events", "short")["youtube_shorts"]["title"].endswith("| True Story")); self.assertNotIn("True Story", make("Science & Universe", "main")["youtube"]["title"])

    def test_poster_words_are_short_or_the_whole_title(self):
        self.assertEqual(graphics.poster_words("Lake Vostok: The Lake Buried Under 4 km of Ice"), "4 KM UNDER ICE\nLake Vostok"); self.assertEqual(graphics.poster_words("The Bridge That Fell in a Storm at Night"), "The Bridge That Fell in a Storm at Night")

    def test_a_cover_can_carry_hindi_letters_and_prefers_a_face(self):
        import json, tempfile
        from unittest import mock
        words = json.loads(Path("data/doc_v2/covers.json").read_text()); self.assertTrue(all(x["hi"][-1].startswith("*") and len(x["hi"]) == len(x["lines"]) for x in words.values()))
        self.assertEqual({p.stem for p in Path("data/doc_v2/packs").glob("*.json") if json.loads(p.read_text(encoding="utf-8")).get("origin") == "curated"} - set(words), set(), "every script written by hand has cover words")
        pack = {"id": "new-one", "subject": "Dalda", "title_hi": "डालडा कैसे हर घर पहुँचा?", "title_en": "Dalda: How It Won"}; real = Path.read_text
        for on in (True, False):
            with mock.patch.object(Path, "read_text", lambda s, *a, **k: json.dumps({"cover_hindi": on}) if s.name == "new_look.json" else real(s, *a, **k)):
                got = [graphics.cover_words({"id": "kodak-invented-its-own-end"}, "x")[0], graphics.cover_words(pack, pack["title_en"])[0]]; self.assertEqual(graphics.cover_under({"id": "kodak-invented-its-own-end"}), "APNI HI INVENTION NE DUBO DIYA" if on else ""); self.assertEqual(bool(graphics.cover_under(pack)), on); self.assertFalse(any(ord(c) > 0x24f for c in graphics.cover_under(pack)), "only Latin letters"); self.assertEqual([any("\u0900" <= c <= "\u097f" for c in "".join(g)) for g in got], [on, on])
        shots = [{"scene": "workshop", "frames": 72, "params": {}}, {"scene": "workshop", "frames": 72, "params": {"person": {"who": "engineer", "how": "front"}}}]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(graphics.subprocess, "run"), mock.patch.object(graphics.Image, "open"), mock.patch.object(graphics, "striking", return_value=50.0): self.assertGreater(graphics.best_moment(Path("x"), {"shots": shots, "fps": 24}, Path(d), 0, 6, cover=True), 3)

    def test_the_words_keep_off_the_person(self):
        from PIL import Image
        import numpy as np
        v = {"fps": 24, "shots": [{"frames": 48, "params": {"person": {"who": "engineer", "left": 1}}}, {"frames": 48, "params": {"person": {"who": "engineer"}}}, {"frames": 48, "params": {}}]}
        self.assertEqual([graphics.person_side(v, t) for t in (1, 3, 5)], ["left", "right", ""])
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (1280, 720), (60, 90, 140)).save(Path(t) / "a.png")
            for side in ("left", "right"):
                px = np.asarray(Image.open(graphics.make_cover(Path(t) / "a.png", ["4 KM", "*NEECHE"], "LAKE", Path(t) / "b.jpg", person=side)).convert("RGB"), int); yellow = np.argwhere((px[..., 0] > 200) & (px[..., 1] > 160) & (px[..., 2] < 90))[:, 1].mean(); self.assertEqual(yellow > 640, side == "left")

    def test_every_script_has_a_cover_that_can_be_read_on_a_phone(self):
        from PIL import Image
        packs = [json.loads(p.read_text(encoding="utf-8")) for p in Path("data/doc_v2/packs").glob("*.json")]
        for pack in packs + [{"subject": "A bridge", "title_en": "The Bridge That Fell in a Storm at Night"}]:
            lines, tag = graphics.cover_words(pack, pack["title_en"]); self.assertTrue(1 <= len(lines) <= 3 and lines[-1].startswith("*") and all(x.strip("*") for x in lines), lines); self.assertLessEqual(len(tag), 24)
            if pack in packs: self.assertLessEqual(max(len(x.strip("*")) for x in lines), 14)
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB", (1280, 720), (60, 90, 140)).save(Path(t) / "a.png"); im = Image.open(graphics.make_cover(Path(t) / "a.png", ["4 KM", "*NEECHE"], "LAKE", Path(t) / "a.jpg")); self.assertEqual(im.size, (1280, 720))
            r, g, b = im.crop((1080, 640, 1280, 720)).resize((1, 1)).getpixel((0, 0)); self.assertLess(r, 200)          # nothing under YouTube's time stamp

    def test_a_finished_film_keeps_the_layout_it_was_made_with(self):
        self.assertTrue(parts.close_up()); self.assertTrue(parts.close_up("doc2-20261228-history-x")); self.assertFalse(parts.close_up("doc2-20261227-hidden-world-e326a727"))

    def test_the_closer_layout(self):
        self.assertNotIn("1080:1080", parts.look(Path("a.ass"), "f")); self.assertIn("crop=1080:1080", parts.look(Path("a.ass"), "f", True)); self.assertIn("between(t", parts.look(Path("a.ass"), "f", True, [(1, 2)]))
        plan = {"mode": "clip", "width": 1080, "height": 1920, "fps": 24, "duration": 12, "cues": [], "charts": [], "next": "", "lines": [{"start": 0, "end": 5, "ur": UR, "en": "x", "hi": HI}]}
        with tempfile.TemporaryDirectory() as t:
            old, new = (storyboard.write_ass(plan, "T", "C", Path(t) / f"{c}.ass", badge="Part 1/6", close=c).read_text() for c in (False, True)); self.assertNotIn("Diver", old); self.assertIn("Diver", new)


if __name__ == "__main__": unittest.main()
