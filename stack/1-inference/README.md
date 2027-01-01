# Height 1 · Inference

*The bottom of everything agents do, and the original reason for this notebook. State of 2027-01-01.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-1-inference-dark.svg">
  <img alt="The inference floor. Glimmer 1.5 under vLLM on the DGX Spark as the second model, with three dashed outlines for the standby models Inkling 2 Mini, Mistral 5 Nano and Qwen3.8 Flash-Next; embedders, rerankers and speech on the M4 Max; Qwen4-35B-A3B under vLLM on the RTX 5090 as the primary model; behind them the model supply, olah and olah-local. In front, across the floor, harness-gateway and the LiteLLM proxy that maps functions to boxes. A teal riser leaves the gateway upwards: model functions for apps and agents. To the right, as an outline, the platform services wing." src="../../assets/diagrams/level-1-inference-light.svg" width="100%">
</picture>

## On this level

| Page | What |
|---|---|
| this page | the line-up, the method, what was learned in order of leverage |
| [Models](models.md) | who sits where, what is on standby, what I published |
| [Qwen4 on the RTX 5090](qwen4-on-the-rtx-5090.md) | the recipe of the primary model |
| [Glimmer 1.5 on the Spark](glimmer-15-on-the-spark.md) | the recipe of the second model |
| [Standby models](standby-models.md) | Inkling 2 Mini, Mistral 5 Nano, Qwen3.8 Flash-Next: how each ran, how a switch back works |
| [Gateways](gateways.md) | functions instead of models; guards in front of the proxy |
| [Model supply](model-supply.md) | a Hugging Face mirror and an immutable store for own builds |

## The line-up

| Box | Model | Role | Numbers that matter |
|---|---|---|---|
| RTX 5090 (32 GB) | **Qwen4-35B-A3B**, own NVFP4 build, refusal-steered | primary: agents, code, tools, vision, video | 860,160 tokens per request; 178 tok/s for one agent, 1,551 for sixteen |
| DGX Spark (128 GB unified) | **Glimmer 1.5**, 5-bit carrier, DFlash-2 drafter, refusal steering | second model: judge, reviewer, auditor, text fallback | 1,048,576 tokens per request; about 4 full sequences in the KV pool; 49 tok/s on code for one session |
| M4 Max | four embedders, two rerankers, speech models | retrieval and audio | loaded on demand |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/inference-timeline-dark.svg">
  <img alt="Timeline of which model ran on which box from August 2026 to January 2027. RTX 5090: Qwen3.8 AQUA 24 GB, then Qwen3.8 GridBook 13 GB, LAR-27B GridBook, Inkling as reviewer, and Qwen4-35B-A3B since 6 December. DGX Spark: Qwen3.8 AQUA with DFlash2, Gemma-4-31B, Qwen3.8 Flash-Next, Inkling 2 Mini, and Glimmer 1.5 since 1 January 2027, with the Mistral 5 Nano evaluation at the end of December." src="../../assets/diagrams/inference-timeline-light.svg" width="100%">
</picture>

*Who ran where. Dates are approximate and taken from the chapters. Every change of model is a chapter in the
[notebook](../../notebook/README.md).*

## The two recipes in production

**[Qwen4 on the RTX 5090](qwen4-on-the-rtx-5090.md).** Quantize only what can take it: the routed experts go to
4 bit, everything else stays byte-identical to the release. The build matches the vendor's FP8 release on stock
vLLM. A one-lever-at-a-time round on the KV cache took the context from 440k to 992k tokens; an image-size cap keeps
vision at 860k.

**[Glimmer 1.5 on the Spark](glimmer-15-on-the-spark.md).** Meta's dense 30B model on Rob Tand's weight-only
PrismaQuant 5-bit build, with Meta's DFlash-2 drafter unchanged and a one-sided runtime clamp for refusal steering.
My own quantization builds only tied the vendor's, and the page says why.

## What was learned, in order of leverage

1. **A 4-bit KV cache on a consumer card.** NVFP4 KV took the 5090 from a 342k-token pool to 765k for a 27B model
   and to 860k tokens per request for Qwen4 with vision. Calibrating KV scales turned out to *hurt* at 4 bit; that
   finding is a probe, not an opinion. Kernel work and validations went upstream
   ([contributions](../../notebook/upstream-contributions.md)).
2. **Quantize weights, not activations.** On Glimmer 1.5 the same weights with 16-bit activations halve the damage.
   The weight-only community build beat both my builds and the vendor's.
3. **Speculation is judged per path and per kind of text.** A drafter gives 3.9 times the speed on code and almost
   nothing on German prose. Multi-token prediction on Qwen4 costs more context than it earns and stays off.
4. **Stock engines.** From up to thirteen carried patch lines to an unmodified vLLM nightly plus one cherry-pick,
   and a self-built quant that needs no custom image.
5. **Unified-memory discipline.** Memory on the Spark is a budget, pinned per service
   ([hardware](../0-infrastructure/hardware.md#unified-memory-on-the-spark-the-safety-net-that-was-not-there)).
6. **Fair scheduling for long prefills.** A 1M-token window is only usable if a short request does not wait behind
   a long one.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/rtx-context-dark.svg">
  <img alt="Bar chart: tokens the RTX 5090 holds in its KV cache by milestone, from 342,604 in August 2026 to 860,160 per request with vision in December, and about 992,000 text only." src="../../assets/charts/rtx-context-light.svg" width="100%">
</picture>

*The levers, one at a time: smaller weights, a 4-bit KV cache, and an image-size cap worth 232k tokens.*

## Method

Measure, then believe.

- **Screening** at n = 250 is triage only (±2.7 points on GSM8K).
- **Verdicts** take the full split (n = 1,319) and paired statistics.
- **A same-configuration repeat is the noise floor.** Two byte-identical runs disagreed on 15 items; a difference
  smaller than that is not a difference.
- **Mechanisms get model-free probes**, so they stand independent of any benchmark.
- **Fidelity before tasks.** A quantized build is first compared with its BF16 original on held-out text (next-token
  loss, KL, top-1 agreement), then on tasks.
- **Small samples are called tendencies.** The harness comparisons on this page family have two runs per arm and
  say so wherever they appear.

When a result kills a nice idea, the idea stays dead and the numbers stay up. Several chapters are corrections of my
own earlier claims.

Start with the [findings table](../../notebook/FINDINGS.md). Run it yourself from
[`containers/`](../../containers/README.md) and [`evidence/scripts/`](../../evidence/scripts/).

## Not deployed: llm-d

Disaggregated serving with prefill on the Spark (much memory) and decode on the RTX (fast decode) is a concept, drawn
dashed. The [setup sketch](../../notebook/2026-09/llm-d-setup-sketch-2026-09-17.md) has the details.

## Next

The [roadmap](../roadmap-2027.md#inference-engines) lists what is planned: a capability suite for the second model,
a drafter for German prose, a fused implementation of the refusal clamp, perplexity and KL of the Qwen4 build
against BF16.
