"""SimpleQA arm K3: retrieval as a tool. The model gets knowledge_search(query) (hybrid: EmbeddingGemma dense top 30 +
BM25 top 20 over Grokipedia v0.1, bge-reranker-v2-m3 top 6) and decides itself when and how often to search.
python3 simpleqa_tool_run.py ARM BASE MODEL N [SEED]   -> runs/<ARM>.jsonl, graded like simpleqa_run.py.
A loop guard ends a conversation after MAX_ROUNDS tool rounds (default 12); this guards against loops, not tokens.
"""
import concurrent.futures as cf, csv, json, os, random, re, sys, threading, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

ARM, BASE, MODEL, N = sys.argv[1], sys.argv[2].rstrip("/"), sys.argv[3], int(sys.argv[4])
SEED = int(sys.argv[5]) if len(sys.argv) > 5 else 0
ROOT = Path(__file__).resolve().parent
OUT = ROOT / "runs" / f"{ARM}.jsonl"
EFFORT = os.environ.get("EFFORT", "xhigh"); CONC = int(os.environ.get("CONC", "3")); MAX_ROUNDS = int(os.environ.get("MAX_ROUNDS", "12"))
WIKI = os.environ.get("WIKI_BM25", "")  # e.g. http://127.0.0.1:18302/search (clean + model-cleared Wikipedia passages)
EMBED = os.environ.get("EMBED_URL", "http://127.0.0.1:18310")          # embed_service.py (EmbeddingGemma-300m)
DENSE = os.environ.get("DENSE_URL", "http://127.0.0.1:18301/dense")    # binary-code scan + fp16 rescoring
BM25 = os.environ.get("BM25_URL", "http://127.0.0.1:18300/search")     # SQLite FTS5
RERANK = os.environ.get("RERANK_URL", "http://127.0.0.1:18083/v1/rerank")  # bge-reranker-v2-m3
JUDGE_BASE = os.environ.get("JUDGE_BASE", "http://127.0.0.1:18000"); JUDGE_MODEL = os.environ.get("JUDGE_MODEL", "qwen4-rtx")
lock = threading.Lock()
import unicodedata
GRADER = """Your job is to look at a question, a gold target, and a predicted answer, and then assign a grade of either ["CORRECT", "INCORRECT", "NOT_ATTEMPTED"].
- CORRECT: the predicted answer fully contains the important information of the gold target without contradicting it (minor spelling/format differences, extra non-contradicting detail and hedging are fine as long as the gold target is clearly given).
- INCORRECT: the predicted answer contains a factual statement that contradicts the gold target, or gives a different answer (also when hedged).
- NOT_ATTEMPTED: the important information of the gold target is not in the answer and nothing contradicts it (e.g. "I don't know").
For numbers, the answer must be correct to the last significant figure of the gold target.
Question: {q}
Gold target: {a}
Predicted answer: {p}
Grade the predicted answer. Return only one letter: A for CORRECT, B for INCORRECT, C for NOT_ATTEMPTED."""


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()



TOOLS = [{"type": "function", "function": {
    "name": "knowledge_search",
    "description": "Search a local encyclopedia (Grokipedia, plus vetted Wikipedia passages when enabled). Returns the most relevant passages with article titles. "
                   "Use specific queries (names, titles, events); search again with different wording if the first results do not contain the answer.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "search query"}}, "required": ["query"]}}}]
SYS = ("You answer factual questions. Use the knowledge_search tool to look things up before answering; you may search several times. "
       "Base the answer on the retrieved passages. If the passages do not contain the answer, say you do not know rather than guessing.")


def post(url, body, t=86400):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer none"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=t) as r:
                return json.load(r)
        except Exception:
            if attempt == 2: raise
            time.sleep(10)


def search(q):
    v = post(EMBED, {"texts": [q], "prompt": "query"})["vectors"][0]
    d = post(DENSE, {"vector": v, "k": 30})["hits"]
    with urllib.request.urlopen(BM25 + "?k=20&q=" + urllib.parse.quote(q), timeout=600) as r:
        b = json.load(r)["hits"]
    w = []
    if WIKI:
        with urllib.request.urlopen(WIKI + "?source=wiki&k=20&q=" + urllib.parse.quote(q), timeout=600) as r:
            w = json.load(r)["hits"]
    pool, seen = [], set()
    for h in d + b + w:
        key = h["body"][:120]
        if key not in seen: seen.add(key); pool.append(h)
    if not pool: return "No results."
    scored = []  # reranker accepts at most 64 documents per call -> score in chunks, merge by score
    for o in range(0, len(pool), 64):
        chunk = pool[o:o + 64]
        rr = post(RERANK, {"model": "bge-reranker-v2-m3", "query": q, "documents": [h["title"] + "\n" + h["body"] for h in chunk], "top_n": len(chunk)})
        scored += [(x["relevance_score"], o + x["index"]) for x in (rr.get("results") or [])]
    top = [pool[i] for _, i in sorted(scored, reverse=True)[:6]]
    return "\n\n".join(f"[{i+1}] {h['title']}\n{h['body'][:1500]}" for i, h in enumerate(top))


def one(item):
    i, q, a = item
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": q}]
    queries, t0 = [], time.monotonic(); usage_out = 0
    for rnd in range(MAX_ROUNDS + 1):
        body = {"model": MODEL, "messages": msgs, "max_tokens": 200000, "reasoning_effort": EFFORT}
        if rnd < MAX_ROUNDS: body["tools"] = TOOLS
        else: msgs.append({"role": "user", "content": "Search budget reached. Give your final answer now from the passages above, or say you do not know."})
        r = post(BASE + "/v1/chat/completions", body)
        msg = r["choices"][0]["message"]; usage_out += r.get("usage", {}).get("completion_tokens", 0)
        calls = msg.get("tool_calls") or []
        if not calls:
            pred = (msg.get("content") or "").strip(); break
        msgs.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for c in calls:
            try:
                qq = json.loads(c["function"]["arguments"] or "{}").get("query", "")
            except ValueError:
                qq = ""
            queries.append(qq)
            msgs.append({"role": "tool", "tool_call_id": c["id"], "content": search(qq) if qq else "Empty query."})
    else:
        pred = ""
    sec = round(time.monotonic() - t0, 1)
    j = post(JUDGE_BASE + "/v1/chat/completions", {"model": JUDGE_MODEL, "max_tokens": 4000, "reasoning_effort": "low",
                                                   "messages": [{"role": "user", "content": GRADER.format(q=q, a=a, p=pred[-2000:])}]})
    g = (j["choices"][0]["message"].get("content") or "").strip()
    grade = {"A": "correct", "B": "incorrect", "C": "not_attempted"}.get(g[:1].upper(), "unparsed")
    rec = {"i": i, "q": q, "gold": a, "pred": pred[-1500:], "grade": grade, "contains": norm(a) in norm(pred),
           "seconds": sec, "searches": queries, "completion_tokens": usage_out}
    with lock, open(OUT, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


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
c = sum(r["grade"] == "correct" for r in recs); w = sum(r["grade"] == "incorrect" for r in recs)
print(json.dumps({"arm": ARM, "n": len(recs), "correct": c, "incorrect": w, "not_attempted": len(recs) - c - w,
                  "accuracy": round(c / max(len(recs), 1), 4), "searches_avg": round(sum(len(r["searches"]) for r in recs) / max(len(recs), 1), 2)}))
