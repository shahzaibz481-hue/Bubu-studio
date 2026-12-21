# Documentary Studio review build

This branch is an isolated review build. The existing production dashboard on `main` is unchanged.

## Queue contract

`docs/documentary-queue.json` contains only finished review candidates. Each item must include:

- `id`, `title`, `video` (repository-relative MP4 path)
- `script`, `captions`, `thumbnail` (repository-relative paths)
- `sources` (non-empty list of source URLs)
- `status` (`rendered`, `needs_review`, `approved`, `rejected`, or `published`)

## Quality gate

Run `python3 bot/documentary_pipeline.py validate`. The gate checks file existence, MP4 streams, audio, minimum 1920x1080 resolution, duration, source ledger and queue state.

An item can be approved with `python3 bot/documentary_pipeline.py approve ITEM_ID` only after the technical gate passes. Rejection is recorded with `python3 bot/documentary_pipeline.py reject ITEM_ID`.

## Publishing boundary

This workflow does not publish. The owner must approve the exact finished video and its destination-specific post draft. vidIQ publishing is a separate authorized connector action; no vidIQ credentials or paid generation APIs are stored in GitHub. A successful GitHub Actions run is not proof that a documentary has been generated.
