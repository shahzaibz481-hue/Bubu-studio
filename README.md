# Bubu Toons Studio

A free, self-running studio for a no-words kids' cartoon channel starring **Dudi** (a mint-green baby) and **Dam Dam** (a lavender baby hippo).

Every day it runs this pipeline on GitHub Actions:

**Researcher** (YouTube Data API + season + history; `bot/viral.py` ranks what is going viral on our channel and in Hindi/Urdu kids videos, and swaps the day's Short or main video for it; 5 days a week the third upload is one of our songs) → **Director/Lyricist** (story + baby-talk lines) → **Editor** (2D animation engine: 1 main video, 3 Shorts, thumbnail) → **Reviewer** (story and video checks) → **Publisher** (opens a GitHub Issue with the videos and waits for the owner to comment `ok`, or optionally uses Telegram buttons, then schedules on YouTube with Made for Kids, and on a Facebook Page).

- `studio/`: rendering engine (pycairo + numpy + ffmpeg). Music, voices and sound effects are all synthesized, so there is no copyright risk. Story format: `studio/STORY_FORMAT.md`.
**Trend engine** (`bot/trend_engine.py`): every day it reads the trending Hindi/Urdu kids video titles, finds the things our studio can draw (47 of them: animals, fruits, vehicles, toys, sky, habits) and turns a hot one with no story yet into a brand-new story topic (place, problem, fix, ending, lesson, friends, music and a 4-line song in Hindi, Urdu and Roman). With no trend it still adds an evergreen topic every 3 days. New topics live in `data/auto_topics.json`; a trending one takes the main video on story days or the story Short on learning days. No AI, no paid service, and nothing posts without the owner's Approve.

- `bot/`: research, writer, review, gh_approval (default), telegram (optional), publish, daily, approvals.
- `stories/queue/`: hand-written story JSONs placed here are used before the auto-writer.
- `config.json`: brand, posting times, platforms.
- Setup (Roman Urdu): `SETUP_URDU.md`.

Local test with no network posting: `pip install -r requirements.txt && python -m bot.daily --dry` (output goes to `out/`).

The title font, Archivo Black, is under the SIL Open Font License (`fonts/OFL-ArchivoBlack.txt`).
