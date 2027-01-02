"""The film look of 1 January 2027: pictures follow the words, real cuts, natural colours, yellow key words, the director's questions."""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from documentary_v2 import auto_producer as A, casting, cutaways, filmic, foley, looks, packs, parts, places, render_shard, storyboard
from documentary_v2.qc_gate import run_qc_gate


def say(ur, wav, hi="", rate=0, **_):
    n = len(ur.split()); d = n * .36 / (1 + rate / 100); return {"duration": d, "marks": [(i * d / n, (i + .85) * d / n) for i in range(n)], "engine": "test", "said": ur}


def planned(name):
    pack = json.loads(Path(f"data/doc_v2/packs/{name}.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as t:
        out, _ = looks.dress(pack, Path(t), [], f"doc-20270102-{name}", collect=lambda *a, **k: [], fine=True); return out, A.storyboard_all(out, Path(t), say)

ROOT = Path(__file__).resolve().parent.parent


class Filmic(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.salt, cls.khewra = planned("khewra-salt-mine-secret"); cls.jet, cls.gimli = planned("gimli-glider-no-fuel")

    def said(self, v):
        at = 0
        for s in v["shots"]: a, b = at / v["fps"], (at + s["frames"]) / v["fps"]; at += s["frames"]; yield s, " ".join(c["text"] for c in v["cues"] if min(b, c["end"]) - max(a, c["start"]) > min(.4 * (b - a), .5 * (c["end"] - c["start"]))), b - a

    def test_not_one_frame_is_lost_and_no_view_stays_long(self):
        for v in self.khewra + self.gimli:
            self.assertTrue(v["filmic"]); self.assertEqual(sum(s["frames"] for s in v["shots"]), v["frames"]); self.assertEqual(len({s["id"] for s in v["shots"]}), len(v["shots"]))
            self.assertLess(v["duration"] / len(v["shots"]), 5); self.assertTrue(all(s["frames"] >= 1.2 * v["fps"] for s in v["shots"]))
            for s in v["shots"]:
                if s.get("of"): self.assertLessEqual(s["of"][0] + s["frames"], s["of"][1])

    def test_the_picture_shows_what_is_said(self):
        main = self.khewra[0]; rows = list(self.said(main)); shown = lambda word: [s["scene"] for s, text, _ in rows if word in text.lower()]
        self.assertIn("salt_horses", shown("licking")); self.assertIn("pink_salt", shown("packet")); self.assertIn("lahore_fort", shown("mughals")); self.assertIn("drying_sea", shown("dried"))
        self.assertTrue(any(s["scene"] == "salt_mine" and s["cam"] == 3 for s, text, _ in rows if "mosque" in text.lower()))

    def test_a_flight_is_seen_from_its_cockpit_and_engines(self):
        main = self.gimli[0]; rows = list(self.said(main)); self.assertEqual(main["shots"][0]["scene"], "above_clouds"); self.assertTrue(main["shots"][0]["params"]["stop"])
        self.assertTrue(any(s["scene"] == "cockpit" and s["cam"] == 2 for s, text, _ in rows if "no such page" in text)); self.assertTrue(any(s["scene"] == "cockpit" and s["params"].get("black") for s, _, _ in rows)); self.assertFalse(any((s["params"] or {}).get("person") for s, _, _ in rows), "the crew sits in the cockpit, not on a mountain")
        self.assertIsNone(cutaways.flight("The plane hit the runway.", "day", 0)); self.assertFalse(cutaways.jet_story("A Boeing bomber of the world war. The Boeing fell.")); self.assertFalse(cutaways.jet_story("The Lockheed Electra, an airliner with propellers, an airliner."))

    def test_a_secret_aircraft_is_that_aircraft(self):
        from documentary_v2 import places
        self.assertEqual([places.craft(x, "u2") for x in ("The A-12 was made of titanium", "an Iraqi MiG-21", "then came the F-117", "it landed")], ["a12", "mig", "f117", "u2"])
        pack = json.loads(Path("data/doc_v2/packs/area-51-the-secret-base.json").read_text(encoding="utf-8")); film = " ".join(x["en"] for c in pack["chapters"] for x in c["lines"]); found = [n for _, n in places.fitting("The pilot flew the U-2 over the desert base.", film)]
        self.assertTrue({"secret_base", "spy_plane:u2"} <= set(found)); self.assertFalse({"airplane", "night_village", "mountains"} & set(found)); self.assertNotIn("spy_plane:u2", [n for _, n in places.fitting("The pilot flew the plane.", "The pilot flew the plane over the mountains. The plane fell.")])

    def test_the_tool_builds_what_a_sentence_names(self):
        from documentary_v2 import story_set
        war = "In November 1932 the army went to war with emus in the fields of Australia."; t = story_set.told("They put a machine gun on a truck, and the birds ran ahead.", war, war)
        self.assertEqual((t["land"], t["act"], t["year"]), ("field", "run", 1932)); self.assertEqual(t["things"][0], "emu"); self.assertIn("machine_gun", story_set.named("The machine gun jammed.", 1932)); self.assertIsNone(story_set.told("He thought about it.", war, war))
        self.assertEqual(story_set.told("He had no money, and the telephone rang.", "", "In 1920 a man lived in Boston.")["things"], ["lib:telephone"]); self.assertEqual(story_set.named("The soldiers took the telephone.", -500), ()); self.assertEqual(story_set.told("They hid in a small boat.", "", "1912")["land"], "sea")
        code = Path("documentary_v2/story_set.py").read_text(); self.assertTrue(all(x["size"][2] > 0 and x["words"] for x in story_set.store().values())); self.assertGreaterEqual(len(story_set.store()), 40); self.assertTrue(all(f'"{n}"' in code for n in story_set.GENERAL)); self.assertTrue(story_set.GENERAL <= set(story_set.store()))

    def test_no_car_of_today_in_an_old_story(self):
        lines = [{"en": "November 1932. Two machine guns, and an enemy army ahead."}, {"en": "It had wings, but it could not fly."}]; pack = {"chapters": [{"lines": lines, "shots": []}]}; cues = [{"start": 3 * i, "end": 3 * i + 3, "text": x["en"]} for i, x in enumerate(lines)]
        shots = [{"scene": "desert_drive", "cam": i, "frames": 72, "params": {"fort": False}, "seed": i} for i in range(2)]; got = filmic.direct(shots, cues, 24, pack, " ".join(x["en"] for x in lines))
        self.assertEqual([x["scene"] for x in got], ["story_set"] * 2); self.assertIn("machine_gun", got[0]["params"]["things"]); self.assertIn("river_city", filmic.unfit("The boat was lowered.", 1912)); self.assertNotIn("river_city", filmic.unfit("The boat crossed the river.", 1990)); pack["chapters"][0]["lines"] = [{"en": "In 2015 a jeep drove through the desert."}]
        self.assertIn("desert_drive", [x["scene"] for x in filmic.direct(shots, cues[1:], 24, pack, "In 2015 a jeep drove through the desert.")])

    def test_paper_belongs_to_stories_with_paper(self):
        self.assertEqual(cutaways.page("A letter from his mother came."), "letter"); self.assertEqual(cutaways.page("He wrote it down."), "book"); self.assertEqual(cutaways.page("The letters of the alphabet"), ""); self.assertTrue(cutaways.long_ago("It was 326 BC.")); self.assertFalse(cutaways.long_ago("In 1920 and 1921."))

    def test_people_of_today_may_stand_in_an_old_story(self):
        self.assertTrue(casting.of_our_time(self.salt)); self.assertEqual(casting.follow(self.salt, ["He drove one tunnel. Warth was his name."]), [""]); who = [s for v in self.khewra for s in v["shots"] if (s["params"] or {}).get("person")]; self.assertTrue(who)

    def test_key_words(self):
        mark = lambda t: " ".join(t.split()[slice(*filmic.stress(t))])
        self.assertEqual(mark("Inside there are forty kilometres of tunnels"), "forty kilometres"); self.assertEqual(mark("and nobody on board knew"), "nobody"); self.assertEqual(mark("This was it"), ""); self.assertEqual(mark("Then the soldiers saw something odd."), "soldiers")

    def test_subtitles_in_the_new_letters(self):
        with tempfile.TemporaryDirectory() as t: text = storyboard.write_ass(self.khewra[0], "Khewra", "Sources: x", Path(t) / "a.ass", close=True).read_text()
        self.assertEqual(text.count("Style: Cap,"), 1); self.assertIn("Style: Cap,Inter Display SemiBold", text); self.assertIn(r"{\c&H005CCEFF&}Nineteen{", text); self.assertTrue(Path("documentary_v2/assets/InterDisplay-SemiBold.otf").is_file())

    def test_colours_stay_natural(self):
        skin = Image.new("RGB", (64, 64), (196, 150, 124)); r, g, b = render_shard.grade(skin, 1, filmic.FACE_COLOUR, natural=True).getpixel((32, 32)); self.assertLess(abs(r - 196) + abs(g - 150) + abs(b - 124), 12)
        self.assertTrue(filmic.natural((1080, 1920)).endswith(",")); self.assertIn("saturation=1.0", parts.look(Path("a"), "f", natural=True)); self.assertIn("saturation=1.45", parts.look(Path("a"), "f"))

    def test_sounds_only_where_the_picture_makes_them(self):
        self.assertEqual(foley.doings(self.khewra[0]["shots"], 24), []); made = {x[1] for x in foley.doings(self.gimli[0]["shots"], 24)}; self.assertTrue({"rundown", "bong", "engine"} <= made); x = foley.track(4.0, [{"scene": "reading", "frames": 96, "params": {"kind": "book"}}], 24); self.assertEqual(x.shape, (4 * 48000, 2)); self.assertGreater(abs(x).max(), 0)

    def test_the_directors_questions_never_hold_a_film_back(self):
        notes = filmic.creative(self.khewra[0], self.salt); self.assertEqual([n for n, _, _ in notes], ["director_hook", "director_cutting", "director_no_repeats", "director_no_filler", "director_people", "director_chapters_pull"]); self.assertTrue(notes[0][1])
        q = run_qc_gate(Path("none.mp4"), None, {}, [], {}, "x", advice=[("director_hook", False, "weak")]); mine = [c for c in q["checks"] if c["name"] == "director_hook"]; self.assertEqual(mine[0]["severity"], "warning"); self.assertEqual(q["blocking_failure_count"], sum(not c["passed"] and c["severity"] == "error" for c in q["checks"]))

    def test_a_film_without_the_flag_keeps_the_older_look(self):
        self.assertEqual(render_shard.size_of({"width": 1920, "height": 1080, "shots": [{"frames": 10}], "fps": 24}, True), 75); self.assertEqual(render_shard.size_of({"width": 1920, "height": 1080, "shots": [{"frames": 10}], "fps": 24, "filmic": True}, True), 60)



class Library(unittest.TestCase):
    """The store of real models: what may be in it, when a word calls a model, and that every maker is named."""
    def test_every_model_is_complete_and_free(self):
        from documentary_v2 import library, story_set
        rows = library.rows(); self.assertGreater(len(rows), 600)
        for w, x in rows.items():
            self.assertRegex(x["path"], r"^glbs/\d{3}-\d{3}/[0-9a-zA-Z]+\.glb$", w); self.assertIn(x["free"], ("by", "cc0"), w); self.assertIn(x["place"], library.LIFE, w); self.assertTrue(x["by"] and x["name"], w); self.assertEqual(len(x["box"]), 3, w); self.assertTrue(0 < max(x["box"]) < 2000 and min(x["box"]) >= 0, w)
        self.assertTrue({"lib:" + w for w in rows} <= set(story_set.store()))

    def test_a_word_with_two_meanings_needs_an_owner(self):
        from documentary_v2 import library
        got = lambda text: [n for _, n in library.named(text)]
        for text in ("Then a huge wave rose from the sea.", "This man saw a pole in the ground.", "They became the first to cross the land.", "It is the size of a dog.", "He went in with three tanks of air.", "Boats would only ferry people across.", "These birds face machine guns like tanks.", "They reached Elephant Island."): self.assertEqual([n for n in got(text) if n != "lib:machine gun"], [], text)
        self.assertEqual(got("Forty camels walked through the sand."), ["lib:camel"]); self.assertIn("lib:throne", got("Then a child was put on the throne.")); self.assertEqual(got("No camels came."), [])

    def test_nothing_of_today_in_an_old_story(self):
        from documentary_v2 import story_set
        self.assertNotIn("lib:rocket", story_set.named("Then the ship fired a rocket.", 1912)); self.assertNotIn("lib:radio", story_set.named("He sat at the radio.", 1912)); self.assertIn("lib:rocket", story_set.named("A rocket lifted off.", 1977))

    def test_makers_are_named_under_the_video(self):
        from documentary_v2 import library
        from documentary_v2.auto_producer import add_models
        w = next(w for w, x in library.rows().items() if x["free"] == "by"); free = next(w for w, x in library.rows().items() if x["free"] == "cc0"); shot = lambda n: {"scene": "story_set", "params": {"things": ["lib:" + n]}}
        seo = {"youtube": {"description": "Text"}, "tiktok": {"caption": "Text"}, "instagram": {"caption": "x" * 2140}}; add_models(seo, [shot(w), shot(w), shot(free)]); by = library.rows()[w]["by"]
        self.assertEqual(seo["youtube"]["description"].count(by), 1); self.assertIn(by, seo["tiktok"]["caption"]); self.assertEqual(seo["instagram"]["caption"], "x" * 2140); self.assertNotIn(library.rows()[free]["by"], seo["youtube"]["description"])
        plain = {"youtube": {"description": "Text"}}; add_models(plain, [{"scene": "cave", "params": {}}]); self.assertEqual(plain["youtube"]["description"], "Text")

    def test_a_third_look_is_exchanged_for_something_already_told(self):
        from documentary_v2 import filmic
        own = "Forty camels walked through the sand. The box was on only one. Later a child was put on the throne."
        new = filmic.spare("The box was on only one.", ["Forty camels walked through the sand."], own, [], ("diamond", 0), {("diamond", 0): 2}, own)
        self.assertEqual(new["params"]["things"][0], "lib:camel"); self.assertIsNone(filmic.spare("The box was on only one.", [], own, [], ("diamond", 0), {("diamond", 0): 1}, own))

    def test_animals_walk_without_sliding_apart(self):
        """Every animal of the store knows how it moves, and its body stays whole while the legs go."""
        import numpy as np
        from documentary_v2 import gait, library, story_set
        kinds = {w: x["gait"] for w, x in library.rows().items() if x.get("gait")}; self.assertGreater(len(kinds), 70); self.assertTrue(set(kinds.values()) <= {"walk", "hop", "crawl", "swim", "whale", "flap", "glide", "pulse", "idle"})
        self.assertTrue(all(story_set.store()["lib:" + w]["pace"] for w, k in kinds.items() if k == "walk" and library.rows()[w].get("moves") == "walk"))
        box = lambda x, y, z, a, b, c: np.array([(x + i * a / 6, y + j * b / 6, z + k * c / 6) for i in range(-3, 4) for j in range(-3, 4) for k in range(-3, 4)]); horse = np.concatenate([box(0, 0, 1.2, .5, 1.6, .5), *[box(e * .2, f * .7, .5, .12, .14, 1.0) for e in (-1, 1) for f in (-1, 1)]])
        b = gait.Body(horse); feet = horse[:, 2] < .1; moved = [b.walk(t / 10, 1.4, 0, False) for t in range(12)]
        self.assertTrue(all(np.isfinite(v).all() and abs(v - horse).max() < .7 for v in moved)); self.assertGreater(max(abs(v - horse)[feet].max() for v in moved), .15); self.assertLess(max(abs(v - horse)[horse[:, 2] > 1.1].max() for v in moved), .12); self.assertTrue(np.allclose(b.idle(0, 0)[feet], horse[feet], atol=.02))

    def test_no_sails_in_the_age_of_steamers(self):
        from documentary_v2 import filmic, story_set
        late = "In 1912 the ship left Southampton. The captain was on board."; old = "In 1872 the ship left New York. The captain was on board."
        self.assertTrue({"ocean_ship", "ship_deck"} <= filmic.unfit(late, 1912)); self.assertFalse({"ocean_ship", "ship_deck"} & filmic.unfit(old, 1872)); self.assertEqual(story_set.told("The ship was sinking.", "", late)["things"], ["lib:titanic"]); self.assertFalse(story_set.steam("In 1915 the schooner lay in the ice."))

    def test_the_second_look_comes_from_the_other_side(self):
        from documentary_v2 import story_set
        seen = []
        for _ in range(10): v = story_set.view("lib:camel", seen, seen[-1][0] if seen else None); seen.append((v["cam"], v["mirror"]))
        self.assertEqual(len(set(seen)), 10); self.assertTrue(all(a[0] != b[0] for a, b in zip(seen, seen[1:])))

    def test_the_people_of_the_sets_exist(self):
        from documentary_v2 import actors
        for n in {*actors.MEN, *actors.WOMEN}: self.assertTrue((ROOT / "documentary_v2" / "assets" / "cast" / f"{n}.npz").exists(), n)



class Air(unittest.TestCase):
    """HDRI light and the particles of the air."""
    def light(self, scene, **p):
        from documentary_v2.air import light_of
        return light_of({"scene": scene, "params": p})

    def test_light_fits_the_place_and_the_hour(self):
        for want, scene, p in [("sunrise", "story_set", {"land": "desert", "sky": "dawn"}), ("night", "story_set", {"land": "sea", "sky": "night"}), ("interior", "story_set", {"land": "room"}), ("studio", "story_set", {"land": "museum"}), ("forest", "story_set", {"land": "forest"}), ("city", "story_set", {"land": "street", "sky": "day"}), ("night", "story_set", {"land": "street", "sky": "night"}), ("sunset", "lahore_fort", {})]:
            self.assertEqual(self.light(scene, **p), want, (scene, p))

    def test_no_sky_light_under_the_ground_or_in_the_deep(self):
        for scene, p in [("story_set", {"land": "deep"}), ("story_set", {"land": "mine"}), ("salt_mine", {}), ("cave", {})]: self.assertEqual(self.light(scene, **p), "", scene)

    def test_snow_falls_only_when_the_words_say_so(self):
        from documentary_v2 import finer
        scene = sorted(finer.OPEN - finer.SEA)[0]
        self.assertTrue(finer.told(scene, "A blizzard hit the camp.").get("snowfall"))
        for words in ("They walked over old snow.", "The sun was hot.", "There was no blizzard that day."): self.assertFalse(finer.told(scene, words).get("snowfall"), words)

    def test_a_sick_horse_gets_no_bed(self):
        from documentary_v2 import story_set
        self.assertNotIn("bed", (story_set.told("The story says that the sick horses began to get well.", "", "Horses.") or {}).get("things", [])); self.assertIn("bed", story_set.told("The sick men lay in a hospital bed.", "", "Men.")["things"])

    def test_inside_a_mine_things_stay_inside(self):
        from documentary_v2 import story_set
        film = "The salt mine is old. The mines are deep. This mine has salt and salt and salt. Miners cut it."
        self.assertEqual(story_set.told("That train still goes in today.", "", film), {"land": "mine", "things": ["lib:minecart"], "act": "run", "rock": "salt", "year": story_set.year_of(film)})
        self.assertEqual(story_set.told("Every year 250,000 people go inside the mountain to see it.", "", film)["things"], ["crowd"]); self.assertNotEqual((story_set.told("The train left the town.", "", "A train. A town.") or {}).get("land"), "mine")

    def test_the_rock_stays_the_same_from_one_camera_to_the_next(self):
        import inspect; from documentary_v2 import filmic
        self.assertIn('"rock"', inspect.getsource(filmic))

    def test_the_things_of_the_new_stories_stand_where_they_belong(self):
        from documentary_v2 import story_set; t = lambda words, film: story_set.told(words, "", film); nome, town = "In 1925 the snow lay deep.", "In 1962 a town in America."
        self.assertEqual((t("Togo led the sled on.", nome)["land"], t("Togo led the sled on.", nome)["things"]), ("snow", ["dog_team"])); self.assertEqual((t("The fire took no days off.", town)["land"], t("One man would keep the coal.", town)["things"]), ("mine", ["coal_fire"]))
        self.assertEqual(t("Our people eat noodles.", "In 1958 in Japan.")["things"], ["noodles"]); self.assertEqual(t("A wave of syrup came down the street.", "In 1919.")["things"], ["syrup"]); self.assertEqual(t("Every time the vat was filled, it groaned.", "In 1919.")["things"], ["vat"])
        self.assertNotIn("syrup", story_set.named("A wave came over the ship.", 1919)); self.assertEqual(story_set.named("He checked the petrol.", 1900), ())

    def test_planning_needs_no_blender(self):
        import subprocess, sys
        out = subprocess.run([sys.executable, "-c", "import sys; sys.modules['bpy'] = None; sys.modules['mathutils'] = None; import documentary_v2.air, documentary_v2.finer as f; f.told('castle', 'snow fell')"], capture_output=True, text=True); self.assertEqual(out.returncode, 0, out.stderr)

if __name__ == "__main__": unittest.main()
