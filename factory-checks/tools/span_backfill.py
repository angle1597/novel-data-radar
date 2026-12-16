#!/usr/bin/env python3
"""引文 span_id 回填制：模型只报 {chapter, para_id, claim, verdict}，引文脚本贴。
幻觉引文结构性消失：para_id 不存在=整条作废。
用法:
  span_backfill.py index <chapters_dir> --out index.json   # 生成段落索引
  span_backfill.py backfill <chapters_dir> findings.json    # 回填引文并校验
findings.json: [{"chapter":123,"para_id":5,"claim":"...","verdict":"contradicted"}]
"""
import argparse, json, pathlib, re, sys

def paras(t): return [p.strip() for p in re.split(r'\n\s*\n', t) if p.strip()]

def load_chapter(d, ch):
    f = pathlib.Path(d) / f'ch{ch:03d}.txt'
    if not f.exists():
        cands = list(pathlib.Path(d).glob(f'ch{ch}*.txt'))
        if not cands: return None
        f = cands[0]
    return paras(f.read_text(encoding='utf-8', errors='ignore'))

def index(d):
    out = {}
    for f in sorted(pathlib.Path(d).glob('ch*.txt')):
        m = re.search(r'ch(\d+)', f.name)
        if m: out[int(m.group(1))] = len(paras(f.read_text(encoding='utf-8', errors='ignore')))
    return out

def backfill(d, findings):
    ok, bad = [], []
    for i, fd in enumerate(findings):
        ps = load_chapter(d, int(fd.get('chapter', 0)))
        pid = int(fd.get('para_id', 0))
        if ps is None or not (1 <= pid <= len(ps)):
            bad.append({**fd, 'error': 'para_id不存在/章不存在'}); continue
        ok.append({**fd, 'quote': ps[pid-1][:200], 'span_id': f"ch{fd['chapter']}:p{pid}"})
    return ok, bad

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['index', 'backfill'])
    ap.add_argument('chapters_dir'); ap.add_argument('findings', nargs='?'); ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'index':
        idx = index(a.chapters_dir)
        print(f"indexed {len(idx)} chapters, {sum(idx.values())} paras")
        if a.out: pathlib.Path(a.out).write_text(json.dumps(idx), encoding='utf-8')
    else:
        findings = json.loads(pathlib.Path(a.findings).read_text(encoding='utf-8'))
        ok, bad = backfill(a.chapters_dir, findings)
        print(json.dumps({'ok': ok, 'rejected': bad, 'ok_rate': f"{len(ok)}/{len(findings)}"}, ensure_ascii=False, indent=1))
        sys.exit(1 if bad else 0)
