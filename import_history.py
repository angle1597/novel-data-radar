#!/usr/bin/env python3
"""Import historical Fanqie ranking METADATA from MIT-licensed trackers.

Sources (license verified 2026-12-11):
- wen1701/FanqieRankTracker: README declares "License: MIT" (no LICENSE
  file). Female new-book board, daily snapshots 2026-04-10..2026-12-10.
- Lisiyan-Cheer/FanqieAllRankTracker: MIT LICENSE file in repo.
  Female-read / male-new / male-read boards, 2026-07-10..2026-11-26.
  Its female_new board overlaps the first source and is skipped.

Only whitelist metadata fields are kept (title/author/category/tags/reads/
url); intro text and cover URLs are dropped. Rows whose title is a bare
rank number (upstream parsing bug, first day) are dropped. Corrupt
upstream JSON files are skipped and counted.

Usage: clone the two upstream repos, then
  python3 import_history.py --frt <FanqieRankTracker> --fart <FanqieAllRankTracker>
Output: data/history/<source>/YYYY-MM.csv plus SOURCE.md per source.
"""
import argparse, csv, glob, json, re
from collections import defaultdict
from pathlib import Path

from collect import FIELDS, clean, num, row

ROOT = Path(__file__).parent


def convert(files_with_board):
    """Yield (rows, stats) from [(path, board), ...]."""
    rows, bad_files, dropped = [], 0, 0
    for path, board in files_with_board:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception:
            bad_files += 1
            continue
        date = str(data.get("date") or "")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            bad_files += 1
            continue
        for cat in data.get("categories", []):
            cname = clean(str(cat.get("name") or ""))
            for i, b in enumerate(cat.get("books", []), 1):
                title = clean(str(b.get("title") or ""))
                if not title or re.fullmatch(r"\d+", title):
                    dropped += 1
                    continue
                tags = b.get("keywords") or []
                rows.append(row(date, "fanqie", f"{board}:{cname}", i,
                    title=title, author=clean(str(b.get("author") or "")),
                    category=cname,
                    tags=";".join(clean(str(t)) for t in tags if str(t).strip()),
                    followers=num(b.get("reads") or ""),
                    url=str(b.get("url") or "")))
    rows.sort(key=lambda r: (r["date"], r["board"], r["rank"]))
    return rows, bad_files, dropped


def write_monthly(rows, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    by_month = defaultdict(list)
    for r in rows:
        by_month[r["date"][:7]].append(r)
    for month, mrows in sorted(by_month.items()):
        with open(outdir / f"{month}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(mrows)
    return sorted(by_month)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--frt", required=True, help="wen1701/FanqieRankTracker clone")
    p.add_argument("--fart", required=True, help="Lisiyan-Cheer/FanqieAllRankTracker clone")
    a = p.parse_args()

    jobs = [
        ("fanqie-rank-tracker",
         [(f, "female_new") for f in sorted(glob.glob(
             str(Path(a.frt) / "data" / "fanqie_female_new_ranks_*.json")))],
         "- Upstream: https://github.com/wen1701/FanqieRankTracker (`data/fanqie_female_new_ranks_YYYYMMDD.json` daily snapshots)\n"
         "- License: MIT, declared in upstream README License section (no separate LICENSE file); imported with attribution.\n"
         "- Content: Fanqie female new-book ranking metadata only (title/author/category/reads/url). Intro text and cover URLs dropped on import.\n"),
        ("fanqie-all-rank-tracker",
         [(f, board) for board in ("female_read", "male_new", "male_read")
          for f in sorted(glob.glob(
              str(Path(a.fart) / "data" / f"fanqie_{board}_ranks_*.json")))],
         "- Upstream: https://github.com/Lisiyan-Cheer/FanqieAllRankTracker (`data/fanqie_<board>_ranks_YYYYMMDD.json` daily snapshots)\n"
         "- License: MIT License (repository LICENSE file); imported with attribution.\n"
         "- Content: Fanqie female-read / male-new / male-read ranking metadata only (title/author/category/tags/reads/url). Intro text and cover URLs dropped on import. The upstream female_new board overlaps fanqie-rank-tracker and was not imported.\n"),
    ]
    for name, files, source_note in jobs:
        rows, bad, dropped = convert(files)
        outdir = ROOT / "data" / "history" / name
        months = write_monthly(rows, outdir)
        dates = sorted({r["date"] for r in rows})
        (outdir / "SOURCE.md").write_text(
            "# Historical data source\n\n" + source_note +
            f"- Coverage: {dates[0]} .. {dates[-1]} ({len(dates)} snapshot days, "
            f"monthly files {months[0]}.csv .. {months[-1]}.csv)\n"
            f"- Rows: {len(rows)}\n"
            f"- Skipped: {bad} corrupt upstream files, {dropped} rows with missing/numeric titles\n",
            encoding="utf-8")
        print(f"{name}: {len(rows)} rows, {dates[0]}..{dates[-1]}, "
              f"{len(dates)} days, bad_files={bad}, dropped_rows={dropped}")


if __name__ == "__main__":
    main()
