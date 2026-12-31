# Old Documentary Pipeline — Proposed Cleanup Report (HOLD: Awaiting Owner Approval)

**Audit date:** 2026-12-23  
**Repository:** `https://github.com/shahzaibz481-hue/Bubu-studio`  
**Status:** **NO old files, branches, workflows, artifacts, or secrets have been deleted.**  
**Active action taken:** Only running old documentary job **#47** (`Documentary Sequential Recovery Pipeline`, branch `documentary-review-build-2026-12-21`) was cancelled. Cartoon Studio runs **Daily videos (#74)** and **Telegram approvals (#426)** remain untouched.

## 1. Old Documentary Workflows Proposed for Removal/Disable (10 total)

### Present on `main` (7 files)
1. `.github/workflows/documentary-background-watchdog.yml`
2. `.github/workflows/documentary-demo-render.yml`
3. `.github/workflows/documentary-production.yml`
4. `.github/workflows/documentary-quality-gate.yml`
5. `.github/workflows/documentary-review-action.yml`
6. `.github/workflows/documentary-scene-production.yml`
7. `.github/workflows/documentary-seo.yml`

### Present only on other branches (3 workflows)
8. `documentary-cinematic-test.yml` (*Documentary cinematic 3D pilot*)
9. `documentary-checks.yml` (*Documentary scaffold checks*)
10. `documentary-sequential-pipeline.yml` (*Documentary Sequential Recovery Pipeline*)

## 2. Old Documentary Branches Proposed for Archival/Deletion (3 branches)
1. `backup-before-documentary-2026-12-21` *(keep until final sign-off)*
2. `documentary-conversion-2026-12-21`
3. `documentary-review-build-2026-12-21`

## 3. Protected Items — NEVER DELETE
- Default branch `main` and all Cartoon Studio files (`bot/`, `docs/`, `fonts/`, `stories/`, `studio/`, etc.)
- GitHub Pages deployment (`pages-build-deployment`)
- All 17 Cartoon Studio workflows (`daily.yml`, `cutout-shorts.yml`, `approvals.yml`, `telegram.yml`, `facebook.yml`, `instagram.yml`, `tiktok.yml`, `tiktok-set.yml`, `own-story.yml`, `ref3d-test.yml`, `song-test.yml`, `parler-samples.yml`, `voice-test.yml`, `channel.yml`, `daily-stats.yml`, `growth.yml`, `weekly-report.yml`, `audit-check.yml`)
- Shared CI (`tests.yml`) and all GitHub Secrets / OAuth tokens / vidIQ & Facebook API connections
- New branch **`documentary-studio-v2`**

## 4. Approval Gate
Before permanently deleting any item in Sections 1 or 2:
1. Push & verify `documentary-studio-v2` on GitHub.
2. Confirm your first complete Documentary Studio 2.0 video passes review and playback on mobile + desktop.
3. Explicitly reply **"Approve cleanup of old documentary assets"** to confirm deletion.
