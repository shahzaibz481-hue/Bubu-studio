"""The inspection of the whole studio."""
import unittest
import unittest.mock
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from documentary_v2 import inspection as I

NOW = datetime(2026, 12, 28, 19, tzinfo=timezone.utc)


class Inspection(unittest.TestCase):
    def test_every_part_of_the_studio_can_be_checked(self):
        r = I.look(datetime.now(timezone.utc), online=False); self.assertNotIn("Inspection", r["areas"], r["found"]); self.assertGreaterEqual(r["checks"], 150); self.assertEqual(r["checks"] - r["passed"], len(r["found"]))
        self.assertLessEqual({"Scripts", "Topics", "Films", "Search", "Posting", "Numbers", "Growth", "Market", "Records", "Safety", "Accounts"}, set(r["areas"]))

    def test_the_night_rehearses_a_film_and_adds_to_the_inspection(self):
        from documentary_v2 import night, packs
        found = night.plan(packs.load_all(I.DATA / "packs")[0], 2.9); self.assertTrue(all(c[2] for c in found), found)
        r = night.join({"checks": 2, "passed": 2, "areas": {"Files": [2, 2]}, "found": []}, [*found[:1], ("Video", "x: never black", False, "[1.0]")]); self.assertEqual((r["checks"], r["passed"], r["areas"]["Video"], r["found"][0]["found"]), (4, 3, [0, 1], "[1.0]"))

    def test_a_script_without_a_trusted_source_is_refused_before_it_is_drawn(self):
        from documentary_v2 import packs
        p = packs.load_all(I.DATA / "packs")[0]; self.assertEqual(packs.validate(p), []); poor = {**p, "sources": [{**s, "url": f"https://en.wikipedia.org/wiki/{n}"} for n, s in enumerate(p["sources"])]}; self.assertTrue(any("trusted" in x for x in packs.validate(poor)))

    def test_a_busy_server_is_asked_again(self):
        busy = I.urllib.error.HTTPError("u", 429, "busy", {}, None); good = unittest.mock.MagicMock(); good.__enter__.return_value.status = 200; good.__enter__.return_value.headers = {"Content-Length": "9"}
        with unittest.mock.patch.object(I.time, "sleep"), unittest.mock.patch.object(I.urllib.request, "urlopen", side_effect=[busy, good]): self.assertEqual(I.answers("https://x"), (200, 9))

    def test_a_key_in_a_public_file_is_found(self):
        self.assertTrue(I.KEYS.search("Object with ID 'EAA" + "x9" * 60 + "' does not exist")); self.assertFalse(I.KEYS.search("The EAA is a union of states. ghp_short"))
        with TemporaryDirectory() as t:
            (Path(t) / "docs").mkdir(); (Path(t) / "docs/a.json").write_text('{"error": "ghp_' + "a1" * 18 + '"}')
            with mock.patch.object(I, "ROOT", Path(t)), mock.patch.object(I, "DATA", Path(t) / "none"): found = [f for a, s, ok, f in I.studio(NOW, False) if not ok and a == "Safety"]
        self.assertEqual(len(found), 1); self.assertIn("a.json", found[0])

    def test_a_double_or_unapproved_post_is_found(self):
        row = lambda key, **f: {"key": key, "production_id": "p", "platform": "youtube", "status": "published", "url": "https://youtu.be/a", "publish_at": NOW.isoformat(), "title": "T", "text": "Would you go?", "approved_by": "owner", **f}
        def found(*rows):
            with mock.patch.object(I, "load", lambda name, default, data=None: list(rows) if name == "publish_log.json" else default): return {s for _, s, ok, _ in I.posts(NOW) if not ok}
        self.assertEqual(found(row("a")), set()); self.assertIn("nothing is posted twice", found(row("a"), row("b"))); self.assertIn("nothing goes out without the owner's approval", found(row("a", approved_by="")))
        self.assertIn("youtube: every text asks the viewer something", found(row("a", text="No question.")))


if __name__ == "__main__": unittest.main()
