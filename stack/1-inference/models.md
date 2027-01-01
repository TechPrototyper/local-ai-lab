# Models and recipes

*State of 2027-01-01. Private research on my own hardware; every recipe here is something I run or ran, with
the measurement that justified it. The dated chapters in [`notes/`](../../notebook/) are the evidence; this page is
the map.*

## Who sits where today

| Box | Model | Role | Where to read more |
|---|---|---|---|
| RTX 5090 (32 GB) | **Qwen4-35B-A3B**, own NVFP4-W4A16 build, with a refusal-steered variant as the base model since 2026-12-11 | agents, code, tools, vision and video, 860,160 tokens per request | [Qwen4 chapter](../../notebook/2026-12/qwen4-on-the-5090-2026-12.md), [steered variant](../../notebook/2026-12/qwen4-refusal-steered-2026-12-09.md) |
| DGX Spark (GB10, 128 GB unified) | **Glimmer 1.5** (refusal-steered, text only), the second model in production since 2027-01-01. Inkling 2 Mini, Mistral 5 Nano and Qwen3.8 Flash-Next are on **standby**: configurations, images and scripts are kept, they are only not routed as the second model | second model: auditor and second coder (the strict judge role is served by Inkling when it is switched back in) | [Glimmer 1.5](#glimmer-15), [Inkling on the Spark](../../notebook/2026-12/inkling-on-the-spark-2026-12-11.md), [Mistral 5 Nano](#mistral-5-nano-on-the-spark) |
| Mac (M4 Max) | agent host; embedders, rerankers, speech models when needed | retrieval and audio | [the Mac as host](../3-agents-and-tools/README.md#the-mac-as-the-agent-host) |

Clients never name a model. They call a function (`local-main`, `local-review`, `local-judge`, ...) and the
[gateway](gateways.md) decides. That is also why the Spark slot can rotate: a run that needs a model that is
being swapped out gets an honest 503, not a different model that quietly takes the judge's place. The rotation is slow on purpose: one engine on the GPU at a time, and a switch back to a standby model is a documented procedure, not an improvisation.

## Models I published

All on [Hugging Face under TechPrototyper](https://huggingface.co/TechPrototyper):

| Model | What it is |
|---|---|
| [Qwen4-35B-A3B-NVFP4-W4A16-vllm](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-vllm) | own build: experts 4-bit, everything else byte-identical to Qwen's release |
| [Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm) | the same build with a published refusal edit written into the 4-bit weights |
| [NemoChonk-Nano-95B-A7B-Preview-abliterated-d030-vllm](https://huggingface.co/TechPrototyper/NemoChonk-Nano-95B-A7B-Preview-abliterated-d030-vllm) | Mistral 5 Nano with a partial refusal edit (dose 0.30), for the Spark |
| [LAR-27B-GridBook-13GB-vision-abliterated-vllm](https://huggingface.co/TechPrototyper/LAR-27B-GridBook-13GB-vision-abliterated-vllm), [Qwen3.8-27B-GridBook-13GB-vision-abliterated-vllm](https://huggingface.co/TechPrototyper/Qwen3.8-27B-GridBook-13GB-vision-abliterated-vllm), [Gemma4-31B-IT-PrismaQuant-6bit-abliterated-vllm](https://huggingface.co/TechPrototyper/Gemma4-31B-IT-PrismaQuant-6bit-abliterated-vllm) | the autumn line, superseded but reproducible |
| [Qwen3.8-27B-DFlash2-fp8-vllm](https://huggingface.co/TechPrototyper/Qwen3.8-27B-DFlash2-fp8-vllm) | an FP8 draft model for block-diffusion speculation |

Refusal edits are published as a method with aggregate counts only, and the credits for the directions go to the
people who found them ([OpenUncensored](https://huggingface.co/OpenUncensored); the technique goes back to
[Heretic](https://github.com/p-e-w/heretic)). I treat it as removing a bias that makes private work impossible,
and I measure what it costs: on Qwen4 code review gets worse and one tool behaviour gets worse, and the chapter
says so.

## Qwen4 on the RTX 5090

Our own NVFP4 build matches Qwen's FP8 release on stock vLLM. A one-lever-at-a-time KV round took the context
from 440k to 992k tokens; capping the image size to 4.2 MP keeps vision at **860,160 tokens per request**.
Multi-token prediction was measured on 2026-12-07 and stays off: it costs 23–35 % of the context for at most
+24–27 % speed ([note](../../notebook/2026-12/qwen4-mtp-2026-12-07.md)). The build script pins both upstream revisions and
the pins are proven by file hash ([note](../../notebook/2026-12/qwen4-build-pinned-2026-12.md)). Since 2026-12-11 the
refusal-steered variant is the production model.

## Mistral 5 Nano on the Spark

*Evaluated 2026-12-25 to 2026-12-30. It never entered the cluster's production routing; it ran in a test chain
and as the auditor in the [pair comparison](../3-agents-and-tools/coderplus.md#pair-comparison-v2-20261229-30).*

**Model.** Mistral's 95B-A7B *Nano* preview as released: MXFP4 routed experts, BF16 elsewhere.

**Engine.** Mistral's vLLM fork with a community GB10 port and an upstream fix for multi-token prediction.

**Serving configuration (the one that survived).**

| Setting | Value |
|---|---|
| Context | 1,048,576 tokens; 16 sequences; chunked prefill 8,192; prefix caching on |
| KV | 16 GiB pinned, about 2.85 M token slots (2.7 times the full context) |
| Memory | `gpu-memory-utilization` 0.75, plus an explicit KV byte budget (unified memory: see [the Spark profile](../../archive/node-profiles/dgx-spark-gb10.md)) |
| Speculation | the model's own MTP head, one token; draft head in NVFP4 |
| Attention gate projection | MXFP8 online for 32 layers |
| Sampling | temperature 1.0, top-p 1.0, min-p 0.005; reasoning cannot be switched off |

**Why this one.** Five configurations were compared by paired next-token loss against a reference on the same
texts: the chosen one landed at +0.0003 (interval inside run-to-run noise); the others cost +0.002 to +0.005. A
third-party engine was two to two and a half times faster and lossy, so it was excluded.

**Speed.** About 41 tokens per second for one session, 21 each at eight sessions (about 165 in total); prefill
2,500–3,100 tokens per second from 2k to 192k; needle retrieval passes at 284k tokens.

**Refusal steering.** The edit uses a published rank-3 basis over blocks 8–35 and is applied either baked into the
weights or as a runtime projection with the same factor; the two are statistically indistinguishable
(ΔNLL +0.0003, interval −0.0003 to +0.0010). The dose was searched against a gate (loss upper bound ≤ +0.003, tools
no worse than base, acceptance within 10 %): dose 0.30 passes (+0.0015); 0.35 and above fail. At 0.30 the refusal
rate of the measured set falls from about 86 % to about 55 %: a deliberately partial edit. A controlled switch
with the factor set to zero serves the original model through the identical compute path; in the pair comparison
the original and the steered model audited indistinguishably.

**Verdict.** Not worse than Inkling as an auditor, in doubt better on the main task, but it thinks much longer and
raises more false blockades on an audit replay. Default for single deep sessions; Inkling for many parallel ones.

## Glimmer 1.5

*Full chapter: [Glimmer 1.5 on the Spark](../../notebook/2026-12/glimmer-15-on-the-spark-2026-12-31.md), with the decision and the
harness tendency of 2027-01-01 at its end. In production as the second model since 2027-01-01.*

Meta's dense 30B model with a 1M-token context and an Apache-2.0 licence, as the second model on the Spark next to
Qwen4 on the RTX. The short version of the recipe:

- **Carrier.** Rob Tand's weight-only 5.00-bit build (18 GB, pinned revision): fidelity to BF16 of 99.6 % on English,
  German and code, tool-dialogue top-1 0.976. My own PrismaQuant builds through `compressed-tensors` only tied Meta's
  NVFP4, because that export also quantizes activations; leaving them in 16 bit halved the damage on my own weights.
- **Drafter.** Meta's DFlash-2, unchanged: 12.7 → 49.3 tokens per second on code for one session, 49 → 139 for four.
  German prose is the weak spot (0.65 accepted tokens per draft).
- **Refusal steering.** A one-sided runtime clamp above a threshold taken from harmless text (K = 2, blocks 16–50) in
  place of a linear projection that failed the quality gate: refusals on the probe 83 % → 51 %, KL +0.0007, ordinary
  tokens bit-identical. A tempo regression on code traced to thresholds calibrated without code, fixed by
  recalibration and a correction of the drafter's taps.

**Why it became the secondary.** Fast overall, it does not overthink and mostly delivers good results; Rob Tand's 5-bit
recipe keeps a dense model quick on the Spark; as auditor it raised no false blockade against 11 blocking findings
and was three to six times faster in the audit phase (two runs, one task: a tendency); answers stay short; 1M tokens
with room for about four full sequences and fair prefill scheduling; it now also serves as judge and reviewer. Inkling,
Mistral and Flash-Next stay on standby.
- **Context.** 1,048,576 tokens per request since 2026-12-31 with fair scheduling for long prefills: needle tests pass
  at 256K, 512K and 1M, a cold 1M prefill takes about 49 minutes, a follow-up question on cached text two to five seconds.
- **Harness tendency (one task, two runs per arm, so only a tendency).** As auditor next to Qwen4 it raised no false
  blockade on 11 blocking findings (the two earlier auditors: 2 of 10 and 4 of 10) and was three to six times faster in
  the audit phase; as coder it reached the same acceptance range as Qwen4 (51 and 52 of 53 tests), but its result is coupled
  to the quality of its auditor.
- **Publication** of the adapter package is pending.

## Credits

[Rob Tand](https://github.com/RobTand) for [PrismaQuant](https://github.com/RobTand/prismaquant) and
[GridBook](https://github.com/RobTand/gridbook); the vLLM, FlashInfer and SGLang maintainers; the community
overlays that make the Spark a serving machine at all.
