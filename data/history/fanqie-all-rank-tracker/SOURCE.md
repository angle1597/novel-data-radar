# Historical data source

- Upstream: https://github.com/Lisiyan-Cheer/FanqieAllRankTracker (`data/fanqie_<board>_ranks_YYYYMMDD.json` daily snapshots)
- License: MIT License (repository LICENSE file); imported with attribution.
- Content: Fanqie female-read / male-new / male-read ranking metadata only (title/author/category/tags/reads/url). Intro text and cover URLs dropped on import. The upstream female_new board overlaps fanqie-rank-tracker and was not imported.
- Coverage: 2026-07-10 .. 2026-11-26 (139 snapshot days, monthly files 2026-07.csv .. 2026-11.csv)
- Rows: 208635
- Skipped: 0 corrupt upstream files, 0 rows with missing/numeric titles
