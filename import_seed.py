#!/usr/bin/env python3
"""One-time import of pre-collected ranking METADATA seed data.

Source: WindXRan/fanqie-radar (MIT License), examples/sample_data snapshot
2026-09-06: female/male x read/new boards. Only whitelist metadata fields
(title/author/category/reads/url) are kept; intro and cover are dropped.
Attribution and license note are written alongside the data.

Historical tracker archives are imported separately by import_history.py.
Novel body-text corpora are never imported (rights cannot be granted by
uploaders).
"""
import csv, json, urllib.request
from pathlib import Path

from collect import FIELDS, clean, num, row

BASE = "https://raw.githubusercontent.com/WindXRan/fanqie-radar/master/examples/sample_data/"
FILES = [("fanqie_female_read_ranks_20260906.json", "female_read"),
         ("fanqie_male_read_ranks_20260906.json", "male_read"),
         ("fanqie_female_new_ranks_20260906.json", "female_new"),
         ("fanqie_male_new_ranks_20260906.json", "male_new")]
UA = "Mozilla/5.0 (compatible; novel-data-radar/1.0; metadata only)"

def main():
    rows = []
    for fname, board in FILES:
        req = urllib.request.Request(BASE + fname, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
        date = str(data.get("date") or "20260906")
        date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
        for cat in data.get("categories", []):
            cname = clean(str(cat.get("name") or ""))
            for i, b in enumerate(cat.get("books", []), 1):
                # whitelist only; intro/cover deliberately dropped
                rows.append(row(date, "fanqie", f"{board}:{cname}", i,
                    title=clean(str(b.get("title") or "")),
                    author=clean(str(b.get("author") or "")),
                    category=cname, followers=num(b.get("reads") or ""),
                    url=str(b.get("url") or "")))
    outdir = Path(__file__).parent / "data" / "seed" / "fanqie-radar-2026-09-06"
    outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "rankings.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    with open(outdir / "rankings.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (outdir / "SOURCE.md").write_text(
        "# Seed data source\n\n"
        "- Upstream: https://github.com/WindXRan/fanqie-radar "
        "(`examples/sample_data/`, snapshot 2026-09-06)\n"
        "- License: MIT License (repository LICENSE file); imported with attribution.\n"
        "- Content: public Fanqie ranking metadata only "
        "(female/male x read/new boards; title/author/category/reads/url). "
        "Intro text and cover URLs from upstream were dropped on import.\n"
        f"- Rows: {len(rows)}\n", encoding="utf-8")
    print(f"seed rows: {len(rows)} -> {outdir}")

if __name__ == "__main__":
    main()
