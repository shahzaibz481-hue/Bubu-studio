"""Drawing scenes of a finished documentary again."""
import unittest
from datetime import datetime, timezone

from documentary_v2 import redraw as D


class Redraw(unittest.TestCase):
    def test_spans_and_pieces(self):
        v = {"shots": [{"scene": "city", "frames": 100}, {"scene": "globe", "frames": 60}, {"scene": "map3d", "frames": 10}]}; todo = D.spans(v, ["globe", "map3d"])
        self.assertEqual(todo, [(100, 160), (160, 170)]); self.assertEqual(D.pieces(todo), [(100, 148), (148, 160), (160, 170)])
        self.assertEqual(D.overlap(todo, 0, 120), [(100, 120)]); self.assertEqual(D.overlap(todo, 0, 100), []); self.assertEqual(D.overlap(todo, 165, 300), [(165, 170)])

    def test_one_moment_gets_another_picture(self):
        v = {"fps": 24, "shots": [{"scene": "city", "frames": 48, "params": {}}, {"scene": "story_set", "cam": 0, "frames": 48, "of": [0, 96], "params": {"things": ["bed"], "fine": {"cinema": 1}}}]}
        self.assertEqual(D.spans(v, [], [{"at": 3, "scene": "salt_horses", "cam": 3}]), [(48, 96)]); self.assertEqual(v["shots"][1], {"scene": "salt_horses", "cam": 3, "frames": 48, "params": {"fine": {"cinema": 1}}}); self.assertEqual(v["shots"][0]["scene"], "city")

    def test_every_new_piece_has_filter_names_of_its_own(self):
        from documentary_v2 import filmic
        a, b = D.own(filmic.natural((1920, 1080)), 1), D.own(filmic.natural((1920, 1080)), 2); self.assertIn("[fa1]", a); self.assertNotIn("[fa1]", b)

    def test_parts_are_cut_where_they_were_delivered(self):
        rows = [{"mode": "clip", "main_production_id": "d", "part": k, "render_evidence": {"frames": f}} for k, f in ((2, 300), (1, 200))]; self.assertEqual(D.cuts("d", {"frames": 500, "fps": 10, "duration": 50.0}, rows), [0.0, 20.0, 50.0])

    def test_what_is_already_out_is_not_offered_again(self):
        now = datetime(2026, 12, 26, 12, tzinfo=timezone.utc); row = lambda who, status, route="vidiq", at="2026-12-26T21:00:00+05:00": {"production_id": who, "status": status, "route": route, "publish_at": at}
        log = [row("d", "withdrawn"), row("d", "scheduled", "api"), row("d-part-01", "published"), row("d-part-02", "scheduled"), row("d-part-03", "scheduled", "api", "2026-12-26T16:00:00+05:00"), row("d-part-04", "withdrawn")]
        self.assertEqual(D.still_ours("d", ["main", "part-01", "part-02", "part-03", "part-04"], log, now), ["main", "part-04"])


if __name__ == "__main__": unittest.main()
