# Bubu Toons Studio

A free, self-running studio for a no-words kids' cartoon channel starring **Dudi** (a mint-green baby) and **Dam Dam** (a lavender baby hippo).

Every day it runs this pipeline on GitHub Actions:

**Researcher** (YouTube Data API + season + history; `bot/viral.py` ranks what is going viral on our channel and in Hindi/Urdu kids videos, and swaps the day's Short or main video for it; 5 days a week the third upload is one of our songs) → **Director/Lyricist** (story + baby-talk lines) → **Editor** (2D animation engine: 1 main video, 3 Shorts, thumbnail) → **Reviewer** (story and video checks) → **Publisher** (opens a GitHub Issue with the videos and waits for the owner to comment `ok`, or optionally uses Telegram buttons, then schedules on YouTube with Made for Kids, and on a Facebook Page).

- `studio/`: rendering engine (pycairo + numpy + ffmpeg). Music, voices and sound effects are all synthesized, so there is no copyright risk. Story format: `studio/STORY_FORMAT.md`.
- `bot/`: research, writer, review, gh_approval (default), telegram (optional), publish, daily, approvals.
- `stories/queue/`: hand-written story JSONs placed here are used before the auto-writer.
- `config.json`: brand, posting times, platforms.
- Setup (Roman Urdu): `SETUP_URDU.md`.

Local test with no network posting: `pip install -r requirements.txt && python -m bot.daily --dry` (output goes to `out/`).

The title font, Archivo Black, is under the SIL Open Font License (`fonts/OFL-ArchivoBlack.txt`).
