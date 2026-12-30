# Launch clip

> 🧭 [kryptos](../../README.md) · [Index](../INDEX.md) · [Features](../FEATURES.md) · [Roadmap](../ROADMAP.md) · [Tasks](../TASKS.md) · [Changelog](../CHANGELOG.md) · [Metrics](../METRICS.md) <!-- nav -->

`kryptos-launch.mp4` (20 s, 1280×720, silent) is recorded from the real app. API answers come from
`frontend/e2e/visual-docs/fixtures.json`, built from the code, so the ledger counts are those at render time.

To record it again:

```bash
python frontend/e2e/visual-docs/build_fixtures.py
cd frontend && npx playwright test -c playwright.launch.config.ts
ffmpeg -ss 0.6 -i test-results/*/video.webm -t 20.5 -c:v libx264 -crf 26 -pix_fmt yuv420p -movflags +faststart -an \
  ../docs/launch/kryptos-launch.mp4
```
