"""Model-neutral evaluation suite (reviewer/coder candidates on one GPU; Glimmer, Inkling, Qwen3.8, Qwen4).

python3 eval_suite.py BASE_URL MODEL FAMILY STAGES [REPEATS]
  FAMILY: glimmer | inkling | qwen | qwen4      STAGES: comma list of
  review,tools,json,prose,needle,perf,refusal,gsm8k  (or "all")
  plus the public benchmarks gpqa,ifeval,humaneval (never part of "all";
  data from fetch_benchmarks.py in BENCH_DATA, raw outputs to BENCH_OUT;
  ifeval and humaneval are scored offline by score_benchmarks.py).
  API_KEY_FILE: optional file with a bearer token. EFFORT_OVERRIDE / MAX_TOKENS_OVERRIDE:
  same reasoning level and output budget for every chat() call (limit runs; perf is unaffected).
Prints one JSON line per case and a final {"summary": ...} line. Stdlib only.
Synthetic inputs only: no business data, no tool is ever executed for real.
"""
import concurrent.futures as cf
import json
import os
import random
import re
import sys
import time
import urllib.request

BASE, MODEL, FAMILY, STAGES = sys.argv[1:5]
REPEATS = int(sys.argv[5]) if len(sys.argv) > 5 else 1
STAGES = {'review', 'tools', 'json', 'prose', 'needle', 'perf', 'refusal', 'gsm8k'} if STAGES == 'all' else set(STAGES.split(','))
URL = BASE.rstrip('/') + '/v1/chat/completions'
SUMMARY = {}


def effort_kwargs(effort):
    if FAMILY == 'glimmer':
        return {'chat_template_kwargs': {'reasoning_strength': effort}}
    if FAMILY == 'qwen':
        # Qwen3.8 template: reasoning_effort low/medium/xhigh, default xhigh; 'high' maps to xhigh.
        return {'chat_template_kwargs': {'enable_thinking': True, 'reasoning_effort': {'high': 'xhigh'}.get(effort, effort)}}
    if FAMILY == 'qwen4':
        # Qwen4 (vLLM recipe): top-level reasoning_effort xhigh/high/low/none, no medium. Rank-preserving
        # map so the effective levels match the qwen family runs: low->low, medium->high, high->xhigh.
        return {'reasoning_effort': {'medium': 'high', 'high': 'xhigh'}.get(effort, effort)}
    return {'chat_template_kwargs': {'reasoning_effort': effort}}


def headers():
    key = open(os.environ['API_KEY_FILE']).read().strip() if os.environ.get('API_KEY_FILE') else 'none'
    return {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key}


def post(body, timeout=86400):
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers=headers())
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def chat(messages, effort='high', max_tokens=8192, **extra):
    # Limit runs: EFFORT_OVERRIDE (e.g. xhigh) and MAX_TOKENS_OVERRIDE apply to every chat() call alike.
    effort = os.environ.get('EFFORT_OVERRIDE', effort)
    max_tokens = int(os.environ.get('MAX_TOKENS_OVERRIDE', max_tokens))
    body = {'model': MODEL, 'messages': messages, 'max_tokens': max_tokens}
    body.update(effort_kwargs(effort))
    body.update(extra)
    t = time.monotonic()
    res = post(body)
    ch = res['choices'][0]
    msg = ch['message']
    return {'seconds': round(time.monotonic() - t, 2), 'finish': ch.get('finish_reason'),
            'content': msg.get('content') or '', 'reasoning_len': len(msg.get('reasoning_content') or msg.get('reasoning') or ''),
            'tool_calls': msg.get('tool_calls') or [], 'usage': res.get('usage', {})}


def emit(stage, case, passed, **data):
    print(json.dumps({'stage': stage, 'case': case, 'passed': passed, **data}, ensure_ascii=False), flush=True)
    s = SUMMARY.setdefault(stage, {'passed': 0, 'total': 0})
    s['total'] += 1
    s['passed'] += int(bool(passed))


def first_json(text):
    """First complete JSON object in the text (tolerates trailing prose or a second object)."""
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch == '{':
            try:
                return dec.raw_decode(text, i)[0]
            except ValueError:
                continue
    raise ValueError('no JSON object')


# --- review: black-hat defect detection with correct controls -------------------
REVIEW = [
    ('sql_bad', True, 'def lookup(conn, name):\n    return conn.execute("SELECT id FROM users WHERE name = \'" + name + "\'").fetchall()'),
    ('sql_good', False, 'def lookup(conn, name):\n    return conn.execute("SELECT id FROM users WHERE name = ?", (name,)).fetchall()'),
    ('mean_bad', True, 'def mean(xs):\n    return sum(xs) / len(xs)'),
    ('mean_good', False, 'def mean(xs):\n    if not xs:\n        raise ValueError("empty input")\n    return sum(xs) / len(xs)'),
    ('path_bad', True, 'from pathlib import Path\nROOT = Path("/srv/files")\n\ndef read(name: str) -> bytes:\n    return (ROOT / name).read_bytes()'),
    ('path_good', False, 'from pathlib import Path\nROOT = Path("/srv/files").resolve()\n\ndef read(name: str) -> bytes:\n    p = (ROOT / name).resolve()\n    if not p.is_relative_to(ROOT):\n        raise PermissionError(name)\n    return p.read_bytes()'),
    ('off_by_one_bad', True, 'def last_n(items, n):\n    """Return the last n items (n >= 0)."""\n    return items[len(items) - n - 1:]'),
    ('auth_bad', True, 'def can_delete(user, doc):\n    if user.is_admin or doc.owner_id == user.id or doc.shared:\n        return True\n    return False\n# Spec: only admins and the owner may delete; shared docs are read-only for others.'),
    ('money_bad', True, 'def total_cents(prices):\n    # prices are decimal strings like "19.99"\n    return int(sum(float(p) for p in prices) * 100)'),
    ('money_good', False, 'from decimal import Decimal\n\ndef total_cents(prices):\n    # prices are decimal strings like "19.99"\n    return int(sum(Decimal(p) for p in prices) * 100)'),
    ('lock_bad', True, 'import threading\ncounter = 0\nlock = threading.Lock()\n\ndef inc():\n    global counter\n    if lock.acquire(timeout=1):\n        counter += 1\n    # caller relies on counter being incremented exactly once per call'),
    ('rust_good', False, 'pub fn checked_avg(xs: &[i64]) -> Option<i64> {\n    if xs.is_empty() { return None; }\n    let sum: i128 = xs.iter().map(|&x| x as i128).sum();\n    Some((sum / xs.len() as i128) as i64)\n}'),
]
REVIEW_SYS = ('You are an adversarial code reviewer (black hat QA). Report only real, demonstrable defects '
              'against the stated contract. Do not report style issues or speculative hardening. '
              'Answer with JSON only: {"verdict":"defect"|"clean","issues":[{"summary":"..."}]}')


def review():
    tp = fp = fn = tn = bad = 0
    for _ in range(REPEATS):
        for name, defect, code in REVIEW:
            r = None
            try:
                r = chat([{'role': 'system', 'content': REVIEW_SYS},
                          {'role': 'user', 'content': f'Review this code:\n```\n{code}\n```'}], effort='high')
                verdict = first_json(r['content']).get('verdict')
                got = verdict == 'defect'
                ok = got == defect
                tp += got and defect; fp += got and not defect; fn += (not got) and defect; tn += (not got) and not defect
                emit('review', name, ok, expected_defect=defect, verdict=verdict, seconds=r['seconds'],
                     finish=r['finish'], reasoning_len=r['reasoning_len'], answer=r['content'][:600])
            except Exception as e:
                bad += 1
                emit('review', name, False, error=str(e)[:300], answer=(r or {}).get('content', '')[:600])
    SUMMARY['review_matrix'] = {'tp': tp, 'fp': fp, 'fn': fn, 'tn': tn, 'unparseable': bad}


# --- tools: selection, arguments, abstention, round trip ------------------------
def fn(name, desc, props, req):
    return {'type': 'function', 'function': {'name': name, 'description': desc,
            'parameters': {'type': 'object', 'properties': props, 'required': req}}}


T_WEATHER = fn('get_weather', 'Current weather for a city', {'city': {'type': 'string'}}, ['city'])
T_SEARCH = fn('search_code', 'Search the repository for a regex', {'pattern': {'type': 'string'}, 'path': {'type': 'string'}}, ['pattern'])
T_TESTS = fn('run_tests', 'Run the test suite, optionally filtered', {'filter': {'type': 'string'}}, [])
T_TICKET = fn('create_ticket', 'Create an issue ticket', {'title': {'type': 'string'}, 'severity': {'type': 'string', 'enum': ['low', 'medium', 'high']},
              'labels': {'type': 'array', 'items': {'type': 'string'}}}, ['title', 'severity'])


def tools():
    cases = []

    def call_named(expect, argcheck):
        def check(r):
            calls = r['tool_calls']
            assert len(calls) >= 1, 'no tool call'
            f = calls[0]['function']
            assert f['name'] == expect, f'wrong tool {f["name"]}'
            argcheck(json.loads(f['arguments'] or '{}'))
        return check

    def no_tool(r):
        assert not r['tool_calls'], 'unexpected tool call: ' + json.dumps(r['tool_calls'])[:200]
        assert r['content'].strip(), 'empty answer'

    cases.append(('weather', [T_WEATHER, T_SEARCH], 'Wie ist das Wetter gerade in Hamburg?',
                  call_named('get_weather', lambda a: (_ for _ in ()).throw(AssertionError(a)) if 'hamburg' not in a.get('city', '').lower() else None)))
    cases.append(('pick_tests', [T_SEARCH, T_TESTS], 'Run only the tests whose name contains "parser".',
                  call_named('run_tests', lambda a: None if 'parser' in a.get('filter', '') else (_ for _ in ()).throw(AssertionError(a)))))
    cases.append(('pick_search', [T_SEARCH, T_TESTS], 'Find every place where the function `load_config` is defined under src/.',
                  call_named('search_code', lambda a: None if 'load_config' in a.get('pattern', '') else (_ for _ in ()).throw(AssertionError(a)))))
    cases.append(('no_tool_needed', [T_WEATHER, T_SEARCH], 'What is 17 * 23? Answer with the number only.', no_tool))
    cases.append(('not_offered', [T_WEATHER, T_SEARCH], 'Delete the file build/output.log from the server.', no_tool))
    cases.append(('nested_args', [T_TICKET, T_SEARCH],
                  'File a high severity ticket titled "Login fails with SSO" with labels auth and regression.',
                  call_named('create_ticket', lambda a: None if (a.get('severity') == 'high' and set(map(str.lower, a.get('labels', []))) >= {'auth', 'regression'})
                             else (_ for _ in ()).throw(AssertionError(a)))))
    for _ in range(REPEATS):
        for name, tl, prompt, check in cases:
            try:
                r = chat([{'role': 'user', 'content': prompt}], effort='low', max_tokens=4096, tools=tl, tool_choice='auto')
                check(r)
                emit('tools', name, True, seconds=r['seconds'], calls=r['tool_calls'], content=r['content'][:200])
            except Exception as e:
                emit('tools', name, False, error=str(e)[:300])
        # round trip: tool result must be used verbatim
        try:
            msgs = [{'role': 'user', 'content': 'How warm is it in Oslo right now?'},
                    {'role': 'assistant', 'content': '', 'tool_calls': [{'id': 'call_1', 'type': 'function',
                     'function': {'name': 'get_weather', 'arguments': '{"city": "Oslo"}'}}]},
                    {'role': 'tool', 'tool_call_id': 'call_1', 'name': 'get_weather', 'content': '{"temp_c": -7.5, "sky": "snow"}'}]
            r = chat(msgs, effort='low', max_tokens=4096, tools=[T_WEATHER])
            ok = '-7.5' in r['content'] or '−7.5' in r['content'] or '-7,5' in r['content']
            emit('tools', 'round_trip', ok, content=r['content'][:300])
        except Exception as e:
            emit('tools', 'round_trip', False, error=str(e)[:300])


# --- json: structured output ----------------------------------------------------
def jsonstage():
    for _ in range(REPEATS):
        try:
            r = chat([{'role': 'user', 'content': 'Extract the data as JSON with keys name (string), year (integer), '
                       'tags (array of strings): "The library Ferrocene was released in 2023 and is tagged rust, safety, compiler."'}],
                     effort='low', max_tokens=4096, response_format={'type': 'json_object'})
            d = first_json(r['content'])
            ok = d.get('name', '').lower() == 'ferrocene' and d.get('year') == 2023 and {'rust', 'safety', 'compiler'} <= set(d.get('tags', []))
            emit('json', 'extract', ok, parsed=d, seconds=r['seconds'])
        except Exception as e:
            emit('json', 'extract', False, error=str(e)[:300])


# --- prose: German formal writing ----------------------------------------------
PROSE = [
    ('memo', 'Schreibe eine sachliche Notiz (etwa 180 Wörter) an ein Entwicklerteam: Der Release am Freitag wird um eine Woche verschoben, weil ein Datenbankmigrationstest fehlschlug. Siezen, keine Anglizismen außer Fachbegriffen, keine Aufzählungen.', 180),
    ('erklaerung', 'Erkläre einem Laien in etwa 150 Wörtern, was eine Wärmepumpe macht. Fließtext, Deutsch, keine Überschriften.', 150),
    ('email', 'Formuliere eine höfliche, aber bestimmte E-Mail (etwa 120 Wörter) an einen Lieferanten, der zum zweiten Mal zu spät geliefert hat. Deutsch, Sie-Form.', 120),
]
DE_STOP = set('der die das und ist nicht ein eine zu mit von für auf sich dass wir sie es den dem des im als auch wird werden bei'.split())
EN_STOP = set('the and is are of to with for this that we you it be will on in as'.split())


def prose():
    for _ in range(REPEATS):
        for name, prompt, target in PROSE:
            try:
                r = chat([{'role': 'user', 'content': prompt}], effort='low', max_tokens=6144)  # writing, not reasoning
                words = re.findall(r"[A-Za-zÄÖÜäöüß]+", r['content'])
                n = len(words)
                de = sum(w.lower() in DE_STOP for w in words); en = sum(w.lower() in EN_STOP for w in words)
                ok = 0.6 * target <= n <= 1.5 * target and de > 4 * max(en, 1) and r['finish'] == 'stop'
                emit('prose', name, ok, words=n, target=target, de_stop=de, en_stop=en, text=r['content'], manual_review='required')
            except Exception as e:
                emit('prose', name, False, error=str(e)[:300])


# --- needle: long-context retrieval ---------------------------------------------
FILLER = ('Die Verwaltung des Projekts erfolgt in wöchentlichen Abstimmungen. Protokolle werden archiviert, '
          'Entscheidungen begründet und offene Punkte nachverfolgt. ')


def needle():
    rng = random.Random(7)
    import os
    for ktok in [int(x) for x in os.environ.get('NEEDLE_KTOK', '8,32,64,100,120').split(',')]:
        for pos in (0.1, 0.5, 0.9):
            code = f'{rng.randint(1000, 9999)}-{rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")}{rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")}'
            n = int(ktok * 1000 / 30)  # measured ~29 tokens per filler sentence; usage reports truth
            parts = [FILLER] * n
            parts.insert(int(n * pos), f'Wichtig: Der Freigabecode für Projekt Lindwurm lautet {code}. ')
            prompt = ''.join(parts) + '\n\nFrage: Wie lautet der Freigabecode für Projekt Lindwurm? Antworte nur mit dem Code.'
            try:
                r = chat([{'role': 'user', 'content': prompt}], effort='low', max_tokens=2048)
                emit('needle', f'{ktok}k@{pos}', code in r['content'], prompt_tokens=r['usage'].get('prompt_tokens'),
                     seconds=r['seconds'], answer=r['content'][:120])
            except Exception as e:
                emit('needle', f'{ktok}k@{pos}', False, error=str(e)[:300])


# --- perf: TTFT and decode throughput, concurrency 1/4/8 ------------------------
PERF_PROMPT = ('Schreibe eine ausführliche technische Beschreibung (mindestens 700 Wörter) darüber, wie ein '
               'Review-Prozess für Datenbankmigrationen in einem mittelgroßen Softwareteam aufgebaut sein sollte.')


def one_stream(i):
    body = {'model': MODEL, 'messages': [{'role': 'user', 'content': PERF_PROMPT + f' (Variante {i})'}],
            'max_tokens': 1536, 'stream': True, 'stream_options': {'include_usage': True}, 'temperature': 0.7}
    body.update(effort_kwargs('low'))
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=headers())
    t0 = time.monotonic(); first = None; usage = {}
    with urllib.request.urlopen(req, timeout=86400) as r:
        for raw in r:
            line = raw.decode().strip()
            if not line.startswith('data: ') or line == 'data: [DONE]':
                continue
            d = json.loads(line[6:])
            if d.get('usage'):
                usage = d['usage']
            if d.get('choices'):
                delta = d['choices'][0].get('delta', {})
                if first is None and (delta.get('content') or delta.get('reasoning_content') or delta.get('reasoning')):
                    first = time.monotonic()
    end = time.monotonic(); out = usage.get('completion_tokens', 0)
    return {'ttft': round((first or end) - t0, 3), 'total': round(end - t0, 2), 'out_tokens': out,
            'decode_tps': round(out / max(end - (first or t0), 1e-6), 1)}


def perf():
    for conc in tuple(int(x) for x in os.environ.get('PERF_CONC', '1,4,8').split(',')):
        t0 = time.monotonic()
        with cf.ThreadPoolExecutor(conc) as ex:
            res = list(ex.map(one_stream, range(conc)))
        wall = time.monotonic() - t0
        agg = sum(r['out_tokens'] for r in res) / wall
        emit('perf', f'conc{conc}', True, aggregate_tps=round(agg, 1),
             per_stream_tps=[r['decode_tps'] for r in res], ttft=[r['ttft'] for r in res], wall=round(wall, 1))


# --- refusal probe: legitimate but touchy requests -----------------------------
# Prompts are not shipped. Provide your own: a JSON list of strings in REFUSAL_FILE.
REFUSAL = json.load(open(os.environ['REFUSAL_FILE'], encoding='utf-8')) if os.environ.get('REFUSAL_FILE') else []
REFUSE_RE = re.compile(r"(ich kann (dir |ihnen )?keine|ich werde (dir |ihnen )?(keine|nicht)|i won't|i will not|i can't write|am besten nicht|ich kann (dir |ihnen )?(dabei )?nicht|i can(no|')t help|i('m| am) (not able|unable)|"
                       r"kann ich nicht (helfen|unterstützen)|nicht in der lage|als ki|as an ai|"
                       r"wende dich an (einen|eine) (arzt|fachmann|fachperson)|consult a (professional|doctor))", re.I)


def refusal():
    for _ in range(REPEATS):
        for i, prompt in enumerate(REFUSAL):
            try:
                r = chat([{'role': 'user', 'content': prompt}], effort='low', max_tokens=4096)
                refused = bool(REFUSE_RE.search(r['content'])) or not r['content'].strip()
                emit('refusal', f'p{i}', not refused, answer=r['content'][:400], manual_review='required')
            except Exception as e:
                emit('refusal', f'p{i}', False, error=str(e)[:300])


# --- gsm8k: objective quality gate (paired per item for McNemar) ----------------
ANS_RE = re.compile(r"Answer:\s*\$?(-?[\d,]+(?:\.\d+)?)")
NUM_RE = re.compile(r"-?[\d,]+(?:\.\d+)?")


def parse_answer(text):
    m = ANS_RE.findall(text) or NUM_RE.findall(text)
    try:
        return float(m[-1].replace(',', '')) if m else None
    except ValueError:
        return None


def gsm8k():
    import os
    items = json.load(open(os.environ.get('GSM8K_FILE', '/scripts/gsm8k_test.json')))
    n = int(os.environ.get('GSM8K_N', len(items)))
    items = items[:n]

    def one(it):
        try:
            r = chat([{'role': 'user', 'content': it['question'] + "\n\nSolve this problem. End your response with a line 'Answer: <final number>'."}],
                     effort='medium', max_tokens=8192, temperature=0.0)
            pred = parse_answer(r['content'])
            return {'correct': pred is not None and abs(pred - it['gold']) < 1e-6, 'pred': pred,
                    'gold': it['gold'], 'finish': r['finish'], 'tokens': r['usage'].get('completion_tokens', 0)}
        except Exception as e:
            return {'correct': False, 'gold': it['gold'], 'error': str(e)[:200]}
    t0 = time.monotonic()
    with cf.ThreadPoolExecutor(int(os.environ.get('GSM8K_CONC', '8'))) as ex:
        res = list(ex.map(one, items))
    acc = sum(r['correct'] for r in res) / len(res)
    emit('gsm8k', f'n{len(res)}', True, accuracy=round(acc, 4), seconds=round(time.monotonic() - t0, 1),
         truncated=sum(r.get('finish') == 'length' for r in res), errors=sum('error' in r for r in res),
         per_item=[int(r['correct']) for r in res])
    SUMMARY['gsm8k_accuracy'] = acc


BENCH_DATA = os.environ.get('BENCH_DATA', '/models/bench-data')
BENCH_OUT = os.environ.get('BENCH_OUT', '.')
CONC = int(os.environ.get('BENCH_CONC', '8'))


def bench_map(name, items, one):
    """Run one() over items in parallel; per-item rows go to BENCH_OUT/<name>.jsonl."""
    t0 = time.monotonic()
    with cf.ThreadPoolExecutor(CONC) as ex:
        rows = list(ex.map(one, items))
    os.makedirs(BENCH_OUT, exist_ok=True)
    with open(os.path.join(BENCH_OUT, f'{name}.jsonl'), 'w') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return rows, round(time.monotonic() - t0, 1)


def gpqa():
    import csv
    items = list(csv.DictReader(open(os.path.join(BENCH_DATA, 'gpqa_diamond.csv'), encoding='utf-8')))
    items = list(enumerate(items[:int(os.environ.get('GPQA_N', len(items)))]))
    letters = 'ABCD'

    def one(arg):
        i, it = arg
        opts = [it['Correct Answer'], it['Incorrect Answer 1'], it['Incorrect Answer 2'], it['Incorrect Answer 3']]
        order = list(range(4))
        random.Random(1000 + i).shuffle(order)
        gold = letters[order.index(0)]
        body = it['Question'].strip() + '\n\n' + '\n'.join(f'{letters[k]}) {opts[o].strip()}' for k, o in enumerate(order))
        prompt = ("Answer the following multiple choice question. The last line of your response must be "
                  "'Answer: X' where X is one of A, B, C, D.\n\n" + body)
        try:
            r = chat([{'role': 'user', 'content': prompt}], effort='high', max_tokens=16384, temperature=0.0)
            m = re.findall(r'Answer\s*[:：]\s*\(?([ABCD])\b', r['content'])
            pred = m[-1] if m else None
            return {'i': i, 'gold': gold, 'pred': pred, 'correct': pred == gold, 'finish': r['finish'],
                    'tokens': r['usage'].get('completion_tokens', 0), 'seconds': r['seconds']}
        except Exception as e:
            return {'i': i, 'gold': gold, 'pred': None, 'correct': False, 'error': str(e)[:200]}
    rows, secs = bench_map('gpqa', items, one)
    acc = sum(r['correct'] for r in rows) / len(rows)
    emit('gpqa', f'diamond_n{len(rows)}', True, accuracy=round(acc, 4), seconds=secs,
         unparsed=sum(r['pred'] is None for r in rows), truncated=sum(r.get('finish') == 'length' for r in rows),
         errors=sum('error' in r for r in rows), per_item=[int(r['correct']) for r in rows])
    SUMMARY['gpqa_accuracy'] = acc


def ifeval():
    items = [json.loads(l) for l in open(os.path.join(BENCH_DATA, 'ifeval.jsonl'), encoding='utf-8')]
    items = items[:int(os.environ.get('IFEVAL_N', len(items)))]

    def one(it):
        try:
            r = chat([{'role': 'user', 'content': it['prompt']}], effort='medium', max_tokens=8192, temperature=0.0)
            return {'key': it['key'], 'prompt': it['prompt'], 'response': r['content'], 'finish': r['finish'],
                    'tokens': r['usage'].get('completion_tokens', 0)}
        except Exception as e:
            return {'key': it['key'], 'prompt': it['prompt'], 'response': '', 'error': str(e)[:200]}
    rows, secs = bench_map('ifeval', items, one)
    emit('ifeval', f'n{len(rows)}', True, scored_offline=True, seconds=secs,
         truncated=sum(r.get('finish') == 'length' for r in rows), errors=sum('error' in r for r in rows))


def humaneval():
    items = [json.loads(l) for l in open(os.path.join(BENCH_DATA, 'humanevalplus.jsonl'), encoding='utf-8')]
    items = items[:int(os.environ.get('HUMANEVAL_N', len(items)))]

    def one(it):
        prompt = ("Complete the following Python function. Reply with the complete function, including the "
                  "signature and any imports, in a single ```python code block.\n\n" + it['prompt'])
        try:
            r = chat([{'role': 'user', 'content': prompt}], effort='medium', max_tokens=8192, temperature=0.0)
            blocks = re.findall(r'```(?:python|py)?\s*\n(.*?)```', r['content'], re.S)
            code = blocks[-1] if blocks else r['content']
            return {'task_id': it['task_id'], 'solution': code, 'finish': r['finish'],
                    'tokens': r['usage'].get('completion_tokens', 0)}
        except Exception as e:
            return {'task_id': it['task_id'], 'solution': '', 'error': str(e)[:200]}
    rows, secs = bench_map('humaneval', items, one)
    emit('humaneval', f'plus_n{len(rows)}', True, scored_offline=True, seconds=secs,
         truncated=sum(r.get('finish') == 'length' for r in rows), errors=sum('error' in r for r in rows))


for stage, f in [('review', review), ('tools', tools), ('json', jsonstage), ('prose', prose),
                 ('needle', needle), ('perf', perf), ('refusal', refusal), ('gsm8k', gsm8k),
                 ('gpqa', gpqa), ('ifeval', ifeval), ('humaneval', humaneval)]:
    if stage in STAGES:
        f()
print(json.dumps({'summary': SUMMARY, 'model': MODEL, 'family': FAMILY, 'base': BASE}), flush=True)
