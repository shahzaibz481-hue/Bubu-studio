import unittest
from datetime import datetime, timedelta, timezone
from documentary_v2 import rivals

NOW = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)


class Call:
    def __init__(self, out): self.out = out
    def execute(self): return self.out


class Fake:
    """YouTube's answers: one documentary that did well on a small channel, one song, one video whose views are hidden."""
    def search(self): return self
    def videos(self): return Fake.Videos()
    def channels(self): return Fake.Channels()
    def list(self, **q): return Call({"items": [{"id": {"videoId": x}} for x in ("a", "b", "c")]})
    class Videos:
        def list(self, **q):
            s = lambda t: {"title": t, "channelId": "k", "channelTitle": "Chhota Channel", "publishedAt": "2026-12-20T14:30:00Z"}
            d = {"duration": "PT8M5S"}
            return Call({"items": [{"id": "a", "snippet": s("एक जहाज़ जो कभी वापस नहीं आया?"), "statistics": {"viewCount": "90000"}, "contentDetails": d}, {"id": "b", "snippet": s("New song 2026"), "statistics": {"viewCount": "5"}, "contentDetails": d}, {"id": "c", "snippet": s("Hidden"), "statistics": {}, "contentDetails": d}]})
    class Channels:
        def list(self, **q): return Call({"items": [{"id": "k", "statistics": {"viewCount": "30000", "videoCount": "10"}}]})


class Rivals(unittest.TestCase):
    def test_reads_only_our_niche_and_measures_against_the_channel_itself(self):
        out = rivals.read(Fake(), NOW); self.assertEqual([v["id"] for v in out["videos"]], ["a"]); v = out["videos"][0]
        self.assertEqual((v["usual_views"], v["strength"], v["seconds"], v["posted"], v["subscribers"]), (3000, 30.0, 485, "Sun 19:30", None))
        self.assertEqual((out["summary"]["film"]["question"], out["summary"]["film"]["hindi_letters"]), (100, 100)); self.assertNotIn("short", out["summary"])

    def test_once_a_week(self):
        self.assertTrue(rivals.due({}, NOW)); old = {"checked_at": (NOW - timedelta(days=3)).isoformat()}
        self.assertFalse(rivals.due(old, NOW)); self.assertTrue(rivals.due(old, NOW + timedelta(days=4)))


if __name__ == "__main__": unittest.main()
