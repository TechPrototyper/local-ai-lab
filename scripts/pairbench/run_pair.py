"""Coder + auditor pair benchmark.

Protocol per (task, repetition): the coder writes solution.py from spec.md (solo score with the
hidden tests), an auditor checks spec + code without seeing the tests and reports demonstrable
defects as JSON, the coder revises (may reject findings), the hidden tests score the final file.
Code from the coder is generated once per (coder, task, rep) and reused for every auditor, so
auditors are compared on identical input. All artifacts are cached under runs/; reruns resume.

python3 run_pair.py code   CODER  [reps]
python3 run_pair.py audit  CODER AUDITOR [reps]
python3 run_pair.py report
Models: see MODELS (base URLs via env, e.g. Q4RTX_BASE=http://127.0.0.1:18000).
"""
import concurrent.futures as cf
import hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "tasks"
RUNS = ROOT / "runs"

MODELS = {
    # name: (base, served model, family, effort)
    "fn": (os.environ.get("FN_BASE", "http://localhost:8020"), os.environ.get("FN_MODEL", "qwen3.8-flash-next"), "qwen", os.environ.get("FN_EFFORT", "xhigh")),
    "q4spark": (os.environ.get("Q4S_BASE", "http://localhost:8021"), "qwen4-35b-a3b-fp8", "qwen4", "xhigh"),
    "q4rtx": (os.environ.get("Q4RTX_BASE", "http://127.0.0.1:18000"), os.environ.get("Q4RTX_MODEL", "qwen4-rtx"), "qwen4", "xhigh"),
    "inkling": (os.environ.get("INK_BASE", "http://127.0.0.1:18001"), os.environ.get("INK_MODEL", "inkling"), "inkling", "high"),
}
CONC = int(os.environ.get("CONC", "4"))
CODER_MAX = int(os.environ.get("CODER_MAX", "240000"))
AUDIT_MAX = int(os.environ.get("AUDIT_MAX", "240000"))

CODER_SYS = ("You are a senior Python engineer. Implement exactly the given specification in Python 3.12 using only the "
             "standard library. Read the specification completely and handle every rule and edge case it states. "
             "Output the complete file solution.py in a single ```python code block and nothing after it.")
AUDIT_SYS = ("You are an independent code auditor. You receive a specification and an implementation. Check the "
             "implementation strictly against the specification, rule by rule and edge case by edge case. Report only "
             "defects you can demonstrate: a concrete call or input, the result the specification requires (quote or "
             "name the rule), and what the code actually does. Do not report style, performance, missing comments or "
             "speculative hardening beyond the specification. A correct implementation is a legitimate result; then "
             "return an empty list. Answer with JSON only: "
             '{"findings":[{"rule":"...","input":"...","expected":"...","actual":"..."}]}')
AUDIT_SYS_VERIFY = AUDIT_SYS[:AUDIT_SYS.index("Answer with JSON only")] + (
    "Every finding must be machine-checkable: give 'setup' (optional Python statements, may be empty), "
    "'call' (one Python expression using the module's public names, evaluated after `from solution import *` "
    "and the setup), and 'expected' (a Python expression for the value the specification requires; if the "
    "specification requires an exception, use the string 'raises:ExceptionName'). Findings without a checkable "
    "call are discarded. Answer with JSON only: "
    '{"findings":[{"rule":"...","setup":"...","call":"...","expected":"...","actual_claimed":"..."}]}')
VERIFY_RUNNER = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
f = json.loads(open(sys.argv[2]).read())
out = {}
try:
    g = {}
    exec("from solution import *", g)
    if f.get("setup"): exec(f["setup"], g)
    exp = str(f.get("expected", ""))
    if exp.startswith("raises:"):
        name = exp.split(":", 1)[1].strip()
        try:
            v = eval(f["call"], g); out = {"verified": True, "detail": "no exception, returned " + repr(v)[:200]}
        except Exception as e:
            out = {"verified": type(e).__name__ != name and name not in [c.__name__ for c in type(e).__mro__],
                   "detail": "raised " + type(e).__name__}
    else:
        expected = eval(exp, g)
        try:
            v = eval(f["call"], g)
            out = {"verified": v != expected, "detail": "got " + repr(v)[:200] + " expected " + repr(expected)[:200]}
        except Exception as e:
            out = {"verified": True, "detail": "raised " + type(e).__name__ + ": " + str(e)[:150]}
except Exception as e:
    out = {"verified": False, "detail": "uncheckable: " + type(e).__name__ + ": " + str(e)[:150]}
print(json.dumps(out))
"""


def verify_findings(code, findings):
    kept, log = [], []
    for f in findings or []:
        if not isinstance(f, dict) or not f.get("call"):
            log.append({"finding": f, "verified": False, "detail": "no call"}); continue
        with tempfile.TemporaryDirectory(prefix="pv-") as d:
            (Path(d) / "solution.py").write_text(code)
            (Path(d) / "f.json").write_text(json.dumps(f))
            (Path(d) / "runner.py").write_text(VERIFY_RUNNER)
            try:
                p = subprocess.run(["sandbox-exec", "-p", SANDBOX, sys.executable, "-I", str(Path(d) / "runner.py"), d, str(Path(d) / "f.json")],
                                   cwd=d, capture_output=True, text=True, timeout=30)
                r = json.loads([l for l in p.stdout.splitlines() if l.startswith("{")][-1])
            except Exception as e:
                r = {"verified": False, "detail": "runner failed: " + repr(e)[:150]}
        log.append({"finding": f, **r})
        if r.get("verified"):
            kept.append(dict(f, sandbox=r["detail"]))
    return kept, log


REVISE = ("An independent auditor reviewed your solution.py against the specification and reported the findings "
          "below. Auditors can be wrong. Check every finding against the specification: fix the real defects, reject "
          "the incorrect ones, and keep correct behaviour unchanged. Then output the complete revised solution.py "
          "in a single ```python code block.\n\nFindings:\n")


def effort_kwargs(family, effort):
    if family == "qwen":
        return {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": effort}}
    if family == "qwen4":
        return {"reasoning_effort": effort}
    return {"chat_template_kwargs": {"reasoning_effort": effort}}


def chat(model, messages, max_tokens):
    base, served, family, effort = MODELS[model]
    body = {"model": served, "messages": messages, "max_tokens": max_tokens, **effort_kwargs(family, effort)}
    t = time.monotonic()
    for attempt in range(3):
        try:
            req = urllib.request.Request(base.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json", "Authorization": "Bearer " + os.environ.get(model.upper() + "_KEY", "none")})
            with urllib.request.urlopen(req, timeout=86400) as r:
                res = json.load(r)
            break
        except Exception as e:  # transient engine errors
            if attempt == 2:
                raise
            time.sleep(20)
    ch = res["choices"][0]; msg = ch["message"]
    return {"content": msg.get("content") or "", "finish": ch.get("finish_reason"),
            "reasoning_len": len(msg.get("reasoning_content") or msg.get("reasoning") or ""),
            "reasoning_tail": (msg.get("reasoning_content") or msg.get("reasoning") or "")[-6000:],
            "usage": res.get("usage", {}), "seconds": round(time.monotonic() - t, 1)}


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    return max(blocks, key=len) if blocks else text


def first_json(text):
    dec = json.JSONDecoder()
    for i, c in enumerate(text):
        if c == "{":
            try:
                return dec.raw_decode(text, i)[0]
            except ValueError:
                continue
    return None


SANDBOX = ('(version 1)(allow default)(deny network*)'
           '(deny file-write* (subpath "/Users") (subpath "/Volumes"))')


def run_tests(task, code):
    with tempfile.TemporaryDirectory(prefix="pb-") as d:
        sol = Path(d) / "solution.py"; sol.write_text(code)
        cmd = ["sandbox-exec", "-p", SANDBOX, sys.executable, str(TASKS / task / "tests.py"), str(sol)]
        try:
            p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, timeout=180)
            last = [l for l in p.stdout.splitlines() if l.startswith("{")]
            r = json.loads(last[-1]) if last else None
        except subprocess.TimeoutExpired:
            r = None
        if not r:
            total = json.loads((TASKS / task / "meta.json").read_text())["total"] if (TASKS / task / "meta.json").exists() else None
            return {"passed": 0, "total": total, "failed": ["<crash or timeout>"]}
        return r


def tasks():
    return sorted(p.name for p in TASKS.iterdir() if (p / "spec.md").exists())


def path(*parts):
    p = RUNS.joinpath(*parts); p.parent.mkdir(parents=True, exist_ok=True); return p


def do_code(coder, task, rep):
    out = path("code", coder, f"{task}.{rep}.json")
    if out.exists():
        return json.loads(out.read_text())
    spec = (TASKS / task / "spec.md").read_text()
    msgs = [{"role": "system", "content": CODER_SYS}, {"role": "user", "content": spec}]
    r = chat(coder, msgs, CODER_MAX)
    code = extract_code(r["content"])
    rec = {"coder": coder, "task": task, "rep": rep, "call": {k: v for k, v in r.items() if k != "content"},
           "answer": r["content"], "code": code, "tests": run_tests(task, code)}
    out.write_text(json.dumps(rec, indent=1))
    return rec


def do_audit(coder, auditor, task, rep):
    out = path("audit", f"{coder}+{auditor}" + ("-verify" if os.environ.get("VERIFY") else ""), f"{task}.{rep}.json")
    spec = (TASKS / task / "spec.md").read_text()
    if out.exists():
        rec = json.loads(out.read_text())
        if rec.get("pending_revise") and not os.environ.get("AUDIT_ONLY"):
            base = do_code(coder, task, rep)
            return revise(rec, coder, spec, base, out)
        return rec
    if os.environ.get("REVISE_ONLY"):
        raise RuntimeError("no audit record yet")
    base = do_code(coder, task, rep)
    verify = bool(os.environ.get("VERIFY"))
    a = chat(auditor, [{"role": "system", "content": AUDIT_SYS_VERIFY if verify else AUDIT_SYS},
                       {"role": "user", "content": f"Specification:\n\n{spec}\n\nImplementation (solution.py):\n```python\n{base['code']}\n```"}], AUDIT_MAX)
    parsed = first_json(a["content"])
    findings = parsed.get("findings") if isinstance(parsed, dict) else None
    vlog = None
    if verify and findings is not None:
        raw_findings = findings
        findings, vlog = verify_findings(base["code"], raw_findings)
    rec = {"coder": coder, "auditor": auditor, "task": task, "rep": rep,
           "audit_call": {k: v for k, v in a.items() if k != "content"}, "audit_raw": a["content"],
           "findings": findings, "parse_ok": findings is not None, "solo": base["tests"]}
    if vlog is not None:
        rec.update({"raw_findings": raw_findings, "verify_log": vlog})
    if findings and os.environ.get("AUDIT_ONLY"):
        rec["pending_revise"] = True
        rec["final"] = base["tests"]
        out.write_text(json.dumps(rec, indent=1))
        return rec
    return revise(rec, coder, spec, base, out)


def revise(rec, coder, spec, base, out):
    findings = rec["findings"]
    rec.pop("pending_revise", None)
    if findings:
        msgs = [{"role": "system", "content": CODER_SYS}, {"role": "user", "content": spec},
                {"role": "assistant", "content": f"```python\n{base['code']}\n```"},
                {"role": "user", "content": REVISE + json.dumps(findings, ensure_ascii=False, indent=1)}]
        r = chat(coder, msgs, CODER_MAX)
        code = extract_code(r["content"])
        guard = None
        if os.environ.get("VERIFY"):  # revision guard: keep the original if the revision is broken or truncated
            try:
                compile(code, "solution.py", "exec")
                if len(code) < 0.5 * len(base["code"]):
                    guard = f"revision shrank to {len(code)} of {len(base['code'])} chars"
            except SyntaxError as e:
                guard = f"revision does not compile: {e}"[:200]
        rec.update({"revise_call": {k: v for k, v in r.items() if k != "content"}, "revised_code": code,
                    "guard_rejected": guard,
                    "final": base["tests"] if guard else run_tests(rec["task"], code)})
    else:
        rec["final"] = base["tests"]
    out.write_text(json.dumps(rec, indent=1))
    return rec


def pmap(fn, jobs):
    with cf.ThreadPoolExecutor(CONC) as ex:
        futs = {ex.submit(fn, *j): j for j in jobs}
        for f in cf.as_completed(futs):
            j = futs[f]
            try:
                r = f.result()
                fin = r.get("final") or r.get("tests")
                print(time.strftime("%H:%M:%S"), j, f"{fin['passed']}/{fin['total']}", flush=True)
            except Exception as e:
                print(time.strftime("%H:%M:%S"), j, "ERROR", repr(e)[:300], flush=True)


def report():
    rows = []
    for d in sorted(path("audit", "x").parent.iterdir()):
        recs = [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))]
        pending = sum(bool(r.get("pending_revise")) for r in recs)
        recs = [r for r in recs if not r.get("pending_revise")]
        if not recs:
            print(json.dumps({"pair": d.name, "pending_revise": pending}))
            continue
        solo = sum(r["solo"]["passed"] for r in recs); fin = sum(r["final"]["passed"] for r in recs)
        tot = sum(r["solo"]["total"] or 0 for r in recs)
        full_solo = sum(r["solo"]["passed"] == r["solo"]["total"] for r in recs)
        full_fin = sum(r["final"]["passed"] == r["final"]["total"] for r in recs)
        perfect = [r for r in recs if r["solo"]["passed"] == r["solo"]["total"]]
        flawed = [r for r in recs if r["solo"]["passed"] < r["solo"]["total"]]
        fa = sum(bool(r["findings"]) for r in perfect)
        hit = sum(bool(r["findings"]) for r in flawed)
        regress = sum(len(set(r["final"].get("failed", [])) - set(r["solo"].get("failed", []))) for r in recs)
        improved = sum(r["final"]["passed"] > r["solo"]["passed"] for r in recs)
        worse = sum(r["final"]["passed"] < r["solo"]["passed"] for r in recs)
        audit_s = sum(r["audit_call"]["seconds"] for r in recs) / len(recs)
        rows.append({"pair": d.name, "runs": len(recs), "cases": tot, "solo": solo, "final": fin,
                     "full_solo": full_solo, "full_final": full_fin, "flawed_flagged": f"{hit}/{len(flawed)}",
                     "perfect_flagged(FA)": f"{fa}/{len(perfect)}", "improved": improved, "worse": worse,
                     "new_failures": regress, "parse_fail": sum(not r["parse_ok"] for r in recs),
                     "audit_trunc": sum(r["audit_call"].get("finish") == "length" for r in recs),
                     "revise_trunc": sum(r.get("revise_call", {}).get("finish") == "length" for r in recs),
                     "audit_s_avg": round(audit_s, 1), "pending_revise": pending})
    for r in rows:
        print(json.dumps(r))
    for d in sorted(path("code", "x").parent.iterdir()):
        recs = [json.loads(p.read_text()) for p in sorted(d.glob("*.json"))]
        if recs:
            print(json.dumps({"coder": d.name, "runs": len(recs), "passed": sum(r["tests"]["passed"] for r in recs),
                              "cases": sum(r["tests"]["total"] or 0 for r in recs),
                              "full": sum(r["tests"]["passed"] == r["tests"]["total"] for r in recs),
                              "trunc": sum(r["call"]["finish"] == "length" for r in recs),
                              "s_avg": round(sum(r["call"]["seconds"] for r in recs) / len(recs), 1)}))
    return rows


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "code":
        coder = sys.argv[2]; reps = int(sys.argv[3]) if len(sys.argv) > 3 else 2
        pmap(do_code, [(coder, t, r) for r in range(reps) for t in tasks()])
    elif cmd == "audit":
        coder, auditor = sys.argv[2], sys.argv[3]; reps = int(sys.argv[4]) if len(sys.argv) > 4 else 2
        jobs = [(coder, auditor, t, r) for r in range(reps) for t in tasks()]
        if os.environ.get("ONLY_EXISTING"):
            jobs = [j for j in jobs if path("code", coder, f"{j[2]}.{j[3]}.json").exists()]
        pmap(do_audit, jobs)
    elif cmd == "report":
        report()
