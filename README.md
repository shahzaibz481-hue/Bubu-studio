# Bubu Toons Studio

**Dec 2026, studio-v2 (free, no paid service):** the 3D picture was upgraded: a cinema camera at a child's eye level (3/4 view,
depth of field, a slow push-in toward whoever talks, everybody always in frame), three-point lighting and AgX film colours,
soft skin and cloth materials, colourful rooms, natural walking/breathing, characters that keep the same places in every scene,
and listeners who turn to the speaker. Grown-ups have their own Urdu voices (Asad, Uzma, Gul). Frames are rendered at 30 fps,
3D at 66% of 1080p then upscaled to a 1080p file (not native 4K), on 20 free GitHub machines that share the frames evenly.
Every video passes a quality gate before approval (`bot/review.py`): size, frame rate, full decode, black or frozen picture,
silence, loudness and clipping.

**Dec 2026: every video is now a family story** (`bot/saga.py`, `"story_engine": "saga"` in `config.json`).
The cast is Bunty (6), Pari (8), Dadi, Ammi, Abbu, Mano the cat and an animal friend from the neighbourhood, and each of them speaks in their own voice.
Each day has 1 main story (about 3 min) and 2 Shorts (one joke each). On Sundays the week's stories are joined into one long video.
A story is built from parts: a cold open, a title, a problem that gets worse three times, family jokes for parents, a sad moment, a clever idea, a twist, a moral, a question for the comments and a teaser.
There are 6 main genres (who stole it, surprise party, Abbu's challenge, the truth, a ghost in the house, a lost baby animal) and 7 kinds of Short.
The parts can make `python -m bot.saga` = about 634 crore different main stories, not counting camera moves.
The day's thing and genre come from the trends (`docs/research.json`) and from how each genre does on our channel.
Set `"story_engine": ""` in `config.json` to go back to the old learning and song videos.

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
