import unittest
from bot.documentary_story import validate_episode

class DocumentaryStoryTests(unittest.TestCase):
 def test_missing_sources_fails(self):
  self.assertTrue(any("source" in e for e in validate_episode({"id":"x","category":"history","language":"ur-hi","title":"t","hook":"h","scenes":[{"start":0,"end":5,"narration_ur":"a","narration_hi":"b","visual":"c","on_screen_text":"d"}],"sources":[]})))
 def test_overlapping_scenes_fail(self):
  base={"id":"x","category":"history","language":"ur-hi","title":"t","hook":"h","sources":["https://example.org"],"scenes":[]}
  scene={"start":0,"end":5,"narration_ur":"a","narration_hi":"b","visual":"c","on_screen_text":"d"}
  base["scenes"]=[scene,dict(scene,start=4,end=8)]
  self.assertTrue(any("overlaps" in e for e in validate_episode(base)))
 def test_valid_episode_passes(self):
  ep={"id":"x","category":"history","language":"ur-hi","title":"t","hook":"h","sources":["https://example.org"],"scenes":[{"start":0,"end":5,"narration_ur":"a","narration_hi":"b","visual":"c","on_screen_text":"d"}]}
  self.assertEqual(validate_episode(ep),[])

if __name__ == "__main__": unittest.main()
