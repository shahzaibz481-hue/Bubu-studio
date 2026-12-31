"""Numbers and charts over the picture: only what the line says, never a wrong or uncertain figure."""
import json
import re
import unittest
from pathlib import Path

from documentary_v2 import figures as F

SAID = {
    "about four kilometres of it": ["ABOUT 4 KM"], "two hundred and fifty kilometres long": ["250 KM LONG"], "for fifteen million years": ["15 MILLION YEARS"],
    "In 1983 the temperature fell to minus eighty-nine degrees.": ["1983", "−89°C"], "tilted by 23 degrees": ["23°"], "it was 40 degrees Fahrenheit": ["40°F"],
    "A city four and a half thousand years old": ["4,500 YEARS OLD"], "Six and a half billion Suns.": ["6.5 BILLION SUNS"], "half a million people": ["500,000 PEOPLE"],
    "$2.5 billion was paid": ["$2.5 BILLION"], "In 1602 Dutch merchants sailed": ["1602"], "after about 1900 BCE, it emptied": ["1900 BCE"], "55 million light-years away": ["55 MILLION LIGHT YEARS AWAY"], "65 percent of it": ["65%"],
    "several hundred people died": [], "a quarter of a million people": [], "nine or ten days": [], "between 5 and 10 kilometres": [], "from 20 to 30 metres": [], "a 100-year-old man": [], "at 7:15 there": [], "an F-35 there": [], "one of the first ships": []}


def plan(mode="main", size=(1920, 1080), *cues):
    return {"mode": mode, "width": size[0], "height": size[1], "fps": 24, "duration": 30.0, "shots": [], "lines": [{"start": 1.0, "end": 9.0}], "cues": [{"start": a, "end": b, "text": t} for a, b, t in cues]}


class Figures(unittest.TestCase):
    def test_reads_exactly_what_is_said(self):
        for line, want in SAID.items():
            with self.subTest(line): self.assertEqual([f.get("text") or f"{f['how']} {F.shown(f)}".strip() for f in F.read(line)], want)

    def test_every_script_gives_only_figures_of_its_own_line(self):
        for path in Path("data/doc_v2/packs").glob("*.json"):
            pack = json.loads(path.read_text(encoding="utf-8"))
            for x in (x for c in pack["chapters"] + pack["shorts"] for x in c["lines"]):
                known = {F.value_of(m[0]) for m in re.finditer(rf"\d[\d,]*(?:\.\d+)?|\b{F.SPELLED}\b", F.plain(x["en"]), re.I)}
                for f in F.read(x["en"]): self.assertTrue({f["value"], f["value"] * f.get("scale", 1), -f["value"]} & known, f"{path.name}: {x['en']}")

    def test_two_of_a_kind_become_bars_in_true_proportion(self):
        p = plan("main", (1920, 1080), (1, 4, "heard 4,800 kilometres away,"), (4, 9, "a siren only 1,600 kilometres away.")); m = F.moments(p); self.assertEqual(len(m), 1); self.assertEqual(m[0]["other"]["value"], 1600)
        wide = sorted({int(x) for e in F.events(p) if "\\p1" in e and "\\fscx0" in e for x in re.findall(r"l (\d+) 0 b", e)}); self.assertEqual(len(wide), 2); r = 18; self.assertAlmostEqual((wide[0] + r) / (wide[1] + r), 1 / 3, delta=.02)

    def test_never_two_groups_at_once_and_not_over_a_chart(self):
        p = plan("main", (1920, 1080), (1, 3, "In 1983 it fell to minus 89 degrees"), (3, 9, "and 200 lakes were found")); m = F.moments(p)
        for a, b in zip(m, m[1:]): self.assertLessEqual(a["end"], b["start"])
        self.assertTrue(F.events(p)); self.assertFalse(F.events({**p, "shots": [{"scene": "bars", "frames": 720}]}))

    def test_on_a_part_everything_is_inside_the_picture_that_facebook_keeps(self):
        for text in ("up to 40 metres high", "In 1983", "minus 89 degrees", "65 percent of it"):
            for e in F.events(plan("clip", (1080, 1920), (1, 4, text))):
                y = float(re.search(r"\\(?:pos|move)\([\d.-]+,([\d.-]+)", e)[1]); self.assertTrue(560 <= y <= 1200, e)

    def test_subtitles_light_up_numbers_only(self):
        self.assertIn("}four{", F.lit("about four kilometres")); self.assertEqual(F.lit("one of them"), "one of them")

    def test_titles_break_evenly_and_an_empty_one_is_allowed(self):
        from PIL import Image, ImageDraw
        from documentary_v2 import graphics as G
        d, f = ImageDraw.Draw(Image.new("L", (8, 8))), G.font(96, text="A"); self.assertEqual(G.even("", f, 900, d), []); self.assertEqual(G.even("Lake Vostok: The Lake Buried Under 4 km of Ice", f, 1500, d), ["Lake Vostok: The Lake", "Buried Under 4 km of Ice"])


if __name__ == "__main__": unittest.main()
