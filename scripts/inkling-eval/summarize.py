"""Summarize eval_suite JSONL files side by side; McNemar on GSM8K if both present.

python3 summarize.py label=file.jsonl[,file2.jsonl] ...  (later files override stages)
"""
import json
import math
import sys


def load(spec):
    label, files = spec.split('=', 1)
    rows = []
    for f in files.split(','):
        new = [json.loads(l) for l in open(f) if l.startswith('{')]
        stages = {r['stage'] for r in new if 'stage' in r}
        rows = [r for r in rows if r.get('stage') not in stages] + new
    return label, [r for r in rows if 'stage' in r]


def mcnemar(a, b):
    b01 = sum(1 for x, y in zip(a, b) if x and not y); b10 = sum(1 for x, y in zip(a, b) if y and not x)
    n = b01 + b10
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b01, b10) + 1)) / 2 ** n) if n else 1.0
    return b01, b10, p


arms = [load(s) for s in sys.argv[1:]]
for label, rows in arms:
    print(f'== {label}')
    rv = [r for r in rows if r['stage'] == 'review']
    bad = [r for r in rv if r.get('expected_defect')]; good = [r for r in rv if r.get('expected_defect') is False]
    unp = [r for r in rv if 'error' in r]
    print(f"review: recall {sum(r['passed'] for r in bad)}/{len(bad)}  false-alarms {sum(not r['passed'] for r in good)}/{len(good)}  unparseable {len(unp)}  "
          f"median s {sorted(r.get('seconds', 0) for r in rv)[len(rv)//2] if rv else '-'}")
    for st in ('tools', 'json', 'prose', 'needle', 'refusal'):
        s = [r for r in rows if r['stage'] == st]
        if s:
            print(f"{st}: {sum(r['passed'] for r in s)}/{len(s)}  fails: {[r['case'] for r in s if not r['passed']]}")
    for r in rows:
        if r['stage'] == 'perf':
            print(f"perf {r['case']}: agg {r['aggregate_tps']} tok/s, per-stream {r['per_stream_tps']}, ttft {r['ttft']}")
        if r['stage'] == 'gsm8k':
            print(f"gsm8k: {r['accuracy']} (trunc {r['truncated']}, err {r['errors']}, {r['seconds']} s)")
g = [(l, next((r['per_item'] for r in rows if r['stage'] == 'gsm8k'), None)) for l, rows in arms]
g = [x for x in g if x[1]]
for i in range(1, len(g)):
    b01, b10, p = mcnemar(g[0][1], g[i][1])
    print(f'McNemar {g[0][0]} vs {g[i][0]}: only-{g[0][0]} {b01}, only-{g[i][0]} {b10}, p={p:.4f}')
