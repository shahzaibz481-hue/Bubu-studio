# Bubu Toons Documentary Mode

Development-only scaffold on `documentary-conversion-2026-12-21`. The legacy cartoon pipeline remains untouched and this is not yet a fully activated end-to-end system.

## Weekly calendar
Monday History & Civilizations; Tuesday Mystery & Unsolved; Wednesday Science & Universe; Thursday Real Stories & Events; Friday Business & Billionaires; Saturday Hidden World & Geography. Sunday chooses the best-performing category over 28 days using average views 35%, average watch time 30%, completion 20%, engagement 15%. Require at least two videos/category; otherwise rotate.

## Production
Urdu + Hindi narration. Long-form target 8-12 minutes; Shorts 30-60 seconds; 1920x1080 minimum. First 10 seconds need a compelling hook and question, followed by context, evidence, progression, discovery/twist and satisfying ending. Use animated maps, timelines, charts, statistics, motion graphics, properly licensed/public-domain visuals and 3D reconstructions where feasible. Aim for meaningful visual progression every 20-35 seconds. Verify claims and retain source records; distinguish established facts from theories.

## Platforms
YouTube, TikTok, Instagram and Facebook. Same category calendar, platform-specific duration, aspect ratio, titles, captions and metadata. TikTok target: 8 posts/day at 00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00 PKT, only where free platform access supports it. Do not claim playlist automation until tested.

## Approval, rights and audience
Every video requires owner approval. Maintain per-platform duplicate-prevention records and confirm platform responses before marking published. No paid AI, subscriptions, API credits, paid stock or paid services. Preserve old cartoons and their accurate Made for Kids settings; review each new video's audience individually. Never change channel-wide designation blindly.

## Release gate
`bot/documentary.py` blocks release unless there is a first-10-second hook, sourced facts, matched visuals, meaningful visual progression, clear Urdu/Hindi narration, balanced audio, accurate subtitles, strong ending, verified 1080p render and rights clearance.

## Still required before activation
Free research/fact-check pipeline; documentary script and scene schema; rights-aware visual acquisition; Urdu/Hindi voice and subtitles; genuine 1080p renderer (no slideshow fallback); automated quality report; dashboard approval flow; tested platform adapters and duplicate prevention; 28-day analytics ingestion; private end-to-end test. Do not merge to production or publish until these pass.
