from __future__ import annotations
import subprocess
import tempfile
import unittest
from pathlib import Path

from documentary_v2.shorts_producer import _subtitle_files, _vertical_render
from documentary_v2.facebook_qc import validate_facebook_mp4


class VerticalShortsTests(unittest.TestCase):
    def test_vertical_short_render_passes_technical_qc(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "source.mp4"
            subprocess.run([
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=0x203040:s=1920x1080:r=24:d=32",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=32",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-shortest", str(source)
            ], check=True)
            srt, _ = _subtitle_files("یہ ایک آزمائشی دستاویزی کلپ ہے جس میں اہم معلومات اور وضاحت شامل ہے۔", 32, root, "test")
            target = root / "short.mp4"
            _vertical_render(source, target, srt, 32)
            result = validate_facebook_mp4(target, content_type="short", min_duration_sec=30, max_duration_sec=60)
            self.assertTrue(result["valid"], result["checks"])
            self.assertEqual(result["resolution"], "1080x1920")

    def test_subtitles_are_timecoded_webvtt(self):
        with tempfile.TemporaryDirectory() as td:
            srt, vtt = _subtitle_files(" ".join(["Urdu"] * 30), 30, Path(td), "clip")
            self.assertTrue(srt.is_file())
            text = vtt.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("WEBVTT"))
            self.assertIn("00:00:00.000 -->", text)


if __name__ == "__main__":
    unittest.main()
