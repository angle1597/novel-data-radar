#!/usr/bin/env python3
import argparse, collections, pathlib, re, subprocess, sys
ap = argparse.ArgumentParser(); ap.add_argument("--book", required=True)
ap.add_argument("--start", type=int, required=True); ap.add_argument("--end", type=int, required=True)
a = ap.parse_args()
root = pathlib.Path(a.book); files = [root/"chapters"/f"ch{i:03d}.txt" for i in range(a.start, a.end+1)]
missing = [str(f) for f in files if not f.exists()]
present = [f for f in files if f.exists()]
gate = subprocess.run([sys.executable, str(root/"quality_gate.py")]+[str(f) for f in present], capture_output=True, text=True)
gate_pass = gate.stdout.count(": PASS"); gate_fail = gate.stdout.count(": FAIL")
lock = subprocess.run([sys.executable, "tools/lock_assert.py", "--book", a.book, str(root/"chapters")], capture_output=True, text=True)
lock_hits = len(re.findall(r"ch\d+", lock.stdout))
sents = collections.Counter()
for f in present:
    t = f.read_text(encoding="utf-8")
    for s in re.split(r"[。！？\n]", t):
        s = s.strip()
        if len(s) >= 20: sents[s] += 1
dup = sum(1 for s,c in sents.items() if c > 1)
chars = sum(len(re.sub(r"\s","",f.read_text(encoding="utf-8"))) for f in present)
pathlib.Path("reports").mkdir(exist_ok=True)
out = pathlib.Path(f"reports/{a.book}-{a.start}-{a.end}.txt")
out.write_text(f"book={a.book} range={a.start}-{a.end} chapters={len(present)} missing={len(missing)} chars={chars} gate_pass={gate_pass} gate_fail={gate_fail} lock_hits_fullbook={lock_hits} dup_sentences={dup}\n", encoding="utf-8")
print(out.read_text())
