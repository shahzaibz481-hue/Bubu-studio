"""The inspection of the whole studio."""
import unittest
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
