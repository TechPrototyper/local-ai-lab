# knowledge-injection

Measurement scripts behind [`notebook/2026-12/knowledge-injection-2026-12.md`](../../../notebook/2026-12/knowledge-injection-2026-12.md).

- `simpleqa_run.py` — arms K0–K2: closed book, or through an injection proxy (set the base URL to the proxy).
- `simpleqa_tool_run.py` — arms K3/K4: retrieval as a tool (`knowledge_search`), hybrid dense + BM25 +
  reranker; `WIKI_BM25` adds a second BM25 source. Endpoints via `EMBED_URL`, `DENSE_URL`, `BM25_URL`,
  `RERANK_URL`, `JUDGE_BASE`. Grading uses the official SimpleQA grader template.
- `embed_service.py` — EmbeddingGemma-300m as a tiny HTTP service (`{"texts": [...], "prompt": "query"}`).

The knowledge base itself (encyclopedia dumps, index jobs, the injection proxy and its content policy)
is not published. Data: the public SimpleQA test set.
