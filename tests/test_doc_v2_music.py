"""The studio's own music: composed by code, new for every film, and always under the narrator."""
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from documentary_v2 import composer as C, sound_mix as M


class MusicTests(unittest.TestCase):
    def test_every_film_gets_its_own_music_and_always_the_same_one(self):
        for mood in C.MOODS:
            a, band = C.compose(200, mood, [20, 50, 80, 110, 140, 170], "film-a"); b, _ = C.compose(200, mood, [20, 50, 80, 110, 140, 170], "film-b")
            self.assertEqual(a, C.compose(200, mood, [20, 50, 80, 110, 140, 170], "film-a")[0]); self.assertNotEqual(a, b)
            self.assertTrue(all(0 <= n[0] and n[0] + n[1] <= 200.2 and 20 < n[3] < 100 and 0 < n[4] < 120 for n in a)); self.assertEqual(C.midi(a, band)[:4], b"MThd")

    def test_the_music_opens_softly_and_peaks_before_a_calm_end(self):
        self.assertEqual(C.arc(7, False)[0], 1); self.assertEqual(C.arc(7, False)[-2:], [3, 1]); self.assertEqual(C.arc(1, True), [3])

    def test_music_stays_under_the_voice_and_rises_when_it_rests(self):
        n = 20 * M.SR; t = np.arange(n) / M.SR; voice = (.2 * np.sin(2 * np.pi * 180 * t)).astype(np.float32); voice[8 * M.SR:12 * M.SR] = 0
        music = np.stack([.3 * np.sin(2 * np.pi * 440 * t)] * 2, 1).astype(np.float32); music[:5 * M.SR] *= .2
        out = M.follow(voice, music); db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean())); part = lambda a, z: db(out[a * M.SR:z * M.SR]) - db(voice[:4 * M.SR])
        for a, z in ((1, 4), (6, 7), (14, 19)): self.assertLess(part(a, z), -11); self.assertGreater(part(a, z), -24)
        self.assertGreater(part(9, 11), part(14, 19) + 5)

    @unittest.skipUnless(shutil.which("fluidsynth"), "needs FluidSynth")
    def test_real_instruments_play_the_piece(self):
        with tempfile.TemporaryDirectory() as d: x = C.play(12, "history-civilizations", [6], "t", False, Path(d))
        self.assertEqual(x.shape, (12 * C.SR, 2)); self.assertGreater(np.abs(x).max(), .02); self.assertLess(np.abs(x).max(), .99)


if __name__ == "__main__":
    unittest.main()
