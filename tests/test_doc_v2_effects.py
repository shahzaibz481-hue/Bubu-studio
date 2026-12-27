"""Fast camera moves, mirrors, HDR look and shadows are laid over the finished picture."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from documentary_v2 import pace

SHOTS = [{"scene": s, "frames": 30, **more} for s, more in (("pic_depth", {}), ("pic_wall", {}), ("map3d", {}), ("pic_hall", {}), ("pic_tiles", {"fade_out": .25}), ("terrain", {"fade_in": .25}), ("pic_depth", {}))]


class Effects(unittest.TestCase):
    def test_no_rush_at_maps_and_fades_or_near_the_ends(self):
        self.assertEqual(pace.sweeps(SHOTS, 0, 210), [(30, 1), (120, -1)]); self.assertEqual(pace.sweeps(SHOTS, 25, 210)[0][0], 95); self.assertEqual(pace.rush(SHOTS[1:3], 0, 60, (320, 180)), "")

    def test_the_whole_chain_keeps_length_size_and_a_still_picture_between_cuts(self):
        size = (320, 180)
        with tempfile.TemporaryDirectory() as d:
            for name, chain in (("plain", ""), ("full", pace.vivid(size, 24) + pace.depth(size, 24)), ("rush", pace.rush(SHOTS, 0, 72, size))):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=3", "-vf", chain + "null", "-pix_fmt", "yuv420p", "-c:v", "ffv1", f"{d}/{name}.mkv"], check=True)
                got = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries", "stream=width,height,nb_read_packets", "-of", "csv=p=0", f"{d}/{name}.mkv"], check=True, capture_output=True, text=True).stdout.strip(); self.assertEqual(got, "320,180,72", name)
            frame = lambda n, k: subprocess.run(["ffmpeg", "-v", "error", "-i", f"{d}/{n}.mkv", "-vf", f"select='eq(n,{k})'", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
            self.assertEqual(frame("plain", 10), frame("rush", 10)); self.assertNotEqual(frame("plain", 29), frame("rush", 29)); self.assertEqual(frame("plain", 50), frame("rush", 50)); self.assertTrue(Path(d, "full.mkv").stat().st_size)


if __name__ == "__main__": unittest.main()
