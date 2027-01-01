# Evidence: raw results, probes, suites

*What the chapters in the [notebook](../notebook/README.md) cite. Files here are never edited after the fact: a
result that turned out to be wrong stays, and the chapter that corrects it says so.*

| Directory | What it holds |
|---|---|
| [`evidence/results/`](results/) | raw JSON and JSONL exactly as measured. Files of the August campaign sit at the top level (`RESULT_*.json`, verdicts, sweeps); later campaigns have a dated directory each |
| [`evidence/probes/`](probes/) | model-free kernel round-trip studies: a mechanism is tested without any model or benchmark in the loop |
| [`evidence/scripts/`](scripts/) | evaluation suites, build scripts and benchmark harnesses, one directory per campaign |

## Results by campaign

| Directory or pattern | Campaign | Chapter |
|---|---|---|
| `evidence/results/RESULT_*.json`, `evidence/results/SWEEP_*.json`, `evidence/results/sm12*` | the KV-cache and DFlash2 campaign, August 2026 | [2026-08](../notebook/README.md#2026-08-the-kv-cache-campaign) |
| [`evidence/results/inkling-rtx-2026-11-22/`](results/inkling-rtx-2026-11-22/) | Inkling 2 Mini on the 5090 | [chapter](../notebook/2026-11/inkling-on-the-5090-2026-11-22.md) |
| [`evidence/results/qwen4-rtx-2026-12-06/`](results/qwen4-rtx-2026-12-06/) | Qwen4 on the 5090: the KV round, quality, the coder runs | [chapter](../notebook/2026-12/qwen4-on-the-5090-2026-12.md) |
| [`evidence/results/knowledge-injection-2026-12-06/`](results/knowledge-injection-2026-12-06/) | SimpleQA with a local library | [chapter](../notebook/2026-12/knowledge-injection-2026-12.md) |
| [`evidence/results/qwen4-abliteration-2026-12-09/`](results/qwen4-abliteration-2026-12-09/) | refusal steering on Qwen4, aggregate counts | [chapter](../notebook/2026-12/qwen4-refusal-steered-2026-12-09.md) |
| [`evidence/results/flash-next-vs-qwen4-2026-12-11/`](results/flash-next-vs-qwen4-2026-12-11/) | the paired comparison behind the line-up | [chapter](../notebook/2026-12/flash-next-vs-qwen4-and-the-lineup-2026-12-11.md) |
| [`evidence/results/inkling-spark-2026-12-11/`](results/inkling-spark-2026-12-11/) | Inkling 2 Mini on the Spark | [chapter](../notebook/2026-12/inkling-on-the-spark-2026-12-11.md) |
| [`evidence/results/gateway-ab-2026-12-11/`](results/gateway-ab-2026-12-11/) | the gateway against a real model | [chapter](../notebook/2026-12/harness-gateway-first-measurement-2026-12-11.md) |

The Glimmer 1.5 and Mistral 5 Nano measurements are published as aggregates in their chapters; their raw files
contain prompts and model outputs and stay private.

## Suites and scripts

| Directory | What it does |
|---|---|
| [`evidence/scripts/qwen4-eval/`](scripts/qwen4-eval/) | the Qwen4 build script with pinned revisions, the evaluation suite, the scorer |
| [`evidence/scripts/inkling-eval/`](scripts/inkling-eval/) | the evaluation suite of the November comparison, and the in-format variant builder |
| [`evidence/scripts/pairbench/`](scripts/pairbench/) | coder and auditor pairs against hidden test suites |
| [`evidence/scripts/knowledge-injection/`](scripts/knowledge-injection/) | the SimpleQA runs with and without a library |
| [`evidence/scripts/kvsweep/`](scripts/kvsweep/), [`evidence/scripts/farwindow/`](scripts/farwindow/) | KV-cache sweeps and far-window needle tests |
| [`evidence/scripts/spark-bench/`](scripts/spark-bench/) | the end-to-end benchmark of the August serve on the Spark |

## Method

How a verdict is reached is described once, on the [inference page](../stack/1-inference/README.md#method).
