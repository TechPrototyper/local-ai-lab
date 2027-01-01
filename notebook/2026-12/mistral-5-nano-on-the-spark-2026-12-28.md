# Mistral 5 Nano on the Spark: five configurations, a dose search, a controlled switch (2026-12-28)

*Covers 2026-12-25 to 2026-12-30. The model never entered the cluster's production routing. It ran in a test chain
and as the auditor in the [pair comparison](coderplus-pair-comparison-v2-2026-12-30.md). Since 2027-01-01 it is a
[standby model](../../stack/1-inference/standby-models.md). This chapter first appeared as a section of the models
page on 2026-12-31 and was moved here unchanged in content on 2027-01-01.*

**Model.** Mistral's 95B-A7B *Nano* preview as released: MXFP4 routed experts, BF16 elsewhere.

**Engine.** Mistral's vLLM fork with a community GB10 port and an upstream fix for multi-token prediction.

## The serving configuration that survived

| Setting | Value |
|---|---|
| Context | 1,048,576 tokens; 16 sequences; chunked prefill 8,192; prefix caching on |
| KV | 16 GiB pinned, about 2.85 M token slots (2.7 times the full context) |
| Memory | `gpu-memory-utilization` 0.75, plus an explicit KV byte budget (unified memory: see [hardware](../../stack/0-infrastructure/hardware.md)) |
| Speculation | the model's own MTP head, one token; draft head in NVFP4 |
| Attention gate projection | MXFP8 online for 32 layers |
| Sampling | temperature 1.0, top-p 1.0, min-p 0.005; reasoning cannot be switched off |

## Why this one

Five configurations were compared by paired next-token loss against a reference on the same texts. The chosen one
landed at +0.0003 (interval inside run-to-run noise); the others cost +0.002 to +0.005. A third-party engine was two
to two and a half times faster and lossy, so it was excluded.

## Speed

About 41 tokens per second for one session, 21 each at eight sessions (about 165 in total). Prefill runs at
2,500–3,100 tokens per second from 2k to 192k. Needle retrieval passes at 284k tokens.

## Refusal steering

The edit uses a published rank-3 basis over blocks 8–35. It is applied either baked into the weights or as a runtime
projection with the same factor; the two are statistically indistinguishable (ΔNLL +0.0003, interval −0.0003 to
+0.0010).

The dose was searched against a gate: loss upper bound ≤ +0.003, tools no worse than base, acceptance within 10 %.
Dose 0.30 passes (+0.0015); 0.35 and above fail. At 0.30 the refusal rate of the measured set falls from about 86 %
to about 55 %: a deliberately partial edit.

A controlled switch with the factor set to zero serves the original model through the identical compute path. In the
pair comparison the original and the steered model audited indistinguishably.

Published: [NemoChonk-Nano-95B-A7B-Preview-abliterated-d030-vllm](https://huggingface.co/TechPrototyper/NemoChonk-Nano-95B-A7B-Preview-abliterated-d030-vllm).

## Verdict

Not worse than Inkling as an auditor, in doubt better on the main task. But it thinks much longer and raises more
false blockades on an audit replay. On 2026-12-30 it was the default for single deep sessions, with Inkling for many
parallel ones. Two days later [Glimmer 1.5](glimmer-15-on-the-spark-2026-12-31.md) took the role.
