"""Makes one test song video with the real narrator voice (run by .github/workflows/song-test.yml)."""
import datetime as dt
import json
import os
import sys

sys.path.insert(0, "."); sys.path.insert(0, "studio")
import engine  # noqa: E402
from bot import cast, narrate, song  # noqa: E402

req = json.load(open("tools/song_request.json"))
cfg = json.load(open("config.json"))
os.makedirs("out/song", exist_ok=True)
voice = narrate.Voice(cfg["narration"], "out/song/tts")
pair = cast.pair_for(dt.date.today().toordinal(), 0)
st = song.make_song(req["topic"], voice, 7, friends=pair, mood=req.get("mood", "party"))
engine.render(st, "out/song/song_long.mp4", "long", crf=23)
engine.render(st, "out/song/song_short.mp4", "short", crf=23)
print("song ready", req, [f["names"][2] for f in pair], "fallbacks:", voice.fallbacks)
