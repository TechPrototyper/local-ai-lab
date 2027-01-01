# Recipe: Qwen4-35B-A3B on the RTX 5090

*The primary model. In production since 2026-12-06, as the refusal-steered variant since 2026-12-11. Chapters with
all measurements: [the build and the KV round](../../notebook/2026-12/qwen4-on-the-5090-2026-12.md),
[multi-token prediction](../../notebook/2026-12/qwen4-mtp-2026-12-07.md),
[pins and proofs](../../notebook/2026-12/qwen4-build-pinned-2026-12.md),
[refusal steering](../../notebook/2026-12/qwen4-refusal-steered-2026-12-09.md).*

## The idea

32 GB of VRAM is a hard wall. Qwen4-35B-A3B is about 70 GB in BF16, and the vendor's FP8 release is about 38 GB plus
a 19 GB embedding table. Neither fits next to a useful KV cache. So the build has one rule: **quantize the part that
is big and robust, and leave the rest exactly as shipped.**

| Part | Format | Why |
|---|---|---|
| Routed experts | NVFP4 W4A16, group 16, block scales chosen by an error search | the bulk of the weights; each token touches only a few experts, so they tolerate 4 bit |
| Attention, shared experts, gates, embeddings, head, vision tower | BF16, byte-identical to the release | small and quality-critical |
| Per-layer embedding table | FP8 from the vendor's release, byte-identical, served from disk | 19 GiB the engine streams instead of holding |

The only non-standard step is the choice of scale: 17 candidates per block, keep the one with the smallest error
after rounding (relative RMS error 0.0858 against 0.0946 for plain max rounding). The result is a standard checkpoint
that **stock vLLM loads without plugins**. On the GPU: 23.1 GiB of weights. Everything else on the card is KV cache.

## Serving profile

| Setting | Value |
|---|---|
| Engine | stock vLLM image for Qwen4, no custom build |
| Context | **860,160 tokens per request** (largest that starts: 865,920) |
| KV cache | NVFP4 (4 bit); quality equal to FP8 KV (GSM8K 294 against 295, p = 1.0) |
| Prefill | 2k chunks, expandable allocator segments |
| Vision | on, images capped at 4.2 megapixels (`max_pixels` plus a matching profiling size); video shares the budget |
| Sequences | 16 |
| Multi-token prediction | **off**: it costs 23–35 % of the context for at most +24–27 % speed |
| Power | capped at 550 W |

## What it delivers

| Concurrent agents | Total tok/s | Per agent tok/s | Time to first token |
|---|---|---|---|
| 1 | 178 | 178 | 0.08 s |
| 8 | 947 | 118 | 0.11 s |
| 16 | 1,551 | 97 | 0.11 s |

Quality against the vendor's FP8 release: GSM8K (n = 300) 294 against 294 on the same items, review 21 against 21,
tools 14 of 14. As a coder it solved 572 of 588 hidden test cases on ten private tasks.

## The KV round: one lever at a time

| Step | Context |
|---|---|
| FP8 KV, text only | 440k |
| NVFP4 KV, smaller prefill chunks | 592k |
| no multi-token prediction | 896k |
| 2k prefill chunks, expandable segments | 992k |
| + vision with uncapped image size | 633,600 |
| **+ vision with images ≤ 4.2 MP, video** | **860,160** |

The vision lesson: the image processor accepts up to 16.7 megapixels and the engine reserves memory for that worst
case at startup. Capping the size brought back 232k tokens. Larger images are downscaled, not rejected.

## Refusal steering

The production model carries a published refusal edit written into the 4-bit weights, re-encoded with the base
build's own encoder. Aggregate effect: refusals fall from 97–99 to 6–10 of 100 on the measured set, capability
benchmarks are unchanged (GSM8K 0.970 → 0.973, HumanEval+ 0.902 → 0.921). The cost is real and stated: more false
alarms in code review on correct code (14 against 4 in 60 runs) and weaker tool abstention. That cost is one reason
the reviewer and judge functions run on a different model family.

## Rebuild it

The [build script](../../evidence/scripts/qwen4-eval/q4q_build.py) pins both upstream revisions, refuses branch
names and writes its checksums; the build takes about 32 minutes on the Spark. Upstream replaced files one day after
the first build, and the pins were proven after the fact by file hash. Both builds are on
[Hugging Face](models.md#published-on-hugging-face). Two things callers have to know: Qwen4 takes `reasoning_effort`
at the top level of the request, and the gateway maps its "high" tier to the level all quality numbers were measured
at.

## Open

Perplexity and KL of the build against BF16 (the suites detect gross damage, not small drift); a bit-identical
second build.
