# Standby models on the Spark

*State of 2027-01-01. Three models are kept, not routed: their containers, images, scripts and configurations stay,
nothing was deleted. The Spark carries one engine at a time. A switch back is a short written procedure: stop the
running engine, start the other, change the model list of the gateway. A guard that could start an older engine on
its own stays silenced while another one runs.*

| Model | Ran as | Why it is on standby | Chapter |
|---|---|---|---|
| **Inkling 2 Mini** | reviewer and judge on the Spark, 2026-12-11 to 2027-01-01 | Glimmer 1.5 took the roles; Inkling stays the choice for many parallel sessions | [Inkling on the Spark](../../notebook/2026-12/inkling-on-the-spark-2026-12-11.md) |
| **Mistral 5 Nano** (95B-A7B preview) | evaluated 2026-12-25 to 12-30, auditor in the pair comparison | not worse than Inkling as an auditor, but it thinks much longer | [Mistral 5 Nano on the Spark](../../notebook/2026-12/mistral-5-nano-on-the-spark-2026-12-28.md) |
| **Qwen3.8 Flash-Next** (180B) | main model on the Spark, late October to 2026-12-11 | Qwen4 on the RTX won the coder run by a wide margin in time | [Flash-Next against Qwen4](../../notebook/2026-12/flash-next-vs-qwen4-and-the-lineup-2026-12-11.md) |

## Inkling 2 Mini

SGLang with community overlays and a small community drafter. A 1M-token context at 87 / 136 / 199 tokens per second
on code for one, four and eight sessions (without the drafter: 37 / 83 / 120), with unchanged quality gates: GSM8K
0.977 with and without the drafter, needle found up to 990k tokens. The KV cache is packed at 12 bits and holds
1,882,496 tokens. The memory budget is the other half of the story: the model server takes 103.4 of the 121.6 GiB
Linux sees.

## Mistral 5 Nano

The vendor's vLLM fork with a community port for the Spark. The configuration that survived: 1,048,576 tokens of
context, 16 sequences, a pinned 16 GiB KV cache (about 2.85 million token slots), the model's own multi-token head
with one token. Five configurations were compared by paired next-token loss against a reference; the chosen one
landed inside run-to-run noise. About 41 tokens per second for one session, about 165 in total at eight. A partial
refusal edit at dose 0.30 is [published](models.md#published-on-hugging-face); baked into the weights and applied
at runtime it is statistically the same model.

## Qwen3.8 Flash-Next

A 180B model on the Spark, run as a labelled experiment below my own quantization policy and measured with a
repeatable variant matrix. Against Qwen4, paired: better on instruction following (IFEval strict 89.6 against
81.3 %), no clear difference on GPQA and HumanEval+, and as a coder 523 against 572 of 588 hidden cases at 2.2 hours
per run against 12 minutes. The rule for replacing it was "no net quality loss, speed alone is not enough"; the coder
run decided it.

## Earlier lines

The Qwen3.8-27B line of the summer and autumn (AQUA, GridBook 13 GB, the DFlash2 drafter work) and Gemma-4-31B as the
German model are documented in the [notebook](../../notebook/README.md#2026-08-the-kv-cache-campaign) and, as
recipes of their time, in the [archive](../../archive/README.md).
