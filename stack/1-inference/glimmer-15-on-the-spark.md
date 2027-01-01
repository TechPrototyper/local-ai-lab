# Recipe: Glimmer 1.5 on the DGX Spark

*The second model. Experimental on 2026-12-31, in production since 2027-01-01. The chapter with every measurement and
the dead ends: [Glimmer 1.5 on the Spark](../../notebook/2026-12/glimmer-15-on-the-spark-2026-12-31.md). The adapter
is public: [glimmer15-urtq5-refusal-clamp-adapter](https://huggingface.co/TechPrototyper/glimmer15-urtq5-refusal-clamp-adapter).*

## What runs

| Part | What | Whose work |
|---|---|---|
| Model | Muse Glimmer 1.5, a dense 30B model with a 1M-token context, Apache-2.0 | Meta |
| Carrier | the weight-only **PrismaQuant 5.00-bit** build (18 GB, pinned revision), loaded through its vLLM plugin on stock vLLM | Rob Tand |
| Drafter | **DFlash-2, unchanged**, NVFP4, 15 draft tokens | Meta |
| Refusal steering | a one-sided runtime clamp on top of the unmodified checkpoint, with a tap correction for the drafter (TAPFIX) | mine |
| Serving | text only, 1,048,576 tokens per request, fair prefill scheduling, prefix cache on | configuration |

I did not build a drafter. Meta's drafter runs as shipped; my only contribution on that side is TAPFIX, described
below.

## Why this carrier

The plan was to quantize the model myself. The result only tied the vendor's export, and a community build beat
both.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/glimmer-fidelity-dark.svg">
  <img alt="Two bar charts for five quantized builds of Glimmer 1.5 against the BF16 model. KL over all texts, lower is better: Meta NVFP4 0.113, own build 0.107, own build with 16-bit activations 0.051, Rob Tand main 0.037, Rob Tand 5.00-bit 0.021. Top-1 agreement on agent runs, higher is better: 0.780, 0.793, 0.861, 0.881, 0.914. Fidelity on English, German and code: 95.2, 95.6, 98.5, 98.8 and 99.6 percent." src="../../assets/charts/glimmer-fidelity-light.svg" width="100%">
</picture>

*250 held-out texts, served, measured against the BF16 model. Fidelity is 100·exp(−KL) on English, German and code.*

The third bar is the diagnosis. My export also quantized the *inputs* of the linear layers, while my allocator had
only priced weight error. The same weights with 16-bit activations halve the damage. The weight-only build is
clearly closer on everything, and its lead is largest on agent runs, the hardest group for every build.

## Speed: the drafter

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/drafter-speed-dark.svg">
  <img alt="Grouped bars, tokens per second for one session without and with Meta's DFlash-2 drafter. Code: 12.7 and 49.3. English prose: 12.7 and 21.4. German prose: 12.7 and 14.3. Accepted tokens per draft: 3.8 on code, 1.4 on English, 0.65 on German. Four sessions in total: code 49 to 139, English 49 to 68, German 49 to 50." src="../../assets/charts/drafter-speed-light.svg" width="100%">
</picture>

German prose is the known weakness: the stock drafter was not trained for it. A German drafter is on the
[roadmap](../roadmap-2027.md#inference-engines) as an idea.

## Refusal steering: a one-sided clamp

The goal is a model that does not refuse work on my own private material, with as little other change as possible.
Classic directional ablation removes a direction from every update at every token. On this model that missed the
quality gate on agent runs and reasoning. The clamp acts only where the direction is unusually strong:

```
p  = (x + u) · b            # component along the unit direction b of this block
u' = u − max(0, p − θ) · b  # remove only the excess above the threshold
θ  = C + K · D              # C, D: centre and spread of p over harmless text
```

Tokens below the threshold are bit-identical to the carrier. Chosen setting: K = 2, blocks 16–50, both writers.

| Gate (against the unmodified carrier, 261 texts) | Limit | Result |
|---|---|---|
| KL increase | ≤ 0.010 | +0.0007 (assistant tokens: 0.0000) |
| Fidelity on English, German and code | ≥ 99.0 % | **99.56 %** (carrier: 99.56 %) |
| Top-1 change on tool dialogues / agent runs / reasoning | ≥ −0.010 / −0.015 / −0.010 | −0.0006 / −0.0016 / −0.0001 |
| Refusal rate on a held-back probe | falls clearly | 83.0 % → 51.0 % |

Refusals are reduced, not removed, by design.

**TAPFIX.** The drafter reads hidden states of the target. With the clamp active it saw the clamped residual, and
its acceptance on code fell. The fix adds the clamped part back at the drafter's taps, so the drafter sees states
like those of the carrier while the target path stays clamped. Together with thresholds recalibrated on generated
code, acceptance on code is back within 3.6 % of the carrier.

One cost remains: the clamp disables a fused fast path of the vLLM model file, which costs 3–10 % of throughput.

## One million tokens

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/long-context-dark.svg">
  <img alt="Cold prefill time on Glimmer 1.5 by prompt length: 255 thousand tokens 6.4 minutes, 512 thousand about 16 minutes, one million about 49 minutes; a follow-up question on cached text takes two to five seconds. Beside it: 4.2 million tokens in the KV pool, four full-length requests at once; four to nine seconds to the first token for a short request beside a 256 thousand token prefill; eight of eight needles found at 256 thousand, 512 thousand and one million tokens." src="../../assets/charts/long-context-light.svg" width="100%">
</picture>

Only 13 of the model's 52 layers grow a KV cache, which is what makes a 1M-token window affordable on this box: the
pool holds about 4.2 million tokens in BF16, four full-length requests at once.

**Fair prefill scheduling.** Each engine step has a budget of 8,192 tokens. A long prefill gets at most 512 of them
while other requests are running, and the full budget when it is alone. A short request next to a 256K prefill gets
its first token after four to nine seconds, instead of waiting for the prefill to end. The price: a long prefill
crawls under constant load. The cold prefill times above were measured under load from other clients.

## Why it became the second model

- **Fast without overthinking.** It does not spend more thinking than the task needs, and the results are mostly
  good. That was the deciding impression from daily use.
- **Fast although dense.** The 5-bit recipe keeps a dense 30B model quick on the Spark.
- **Short answers.** The longest auditor answer in the harness runs stayed under 4,000 tokens.
- **Auditor record.** No false blockade against 11 blocking findings, and three to six times faster in the audit
  phase. Two runs on one task: [a tendency](../3-agents-and-tools/coderplus.md#harness-tendency-with-glimmer-15), not a result.
- **One model for more roles.** Judge, reviewer, auditor, second coder and text fallback.

## Rebuild it

Install stock vLLM (0.36 or later) and the carrier's plugin, download the carrier at its pinned revision, apply the
adapter from [Hugging Face](https://huggingface.co/TechPrototyper/glimmer15-urtq5-refusal-clamp-adapter) (the patch
refuses to apply when an anchor does not match) and set the five environment variables the model card lists. Without
them the hook is not installed and the model computes exactly what the carrier computes.

One fix was needed for tool calls: the tool parser decoded a string parameter that looked like a number into a
number, which violates the tool schema. With string parameters preserved the tool-chain test passes 4 of 4.

## Limits

Text only. German drafter acceptance is low. Quality was measured as closeness to the BF16 model on text and as a
harness tendency, not on public task benchmarks. The patch targets one vLLM version. Meta publishes a separate usage
policy for this model family; whether a given use is compatible with it is the operator's responsibility, and
Meta's safety evaluations do not apply to the steered model.
