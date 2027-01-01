# Qwen3.8-27B PrismaAQUA · DFlash2 · DGX Spark (GB10) — state as of August 2026

> **Archived 2027-01-01.** This page describes an earlier state of the lab and is kept for reference; it is not updated any more. Current: the [models page](../../stack/1-inference/models.md). [About the archive](../README.md).

Background page for the model card. Every configuration state gets its own page in
this directory; the card links here, the path to the configuration lives in the linked notes and in the recipe.

## What it is (facts)

| | |
|---|---|
| Model | Qwen3.8-27B, dense, hybrid linear attention (48/64 layers GDN) |
| Quantization | PrismaQuant **AQUA** mixed precision, ~5.5 bit (NVFP4 weights + FP8 attention), `compressed-tensors`, Apache-2.0 — [`rdtand/Qwen3.8-27B-PrismaAQUA-5.5bit-vllm`](https://huggingface.co/rdtand/Qwen3.8-27B-PrismaAQUA-5.5bit-vllm), ~24 GB |
| Speculation | **DFlash2** block-diffusion drafter, draft length 7, drafter itself FP8-quantized (per-channel, 2.25 GB) |
| KV cache | FP8, uncalibrated (scale 1.0) |
| Context | 262,144 tokens per session |
| Target device | NVIDIA DGX Spark (GB10, sm121, 128 GB unified, ~273 GB/s) |
| Serving | vLLM, sm12x custom line — container (ARM64): [`containers/`](../../containers/README.md); source branch: [`dflash2-sm121`](https://github.com/TechPrototyper/vllm/tree/dflash2-sm121) |

## Measured performance (22.08.2026, prod configuration, greedy)

**Decode** (reasoning traffic, 1–4 parallel sessions):

| Sessions | aggregate | per session |
|---:|---:|---:|
| 1 | 42 tk/s | 42 |
| 2 | 73 | 40 |
| 3 | 87 | 35 |
| 4 | 111 | 34 |

Scales further: ~205 tk/s at 8, peak ~227 at 16 sessions
([draft-length map](../../notebook/2026-08/dflash2-draft-length-map.md)). Acceptance
depends on content: reasoning ≈ 5.5, free prose ≈ 2.3 (→ ~20 tk/s).

**Prefill** (fresh prompts, random text, cached=0):

| Context depth | Prefill |
|---:|---:|
| 22k | 1,479 tk/s |
| 66k | 1,175 |
| 176k | 788 |

**KV capacity** — reported at the device maximum per the house rule
(112 GB AI budget = 128 − 16 GB system):

| Configuration | KV pool | Tokens |
|---|---:|---:|
| **Device maximum** (solo, util 0.90, verified) | 80 GiB | **1,771,995** ≈ 6.7 × 262k |
| Fleet operation (embedder/reranker/Whisper alongside) | 21.6 GiB | 478,334 ≈ 1.8 × 262k |

## Why this quantization

1. **NVFP4 weights (~5.5 bpp)** bring the 27B to ~17 GB — only that
   leaves room on 128 GB for millions of KV tokens *and* a fleet.
   Quality: full parity with the reference checkpoint (n=1319, McNemar
   p=0.88, [note](../../notebook/2026-08/qwen36-aura-head-to-head.md)).
2. **KV uncalibrated (scale 1.0):** calibrated amax scales measurably hurt with
   4-bit KV — our own finding, discussed upstream
   ([note](../../notebook/2026-08/dflash2-full-split-verdict.md) · README finding 2026-08-01).
3. **FP8 KV instead of NVFP4 KV** is the price of DFlash2 speculation
   (non-causal drafter attention cannot read NVFP4 on sm12x) —
   verdict-proven quality-neutral, ~4× single-stream speed in return.
4. **FP8 drafter:** by construction, drafter quality can only affect
   speed, never the output (verified-lossless) —
   measured acceptance-neutral and even faster
   ([note](../../notebook/2026-08/dflash2-drafter-fp8-quant.md)).

## How to start

1. Container (ARM64) + build stack: [`containers/`](../../containers/README.md) — until #52816/#52883 are merged upstream, the [`dflash2-sm121`](https://github.com/TechPrototyper/vllm/tree/dflash2-sm121) branch is required (incl. the #53122 fixes for quantized drafters).
2. Model + drafter from Hugging Face (not gated).
3. Serve command, flags and boot discipline (warm-up single request!):
   [`archive/recipes/dgx-spark-sm121.md`](../recipes/dgx-spark-sm121.md).

## Tested quality

| Test | Result |
|---|---|
| GSM8K, full split (n=1319, paired vs. baseline without speculation) | **95.83 %** vs. 95.15 % — McNemar p=0.122, quality-equivalent ([verdict](../../notebook/2026-08/dflash2-full-split-verdict.md)) |
| Tool-calling conformance | byte-identical to the non-speculative canon (4/5 cases, 5/5 conformant) |
| Needle recall | exact up to 240k tokens (campaign 08/2026) |
| Workload acceptance (real agent tasks, paired) | passed — incl. same-config control ([methodology note](../../notebook/2026-08/kanban-workload-acceptance-and-flip-noise.md)) |

## Evolution

The path to this state, chronologically: NVFP4-KV calibration finding
(08-01) → GB10 recipe line (08-06) → DFlash2 first light + gates
(08-20/21) → [adoption](../../notebook/2026-08/dflash2-full-split-verdict.md) (08-21)
→ [FP8 drafter + #53122](../../notebook/2026-08/dflash2-drafter-fp8-quant.md) (08-22).
Full findings history: [README](../../notebook/FINDINGS.md).
