#!/usr/bin/env python3
"""Collect public novel ranking METADATA only. No body text, synopsis, or covers.

Sources are public ranking pages/endpoints, fetched once daily with delays.
Fields are whitelist-extracted; intro/description/cover fields in upstream
payloads are deliberately dropped. Sites that refuse (403/closed) are recorded
in summary.json errors and never bypassed.
"""
import csv, html, json, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

UA = "Mozilla/5.0 (compatible; novel-data-radar/1.0; +https://github.com/angle1597/novel-data-radar; metadata only)"
ROOT = Path(__file__).parent
FIELDS = ["date", "source", "board", "rank", "title", "author", "category", "tags",
          "followers", "views", "rating", "chapters", "url"]

def fetch(url, encoding="utf-8", timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode(encoding, "replace")

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def num(s):
    if s is None or s == "":
        return ""
    s = str(s).replace(",", "").strip()
    m = re.match(r"([\d.]+)\s*([kKmM万亿]?)", s)
    if not m:
        return ""
    v = float(m.group(1))
    mult = {"k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6, "万": 1e4, "亿": 1e8}.get(m.group(2), 1)
    return int(v * mult)

def row(today, source, board, rank, **kw):
    r = {f: "" for f in FIELDS}
    r.update(date=today, source=source, board=board, rank=rank)
    r.update(kw)
    return r

# ---------------------------------------------------------------- fanqie
def fanqie(today):
    # Public metadata snapshot maintained by wen1701/FanqieRankTracker
    # (female new-book ranks, 18 categories x Top20). Whitelist fields only.
    # NOTE: fanqienovel.com rank pages font-obfuscate titles; we do not decode
    # that. Male/read boards are covered by the imported fanqie-radar seed
    # (see data/seed/) until a compliant daily source exists.
    raw = fetch("https://raw.githubusercontent.com/wen1701/FanqieRankTracker/main/api/lastest/all.json")
    data = json.loads(raw)
    out = []
    for cat in data.get("categories", []):
        cname = clean(str(cat.get("name") or ""))
        for i, b in enumerate(cat.get("books", []), 1):
            out.append(row(today, "fanqie", "female_new:" + cname, i,
                title=clean(str(b.get("title") or "")), author=clean(str(b.get("author") or "")),
                category=cname, followers=num(b.get("reads") or ""), url=str(b.get("url") or "")))
    return out

# ---------------------------------------------------------------- wattpad
WATTPAD_CATS = {1: "Teen Fiction", 2: "Poetry", 3: "Fantasy", 4: "Romance",
    5: "Science Fiction", 6: "Fanfiction", 7: "Humor", 8: "Mystery/Thriller",
    9: "Horror", 11: "Adventure", 12: "Paranormal", 13: "Spiritual", 14: "Action",
    16: "Non-Fiction", 17: "Short Story", 18: "Vampire", 19: "Random",
    21: "General Fiction", 22: "Werewolf", 23: "Historical Fiction", 24: "ChickLit"}

def wattpad(today):
    # Public hot-stories endpoint; metadata fields only (no description/body).
    # Per-category hot lists, paged by offset (~25 returned per page after
    # server-side filtering), 4 pages per category.
    out = []
    boards = [(None, "hot")] + [(cid, "hot:" + name) for cid, name in WATTPAD_CATS.items()]
    for cid, board in boards:
        seen = set()
        for offset in (0, 50, 100, 150):
            url = ("https://www.wattpad.com/api/v3/stories?filter=hot&limit=50"
                   f"&offset={offset}&fields=stories(id,title,user(name),categories,tags,readCount,voteCount,numParts,language)")
            if cid:
                url += f"&category={cid}"
            data = json.loads(fetch(url))
            stories = data.get("stories", [])
            for s in stories:
                if s.get("id") in seen:
                    continue
                seen.add(s.get("id"))
                cats = [WATTPAD_CATS.get(c, str(c)) for c in (s.get("categories") or []) if c]
                out.append(row(today, "wattpad", board,
                    sum(1 for r in out if r["board"] == board) + 1,
                    title=clean(str(s.get("title") or "")),
                    author=clean(str((s.get("user") or {}).get("name") or "")),
                    category=";".join(cats),
                    tags=";".join(str(t) for t in (s.get("tags") or [])[:10]),
                    followers=num(s.get("voteCount") or ""), views=num(s.get("readCount") or ""),
                    chapters=num(s.get("numParts") or ""),
                    url=f"https://www.wattpad.com/story/{s.get('id', '')}"))
            time.sleep(0.5)
            if not stories:
                break
    return out

# ---------------------------------------------------------------- qidian
QIDIAN_BOARDS = ["yuepiao", "hotsales", "newauthor", "readindex", "update"]
QIDIAN_CATS = [1, 2, 4, 5, 6, 7, 8, 9, 10, 12, 15, 21, 22, 20109]

def _qidian_page(today, board, url):
    page = fetch(url)
    m = re.search(r'pageContext" type="application/json">(.*?)</script>', page, re.S)
    if not m:
        return []
    records = (json.loads(m.group(1)).get("pageContext", {}).get("pageProps", {})
               .get("pageData", {}).get("records", []))
    out = []
    for rec in records:  # whitelist: desc (synopsis) deliberately dropped
        out.append(row(today, "qidian", board, rec.get("rankNum") or len(out) + 1,
            title=clean(str(rec.get("bName") or "")), author=clean(str(rec.get("bAuth") or "")),
            category="/".join(x for x in [rec.get("cat"), rec.get("subCat")] if x),
            tags=str(rec.get("cnt") or ""),  # word count label, e.g. 73.31万字
            followers=num(rec.get("rankCnt") or ""),
            url=f"https://www.qidian.com/book/{rec.get('bid', '')}/"))
    return out

def qidian(today):
    out = []
    for board in QIDIAN_BOARDS:
        out += _qidian_page(today, board, f"https://m.qidian.com/rank/{board}/")
        time.sleep(1)
    for board in ("yuepiao", "hotsales"):
        for cid in QIDIAN_CATS:
            out += _qidian_page(today, f"{board}:cat{cid}",
                                f"https://m.qidian.com/rank/{board}/catid{cid}/")
            time.sleep(1)
    return out

# ---------------------------------------------------------------- jjwxc
def jjwxc(today):
    # Public topten boards (gb18030). Slow site: one board, long timeout.
    # orderstr=21 千字金榜 (200 rows: author/title/type/words/score).
    page = fetch("https://www.jjwxc.net/topten.php?orderstr=21&t=0",
                 encoding="gb18030", timeout=90)
    out = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        m = re.search(r'<a title="([^"]+)"[^>]*?href="onebook\.php\?novelid=(\d+)"', tr, re.S)
        if not m:
            continue
        cells = [clean(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        # cells: [rank, author, title, type, progress, words, score, date]
        if len(cells) < 7 or not cells[0].isdigit():
            continue
        out.append(row(today, "jjwxc", "qianzi_jinbang", int(cells[0]),
            title=clean(m.group(1)), author=cells[1], category=cells[3],
            tags=cells[5] + "字" if cells[5] else "",
            followers=num(cells[6]),
            url=f"https://www.jjwxc.net/onebook.php?novelid={m.group(2)}"))
    return out

# ---------------------------------------------------------------- zongheng
def _nuxt_vars(page):
    """Resolve Nuxt SSR payload variable indirection: __NUXT__=(function(a,b,..){..}(v1,v2,..))"""
    m = re.search(r"__NUXT__=\(function\(([^)]*)\)\{.*?\}\((.*)\)\);?</script>", page, re.S)
    if not m:
        return {}
    names = [n.strip() for n in m.group(1).split(",")]
    vals, cur, depth, in_str, esc = [], "", 0, False, False
    for ch in m.group(2):
        if in_str:
            cur += ch
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True; cur += ch
        elif ch in "[{(":
            depth += 1; cur += ch
        elif ch in "]})":
            depth -= 1; cur += ch
        elif ch == "," and depth == 0:
            vals.append(cur); cur = ""
        else:
            cur += ch
    if cur:
        vals.append(cur)
    out = {}
    for name, val in zip(names, vals):
        val = val.strip()
        try:
            out[name] = json.loads(val)
        except Exception:
            out[name] = val
    return out

def zongheng(today):
    page = fetch("https://www.zongheng.com/rank")
    variables = _nuxt_vars(page)
    out = []
    # rank lists embedded as {bookId:X,bookName:Y,authorName:Z,...,number:N,rankNo:R}
    for lm in re.finditer(r"(\w+RankList|\w+TicketRank\w*):\[", page):
        board = lm.group(1)
        seg = page[lm.end():lm.end() + 20000]
        for bm in re.finditer(
                r"\{bookId:(\w+),bookName:(\w+),authorId:\w+,authorName:(\w+),"
                r"imageUrl:\w+,description:\w+,serialStatus:\w+,totalWords:(\w+),"
                r"number:([\d.]+),numberDesc:\w+,rankNo:(\w+)", seg):
            def resolve(tok):
                v = variables.get(tok, tok)
                return v if isinstance(v, (str, int, float)) else tok
            title = clean(str(resolve(bm.group(2))))
            if not title:
                continue
            out.append(row(today, "zongheng", board, resolve(bm.group(6)),
                title=title, author=clean(str(resolve(bm.group(3)))),
                tags=f"{resolve(bm.group(4))}字",
                followers=num(bm.group(5)),
                url=f"https://www.zongheng.com/detail/{resolve(bm.group(1))}.html"))
    return out

# ---------------------------------------------------------------- ciweimao
CIWEIMAO_BOARDS = ["yp", "yp_new", "no-vip-click", "favor", "recommend",
                   "blade", "buy", "tsukkomi", "get-update-most-week"]

def ciweimao(today):
    out = []
    for board in CIWEIMAO_BOARDS:
        page = fetch(f"https://www.ciweimao.com/rank-index/{board}")
        seen = set()
        for li in re.findall(r'<li data-book-id="(\d+)"\s+data-book-name="([^"]*)"'
                             r'[^>]*data-total-yp="(\d*)"[^>]*data-total-word-count="(\d*)"'
                             r'[^>]*>(.*?)</li>', page, re.S):
            bid, title, yp, words, body = li
            if bid in seen:
                continue
            seen.add(bid)
            au = re.search(r"小说作者：<a[^>]*>([^<]+)</a>", body)  # desc dropped
            out.append(row(today, "ciweimao", board,
                sum(1 for r in out if r["board"] == board) + 1,
                title=clean(title), author=clean(au.group(1)) if au else "",
                tags=f"{words}字" if words else "", followers=num(yp),
                url=f"https://www.ciweimao.com/book/{bid}"))
        time.sleep(1)
    return out

# ---------------------------------------------------------------- goodnovel
GOODNOVEL_CATS = ["", "Romance", "Fantasy", "Werewolf", "CEO", "Marriage",
                  "Paranormal", "Youth"]

def goodnovel(today):
    out = []
    for cat in GOODNOVEL_CATS:
        board = "best_rated" + (":" + cat if cat else "")
        seen = set()
        for p in (1, 2):
            url = "https://www.goodnovel.com/rankings" + (f"/{cat}" if cat else "") + f"?page={p}"
            page = fetch(url)
            hits = []
            for m in re.finditer(r'href="(/book/[^"]+)"[^>]*><h[23] class="book-name"[^>]*>([^<]+)</h[23]>', page):
                hits.append((m.start(), m.group(1), m.group(2)))
            for m in re.finditer(r'href="(/book/[^"]+)" class="book-title"[^>]*><h2[^>]*>([^<]+)</h2>', page):
                hits.append((m.start(), m.group(1), m.group(2)))
            for pos, link, title in sorted(hits):
                title = clean(title)
                if not title or link in seen:
                    continue
                seen.add(link)
                seg = page[pos:pos + 1200]  # book-desc in segment is dropped
                au = re.search(r'book-author"[^>]*>(.*?)</div>', seg, re.S)
                if au:
                    blob = clean(au.group(1))
                    author = blob.split("·")[-1].strip() if "·" in blob else ""
                else:
                    sp = re.search(r"<span[^>]*>([^<]{1,60})</span>", seg)
                    author = clean(sp.group(1)) if sp else ""
                rat = re.search(r"</ul>\s*([\d.]+)", seg)
                out.append(row(today, "goodnovel", board,
                    sum(1 for r in out if r["board"] == board) + 1,
                    title=title, author=author, category=cat,
                    rating=rat.group(1) if rat else "",
                    url="https://www.goodnovel.com" + link))
            time.sleep(1)
    return out

# ---------------------------------------------------------------- overseas boards (may 403 by egress IP)
def royalroad(today):
    out = []
    for board, url in [("best_rated", "https://www.royalroad.com/fictions/best-rated"),
                       ("trending", "https://www.royalroad.com/fictions/trending")]:
        page = fetch(url); time.sleep(2)
        for m in re.finditer(r'href="(/fiction/(\d+)/[^"]*)"[^>]*>([^<]{2,120})</a>(.{0,1200}?)(?=/fiction/\d+/|</body>)', page, re.S):
            title = clean(m.group(3)); blob = clean(m.group(4))
            if not title or title.lower() in ("read more",):
                continue
            if any(r["title"] == title and r["board"] == board for r in out):
                continue
            fol = re.search(r"([\d,]+)\s+Followers", blob); vie = re.search(r"([\d,]+)\s+Views", blob)
            ch = re.search(r"([\d,]+)\s+Chapters", blob)
            out.append(row(today, "royalroad", board,
                sum(1 for r in out if r["board"] == board) + 1, title=title,
                followers=num(fol.group(1)) if fol else "", views=num(vie.group(1)) if vie else "",
                chapters=num(ch.group(1)) if ch else "",
                url="https://www.royalroad.com" + m.group(1)))
            if sum(1 for r in out if r["board"] == board) >= 50:
                break
    return out

def scribblehub(today):
    page = fetch("https://www.scribblehub.com/series-ranking/")
    out = []
    parts = re.split(r'(?=<a[^>]+href="https://www\.scribblehub\.com/series/\d+/)', page)
    for p in parts:
        m = re.search(r'href="(https://www\.scribblehub\.com/series/\d+/[^"]*)"[^>]*>([^<]{2,150})</a>', p)
        if not m:
            continue
        title = clean(m.group(2))
        if not title or any(r["title"] == title for r in out):
            continue
        blob = clean(p[:3000])
        au = re.search(r'href="https://www\.scribblehub\.com/profile/[^"]*"[^>]*>([^<]+)</a>', p)
        rat = re.search(r"\(([\d.]+)\)", blob); vie = re.search(r"([\d.]+[kKmM]?)\s+Views", blob)
        fav = re.search(r"([\d,]+)\s+Favorites", blob); ch = re.search(r"([\d,]+)\s+Chapters\b", blob)
        out.append(row(today, "scribblehub", "series_ranking", len(out) + 1, title=title,
            author=clean(au.group(1)) if au else "",
            followers=num(fav.group(1)) if fav else "", views=num(vie.group(1)) if vie else "",
            rating=rat.group(1) if rat else "", chapters=num(ch.group(1)) if ch else "",
            url=m.group(1)))
        if len(out) >= 50:
            break
    return out

def novelupdates(today):
    out = []
    for board, url in [("series_ranking", "https://www.novelupdates.com/series-ranking/"),
                       ("series_ranking_monthly", "https://www.novelupdates.com/series-ranking/?rank=month")]:
        page = fetch(url); time.sleep(2)
        for m in re.finditer(r'href="(https://www\.novelupdates\.com/series/[^"]+)"[^>]*>([^<]{2,150})</a>(.{0,900}?)(?=https://www\.novelupdates\.com/series/|</body>)', page, re.S):
            title = clean(m.group(2)); blob = clean(m.group(3))
            if not title or any(r["title"] == title and r["board"] == board for r in out):
                continue
            lang = re.search(r"\b(CN|KR|JP)\s*\(([\d.]+)\)", blob)
            ch = re.search(r"([\d,]+)\s+Chapters", blob); rd = re.search(r"([\d,]+)\s+Readers", blob)
            out.append(row(today, "novelupdates", board,
                sum(1 for r in out if r["board"] == board) + 1, title=title,
                category=lang.group(1) if lang else "", rating=lang.group(2) if lang else "",
                followers=num(rd.group(1)) if rd else "", chapters=num(ch.group(1)) if ch else "",
                url=m.group(1)))
            if sum(1 for r in out if r["board"] == board) >= 50:
                break
    return out

# ---------------------------------------------------------------- known-blocked probes (recorded, not bypassed)
def qimao(today):
    fetch("https://www.qimao.com/paihang")  # connection closed by server as of 2026-12-11
    return []

def webnovel(today):
    fetch("https://www.webnovel.com/ranking/novel/all_time/power_rank")  # 403 as of 2026-12-11
    return []

SOURCES = {"fanqie": fanqie, "wattpad": wattpad, "qidian": qidian, "jjwxc": jjwxc,
           "zongheng": zongheng, "ciweimao": ciweimao, "goodnovel": goodnovel,
           "royalroad": royalroad, "scribblehub": scribblehub,
           "novelupdates": novelupdates, "qimao": qimao, "webnovel": webnovel}

def main():
    today = datetime.now().date().isoformat()  # workflow sets TZ=Asia/Shanghai
    only = sys.argv[1:] or list(SOURCES)
    rows, errors = [], {}
    for name in only:
        fn = SOURCES[name]
        try:
            got = fn(today); rows += got; print(f"{name}: {len(got)} rows", flush=True)
            if not got:
                errors[name] = "0 rows parsed"
        except Exception as e:
            errors[name] = f"{type(e).__name__}: {e}"
            print(f"{name}: ERROR {errors[name]}", file=sys.stderr, flush=True)
        time.sleep(2)
    if sys.argv[1:]:  # partial run = test only, do not overwrite snapshot
        print(json.dumps({"total": len(rows), "errors": errors}, ensure_ascii=False))
        return 0
    if not rows:
        print("No data collected; not writing snapshot.", file=sys.stderr); return 1
    outdir = ROOT / "data" / today; outdir.mkdir(parents=True, exist_ok=True)
    with open(outdir / "rankings.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
    with open(outdir / "rankings.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = {"date": today, "total": len(rows),
               "by_source": {s: sum(1 for r in rows if r["source"] == s) for s in SOURCES},
               "errors": errors}
    (outdir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
