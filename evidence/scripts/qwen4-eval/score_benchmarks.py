"""Score the raw outputs of eval_suite.py's ifeval and humaneval stages offline.

python3 -I score_benchmarks.py ifeval RUN_DIR IFEVAL_SRC BENCH_DATA
    IFEVAL_SRC: directory containing the package instruction_following_eval
    (evaluation_lib.py, instructions*.py from google-research). Needs absl-py,
    langdetect, nltk (punkt), immutabledict. Model output is only parsed.
python3 -I score_benchmarks.py humaneval RUN_DIR EVALPLUS_PYTHON BENCH_DATA
    Runs evalplus.evaluate (HumanEval+ v0.1.10) on RUN_DIR/humaneval.jsonl.
    The generated code is executed, therefore only inside macOS sandbox-exec:
    no network, writes only below a fresh work directory.
Prints one JSON line with the scores and writes RUN_DIR/<bench>_score.json.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

BENCH, RUN = sys.argv[1], sys.argv[2]


def ifeval(src, data):
    sys.path.insert(0, src)
    from instruction_following_eval import evaluation_lib as ev
    inputs = {r['key']: r for r in map(json.loads, open(os.path.join(data, 'ifeval.jsonl'), encoding='utf-8'))}
    rows = [json.loads(l) for l in open(os.path.join(RUN, 'ifeval.jsonl'), encoding='utf-8')]
    resp = {r['prompt']: r['response'] for r in rows}
    out = {}
    for mode, fn in (('strict', ev.test_instruction_following_strict), ('loose', ev.test_instruction_following_loose)):
        res = [fn(ev.InputExample(key=k, instruction_id_list=inputs[k]['instruction_id_list'],
                                  prompt=inputs[k]['prompt'], kwargs=inputs[k]['kwargs']), resp)
               for k in (r['key'] for r in rows)]
        inst = [x for r in res for x in r.follow_instruction_list]
        out[mode] = {'prompt_level': round(sum(r.follow_all_instructions for r in res) / len(res), 4),
                     'instruction_level': round(sum(inst) / len(inst), 4)}
        out[mode + '_per_item'] = [int(r.follow_all_instructions) for r in res]
    out['n'] = len(rows)
    return out


PROFILE = """(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{work}") (subpath "/dev") (subpath "/private/var/folders"))
"""


def humaneval(py, data):
    work = os.path.realpath(tempfile.mkdtemp(prefix='heval-'))
    try:
        samples = os.path.join(work, 'samples.jsonl')
        with open(samples, 'w') as f:
            for l in open(os.path.join(RUN, 'humaneval.jsonl'), encoding='utf-8'):
                r = json.loads(l)
                f.write(json.dumps({'task_id': r['task_id'], 'solution': r['solution']}) + '\n')
        # EVALPLUS_MAX_MEMORY_BYTES=-1: evalplus' RLIMIT_AS call fails on macOS; timeouts still apply.
        env = {'PATH': '/usr/bin:/bin', 'HOME': work, 'PYTHONDONTWRITEBYTECODE': '1', 'EVALPLUS_MAX_MEMORY_BYTES': '-1',
               'HUMANEVAL_OVERRIDE_PATH': os.path.join(data, 'humanevalplus.jsonl')}
        cmd = ['sandbox-exec', '-p', PROFILE.format(work=work), py, '-m', 'evalplus.evaluate',
               '--dataset', 'humaneval', '--samples', samples, '--parallel', '4', '--i_just_wanna_run']
        p = subprocess.run(cmd, env=env, cwd=work, capture_output=True, text=True, timeout=3600)
        if p.returncode != 0:
            raise SystemExit('evalplus failed:\n' + p.stdout[-2000:] + p.stderr[-2000:])
        res = json.load(open(samples.replace('.jsonl', '_eval_results.json')))['eval']
        base = {t: v[0]['base_status'] == 'pass' for t, v in res.items()}
        plus = {t: v[0]['base_status'] == 'pass' and v[0]['plus_status'] == 'pass' for t, v in res.items()}
        order = sorted(res, key=lambda t: int(t.split('/')[1]))
        return {'n': len(res), 'base_pass@1': round(sum(base.values()) / len(res), 4),
                'plus_pass@1': round(sum(plus.values()) / len(res), 4),
                'plus_per_item': [int(plus[t]) for t in order]}
    finally:
        shutil.rmtree(work, ignore_errors=True)


score = ifeval(sys.argv[3], sys.argv[4]) if BENCH == 'ifeval' else humaneval(sys.argv[3], sys.argv[4])
json.dump(score, open(os.path.join(RUN, f'{BENCH}_score.json'), 'w'))
print(json.dumps({k: v for k, v in score.items() if not k.endswith('per_item')}))
