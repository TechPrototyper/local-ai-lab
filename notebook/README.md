# Notebook: what happened, in order

*The dated record. Pages here are written when something was measured or decided, and after that they are only added
to: a later correction is a dated update, not a rewrite. The current state is described in [`stack/`](../stack/README.md).*

| | |
|---|---|
| [**Findings**](FINDINGS.md) | every result with its evidence, newest first |
| [**Changelog**](CHANGELOG.md) | what changed in this repository and why |
| [**Upstream contributions**](upstream-contributions.md) | what went back to the projects this lab stands on |
| Chapters | below, newest month first |

The rule of the repository: **commits are chronological, and the author date of a commit is the date of the events
it records.** File names carry their date; the month directories are the table of contents.


## 2027-01: The second model, and the rebuild

Glimmer 1.5 became the second model in production on 2027-01-01 (update at the end of the
[Glimmer chapter](2026-12/glimmer-15-on-the-spark-2026-12-31.md#update-2027-01-01-the-second-model-in-production)), and the
repository was rebuilt around the building: state in `stack/`, record here, raw material in `evidence/`
([changelog](CHANGELOG.md)).


## 2026-12: Qwen4, Glimmer, the gateway

| Chapter | In one breath |
|---|---|
| [Glimmer 1.5 on the Spark](2026-12/glimmer-15-on-the-spark-2026-12-31.md) | My own quantization builds only tie the vendor's, a community weight-only build becomes the carrier, Meta's drafter runs unchanged, and refusal steering works as a one-sided runtime clamp. With the update of 2027-01-01: the second model in production, the 1M-token window, a first harness tendency. |
| [Coderplus, pair comparison v2](2026-12/coderplus-pair-comparison-v2-2026-12-30.md) | The same coder with two different auditors on hidden-test tasks: 98.7 % against 96.5 %, and the audit replay where the picture reverses. |
| [Mistral 5 Nano on the Spark](2026-12/mistral-5-nano-on-the-spark-2026-12-28.md) | A 95B-A7B preview model with a 1M-token context: five serving configurations compared by paired next-token loss, a dose search for a partial refusal edit, and a controlled switch that serves the original model through the identical compute path. |
| [A gateway in front of the proxy](2026-12/harness-gateway-first-measurement-2026-12-11.md) | Guards, loop detection by rule, injection for new concepts only, with related work credited first. The first measurement against a real model is a null result. |
| [Inkling 2 Mini on the DGX Spark](2026-12/inkling-on-the-spark-2026-12-11.md) | Community overlays and a small drafter give a 1M-token context at 87 / 136 / 199 tok/s on code with unchanged quality. The memory budget is the other half of the story. |
| [Flash-Next against Qwen4, and who runs where](2026-12/flash-next-vs-qwen4-and-the-lineup-2026-12-11.md) | The paired evidence, no clean winner (IFEval for Flash-Next, the coder run for Qwen4), and the line-up decided on it. |
| [Qwen4, refusal-steered inside its 4-bit build](2026-12/qwen4-refusal-steered-2026-12-09.md) | Published refusal directions written into the NVFP4 weights; five variants screened. Capability benchmarks unchanged, code review and tool abstention worse. |
| [Is multi-token prediction worth it on Qwen4?](2026-12/qwen4-mtp-2026-12-07.md) | It costs 23–35 % of the context for at most +24–27 % speed. It stays off. |
| [Keeping the Qwen4 build rebuildable](2026-12/qwen4-build-pinned-2026-12.md) | Upstream moved one day after the build. A file hash is an address: an unrecorded pin can be proven after the fact. |
| [Qwen4 on the 5090](2026-12/qwen4-on-the-5090-2026-12.md) | An own NVFP4 build (experts 4-bit, everything else byte-identical) matches the vendor's FP8 release on stock vLLM. A one-lever-at-a-time KV round goes from 440k to 992k tokens; capping image size keeps vision at 860k. |
| [Knowledge injection](2026-12/knowledge-injection-2026-12.md) | A local library from two encyclopedias, given to a 3B-active model as a search tool: 10 % to 58 % correct on SimpleQA, 49 % to 4 % hallucinated. |
| [Short read: one card, 860,000 tokens](2026-12/article-one-card-860k-tokens.md) | The Qwen4 chapter as an article with figures. |
| [Short read: a small model with a big library](2026-12/article-small-model-big-library.md) | The knowledge chapter as an article with figures. |

## 2026-11: Functions instead of models

| Chapter | In one breath |
|---|---|
| [Inkling 2 Mini on the 5090](2026-11/inkling-on-the-5090-2026-11-22.md) | The reviewer is replaced by a model that is 2.5 times as fast and no worse. At the highest reasoning level the main model gets better and Inkling gets worse. Found out by first comparing them wrongly. |
| [Routes by function, helpers on a Mac, the search for a second opinion](2026-11/functional-routing-and-reviewer-search-2026-11.md) | Consumers stop naming models. Embedders and rerankers leave the Spark. A reviewer misses a real historical defect four times before it finds it. |

## 2026-10: Off the fork

| Chapter | In one breath |
|---|---|
| [A 180B model on the Spark, and an own GridBook build](2026-10/flash-next-and-lar27b-2026-10.md) | Flash-Next as a labelled experiment with a repeatable variant matrix; the first self-run GridBook export, with vision tower and in-format refusal edit. |
| [Off the fork](2026-10/vllm-stock-nightly-migration-2026-10.md) | From up to thirteen carried patch lines to an unmodified vLLM nightly plus one cherry-pick, and an afternoon that taught more about unified memory than the whole summer. |
| [A refusal edit in format](2026-10/refusal-edit-in-format-2026-10.md) | Both production models edited inside their existing quantization: same file size, every other tensor bit-identical. |

## 2026-09: Making it boring

| Chapter | In one breath |
|---|---|
| [Making it boring](2026-09/making-it-boring-sep-2026.md) | The August measurements turned into two serves that stay up: vision tower reattached to GridBook, a German model on the Spark, KV pools pinned. |
| [An MCP gateway: why nothing fit, and what shipped](2026-09/mcp-gateway-selection-2026-09.md) | Fifteen projects against seven failure modes, the choice of agentgateway, a keep-alive switch contributed upstream, and the cut-over in December. |
| [llm-d on a three-box homelab](2026-09/llm-d-setup-sketch-2026-09-17.md) | A setup sketch: prefill on the Spark, decode on the RTX. Planned, not deployed. |

## 2026-08: The KV-cache campaign

| Chapter | In one breath |
|---|---|
| [Qwen3.6 → Qwen3.8: the pipeline story](2026-08/qwen38-pipeline-story.md) | The consolidated write-up of the month: the full-split verdict, the pivot, the speculation re-evaluation. Start here for August. |

August was a campaign of many short notes, one per measurement. Grouped by question:

**NVFP4 KV cache and calibration**

- [NVFP4 KV: does GPTQ or a bigger Hadamard rescue amax calibration?](2026-08/nvfp4-kv-gptq-online-hadamard.md)
- [TurboQuant-KV vs NVFP4-KV: value-cache fidelity probe (2026-08-21)](2026-08/turboquant-vs-nvfp4-kv-value-probe.md)
- [Recon: NVFP4-KV + non-causal DFlash2 drafter attention on sm120/sm121](2026-08/nvfp4-noncausal-kernel-recon.md)
- [Verdict — NVFP4-KV vs fp8-KV cutover, GSM8K n=1319 (2026-08-29)](2026-08/verdict-nvfp4kv-vs-fp8kv-cutover-n1319-2026-08-29.md)
- [NVFP4 vs. INT4 weights, same model: 117B MoE at ~4 bit — screening](2026-08/laguna-nvfp4-vs-int4.md)

**DFlash2 speculation**

- [DFlash2 speculative decoding on sm121 — first light (2026-08-19/20)](2026-08/dflash2-sm121-first-light.md)
- [DFlash2 paired n=250 quality gate — PASSED (2026-08-20, PM pre-night2)](2026-08/dflash2-n250-gate-2026-08-20.md)
- [DFlash2: the batch sweep reverses a finding; the skip-layers hybrid dies honestly (2026-08-20, evening)](2026-08/dflash2-batch-sweep-and-skiplayers.md)
- [DFlash2: the draft-length × concurrency map — n=7 dissolves the inversion (2026-08-21)](2026-08/dflash2-draft-length-map.md)
- [DFlash2 full-split verdict: n=1319, PASS — direction favors the drafter (2026-08-21)](2026-08/dflash2-full-split-verdict.md)
- [Quantizing the DFlash2 drafter: acceptance-neutral, and a fused-scale gap (2026-08-21)](2026-08/dflash2-drafter-fp8-quant.md)
- [DFlash2 on GB10 as a portable container — one-command repro (2026-08-25)](2026-08/dflash2-gb10-portable-container.md)
- [DFlash2 + NVFP4-KV speculative decoding serves end-to-end on the RTX 5090 (sm120)](2026-08/dflash2-nvfp4-sm120-spec-serves.md)
- [MTP × tool-calling — sm121-specific failure mode](2026-08/mtp-tool-calling.md)

**GridBook and the 13 GB line**

- [GridBook 13 GB holds quality against our 24 GB production quant (2026-08-23)](2026-08/gridbook-13gb-quality-holds.md)
- [The full triad ran on the 5090 — and why production rolled it back (2026-08-24)](2026-08/gridbook-nvfp4-dflash2-rtx-triad.md)
- [The 13 GB endgame on the RTX 5090 — GridBook at verdict tier, with the full serving map (2026-08-29)](2026-08/gridbook-13gb-endgame-rtx-2026-08-29.md)
- [RTX Cutover: MTP-on-GridBook (drafter-free) — Build, Serving & Tests](2026-08/rtx-gridbook-mtp-cutover-2026-08-31.md)
- [Spark (sm121) GridBook+DFlash2 — evaluated, DISCARDED (speed)](2026-08/spark-gridbook-eval-2026-08-31.md)
- [Verdict — Scout-20GB vs AQUA-5.5, GSM8K n=1319 (2026-08-29)](2026-08/verdict-scout20gb-vs-aqua55-n1319-2026-08-29.md)

**Prefix caching under speculation**

- [Night window 2026-08-28: #50897 validated cross-arch, Scout-20GB screens equal-and-faster](2026-08/night-2026-08-28-pc50897-scout-h2h.md)
- [50897 on sm120 — prefix caching hits under speculation on the RTX 5090 (2026-08-29)](2026-08/pc50897-sm120-cache-under-spec-2026-08-29.md)
- [Verdict — prod-50897 nachlauf + noise floor, GSM8K n=1319 (2026-08-29)](2026-08/verdict-prod50897-repeat-noisefloor-n1319-2026-08-29.md)

**Quantization pipeline**

- [Quantization runtime probe — 4B measured, 27B extrapolated](2026-08/quant-runtime-probe.md)
- [Qwen3.6-27B: self-produced AURA quant vs. the reference — screening](2026-08/qwen36-aura-head-to-head.md)
- [PrismaQuant PR #80: two bugs, two review rounds, approved for production](2026-08/prismaquant-pr80-review-cycle.md)
- [ModelOpt AutoQuantize: feasibility spike (2026-08-21)](2026-08/modelopt-autoquant-feasibility.md)
- [Looked at, liked, not pursued: DeepSeek V4 Flash @3.0bpw on one Spark (2026-08-21)](2026-08/ds4flash-3bpw-not-pursued.md)

**Operations and incidents**

- [GB10 OOM-hardening (2026-08-11)](2026-08/gb10-oom-hardening.md)
- [GDN first-step crash: concurrent prefills in the very first engine step (2026-08-20)](2026-08/gdn-first-step-crash.md)
- [GDN prefill kernel — discarded for production](2026-08/gdn-prod-decision.md)
- [Overflow-banner runaway (fixed 2026-08-11)](2026-08/banner-runaway.md)
- [The workload acceptance test that almost fired a false rollback (2026-08-21/22)](2026-08/kanban-workload-acceptance-and-flip-noise.md)

**Hermes carry patches**

- [Carry-patch registry](2026-08/carry-patches-registry.md)
- [CP-3 · Hermes loop-signal cleanup — apply-ready patch spec](2026-08/cp3-hermes-loop-cleanup-spec.md)
- [CP-5 · Base-skill reconciliation — design](2026-08/cp5-skill-reconciliation-design.md)


## Reading order for newcomers

1. [Qwen4 on the 5090](2026-12/qwen4-on-the-5090-2026-12.md): the method in one chapter.
2. [Glimmer 1.5 on the Spark](2026-12/glimmer-15-on-the-spark-2026-12-31.md): a plan that failed and what replaced it.
3. [Off the fork](2026-10/vllm-stock-nightly-migration-2026-10.md): operations, and unified memory.
4. [Routes by function](2026-11/functional-routing-and-reviewer-search-2026-11.md): why nothing names a model.
5. [The workload acceptance test that almost fired a false rollback](2026-08/kanban-workload-acceptance-and-flip-noise.md): why a noise floor comes first.
