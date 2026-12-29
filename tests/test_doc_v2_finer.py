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


if __name__ == "__main__": unittest.main()
