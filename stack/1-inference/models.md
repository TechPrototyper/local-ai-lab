# Models: who sits where

*State of 2027-01-01. Every recipe here is something I run or ran, with the measurement that justified it. The dated
chapters in the [notebook](../../notebook/README.md) are the evidence; this page is the map.*

## In production

| Box | Model | Role | Recipe |
|---|---|---|---|
| RTX 5090 (32 GB) | **Qwen4-35B-A3B**, own NVFP4-W4A16 build, refusal-steered variant | primary since 2026-12-11: agents, code, tools, vision and video, 860,160 tokens per request | [Qwen4 on the RTX 5090](qwen4-on-the-rtx-5090.md) |
| DGX Spark (GB10, 128 GB unified) | **Glimmer 1.5** (Meta's Muse Glimmer 1.5, 30B dense), Rob Tand's PrismaQuant 5-bit build, refusal-steered, text only | second model since 2027-01-01: judge, reviewer, auditor and second coder, text fallback | [Glimmer 1.5 on the Spark](glimmer-15-on-the-spark.md) |
| M4 Max | four embedders, two rerankers, speech models when needed | retrieval and audio | [agents and tools](../3-agents-and-tools/README.md#the-m4-max-as-the-agent-host) |

Every chat and reasoning model in the lab today is refusal-steered; the embedders, rerankers and speech models are
used as released. That is a deliberate choice for private work on my own material,
it is disclosed in every model entry of the gateway, and what it costs is measured and published with each recipe.

## On standby

Inkling 2 Mini, Mistral 5 Nano and Qwen3.8 Flash-Next are kept with their images, scripts and configurations. They
are not routed. The Spark carries one engine at a time, and a switch back is a written procedure.
→ [Standby models](standby-models.md)

## Functions, not models

Clients never name a model. They call a function, and the [gateway](gateways.md) decides.

| Function | Served by | Behaviour when the box is down |
|---|---|---|
| `local-main`, `local-code`, `local-vision` | Qwen4 on the RTX | error |
| `local-review`, `local-judge` | Glimmer 1.5 on the Spark | **error, never a stand-in**: a judge from the same model family as the coder is not a judge |
| `local-fast`, `local-summary` and other helpers | whatever is loaded | degrade to the loaded model |
| embedders, rerankers | M4 Max | error |

That is also why a box can be swapped for an experiment without touching a client.

## Published on Hugging Face

All under [TechPrototyper](https://huggingface.co/TechPrototyper):

| Model | What it is |
|---|---|
| [glimmer15-urtq5-refusal-clamp-adapter](https://huggingface.co/TechPrototyper/glimmer15-urtq5-refusal-clamp-adapter) | **an adapter without weights**: the threshold file, a patch for the vLLM model file, 51 unit tests. The base model and the carrier stay with their authors |
| [Qwen4-35B-A3B-NVFP4-W4A16-vllm](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-vllm) | own build: experts 4-bit, everything else byte-identical to Qwen's release |
| [Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm) | the same build with a published refusal edit written into the 4-bit weights; the production model |
| [NemoChonk-Nano-95B-A7B-Preview-abliterated-d030-vllm](https://huggingface.co/TechPrototyper/NemoChonk-Nano-95B-A7B-Preview-abliterated-d030-vllm) | Mistral 5 Nano with a partial refusal edit (dose 0.30), for the Spark |
| [LAR-27B-GridBook-13GB-vision-abliterated-vllm](https://huggingface.co/TechPrototyper/LAR-27B-GridBook-13GB-vision-abliterated-vllm), [Qwen3.8-27B-GridBook-13GB-vision-abliterated-vllm](https://huggingface.co/TechPrototyper/Qwen3.8-27B-GridBook-13GB-vision-abliterated-vllm), [Gemma4-31B-IT-PrismaQuant-6bit-abliterated-vllm](https://huggingface.co/TechPrototyper/Gemma4-31B-IT-PrismaQuant-6bit-abliterated-vllm) | the autumn line, superseded but reproducible |
| [Qwen3.8-27B-DFlash2-fp8-vllm](https://huggingface.co/TechPrototyper/Qwen3.8-27B-DFlash2-fp8-vllm) | an FP8 draft model for block-diffusion speculation on Qwen3.8 |

## How refusal steering is published

As a method with aggregate numbers, and with its costs. The directions used on Qwen4 were found by
[OpenUncensored](https://huggingface.co/OpenUncensored); the technique goes back to
[Heretic](https://github.com/p-e-w/heretic). On Glimmer 1.5 the method is a one-sided clamp of my own, published as
an adapter. Prompts, topic lists and example outputs are not part of any publication. Operators of such a model are
responsible for disclosing it to their users and for their own safeguards.

## Credits

[Rob Tand](https://github.com/RobTand) for [PrismaQuant](https://github.com/RobTand/prismaquant),
[GridBook](https://github.com/RobTand/gridbook) and the Glimmer 5-bit build; Meta for Glimmer 1.5 and DFlash-2; the
vLLM, FlashInfer and SGLang maintainers; the community overlays that make the Spark a serving machine at all.
