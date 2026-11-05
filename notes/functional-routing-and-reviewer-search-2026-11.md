# Routes by function, helpers on a Mac, and the search for a second opinion (Nov 2026)

*Covers 2026-11-02 → 2026-11-05, with the gateway update of 2026-10-17 as a
prologue. Three things happened in four days: consumers stopped naming models
and started naming functions; the embedders, rerankers and transcribers moved
from the GB10 to a Mac so the GB10 could serve one model only; and the RTX 5090
went through a day of candidate trials to get an independent reviewer.
Most of the interesting parts are the things that failed.*

## Where we stood on 2026-11-01

- **Gateway:** every consumer called LiteLLM with a *concrete model name*.
  Each hardware or model change meant reconfiguring consumers or bending a
  name — the RTX was serving a LAR-27B build under an older Qwen3.8 label.
  No fallbacks were active and retries were zero.
- **GB10 (DGX Spark):** six helper containers (two embedders, two rerankers,
  two Whisper transcribers) plus a German Gemma. The intended main model, an
  abliterated Qwen3.8-Flash-Next build with a 96 GiB checkpoint
  ([October note](flash-next-and-lar27b-2026-10.md)), only fits when it has
  the box to itself.
- **A Jetson** served two more embedders (Nomic, BGE-M3).
- **RTX 5090:** the LAR-27B GridBook build with vision, about 765k KV tokens.

Prologue, 2026-10-17: LiteLLM was updated from v1.91.0 to v1.105.1 after a
vulnerability review. The procedure is the reusable part: scan old and new
image with two scanners, run the new version as a canary next to production,
run one gate script against both, cut over by digest with a surge rollout
(readiness polled every 5 s, zero failures), run the gate again.

## Thread 1: consumers call a function, not a model

| Date | What happened | Number / lesson |
|---|---|---|
| 11-02 | **Decision record:** two kinds of names. *Functional endpoints* migrate with the hardware and are the only thing consumers may call; *pinned model names* stay for benchmarks and measurements. Model-specific parameters (temperature, thinking, sampling) hang on the endpoint, not on the consumer. | A measurement against a migrating name is worthless. |
| 11-02 | **Embeddings are the exception:** an embedding endpoint is named after its vector space (Qwen3 4096-d, Harrier 1024-d, BGE-M3 1024-d, Nomic 768-d) and never migrates. A model change is a new name plus a reindex. Fallback only to the *same* model on another box. | Swapping a model behind a generic embedding name silently ruins every existing index. |
| 11-02 | **Inventory of consumers** (read-only): 35 consumer rows, the vector space of every index, and everything that bypasses the gateway. 72 h of access logs: 12,529 chat, 1,464 embedding and 419 rerank calls. | Only transcription bypassed the gateway; embedders and rerankers all went through it. |
| 11-02 | What the inventory found on the way: the German model's container was found exited for three hours; one consumer's rerank calls had succeeded 2 times out of 411 in 72 h; an embedding worker got 587 of 1,061 calls through because of a nightly maintenance window; seven agent profiles pointed at an address that no longer answered; one service polled the model list 20,775 times in 14 days. | The inventory was planned as a migration list. It turned out to be the best monitoring we had run in months. |
| 11-02 | **Functional routes live:** `local-main`, `local-code`, `local-review`, `local-summary`, `local-fast`, `local-vision`, with the old names kept as compatibility aliases. A dozen agent profiles, a coding CLI and our coding harness were switched; a real tool call and a real code repair passed. | |
| 11-02 | **The fallback that worked in isolation and failed live.** The first real GB10 outage test returned HTTP 500 instead of falling back to the RTX. Cause: the proxy's budget check counts a model without price metadata as billable, so a zero-budget caller was refused the fallback target. Declaring the self-hosted targets as zero-cost fixed it. The earlier isolated router tests had passed because they ran without the production auth settings. | Test the fallback with the complete production settings, or you have tested a different proxy. |
| 11-02 | **A scheduled maintenance run as the acceptance test:** 14 route names answered from the RTX, a tool dialogue with streaming passed, the GB10 was restored automatically, 14 route names answered from the GB10 again. | |
| 11-03 | **Caller source code** followed the configuration: a document pipeline, a meeting-minutes service and a knowledge-base service had model names in code defaults, not only in config. 64, 13 and 16 focused tests. | Config migration finds the names you configured. Grep finds the ones you forgot. |
| 11-04 | **Roles re-cut around the new RTX model** (table below), with local outage routing and two maintenance flags that can be flipped without restarting the proxy. 10 routing tests in the deployed image; all 14 public route names verified through production HTTPS by the backend header. | A stored answer text proves nothing about routing; the backend header does. |
| 11-04 | **Telemetry per client and per function.** Metrics carry a client id (from an allowlist; unknown callers become `unattributed`) and the *public* role the caller asked for, stamped before internal rerouting. No keys, key hashes, addresses, user agents or prompt content in metrics. | `local-judge` stays visible as a role even though the request ends up in an internal backend group. |
| 11-05 | **Output budgets raised:** `prosa` to 81,920 tokens, `local-fast` to 32,768. Caller limits of 1,024 or less are replaced by the role budget; larger ones are kept up to the role maximum; `max_completion_tokens` is normalized to `max_tokens`. 75 router cases; engine metrics confirmed the budget that actually arrived. | A small cap in a client default should not override the budget of the role. |

The decision record proposed names like `chat-main` and `judge-main`; what
was built uses the `local-*` scheme. Routing as of 2026-11-04 (Glimmer is the
model thread 3 put on the RTX; the route is chosen at the start of each call
and a running stream is never moved to another model):

| Route | Glimmer ready on RTX (normal) | Only the Qwen overflow ready on RTX | RTX down |
|---|---|---|---|
| `local-main`, `local-code`, `local-main-tools`, `local-main-no-think` | GB10 | GB10 | GB10 |
| `local-summary`, `local-fast`, `local-vision` | Glimmer | Qwen | GB10 |
| `prosa` (wording contract) | Glimmer | GB10 | GB10 |
| `local-review` | Glimmer, high reasoning | Qwen | GB10 |
| `local-judge`, `local-writing` | Glimmer | 503 | 503 |
| `local-counterpart` | Glimmer | Qwen | 503 |

Two rules carry the design. **`local-review` is a helper** and degrades to
whatever is available; **`local-judge` is a promise** of an independent model
and returns 503 rather than silently becoming the main model reviewing
itself. If the GB10 is down, the model already loaded on the RTX takes new
main-model calls. That is not a GPU load scheduler; none is built.

One budget consequence: Glimmer's request window is 131,072 tokens
*including* output. With 81,920 reserved for `prosa`, at most 49,152 tokens
remain for the prompt — a different number from the 303,820-token KV pool.

## Thread 2: the helper fleet moves to a Mac

The target is a 16-inch MacBook Pro (M4 Max, 64 GB) as part of the
infrastructure, not as a cluster node: an authenticated gateway in front of
local backends, unload after 60 s idle, a supervisor that restarted the
service in about four seconds after a deliberate crash. No chat model on it.
The gate from the decision record: cosine ≥ 0.999 against the existing
backend, same reranker ordering. All eight models were live on 11-02.

| Model | Runtime on the Mac | Against the old backend | Against the original weights | Outcome |
|---|---|---|---|---|
| Nomic embed v1.5 (768-d) | llama.cpp, same F16 file (SHA-identical) | min cosine 0.99997931 over 27 texts | — | pass; ~615 MiB peak, ~102 MiB unloaded, wake ~65 ms |
| BGE-M3 (1024-d) | MLX, F16 matrices | **0.997936 at 8,000 tokens — fails** | Mac 0.9999998573, old backend 0.9979314161 | the *old* backend was the one drifting from the model |
| Harrier (1024-d) | MLX F16, unchanged checkpoint | min cosine 0.9998857 over 26 cases | — | pass |
| Qwen3-Embedding-8B (4096-d) | MLX 8-bit, 7.49 GiB | **0.996194 vs the FP8 serve — fails** | min 0.999738 vs the unquantized checkpoint | faithful to the model, not to the old vectors |
| BGE-reranker-v2-m3 | MLX | max score delta 0.000296 | — | pass |
| Qwen3-Reranker-8B | MLX 8-bit | — | see below | pass on ordering, with a disclosed drift |
| Whisper large-v3, large-v3-turbo | native MLX, F16, tensor values unchanged | — | — | pass; process ends after each job |

The gate failed twice, and both times the *old backend* was the party that
differed from the model. So each cutover was also checked against stored
vectors (18,935 in the relational index, 22,672 and 37,580 in the vector
database; six synthetic queries each, exact search). Nomic and BGE-M3:
identical top-10 sets on the relational index (one near-tie top-1 swap for
Nomic), identical top-1 and 90–100 % top-10 overlap on the vector database.
Harrier: top-1 identical, 90–100 %. Qwen embedder: top-1 identical, 80–100 %
— its 90 % gate is recorded as **failed**. Nothing was reindexed.

**Reranker drift against the BF16 original.** At 8,000 tokens the
unquantized Qwen3-Reranker scores a test pair 0.46879; the Mac's 8-bit
runtime 0.50391 (Δ 0.035); the GB10's FP8 serve had said 0.44478 (Δ 0.024).
In this long edge case the old serve was closer to the original. Two short
cases differ by 0.000815 and 0.0000012. We switched and wrote it down.

| Mac finding | What we saw | What it was |
|---|---|---|
| "The Mac is 100× slower" | Long Qwen embeddings: ~100 s on the Mac, under 1 s on the GB10. | Two errors stacked. The GB10 had been hitting its prefix cache on repeated reference texts. Cold against cold (1,024 / 4,096 / 8,000 tokens): 0.156 / 0.560 / 1.239 s vs 1.44 / 20.37 / 140.33 s — still far too slow, because of the next row. |
| GPU clock collapse | A model-independent INT8 matmul benchmark starts at ~9 ms per iteration and falls to 110–116 ms: 338 MHz instead of 1,578 MHz, ~2 W instead of 62–67 W, fans at 0 RPM, 46–55 °C, no thermal warning. QoS, task policy, a wired-memory limit and a newer MLX change nothing. | Unproven. The next day the same code ran at 8.93–9.10 ms for all 200 iterations — in the *same boot session*, so "the reboot fixed it" was our wrong assumption. The power log shows dark wakes before the slow phase and full wakes before recovery: a correlation, not a firmware diagnosis. The service now holds an idle-sleep assertion. |
| 18.8 GiB cache bloat in an 8B model | The runtime's 12 GB ceiling evicted the model after *every* long request; the next call reloaded it from disk. | Both Qwen runtimes fed long inputs in 256-token chunks and grew a K/V cache across 36 layers by concatenation; each step frees buffers of a size that is never requested again, and MLX keeps them pooled. Our microbenchmark hid it behind a hard-coded 512 MiB cache limit. Fix: causal prefill layer by layer, MLP in 2,048-token chunks, so every layer reuses the same buffer sizes. |

| At 8,000 tokens | before | after |
|---|---|---|
| MLX buffer cache | 18.85 GiB | 0.95 GiB |
| Process footprint, embedder / reranker | 26.82 / 27.56 GiB | 8.97 / 9.75 GiB |
| Forced evictions per long request | 1 | 0 |
| Min cosine over 26 reference vectors, new vs old runtime | — | 0.99999571 |
| Live embedding, 7,999 tokens | 65.9–140.3 s (throttled GPU state) | 12.26 / 12.90 s |

The last row mixes two causes: with a healthy GPU and the *old* runtime the
same request took 13.8–14.5 s.

**The GB10 as a single-service box.** All six helper containers are stopped,
their start scripts removed, old weights archived and read back by digest
before deletion. One model, measured on 11-02 and 11-03:

| What | Number |
|---|---|
| Context limit, sequences, speculation | 262,144 tokens, 8 sequences, MTP 4 |
| KV pool | FP8 (NVFP4 KV is not supported by this model's attention backend). 10 GiB = 632,206 slots → **16 GiB = 1,011,569 slots**, 3.86 maximum-size contexts |
| 18 GiB tried | 1,138,088 slots; a small real workload left 197 MiB above the 8 GiB RAM guard → withdrawn |
| SSD prefix cache after an engine restart | 148,974 tokens: cold 73.3 s → **3.3 s**. 259,374 tokens: cold 130.2 s → **5.4 s** |
| CPU staging for the SSD restore | 2 GiB was too small for the large restore (it recomputed, correctly); 6 GiB works |
| Prefill fairness, before | one prefill lane: a 3,850-token request waited 6.9 s for first text behind a 12,009-token one and finished after it |
| Prefill fairness, after | 6,144-token batch, two lanes, decode-aware, 3,024-token chunk cap: 3,848 vs 19,209 tokens, the short one finishes first by 0.2 s. A narrow ordering pass, not smooth streaming under load |
| Four agents at full context | **interrupted, not passed**: after one 259,449-token cold request (143 s) the next prefill delayed a live agent session |

## Thread 3: one day of candidates for the second opinion (11-03)

The brief for the RTX: a default model for helper functions, German text and
independent code audits, plus a Qwen build as extra agentic capacity when the
GB10 is overloaded or down. Vision required; at least 300,000 shared KV
tokens in any released profile.

| Candidate | What happened | Number | Verdict |
|---|---|---|---|
| [unsloth/Qwen3.8-27B-NVFP4](https://huggingface.co/unsloth/Qwen3.8-27B-NVFP4) on the [mkyt engine](https://github.com/mkyt/qwen3-27b-5090), DFlash2 draft, BF16 vision on host memory | Starts, image, tools, streaming and two 150k-token sessions with prefix cache pass. FP8 KV would land at 241,600–249,792 tokens, below the floor, and was not loaded. | 415,808 NVFP4 KV tokens; 150k prefill in 20.1 s; follow-up on the cached prefix 2.6 s | Short tests only; its German prose had grammar mistakes. Returned to standby as the overflow candidate. |
| [RedHatAI/Muse-Glimmer-30B-NVFP4](https://huggingface.co/RedHatAI/Muse-Glimmer-30B-NVFP4) (W4A4) | Smoke 4/4, short fixtures 7/7. The German paper-summary test **fails**: invented processors, RAM and per-category results. | 22.2 GiB weights; 682,732 KV tokens (FP8) | Not released for prose. |
| [nvidia/Muse-Glimmer-30B-NVFP4](https://huggingface.co/nvidia/Muse-Glimmer-30B-NVFP4) (mixed W4A16 / FP8 / BF16 by layer) | Same smoke and fixture results. Prose still unreliable; reviewer path qualified with limits (below). | 23.36 GiB weights; 303,820 KV tokens (BF16 KV); 1,751 MiB GPU free | **Chosen.** |
| [RedHatAI/gemma-4-31B-it-NVFP4](https://huggingface.co/RedHatAI/gemma-4-31B-it-NVFP4) + Google MTP assistant | Three memory profiles to reach the KV floor: 200,453 → 285,090 → 308,318 tokens (vision tower offloaded to host, batch 384, the 0.60 GiB graph-memory estimate switched off after measuring 0.06 GiB). A manual 7.5 GiB pool failed at start. | 19.58 GiB incl. drafter; 1,017 tokens in 8.4 s | **Withdrawn** after the reviewer runs. |

The prose gate, in order:

| Step | What happened | Lesson |
|---|---|---|
| First quality gate (Red Hat checkpoint, FP8 KV) | 463 words where 500–650 were asked, invented test conditions. The script marked it `passed=true`; the manual review overruled it. Three repeats under the production wording contract: 449, 444, 391 words. | "Technically complete" is not a pass. Manual review is now mandatory in the script. |
| BF16-KV isolation | The checkpoint ships no KV scales, so FP8 KV ran on uncalibrated defaults. Same weights with BF16 KV: 439, 435, 459 words, unsupported method claims still there. | Not the KV cache alone. |
| Harness correction | The model's chat template appends a reasoning-strength line to system messages itself; our "low/medium" instructions had been contradicted on every call. Corrected: still fails (331 words). | Read the rendered prompt before comparing reasoning levels. |
| NVIDIA mixed quant, stricter source contract | Stated, inferred and unknown kept apart: 427, 507, 441 words, no invented concrete details, one of three within length. | A better contract, not a quality release. |
| Control on the main model | Same task, same contract: 703 words, unsupported claims. Fails too. | No model ranking follows from one task. |

The reviewer gate used the real path: the adversarial phase of our coding
harness, blinded fresh sessions, generated suites replayed on a corrected
reference, every finding checked by hand against the specification.

| Run | Valid cases | True failures | False alarms | Duration |
|---|---|---|---|---|
| Catalog tool with a deletion bug | 7 | 2 (one defect) | 0 | 325 s |
| Correct CSV tool | 7 | 0 | 1 | 622 s |
| Correct catalog tool | 8 | 0 | 1 | 870 s |
| CSV tool with a null-format bug | 5 | 3 (one defect) | 0 | 291 s |

Both planted defects found, both correct programs wrongly blocked (a UTF-8
BOM requirement the spec never made; a file size nobody demanded). Two
changes followed: a **schema-aware tool-argument parser** (the stock parser
decoded any JSON-looking parameter as JSON, so file contents arrived as
objects) and **evidence rules** in the review prompt (derive each expectation
from the requirement, separate optional from mandatory, allow "no defect").
With both, the correct controls came back 9/9 and 7/7 without false alarm —
changed together, so we cannot say which one did it. That evening the model
was exposed as **`local-judge`**: caller-selected, no fallback.

**The historical miss.** Then a real case: a Rust project from 10-24 whose
index corrupts after an update (hidden suite 82/86; 86/86 with a targeted fix).

| Attempt | Budget | Result |
|---|---|---|
| Evidence profile | 80 tool calls | 821 s; 7 cases, all green. **Defect missed.** |
| Same profile | 256 calls / 3,600 s | 935 s, 54 calls used. Missed; three blockers raised, none of them sound. |
| Rules v2 (521 s), then corrected checklist (702 s) | 256 | No false alarm. Missed both times; no kept case reads the index back after an update. |
| Three new strategies, no hint about the defect | 256 | *state transitions*: right diagnosis, broken assertions. *source paths* (686 s) and *check the assertions* (630 s): **defect reproduced**, corrected reference green. |

A green harness report is not a correctness proof. And two of the three
unsound blockers trace back to us: the harness's default attack checklist
itself demanded that depth limits prune traversal, which the specification
does not say.

| Did not make it | Why |
|---|---|
| Gemma as reviewer | Same three strategies, 218–297 s per run: all nine failed assertions were test errors, no suite reproduced the defect. Withdrawn by the operator. This judges one quantization and runtime configuration on one task, not Gemma. |
| DFlash for Glimmer | Failed before KV allocation: building the draft reserves a 2.51 GiB vocabulary matrix with 2.16 GiB free. No speed number exists. |
| LAR-27B as reviewer | Stopped at a staged recipe: [amazon/LAR-27B](https://huggingface.co/amazon/LAR-27B) in BF16 (851 tensors) plus the existing BF16 vision tower (333), PrismaQuant with NVFP4 and dynamic FP8, FP8 output head, text-only calibration, 23 GB disk target at about 5.5 bits. Job suspended behind a gate; nothing quantized. |

## Where this leaves us on 2026-11-05

| Box | Serves | Key numbers |
|---|---|---|
| GB10 | one model: abliterated Qwen3.8-Flash-Next, MTP 4 — main, code, tools | 262,144 per request; FP8 KV 16 GiB = 1,011,569 slots; SSD prefix cache, 259k context back in 5.4 s after a restart |
| RTX 5090 | `nvidia/Muse-Glimmer-30B-NVFP4`, no draft — summary, fast, vision, prose, review, judge, counterpart | 131,072 per request incl. output; 303,820 KV tokens (BF16) |
| Mac | four embedders, two rerankers, two Whisper models behind unchanged names | the shared pool of the five MLX embedders and rerankers peaked at ~10.7 GiB RSS |
| Gateway | LiteLLM v1.105.1, 14 public route names, per-client and per-function metrics | outage routing between loaded models only |

Open, and stated as open:

- The judge is the harness's default reviewer since 11-04 but **not** an
  unattended blocker: it missed the historical defect four times first.
- Prose on Glimmer passed one source-binding test, no general quality gate.
- No GPU load scheduler; model switches, sleep/wake and reservations untested.
- The Mac's slow GPU state has no proven cause and can come back.
- Qwen embedder and reranker differ numerically from the old serves within
  the limits above; nothing was reindexed.
- The four-agent full-context test on the GB10 has not been passed.
