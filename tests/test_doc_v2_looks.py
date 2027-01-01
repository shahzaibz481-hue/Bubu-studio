"""Every film shows its own subject and never looks like an earlier one."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from documentary_v2 import imagery, looks, packs, places

PACKS = {p["id"]: p for p in packs.load_all(Path("data/doc_v2/packs"))}


def row(title="Harbour at dawn", licence="Public domain", **info):
    return {"title": f"File:{title}.jpg", "imageinfo": [{"mime": "image/jpeg", "width": 3000, "height": 2000, "size": 900000, "thumburl": "https://thumb.wikimedia.org/a/960px-a.jpg", "descriptionurl": "https://commons.wikimedia.org/a", **info, "extmetadata": {"LicenseShortName": {"value": licence}, "Artist": {"value": "<a>Jane Roe</a>"}, "ImageDescription": {"value": "A harbour"}, **info.get("extmetadata", {})}}]}


def fake(n, detail=True):
    def collect(subject, pages, told, folder, tones, used, also=(), want=26):
        told = [sorted(imagery.stems(t), key=lambda w: w not in imagery.stems(subject)) for t in told]
        return [{"file": f"p{k:02d}.jpg", "detail": f"p{k:02d}d.jpg" if detail else "", "ratio": 1.5, "strike": float(k == 7) * 9 + k / 100, "words": told[k % len(told)][:6], "title": f"{subject} {k}", "credit": "public domain, Wikimedia Commons", "page": ""} for k in range(n) if f"{subject} {k}" not in used]
    return collect


def hills(lat, lon, km, out, points=420):
    y, x = np.mgrid[-1:1:60j, -1:1:60j]; np.savez_compressed(out, z=(900 * np.exp(-6 * (x * x + y * y)) - 50).astype(np.float32), km=km, x=0.0, y=0.0); return out


class LooksTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.dir = Path(self.tmp.name); p = mock.patch("documentary_v2.relief.fetch", hills); p.start(); self.addCleanup(p.stop)

    def test_a_plain_word_does_not_make_a_picture_belong_to_the_film(self):
        from documentary_v2 import imagery as I, looks
        key = I.key_of("Flannan Isles Lighthouse"); park = I.stems("Every Kid in a Park at the lighthouse"); self.assertFalse(key & park); self.assertFalse(I.belongs("lighthouse mystery", park, key))
        self.assertTrue(I.belongs("=lighthouse keeper", I.stems("The lighthouse keeper in 1900"), key)); self.assertFalse(I.belongs("=lighthouse keeper", park, key))
        self.assertTrue(I.key_of("Black hole")); self.assertEqual(looks.words_for({"pictures_of": ["Ta Prohm"], "keywords": ["Khmer Empire"]}), ("=Ta Prohm", "Khmer Empire"))

    def test_a_busy_picture_search_is_remembered(self):
        import json as J
        from unittest import mock
        from documentary_v2 import imagery, looks
        pack = {"id": "x", "title_en": "Angkor Wat", "subject": "Angkor Wat", "keywords": [], "sources": [], "chapters": [], "shorts": []}
        with mock.patch.object(imagery.research, "fetch", lambda *a, **k: J.dumps({"error": {"code": "too-busy"}})), mock.patch.object(imagery.time, "sleep"): row = looks.scout(pack)
        self.assertEqual(row["pictures"], 0); self.assertGreater(row["busy"], 0)
        with mock.patch.object(imagery, "candidates", lambda *a: []): self.assertNotIn("busy", looks.scout(pack))

    def test_an_old_city_has_no_skyscrapers(self):
        from documentary_v2 import places
        film = "In 1845 two ships left. In 1850 the officers waited in London. In 2014 the company found one."; names = lambda t: [n for _, n in places.fitting(t, film, ("modern_city",))]
        self.assertNotIn("modern_city", names("The officers waited in London.")); self.assertIn("modern_city", names("In 2014 the company found one."))

    def test_no_landscape_without_its_heights(self):
        for name in ("area-51-the-secret-base", "koh-i-noor-the-diamond-curse"):
            if name not in PACKS: continue
            for lands in (hills, mock.Mock(side_effect=OSError("no net"))):
                with mock.patch("documentary_v2.relief.fetch", lands): film, _ = looks.dress(PACKS[name], Path(tempfile.mkdtemp()), [], "x", lambda *a, **k: [], fine=True)
                self.assertEqual([s for c in film["chapters"] + film["shorts"] for s in c["shots"] if s["scene"] == "terrain" and not s["params"].get("file")], [], name)

    def dress(self, pack, past=(), n=24, pid="x"): return looks.dress(PACKS[pack], self.dir, list(past), pid, fake(n))

    def test_a_temple_and_a_cave_belong_to_their_own_story(self):
        from documentary_v2 import places
        self.assertEqual(places.extras("jungle_temple", "The jungle grew over it.", "Angkor in Cambodia. The jungle grew over it."), {"style": "khmer"})
        self.assertEqual(places.extras("jungle_temple", "The jungle grew over it.", "The Maya built temples."), {})
        cave = "A cave with a jungle inside. Trees grow where the roof fell in."
        found = [name for _, name in places.fitting(cave, cave)]
        self.assertEqual(found[0], "cave_jungle"); self.assertNotIn("jungle_temple", found)

    def test_the_shorts_of_a_day_open_on_different_pictures(self):
        for name in [k for k in PACKS if any(w in PACKS[k]["id"] for w in ("cooper", "vostok", "kodak"))]:
            with mock.patch("documentary_v2.relief.fetch", hills): film, _ = looks.dress(PACKS[name], Path(tempfile.mkdtemp()), [], "x", fake(24))
            first = [(s["scene"], (s.get("params") or {}).get("file")) for s in (sec["shots"][0] for sec in film["shorts"])]; self.assertEqual(len(set(first)), len(first), (name, first))

    def test_new_places_wait_for_the_owners_yes(self):
        pack = next(p for p in PACKS.values() if "mohenjo" in p["id"])
        with mock.patch("documentary_v2.relief.fetch", hills): film, _ = looks.dress(pack, Path(tempfile.mkdtemp()), [], "gate", fake(24), new_places=False)
        shown = {s["scene"] for sec in film["chapters"] + film["shorts"] for s in sec["shots"]}
        self.assertFalse(shown & packs.STORY_SCENES); self.assertFalse(film["look"]["new_places"]); self.assertTrue(all(len(sec["shots"]) >= 3 for sec in film["chapters"] + film["shorts"]))
        self.assertIn('"new_look.json", {}).get("approved") is True', Path("documentary_v2/auto_producer.py").read_text())

    def test_a_film_is_mostly_modelled_3d_with_photographs_as_evidence(self):
        for name in PACKS:
            with self.subTest(name=name):
                film, seen = self.dress(name, n=60 if PACKS[name].get("long") else 24)      # a long film looks for 66 pictures
                for sec in film["chapters"] + film["shorts"]: self.assertGreaterEqual(places.share(sec["shots"]), .55, sec["title_en"]); self.assertEqual(len(sec["shots"]), 5)
                self.assertTrue(seen["pictures"]); self.assertTrue(places.modelled(film["chapters"][0]["shots"][0])); self.assertFalse([b for b in packs.validate(film) if "scene" in b])

    def test_nothing_of_today_in_a_story_of_long_ago(self):
        for name in ("titanic-the-last-night", "the-day-the-dinosaurs-died", "the-man-who-stole-tea"):
            film, _ = self.dress(name, n=60)
            for sec in film["chapters"] + film["shorts"]:
                if places.count(places.NOWADAYS, " ".join(x["en"] for x in sec["lines"])): continue
                self.assertFalse({s["scene"] for s in sec["shots"] if places.name_of(s) in places.OF_TODAY}, (name, sec["title_en"]))
        self.assertNotIn("ice_camp", {s["scene"] for c in self.dress("titanic-the-last-night")[0]["chapters"] for s in c["shots"]}); self.assertFalse(places.long_ago("In 1955 a plane flew. In 1962 it was shown. In 1911 nobody flew.")); self.assertTrue(places.long_ago("It sank in 1912 and was found in 1985. Work began in 1909."))

    def test_places_follow_what_is_told(self):
        names = lambda film: {s["scene"] for c in film["chapters"] + film["shorts"] for s in c["shots"]}
        self.assertLessEqual({"tulip_field", "canal_town", "auction_room", "coins"}, names(self.dress("tulip-mania-five-houses")[0])); self.assertLessEqual({"ice_ship", "lifeboat"}, names(self.dress("shackleton-endurance-survival")[0])); self.assertLessEqual({"ocean_ship", "ship_deck"}, names(self.dress("mary-celeste-ghost-ship")[0]))
        self.assertFalse({"canal_town", "castle", "night_village", "modern_city", "train"} & names(self.dress("mohenjo-daro-water-city")[0])); self.assertIn("under_ice", names(self.dress("lake-vostok-hidden-lake")[0]))

    def test_stories_from_home_are_shown_in_their_own_places(self):
        names = lambda film: {s["scene"] for c in film["chapters"] + film["shorts"] for s in c["shots"]}
        mine, fort, lake = (names(self.dress(x)[0]) for x in ("khewra-salt-mine-secret", "koh-i-noor-boy-king", "roopkund-lake-of-skeletons"))
        self.assertIn("salt_mine", mine); self.assertFalse({"mountains", "ancient_city", "old_well", "train", "castle"} & mine, "no snow peaks, brick city or steam railway in a salt mine")
        self.assertTrue({"lahore_fort", "diamond"} <= fort); self.assertFalse({"castle", "mountains", "bone_lake"} & fort, "no European castle for the king of Lahore"); self.assertIn("bone_lake", lake); self.assertFalse({"lahore_fort", "diamond", "salt_mine"} & lake)
        self.assertEqual(places.extras("diamond", "It came down to about 105 carats."), {"cut": "new"}); self.assertEqual(places.extras("diamond", "It was tied to his arm."), {}); self.assertEqual(places.extras("bone_lake", "Balls of ice fall."), {"hail": True})

    def test_every_place_exists_and_has_the_cameras_it_promises(self):
        import re
        code = Path("documentary_v2/scenes_story.py").read_text() + Path("documentary_v2/scenes.py").read_text() + Path("documentary_v2/drama.py").read_text() + Path("documentary_v2/homeland.py").read_text() + Path("documentary_v2/salt.py").read_text() + Path("documentary_v2/spy_planes.py").read_text()
        for name in places.PLACES:
            scene = places.split(name)[0]; self.assertIn(scene, packs.SCENE_NAMES)
            if scene in ("desert_drive", "spy_plane", "secret_base"): continue          # its cameras ride along, see cinema.py; those of the secret aircraft: cam % 5 in spy_planes.py
            body = code[code.index(f"def {scene}("):]; body = body[:body.find("\ndef ", 5)]; self.assertGreaterEqual(len(re.findall(r"\], \d+\)", body[body.rindex("s.pick("):])), places.cameras(name), name)

    def test_the_strongest_pictures_are_the_first_ones_of_each_video(self):
        film, _ = self.dress("krakatoa-loudest-sound"); first = [next(s["params"]["file"] for s in c["shots"] if s["scene"].startswith("pic_")) for c in [film["chapters"][0], *film["shorts"]]]; self.assertEqual(first[0], "look/p07.jpg"); self.assertEqual(len(set(first)), 3)

    def test_no_picture_twice_in_the_same_form(self):
        film, _ = self.dress("krakatoa-loudest-sound"); files = [s["params"]["file"] for c in film["chapters"] for s in c["shots"] if s["scene"].startswith("pic_")]; self.assertEqual(len(files), len(set(files)))

    def test_no_clip_twice_in_a_whole_day_of_videos(self):
        for n in (9, 14, 24):
            film, _ = self.dress("krakatoa-loudest-sound", n=n); clips = [(s["scene"], s["params"].get("file"), s["cam"], looks.sky_of(s)) if places.modelled(s) else (s["scene"], s["params"].get("file")) for c in film["chapters"] + film["shorts"] for s in c["shots"] if s["scene"] not in packs.DATA_SCENES]; self.assertEqual(len(clips), len(set(clips)), n)

    def test_ready_made_scenes_of_recent_films_do_not_return(self):
        _, first = self.dress("dutch-east-india-company-voc", pid="a"); film, second = self.dress("krakatoa-loudest-sound", [first], pid="b")
        views = lambda seen: {(s["scene"], s["cam"], looks.sky_of(s)) for sec in seen["shots"] for s in sec if places.modelled(s) and s["scene"] not in packs.DATA_SCENES | {"terrain"}}; self.assertFalse(views(first) & views(second)); self.assertNotEqual(first["palette"], second["palette"]); self.assertNotEqual(first["ways"], second["ways"]); self.assertFalse(set(first["pictures"]) & set(second["pictures"]))

    def test_every_waiting_script_gets_a_valid_look_even_without_pictures(self):
        for name in PACKS:
            for n in (0, 3, 24):
                with self.subTest(name=name, pictures=n): film, _ = self.dress(name, n=n); self.assertFalse([b for b in packs.validate(film) if "scene" in b or "empty" in b or "map" in b]); self.assertTrue(all(len(c["shots"]) >= 2 for c in film["chapters"] + film["shorts"]))

    def test_the_same_production_always_gets_the_same_look(self): self.assertEqual(self.dress("krakatoa-loudest-sound"), self.dress("krakatoa-loudest-sound"))

    def test_only_free_pictures_without_maps_are_used(self):
        self.assertEqual(imagery.usable(row())["credit"], "Jane Roe, public domain, Wikimedia Commons"); self.assertTrue(imagery.usable(row(licence="CC BY 4.0"))); self.assertTrue(imagery.usable(row(licence="CC0")))
        for licence in ("CC BY-SA 4.0", "CC BY-NC 2.0", "Fair use", "GFDL", ""): self.assertIsNone(imagery.usable(row(licence=licence)), licence)
        for title in ("Map of India", "Pakistan location map", "Flag of Java", "Kashmir valley", "Company logo", "Prophet Muhammad", "Dead bodies on the beach"): self.assertIsNone(imagery.usable(row(title)), title)
        self.assertIsNone(imagery.usable(row(width=500, height=300))); self.assertIn("/1920px-", imagery.usable(row())["url"]); self.assertIn("/1280px-", imagery.usable(row(width=1500))["url"])

    def test_museum_pictures_follow_the_same_rules(self):
        row = {"title": "Eruption of Krakatoa, 1888", "width": 2000, "height": 1400, "license": "pdm", "source": "met", "provider": "met", "url": "u", "foreign_landing_url": "f", "creator": "Anonymous"}
        self.assertEqual(imagery.museum_picture(row)["credit"], "public domain, met")
        for bad in ({"license": "by-sa"}, {"source": "flickr"}, {"title": "Map of Krakatoa"}, {"width": 800}): self.assertIsNone(imagery.museum_picture({**row, **bad}))

    def test_museums_are_asked_when_wikimedia_does_not_answer(self):
        from unittest import mock
        with mock.patch.object(imagery, "search", side_effect=OSError("busy")), mock.patch.object(imagery, "museums", return_value=[{"title": "a"}]): self.assertEqual(imagery.candidates("Krakatoa", [], []), [{"title": "a"}])

    def test_a_script_with_too_few_pictures_waits(self):
        self.assertTrue(looks.thin("a", {"a": {"pictures": 3}})); self.assertFalse(looks.thin("a", {"a": {"pictures": 30}})); self.assertFalse(looks.thin("new", {}))

    def test_words_for_a_kind_of_story_bring_no_strange_pictures(self):
        fits = lambda q, about, subject: imagery.belongs(q, imagery.stems(about), imagery.key_of(subject))
        self.assertFalse(fits("unsolved mystery", "An unsolved mystery of the ground of Mars", "D. B. Cooper")); self.assertFalse(fits("lost city", "The Lost City, film poster of 1920", "Angkor Wat")); self.assertFalse(fits("history mystery", "Yacht Mystery off North", "Mary Celeste"))
        self.assertTrue(fits("Captain Briggs", "Lap desk of Captain Benjamin Briggs", "Mary Celeste")); self.assertTrue(fits("unsolved mystery", "The Cooper case, an unsolved mystery", "D. B. Cooper")); self.assertEqual(imagery.key_of("Mary Celeste"), {"celest"}); self.assertEqual(imagery.key_of("Angkor Wat"), {"angkor"})

    def test_animals_named_after_the_subject_are_left_out(self):
        self.assertTrue(imagery.named_after("Krakatoa", "Hypselodoris krakatoa 2")); self.assertFalse(imagery.named_after("Krakatoa", "Anak Krakatoa erupts")); self.assertFalse(imagery.named_after("Mary Celeste", "The Mary Celeste in 1861"))

    def test_pictures_the_check_of_the_waiting_scripts_brought_up_stay_out(self):
        self.assertTrue(imagery.out_of_place("Columbia_River_Washington_Temple", "D. B. Cooper jumped over the Columbia River")); self.assertFalse(imagery.out_of_place("Angkor Wat temple", "The temple in the jungle"))
        self.assertTrue(imagery.named_after("Google", "The Ambassadors - Google Art Project")); self.assertFalse(imagery.named_after("Google", "Google Headquarters in Ireland"))
        for t in ("New York, Enumeration District 23, Sheet No. 7B", "Vostok 420ky 4curves insolation to 2004", "Indus Valley, Ladakh, India"): self.assertTrue(imagery.NOT_A_PICTURE.search(t), t)
        self.assertTrue(imagery.NOT_FOR_US.search("Lingam Mohenjo Daro")); self.assertFalse(imagery.NOT_A_PICTURE.search("Mary Celeste engraving"))

    def test_the_quality_check_compares_with_earlier_films(self):
        from documentary_v2 import auto_producer as A, media_checks as M, qc_gate
        fine = {"decode_errors": [], "frames": 9, "expected_frames": 9, "black": [], "freeze": [], "av_gap": 0, "silence": [], "lufs": -9.0}; r = {"video": "v", "voice": "a", "picture": "p", "thumb": "t", "subs": "s", "sources": [], "render": [{"engine": "CYCLES", "blender": "5.0"}]}; v = {"id": "x", "mode": "short", "fps": 24, "cues": [], "lines": [], "shots": []}
        with mock.patch.object(M, "analyse", return_value=fine), mock.patch.object(M, "caption_sync", return_value=(True, "")), mock.patch.object(M, "narration_clarity", return_value=(True, "")), mock.patch.object(M, "scene_changes", return_value=5), mock.patch.object(looks, "frames_of", return_value=["f0" * 32]), mock.patch.object(looks, "load", return_value=[]), mock.patch.object(qc_gate, "run_qc_gate", side_effect=lambda *a, **k: k["measured"]):
            got = {m[0]: m[1] for m in A.check({"production_id": "p"}, v, r, {}, "c")}
        self.assertTrue(got["own_pictures"]); self.assertTrue(got["visual_variety"])

    def test_a_slideshow_does_not_pass(self):
        self.assertEqual(places.share([{"scene": "pic_depth", "frames": 30}, {"scene": "ice_ship", "frames": 90}]), .75); self.assertEqual(places.share([{"scene": "pic_wall"}]), 0)
        self.assertIn('("modelled_3d", built >= least', Path("documentary_v2/auto_producer.py").read_text())

    def test_captions_are_read_from_the_article(self):
        got = imagery.in_article("{{Infobox\n| image = Ship one.jpg\n| caption = The [[Ship|old ship]]\n}}\n[[File:Crew_two.jpg|thumb|upright|The crew of the [[Mary Celeste|ship]] in 1872]]"); self.assertEqual(got, {"Ship one.jpg": "The old ship", "Crew two.jpg": "The crew of the ship in 1872"})

    def test_a_film_like_an_earlier_one_is_found(self):
        rng = np.random.default_rng(1); a = [f"{int(''.join(map(str, rng.integers(0, 2, 256))), 2):064x}" for _ in range(40)]; b = [f"{int(''.join(map(str, rng.integers(0, 2, 256))), 2):064x}" for _ in range(40)]; past = [{"pid": "a", "title": "First", "marks": a}]
        self.assertEqual(looks.likeness(b, past, "b"), (0.0, "")); share, which = looks.likeness(a[:10] + b[:30], past, "b"); self.assertGreater(share, looks.LIMIT); self.assertEqual(which, "First"); self.assertEqual(looks.likeness(a, past, "a")[0], 0)

    def test_a_remake_is_no_duplicate_but_never_chosen_by_itself(self):
        a = PACKS["krakatoa-loudest-sound"]; b = PACKS["krakatoa-loudest-sound-4"]; self.assertIsNone(packs.duplicate_reason(b, [a], [])); self.assertIsNotNone(packs.duplicate_reason({**b, "remake_of": None}, [a], []))
        self.assertIsNotNone(packs.duplicate_reason(b, [a], [{"pack_id": a["id"], "topic": a["title_en"], "status": "produced"}]))

    def test_what_was_shown_is_remembered_once(self):
        path = self.dir / "looks.json"; looks.remember(path, {"pid": "a", "pictures": ["x"], "shots": [[]]}); looks.remember(path, {"pid": "a", "marks": ["0"]}); self.assertEqual(looks.load(path), [{"pid": "a", "pictures": ["x"], "shots": [[]], "marks": ["0"]}])

    def test_makers_are_named_in_the_description(self):
        from documentary_v2.auto_producer import add_pictures
        seo = {k: {"description": "Text"} for k in ("youtube", "youtube_shorts")}; add_pictures(seo, [{"credit": "Jane Roe, CC BY 4.0, Wikimedia Commons"}, {"credit": "public domain, Wikimedia Commons"}]); self.assertIn("Jane Roe, CC BY 4.0", seo["youtube"]["description"]); self.assertNotIn("public domain", seo["youtube"]["description"])


if __name__ == "__main__": unittest.main()
