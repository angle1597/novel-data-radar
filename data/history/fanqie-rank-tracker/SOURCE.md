# Historical data source

- Upstream: https://github.com/wen1701/FanqieRankTracker (`data/fanqie_female_new_ranks_YYYYMMDD.json` daily snapshots)
- License: MIT, declared in upstream README License section (no separate LICENSE file); imported with attribution.
- Content: Fanqie female new-book ranking metadata only (title/author/category/reads/url). Intro text and cover URLs dropped on import.
- Coverage: 2026-04-11 .. 2026-12-10 (235 snapshot days, monthly files 2026-04.csv .. 2026-12.csv)
- Rows: 84460
- Skipped: 0 corrupt upstream files, 360 rows with missing/numeric titles
