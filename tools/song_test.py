"""Makes test song videos with the real narrator voice (run by .github/workflows/song-test.yml).

tools/song_request.json: {"topic": "bus"} or {"topics": ["machli", "haathi"], "release": "viral-songs"}
Each topic gives <topic>_long.mp4 (full song, horizontal) and <topic>_short.mp4 (the Shorts cut)."""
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
topics = req.get("topics") or [req["topic"]]
for i, topic in enumerate(topics):
    pair = cast.pair_for(dt.date.today().toordinal() + i, 1)
    mood = req.get("mood") or "party"
    st = song.make_song(topic, voice, 7 + i, friends=pair, mood=mood)
    engine.render(st, f"out/song/{topic}_long.mp4", "long", crf=23)
    st = song.make_song(topic, voice, 7 + i, friends=pair, mood=mood, short=True)
    engine.render(st, f"out/song/{topic}_short.mp4", "short", crf=23)
    print("song ready", topic, [f["names"][2] for f in pair], "fallbacks:", voice.fallbacks)
    with open("out/song/notes.md", "a") as f:
        f.write(f"**{song.title(topic, cfg.get('brand', 'Bubu Toons'))}**\n\n" + "\n".join(song.lyrics_roman(topic)) + "\n\n")
if len(topics) == 1:  # the old single-song file names
    os.replace(f"out/song/{topics[0]}_long.mp4", "out/song/song_long.mp4")
    os.replace(f"out/song/{topics[0]}_short.mp4", "out/song/song_short.mp4")
