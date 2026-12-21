# Documentary Studio review dashboard

The review dashboard is published at `docs/documentary.html`. The existing cartoon dashboard remains available and unchanged at `docs/index.html`.

## Queue contract

`docs/documentary-queue.json` contains finished review candidates only. Each item must include:

- `id`, `title`, `video` (repository-relative MP4 path; dashboard also accepts `video_url` or `preview_url`)
- `script`, `captions`, `thumbnail` (repository-relative paths)
- `sources` (non-empty list of source URLs)
- `status` (`rendered`, `needs_review`, `approved`, `rejected`, or `published`)

The queue is currently empty. No sample render is represented as a finished documentary.

## Quality gate and review

Run `python3 bot/documentary_pipeline.py validate`. The gate checks file existence, MP4 streams, audio, minimum 1920x1080 resolution, minimum 30-second duration, source ledger and queue state.

The owner can open the **Documentary review action** workflow in GitHub Actions, enter the queue item ID, and select Approve or Reject. Approval is blocked unless technical validation passes. The workflow records the decision in the queue. It does not publish.

## Editorial and narration standard

Documentaries should use a fast-but-clear, mature and expressive Urdu/Hindi narration style: curiosity-led hooks, suspense and emotion, deliberate pauses on key words, and scene changes that follow the narration. Avoid robotic or childish delivery. The exact reference clip itself is not stored in this repository, so exact voice matching is not claimed.

## Important production boundary

This dashboard and approval gate do **not** yet provide an automatic cinematic 3D documentary renderer, natural Urdu/Hindi voice generation, or a complete daily end-to-end production pipeline. The existing 16-second motion-graphics test is not an approved sample and must not be shown as the finished quality target.

## Publishing boundary

Nothing is published automatically. The owner must approve the exact finished video and its destination-specific post draft. Platform publishing is a separate authorized connector action. No paid AI, subscriptions, credits, or paid stock services are part of this build.

## Free Urdu/Hindi narration utility

`bot/documentary_voice.py` reuses the repository's Edge neural TTS wrapper with adult voices (Urdu: `ur-PK-AsadNeural`; Hindi: `hi-IN-MadhurNeural`), adjustable speaking rate, and line-level pauses. It writes a WAV narration track and synchronized SRT subtitles. No paid API key or credit is used.

Example input:

```json
{
  "language": "ur",
  "voice": "ur-PK-AsadNeural",
  "rate": "+4%",
  "lines": [
    {"text": "Zara sochiye, chaar hazaar saal purana ek raaz aaj bhi zinda hai.", "pause_after": 0.5},
    {"text": "Lekin jo baat saamne aayi, us ne tareekh ke kai sawaal badal diye.", "pause_after": 0.7}
  ]
}
```

Run with `python -m bot.documentary_voice script.json --output documentary-voice.wav`. If Edge TTS is unavailable, the existing wrapper falls back to eSpeak; the returned summary reports fallback line count so a robotic backup is not mistaken for the target narration.
