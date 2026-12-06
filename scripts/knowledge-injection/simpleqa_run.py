"""SimpleQA arm runner. python3 simpleqa_run.py ARM BASE MODEL FAMILY N [SEED]
Answers N SimpleQA questions (seeded sample) via BASE (direct engine or injection proxy), then grades each
answer with a judge (JUDGE_BASE/JUDGE_MODEL, official SimpleQA grader template) plus a normalized
contains-match. Output: runs/<ARM>.jsonl (resumable). Effort via EFFORT (default xhigh), no token cap.
"""
import concurrent.futures as cf, csv, json, os, random, re, sys, time, urllib.request, unicodedata
from pathlib import Path

ARM, BASE, MODEL, FAMILY, N = sys.argv[1], sys.argv[2].rstrip("/"), sys.argv[3], sys.argv[4], int(sys.argv[5])
SEED = int(sys.argv[6]) if len(sys.argv) > 6 else 0
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "runs" / f"{ARM}.jsonl"; OUT.parent.mkdir(exist_ok=True)
EFFORT = os.environ.get("EFFORT", "xhigh"); CONC = int(os.environ.get("CONC", "4"))
KEY = open(os.environ["API_KEY_FILE"]).read().strip() if os.environ.get("API_KEY_FILE") else "none"
JUDGE_BASE = os.environ.get("JUDGE_BASE", "http://127.0.0.1:18000").rstrip("/"); JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "qwen4-rtx")
lock = __import__("threading").Lock()

GRADER = """Your job is to look at a question, a gold target, and a predicted answer, and then assign a grade of either ["CORRECT", "INCORRECT", "NOT_ATTEMPTED"].
- CORRECT: the predicted answer fully contains the important information of the gold target without contradicting it (minor spelling/format differences, extra non-contradicting detail and hedging are fine as long as the gold target is clearly given).
- INCORRECT: the predicted answer contains a factual statement that contradicts the gold target, or gives a different answer (also when hedged).
- NOT_ATTEMPTED: the important information of the gold target is not in the answer and nothing contradicts it (e.g. "I don't know").
For numbers, the answer must be correct to the last significant figure of the gold target.
Question: {q}
Gold target: {a}
Predicted answer: {p}
Grade the predicted answer. Return only one letter: A for CORRECT, B for INCORRECT, C for NOT_ATTEMPTED."""


def effort_kwargs(effort):
    if FAMILY == "qwen":
        return {"chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": effort}}
    if FAMILY == "qwen4":
        return {"reasoning_effort": effort}
    return {"chat_template_kwargs": {"reasoning_effort": effort}}


def post(base, body, key="none"):
    req = urllib.request.Request(base + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=86400) as r:
                return json.load(r)
        except Exception:
            if attempt == 2: raise
            time.sleep(15)


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def one(item):
    i, q, a = item
    body = {"model": MODEL, "max_tokens": 200000,
            "messages": [{"role": "user", "content": q + "\n\nAnswer briefly: give the answer itself (a name, date, number or short phrase)."}]}
    body.update(effort_kwargs(EFFORT))
    t = time.monotonic(); r = post(BASE, body, KEY); sec = round(time.monotonic() - t, 1)
    pred = (r["choices"][0]["message"].get("content") or "").strip()
    j = post(JUDGE_BASE, {"model": JUDGE_MODEL, "max_tokens": 4000, "reasoning_effort": "low",
                          "messages": [{"role": "user", "content": GRADER.format(q=q, a=a, p=pred[-2000:])}]})
    g = (j["choices"][0]["message"].get("content") or "").strip()
    grade = {"A": "correct", "B": "incorrect", "C": "not_attempted"}.get(g[:1].upper(), "unparsed")
    rec = {"i": i, "q": q, "gold": a, "pred": pred[-1500:], "grade": grade, "contains": norm(a) in norm(pred),
           "seconds": sec, "usage": r.get("usage", {})}
    with lock, open(OUT, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


rows = list(csv.DictReader(open(ROOT / "data" / "simple_qa_test_set.csv")))
idx = list(range(len(rows))); random.Random(SEED).shuffle(idx); idx = idx[:N]
done = {json.loads(l)["i"] for l in open(OUT)} if OUT.exists() else set()
todo = [(i, rows[i]["problem"], rows[i]["answer"]) for i in idx if i not in done]
print(f"{ARM}: {len(todo)} to do ({len(done)} done)", flush=True)
with cf.ThreadPoolExecutor(CONC) as ex:
    for fut in cf.as_completed([ex.submit(one, it) for it in todo]):
        try:
            fut.result()
        except Exception as e:
            print("ERROR", repr(e)[:200], flush=True)
recs = [json.loads(l) for l in open(OUT)]
c = sum(r["grade"] == "correct" for r in recs); w = sum(r["grade"] == "incorrect" for r in recs); n = sum(r["grade"] == "not_attempted" for r in recs)
att = c + w
print(json.dumps({"arm": ARM, "n": len(recs), "correct": c, "incorrect": w, "not_attempted": n,
                  "accuracy": round(c / max(len(recs), 1), 4), "correct_given_attempted": round(c / max(att, 1), 4),
                  "contains": sum(r["contains"] for r in recs)}))
