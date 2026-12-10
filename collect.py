#!/usr/bin/env python3
"""Collect public novel ranking METADATA only. No body text, synopsis, or covers."""
import csv, html, io, json, re, sys, time, urllib.request
from datetime import date, timezone, datetime
from pathlib import Path

UA = "Mozilla/5.0 (compatible; novel-data-radar/1.0; +https://github.com/angle1597/novel-data-radar; metadata only)"
ROOT = Path(__file__).parent
FIELDS = ["date","source","board","rank","title","author","category","tags",
          "followers","views","rating","chapters","url"]

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def num(s):
    if not s: return ""
    s = str(s).replace(",", "").strip()
    m = re.match(r"([\d.]+)\s*([kKmM万]?)", s)
    if not m: return ""
    v = float(m.group(1)); mult = {"k":1e3,"K":1e3,"m":1e6,"M":1e6,"万":1e4}.get(m.group(2),1)
    return int(v*mult)

def row(today, source, board, rank, **kw):
    r = {f: "" for f in FIELDS}
    r.update(date=today, source=source, board=board, rank=rank); r.update(kw); return r

def fanqie(today):
    # Public metadata snapshot maintained by wen1701/FanqieRankTracker (female new-book ranks).
    # Whitelist fields only; any synopsis/cover fields in upstream are dropped.
    raw = fetch("https://raw.githubusercontent.com/wen1701/FanqieRankTracker/main/api/lastest/all.json")
    data = json.loads(raw)
    out = []
    for cat in data.get("categories", []):
        cname = clean(str(cat.get("name") or ""))
        for i, b in enumerate(cat.get("books", []), 1):
            # whitelist: title/author/reads/url only; intro & cover deliberately dropped
            out.append(row(today, "fanqie", "female_new:"+cname, i,
                title=clean(str(b.get("title") or "")), author=clean(str(b.get("author") or "")),
                category=cname, followers=num(b.get("reads") or ""), url=str(b.get("url") or "")))
    return out

def royalroad(today):
    out = []
    for board, url in [("best_rated","https://www.royalroad.com/fictions/best-rated"),
                       ("trending","https://www.royalroad.com/fictions/trending")]:
        page = fetch(url); time.sleep(2)
        # fiction links with title, followed by stats block
        for m in re.finditer(r'href="(/fiction/(\d+)/[^"]*)"[^>]*>([^<]{2,120})</a>(.{0,1200}?)(?=/fiction/\d+/|</body>)', page, re.S):
            title = clean(m.group(3)); blob = clean(m.group(4))
            if not title or title.lower() in ("read more",): continue
            if any(r["title"]==title and r["board"]==board for r in out): continue
            fol = re.search(r"([\d,]+)\s+Followers", blob); vie = re.search(r"([\d,]+)\s+Views", blob)
            ch = re.search(r"([\d,]+)\s+Chapters", blob)
            out.append(row(today,"royalroad",board,
                sum(1 for r in out if r["board"]==board)+1, title=title,
                followers=num(fol.group(1)) if fol else "", views=num(vie.group(1)) if vie else "",
                chapters=num(ch.group(1)) if ch else "",
                url="https://www.royalroad.com"+m.group(1)))
            if sum(1 for r in out if r["board"]==board) >= 50: break
    return out

def scribblehub(today):
    page = fetch("https://www.scribblehub.com/series-ranking/")
    out = []
    # series links: /series/<id>/<slug>/ ; stats nearby, author link /profile/
    parts = re.split(r'(?=<a[^>]+href="https://www\.scribblehub\.com/series/\d+/)', page)
    for p in parts:
        m = re.search(r'href="(https://www\.scribblehub\.com/series/\d+/[^"]*)"[^>]*>([^<]{2,150})</a>', p)
        if not m: continue
        title = clean(m.group(2))
        if not title or any(r["title"]==title for r in out): continue
        blob = clean(p[:3000])
        au = re.search(r'href="https://www\.scribblehub\.com/profile/[^"]*"[^>]*>([^<]+)</a>', p)
        rat = re.search(r"\(([\d.]+)\)", blob); vie = re.search(r"([\d.]+[kKmM]?)\s+Views", blob)
        fav = re.search(r"([\d,]+)\s+Favorites", blob); ch = re.search(r"([\d,]+)\s+Chapters\b", blob)
        out.append(row(today,"scribblehub","series_ranking",len(out)+1,title=title,
            author=clean(au.group(1)) if au else "",
            followers=num(fav.group(1)) if fav else "", views=num(vie.group(1)) if vie else "",
            rating=rat.group(1) if rat else "", chapters=num(ch.group(1)) if ch else "",
            url=m.group(1)))
        if len(out) >= 50: break
    return out

def novelupdates(today):
    page = fetch("https://www.novelupdates.com/series-ranking/")
    out = []
    for m in re.finditer(r'href="(https://www\.novelupdates\.com/series/[^"]+)"[^>]*>([^<]{2,150})</a>(.{0,900}?)(?=https://www\.novelupdates\.com/series/|</body>)', page, re.S):
        title = clean(m.group(2)); blob = clean(m.group(3))
        if not title or any(r["title"]==title for r in out): continue
        lang = re.search(r"\b(CN|KR|JP)\s*\(([\d.]+)\)", blob)
        ch = re.search(r"([\d,]+)\s+Chapters", blob); rd = re.search(r"([\d,]+)\s+Readers", blob)
        out.append(row(today,"novelupdates","series_ranking",len(out)+1,title=title,
            category=lang.group(1) if lang else "", rating=lang.group(2) if lang else "",
            followers=num(rd.group(1)) if rd else "", chapters=num(ch.group(1)) if ch else "",
            url=m.group(1)))
        if len(out) >= 50: break
    return out

def wattpad(today):
    # Public hot-stories endpoint; request metadata fields only (no description/body).
    url = ("https://www.wattpad.com/api/v3/stories?filter=hot&limit=50"
           "&fields=stories(id,title,user(name),categories,tags,readCount,voteCount,numParts,language)")
    data = json.loads(fetch(url))
    out = []
    for i, s in enumerate(data.get("stories", []), 1):
        out.append(row(today, "wattpad", "hot", i, title=clean(str(s.get("title") or "")),
            author=clean(str((s.get("user") or {}).get("name") or "")),
            category=";".join(str(c) for c in s.get("categories") or []),
            tags=";".join(str(t) for t in (s.get("tags") or [])[:10]),
            followers=num(s.get("voteCount") or ""), views=num(s.get("readCount") or ""),
            chapters=num(s.get("numParts") or ""),
            url=f"https://www.wattpad.com/story/{s.get('id','')}"))
    return out

SOURCES = {"fanqie": fanqie, "wattpad": wattpad, "royalroad": royalroad,
           "scribblehub": scribblehub, "novelupdates": novelupdates}

def main():
    today = datetime.now().date().isoformat()  # workflow sets TZ=Asia/Shanghai
    rows, errors = [], {}
    for name, fn in SOURCES.items():
        try:
            got = fn(today); rows += got; print(f"{name}: {len(got)} rows")
            if not got: errors[name] = "0 rows parsed"
        except Exception as e:
            errors[name] = f"{type(e).__name__}: {e}"; print(f"{name}: ERROR {errors[name]}", file=sys.stderr)
        time.sleep(2)
    if not rows:
        print("No data collected; not writing snapshot.", file=sys.stderr); return 1
    outdir = ROOT / "data" / today; outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "rankings.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    with open(outdir / "rankings.jsonl", "w", encoding="utf-8") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = {"date": today, "total": len(rows),
               "by_source": {s: sum(1 for r in rows if r["source"]==s) for s in SOURCES},
               "errors": errors}
    (outdir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
