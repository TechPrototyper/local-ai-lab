# Knowledge injection: teaching a 3B-active model what it does not know (2026-12-06)

*Covers 2026-12-05 → 2026-12-06. A mixture-of-experts model with 3B active parameters reasons well and
knows little by heart. We built a local knowledge base from two encyclopedias, gave the model access
to it in two different ways, and measured the difference on a public fact benchmark. Closed book it
answers 10 % correctly; with encyclopedia search as a tool, 58 %.*

## The idea

Reasoning ability and stored knowledge scale differently. A sparse MoE like Qwen4-35B-A3B
([chapter](qwen4-on-the-5090-2026-12.md)) is fast and cheap per token because each token uses only a
few experts — and much of what a dense model memorizes is simply not there. If the knowledge can be
fetched at answer time, the small model should close much of that gap. This note tests that on our
own hardware, with nothing leaving the house at answer time.

## The knowledge base

| Source | Size | How it gets in |
|---|---|---|
| Grokipedia (complete public dump) | 883,442 articles, 20.1 M passages | full import |
| Wikipedia de + en (2023-11-01 dumps) | 25.8 M passages served, 6.5 M held in quarantine | import with a content-policy gate (below) |

**Index.** SQLite FTS5 with BM25 for keywords; EmbeddingGemma-300m vectors (768-d, 45.6 M for
Grokipedia) for meaning, stored as binary sign codes for a fast Hamming scan and re-scored in fp16;
bge-reranker-v2-m3 on top. All of it runs on the home lab; the embedder and reranker on a Mac.

**Content-policy gate for Wikipedia.** The operator decides what the private knowledge base serves.
A deliberately broad topic filter sends passages on contested political and historical topics to a
quarantine; quarantined passages are served only after a model check against the operator's
editorial criteria clears them (fail-closed: unchecked means not served). The criteria are a private
editorial choice and are not published here. The check runs on the 5090 between other work at about
6.8 passages per second; of the passages checked so far, roughly 80–89 % were cleared.
Grokipedia is imported without this gate.

Self-edited articles are meant to survive upstream updates through a curation layer on top of the
dumps; that part is not built yet.

## Two ways to give the model the knowledge

1. **Injection.** A proxy in front of the model asks a small helper call for search queries, retrieves
   passages and puts them into the context before the model sees the question. Universal and
   invisible to the caller; the model cannot ask for more.
2. **Retrieval as a tool.** The model gets one tool, `knowledge_search(query)` (dense top 30 + BM25
   top 20, reranked to 6 passages), and decides itself when and how often to search. Script:
   [`evidence/scripts/knowledge-injection/simpleqa_tool_run.py`](../../evidence/scripts/knowledge-injection/simpleqa_tool_run.py).

## Results on SimpleQA

SimpleQA is a public set of short, hard fact questions; graded with the official grader template
(judge: the same model at low reasoning effort). Correct / incorrect ("hallucinated") / not attempted.
Paired on the same questions; McNemar on correct answers.

| Arm | n | Correct | Hallucinated | Not attempted |
|---|---|---|---|---|
| K0 closed book | 492 | 10.0 % | 48.6 % | 41.5 % |
| K1 injection: Grokipedia + live Wikipedia | 492 | 19.1 % | 28.7 % | 52.2 % |
| K2 injection: Grokipedia (local) | 492 | 22.8 % | 26.4 % | 50.8 % |
| K3 tool: Grokipedia | 99 | 28 % | 5 % | 67 % |
| **K4 tool: Grokipedia + Wikipedia (local, gated)** | 98 | **58 %** | **4 %** | 37 % |

- K2 vs K0: 81 vs 18 exclusively correct, p < 0.0001. Injection alone more than doubles the hit rate
  and halves hallucinations.
- K3 vs K2: 10 vs 2, p = 0.039. Letting the model search beats pushing passages at it — and the
  hallucination rate falls from about a quarter to 5 %: the model says "I don't know" instead of guessing.
- **K4 vs K3: 30 vs 1 exclusively correct, p = 3·10⁻⁸.** Adding the gated Wikipedia doubles the hit
  rate again, without more hallucinations (4 vs 5), and with fewer searches (8.7 vs 14.4 per question).
- Cost: with reasoning at `xhigh`, a tool-arm question takes minutes, not seconds (K3: 369 s on average).

Raw records: [`evidence/results/knowledge-injection-2026-12-06/`](../../evidence/results/knowledge-injection-2026-12-06/).

**Where the remaining misses are.** On a 40-question sample, the answer was findable in the corpus for
about 29; BM25 top-20 surfaced it for 16, dense top-50 for 17, the hybrid with reranker in the top 8
for 15. Retrieval, not the model, is the next bottleneck.

## Beyond facts: injection and instruction following

The same universal injection, run against public benchmarks on the 5090 (same model, same settings
otherwise):

| Benchmark | Without | With injection |
|---|---|---|
| IFEval, prompt-level strict / loose | 81.3 % / 85.2 % | **86.9 % / 89.7 %** (paired 470 vs 440 of 541, p = 0.0012) |
| Tool calls | 6/7 | 7/7 |
| GPQA Diamond | 82.3 % | 82.3 % |
| HumanEval+ (plus) | 92.1 % | 91.5 % |

Injection helps where context helps (following instructions, picking tools) and is neutral on
reasoning and code. It did not hurt anything we measured.

## What this does and does not show

- It shows a large, significant gain for **one** sparse model on **one** fact benchmark, with local
  sources only at answer time.
- It does **not** yet show that a small MoE with retrieval beats a dense model that knows more by
  heart. That comparison — a dense 27B model closed book against Qwen4 with retrieval, same questions —
  is the next measurement, not a result.
- n = 98/99 for the tool arms; the effects are large enough for these sizes, small differences would not be.

## Next

- **Bookmarks as a third source, weighted by age.** Saved articles carry a date; newer beats older on
  conflict, a bookmark newer than the model's training cutoff beats its training, and a conflict with a
  bookmark older than about three months triggers a web search. Every passage reaches the model with
  source and date, so it can name a conflict instead of silently picking a side.
- **Domain adapters** (law first) for sub-agents: the injection proxy already classifies the domain of a
  request and can attach a specialist index.
- Dense vectors for Wikipedia, a faster dense scan (currently ~8 s per query), and the curation layer.
