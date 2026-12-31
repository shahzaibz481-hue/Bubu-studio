import json
import unittest
from pathlib import Path
from unittest import mock

from documentary_v2 import casting, packs, places

DIR = Path(__file__).resolve().parents[1] / "data/doc_v2/packs"


def film(year="1975", who="engineer"):
    line = lambda t: {"en": t, "ur": t, "hi": t}
    return {"cast": [{"name": "Sasson", "who": who}, {"name": "Joy", "who": ""}], "chapters": [{"lines": [line(f"In {year} Sasson built a camera.")], "shots": []}], "shorts": []}


def run(texts, scenes, **k):
    sec = {"shots": [{"scene": s, "cam": 0, "params": {}} for s in scenes]}; n = casting.cast(film(**k), [sec], [texts]); return n, sec["shots"]


class CastingTest(unittest.TestCase):
    def test_a_person_stands_only_where_the_words_are_about_them(self):
        n, shots = run(["Sasson built a camera.", "Prices rose.", "Suddenly he was gone!"], ["workshop", "workshop", "modern_city"]); self.assertEqual(n, 2)
        self.assertEqual(shots[0]["params"]["person"]["feel"], "resolve"); self.assertNotIn("person", shots[1]["params"]); self.assertEqual(shots[2]["params"]["person"]["feel"], "shock")

    def test_he_is_the_last_one_named_and_a_woman_is_never_our_actor(self):
        self.assertEqual(casting.follow(film(), ["He took it.", "Joy walked away. She said no.", "He laughed.", "Sasson came back."]), ["engineer", "", "", "engineer"])

    def test_nobody_in_a_shirt_before_1900_and_nobody_on_a_chart_or_under_water(self):
        self.assertEqual(run(["Sasson built."], ["workshop"], year="1845")[0], 0); self.assertEqual(run(["Sasson built."] * 3, ["bars", "deep_sea", "pic_depth"])[0], 0)

    def test_fire_only_when_something_blew_up(self):
        _, s = run(["The ship exploded.", "The ship struck a rock.", "The ship sailed."], ["ocean_ship"] * 3)
        self.assertTrue(s[0]["params"]["strike"]["fire"]); self.assertFalse(s[1]["params"]["strike"]["fire"]); self.assertNotIn("strike", s[2]["params"])

    def test_the_casts_of_the_scripts(self):
        for p in DIR.glob("*.json"):
            pack = json.loads(p.read_text(encoding="utf-8"))
            for c in pack.get("cast", []): self.assertIn(c["who"], (*casting.ACTORS, ""), p.name); self.assertTrue(any(c["name"] in x["en"] for s in pack["chapters"] + pack["shorts"] for x in s["lines"]), (p.name, c["name"]))

    def test_every_stage_is_a_scene(self): self.assertFalse(casting.STAGE - set(packs.SCENE_NAMES)); self.assertIn("workshop", places.PLACES)


if __name__ == "__main__": unittest.main()
