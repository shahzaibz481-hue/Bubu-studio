import unittest
from datetime import date
from bot.documentary import category_for_day, quality_gate, tiktok_schedule

class DocumentaryTests(unittest.TestCase):
 def test_weekdays(self):
  self.assertEqual(category_for_day(date(2026,12,21)), "history_civilizations")
  self.assertEqual(category_for_day(date(2026,12,22)), "mystery_unsolved")
  self.assertEqual(category_for_day(date(2026,12,26)), "hidden_world_geography")
 def test_sunday_winner(self):
  p={"history_civilizations":{"videos":3,"average_views":100,"average_watch_time":20,"completion_rate":.5,"engagement_rate":.1},"science_universe":{"videos":3,"average_views":200,"average_watch_time":30,"completion_rate":.7,"engagement_rate":.2}}
  self.assertEqual(category_for_day(date(2026,12,27),p), "science_universe")
 def test_tiktok(self):
  self.assertEqual(tiktok_schedule(),["00:00","03:00","06:00","09:00","12:00","15:00","18:00","21:00"])
 def test_quality_gate(self):
  ok, missing=quality_gate({"hook_first_10_seconds":True})
  self.assertFalse(ok)
  self.assertIn("1080p_render",missing)

if __name__ == "__main__": unittest.main()
