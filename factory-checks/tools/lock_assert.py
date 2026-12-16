#!/usr/bin/env python3
"""锁断言化校验（确定性脚本裁决，模型只提案）。
用法: lock_assert.py --book ahduo <chapters_dir> [--json out.json]
      lock_assert.py --schema ledger.json --required name,alive,location
规则为可机检断言；命中=FAIL候选，须人工回原文确认说话人/主体。
"""
import argparse, json, pathlib, re, sys

AHDUO_ONLY = re.compile(r'^(阿多[。！？…、\s]*)+$')
QUOTE = re.compile(r'“([^”]{1,120})”')

def paras(t): return [p.strip() for p in re.split(r'\n\s*\n', t) if p.strip()]

def ahduo_checks(ch, t):
    hits = []
    for pi, p in enumerate(paras(t), 1):
        # 说话锁: ch<438 第一人称/阿多开口说非"阿多"台词
        if ch < 438:
            for m in QUOTE.finditer(p):
                q = m.group(1).strip()
                if AHDUO_ONLY.match(q) or len(q) < 2: continue
                before = p[max(0, m.start()-40):m.start()]
                after = p[m.end():m.end()+20]
                # 他人替阿多翻译/转述不算破锁
                if re.search(r'(替我|他说|她说|替阿多|翻译)', before): continue
                # FAIL层: 显式说话人=我/阿多 (紧邻, 防他人对阿多说话误报)
                if re.search(r'(?<!冲)(?<!对)(?<!跟)(?<!向)(我|阿多)(说|喊|开口|吼|叫|念|道)[：:，]?\s*$', before) \
                   or re.search(r'^\s*[，,]?\s*我(说|喊|开口|吼|一个字)', after):
                    hits.append(('speech_lock', pi, q[:60]))
                # 注: 孤儿台词层实测4634条全为正常对话, 已删除; 无说话人标注的破锁靠通读+canary
        # 书写锁: 阿多/我写字成句
        if re.search(r'(我|阿多)(写下|写了|落笔|抄下|写成)', p) \
           and not re.search(r'(不能写|比了个写|上面写|自己写|哈尔|他|她|别人)', p):
            hits.append(('writing_lock', pi, p[:60]))
        # 布兰腿锁: 拄拐, 禁轮椅/深蹲/奔跑
        if '布兰' in p and re.search(r'(轮椅|深蹲|跑起来|蹦)', p):
            hits.append(('bran_leg_lock', pi, p[:60]))
    return hits

def xiaowei_checks(ch, t):
    hits = []
    for pi, p in enumerate(paras(t), 1):
        if re.search(r'(小韦公主|我是公主|我女儿)', p):
            hits.append(('gender_lock', pi, p[:60]))
        if re.search(r'郝伦堡|雪诺|银子|客栈|算盘', p):
            hits.append(('term_lock', pi, p[:60]))
    return hits

BOOKS = {'ahduo': ahduo_checks, 'xiaowei': xiaowei_checks}

def run(book, chapters_dir):
    fn = BOOKS[book]; results = []
    for f in sorted(pathlib.Path(chapters_dir).glob('ch*.txt')):
        m = re.search(r'ch(\d+)', f.name)
        if not m: continue
        ch = int(m.group(1)); t = f.read_text(encoding='utf-8', errors='ignore')
        for rule, pi, ev in fn(ch, t):
            results.append({'chapter': ch, 'rule': rule, 'para': pi, 'evidence': ev})
    return results

def schema_check(path, required):
    data = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    rows = data if isinstance(data, list) else data.get('rows', [])
    bad = []
    for i, r in enumerate(rows):
        missing = [k for k in required if k not in r]
        if missing: bad.append({'row': i, 'missing': missing})
    return bad

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--book', choices=BOOKS)
    ap.add_argument('--schema'); ap.add_argument('--required', default='')
    ap.add_argument('--json', dest='json_out'); ap.add_argument('target', nargs='?')
    a = ap.parse_args()
    if a.schema:
        bad = schema_check(a.schema, [x for x in a.required.split(',') if x])
        print(json.dumps({'schema_violations': bad}, ensure_ascii=False))
        sys.exit(1 if bad else 0)
    res = run(a.book, a.target)
    from collections import Counter
    print(f"{a.book} {a.target}: {len(res)} hits {dict(Counter(r['rule'] for r in res))} chapters={len(set(r['chapter'] for r in res))}")
    for r in res[:40]: print(r)
    if a.json_out: pathlib.Path(a.json_out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(1 if res else 0)
