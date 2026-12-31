"""Every map and globe shows Pakistan as the Government of Pakistan does."""
import unittest

from documentary_v2 import geography as G


def inside(shape, lon, lat):
    """Even-odd test over outlines and holes."""
    hit = False
    for polygon in shape:
        for ring in polygon:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1: hit = not hit
    return hit


class OfficialMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.world = dict(G.topology())

    def owners(self, lon, lat): return [n for n, s in self.world.items() if inside(s, lon, lat)]

    def test_places_in_pakistan(self):
        for name, lon, lat in [("Srinagar", 74.80, 34.08), ("Jammu", 74.86, 32.73), ("Leh", 77.58, 34.16), ("Kargil", 76.13, 34.56), ("Siachen", 77.10, 35.42), ("Gilgit", 74.31, 35.92), ("Muzaffarabad", 73.47, 34.37), ("Junagadh", 70.46, 21.52), ("Lahore", 74.35, 31.55), ("Karachi", 67.05, 24.95), ("Quetta", 67.0, 30.18)]:
            with self.subTest(name): self.assertEqual(self.owners(lon, lat), ["Pakistan"])

    def test_neighbours_keep_their_places(self):
        for name, lon, lat, country in [("Delhi", 77.2, 28.6, "India"), ("Amritsar", 74.87, 31.63, "India"), ("Kabul", 69.2, 34.5, "Afghanistan"), ("Kashgar", 75.99, 39.47, "China"), ("Zahedan", 60.86, 29.5, "Iran")]:
            with self.subTest(name): self.assertEqual(self.owners(lon, lat), [country])

    def test_no_separate_siachen(self): self.assertNotIn("Siachen Glacier", self.world)

    def test_sensitive_subjects_wait_for_the_owner(self):
        for t in ("Siachen Glacier", "the Line of Control", "Indo-Pakistani war of 1965", "Kashmir valley"): self.assertTrue(G.needs_owner(t), t)
        for t in ("Mohenjo-daro", "Krakatoa", "Kashgar market"): self.assertFalse(G.needs_owner(t), t)


if __name__ == "__main__": unittest.main()
