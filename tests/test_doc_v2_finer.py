"""The finer look: what belongs to a place, and what only the spoken words may bring."""
from __future__ import annotations

import unittest

from PIL import Image

from documentary_v2 import finer, places


class FinerTest(unittest.TestCase):
    def test_rain_only_when_the_words_speak_of_it(self) -> None:
        self.assertTrue(finer.told("ship_deck", "Near Greece a boat is caught in a storm.")["rain"]); self.assertTrue(finer.told("jungle_temple", "Months of heavy rain are followed by dry months.")["wet"])
        for scene, words in (("castle", "It did not rain."), ("night_village", "There was no rain that night."), ("ocean_ship", "When the storm passed, one went down."), ("night_village", "The village slept."), ("mountains", "Close pictures of the great red storm.")):
            with self.subTest(words=words): self.assertEqual(finer.told(scene, words)["rain"], 0)

    def test_no_weather_indoors_in_space_or_on_polar_ice(self) -> None:
        for scene in ("laboratory", "archive", "coins", "spacecraft", "ice_camp"): self.assertFalse(finer.told(scene, "Rain, storm and floods.").get("rain"), scene)
        for scene in ("map3d", "bars", "timeline", "pic_depth", "black_hole"): self.assertEqual(finer.needs({"scene": scene, "params": {"fine": {"rain": 1}}}), {})

    def test_every_place_has_a_need_and_none_brings_weather_by_itself(self) -> None:
        for name in places.PLACES:
            k = finer.needs({"scene": places.split(name)[0], "params": {"fine": {"rain": 0}}}); self.assertFalse(k and (k["rain"] or k["fog"]), name)

    def test_cinema_means_follow_the_words(self) -> None:
        self.assertTrue(all(finer.told(x, "He slept.")["cinema"] for x in ("castle", "archive", "ocean_ship"))); self.assertTrue(finer.told("excavation", "They dug in the dust.")["dust"])
        for scene, words in (("excavation", "The king slept."), ("ocean_ship", "The wind was strong."), ("castle", "Dust and wind."), ("old_well", "Rain fell on the dust."), ("old_well", "There was no wind.")):
            with self.subTest(words=words): self.assertNotIn("dust", finer.told(scene, words))
        self.assertEqual([finer.hour(x) for x in ("One evening in May", "At sunrise they left, by evening they were back", "At noon", "In 1883")], ["gold", "dawn", "day", ""])
        self.assertFalse(finer.needs({"scene": "timeline", "params": {"fine": {"cinema": 1}}})); self.assertNotIn("cinema", finer.needs({"scene": "castle", "params": {"fine": {"rain": 0}}}))          # a film planned before keeps its look to the end

    def test_a_car_crosses_the_desert_only_in_our_time(self) -> None:
        names = lambda film: [n for _, n in places.fitting("Two trucks drove across the desert.", film)]
        self.assertIn("desert_drive", names("In 1995 trucks drove across the Sahara desert.")); self.assertNotIn("desert_drive", names("In 1850 a camel crossed the desert.")); self.assertNotIn("desert_drive", names("In 1995 trucks drove to Paris."))

    def test_a_half_drawn_film_gets_the_new_look_and_keeps_its_unchanged_pictures(self) -> None:
        import subprocess, tempfile
        from pathlib import Path
        from unittest import mock
        from documentary_v2 import auto_producer as A
        shots = [{"id": "1-1", "scene": "excavation", "frames": 12, "params": {"fine": {"rain": 0}, "sky": "day"}}, {"id": "1-2", "scene": "pic_wall", "frames": 12, "params": {"file": "a"}}, {"id": "1-3", "scene": "castle", "frames": 12, "params": {"fine": {"rain": 0}, "sky": "night"}}]
        v = {"id": "main", "mode": "main", "fps": 12, "frames": 36, "shots": shots, "lines": [{"start": 0, "end": .9, "en": "One evening they dug in the dust."}, {"start": 2, "end": 3, "en": "At noon he slept."}]}; c = {"id": 0, "video": "main", "shard": 0, "shards": 1}
        new = A.restyle({"production_id": "old", "videos": [v], "chunks": [c]}, "new"); a, b, d = new["videos"][0]["shots"]; self.assertEqual((new["production_id"], new["before"]), ("new", "old"))
        self.assertEqual((a["params"]["sky"], a["params"]["fine"]["dust"], a["params"]["fine"]["cinema"]), ("gold", 1, 1)); self.assertEqual(b["params"], {"file": "a"}); self.assertEqual((d["params"]["sky"], d["params"]["fine"]["cinema"]), ("night", 1))
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); store = t / "store"; store.mkdir(); subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=128x72:rate=12:duration=3", "-pix_fmt", "yuv420p", str(store / "part_000.mp4")], check=True); (store / "part_000.json").write_text('{"start": 0, "end": 36}')
            get = lambda tag, pattern, folder: (folder.mkdir(parents=True, exist_ok=True), [(folder / f.name).write_bytes(f.read_bytes()) for f in store.iterdir()])
            with mock.patch.object(A, "assets", lambda tag: {"part_000.mp4": 1, "part_000.json": 1}), mock.patch.object(A, "download", get): n = A.drawn_before(new, new["videos"][0], c, t / "f", t / "w")
            self.assertEqual(n, 12); self.assertEqual([f.name for f in sorted((t / "f").iterdir())], [f"f_{i:06d}.jpg" for i in range(12, 24)])

    def test_forest_and_smoke(self) -> None:
        self.assertTrue(finer.told("mountains", "Below him there is forest, cold and cloud.")["trees"]); self.assertNotIn("trees", finer.told("mountains", "A wooden boat in the hills.")); self.assertTrue(finer.told("mountains", "The mountain went on smoking.")["fog"]); self.assertTrue(finer.DARK.search("It is dark, the plane is in the air")); self.assertFalse(finer.DARK.search("Every night-watch needs coffee"))

    def test_glow_keeps_dark_places_dark(self) -> None:
        im = Image.new("RGB", (640, 360), (10, 12, 20)); im.paste((255, 240, 200), (300, 160, 340, 200)); out = finer.finish(im); self.assertEqual(out.getpixel((5, 5)), (10, 12, 20)); self.assertGreater(sum(out.getpixel((296, 180))), 42)

    def test_a_laboratory_belongs_to_science(self) -> None:
        film = "scientists tested samples in a laboratory experiment. " * 3
        self.assertNotIn("laboratory", [n for _, n in places.fitting("The king lost his fortune and his debts grew for years.", film)]); self.assertIn("laboratory", [n for _, n in places.fitting("Scientists tested the samples.", film)])

    def test_only_a_long_film_is_drawn_smaller_to_be_ready_in_one_night(self):
        from documentary_v2 import render_shard as R
        plan = lambda seconds, w=1920, h=1080: {"width": w, "height": h, "fps": 24, "shots": [{"frames": seconds * 12}] * 2}
        self.assertEqual([R.size_of(plan(230), True), R.size_of(plan(230), False), R.size_of(plan(1140), True), R.size_of(plan(1140), False), R.size_of(plan(40, 1080, 1920), True), R.size_of(plan(1140, 640, 360), True)], [75, 100, 60, 75, 75, 100])


    def test_leaves_ground_and_light_inside_wait_for_the_switch(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        import numpy as np
        from PIL import Image
        from documentary_v2 import matter
        with mock.patch.object(finer, "matter_on", lambda: False): self.assertNotIn("matter", finer.told("castle", "He slept."))
        with mock.patch.object(finer, "matter_on", lambda: True): self.assertEqual(finer.told("castle", "He slept.")["matter"], 1)
        with tempfile.TemporaryDirectory() as d:
            for p in matter.leaf_pictures(Path(d)): a = np.asarray(Image.open(p).getchannel("A")) / 255; self.assertTrue(.08 < a.mean() < .8, p.name); self.assertEqual(a[0, 0], 0)
        x, y = np.meshgrid(np.linspace(-9, 9, 60), np.linspace(-9, 9, 60))
        for how in ("snow", "sand", "soil"): h = matter.height(x, y, how); self.assertTrue(h.min() >= 0 and h.max() <= 1 and h.std() > .05, how)


if __name__ == "__main__": unittest.main()
