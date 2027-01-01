> 🇩🇪 **Sie wollen das lieber auf Deutsch lesen?** → [Deutsche Fassung](https://tim-walter.net/shell/github.com/TechPrototyper/local-ai-lab)

# local-ai-lab

**A private AI lab on hardware people actually own, documented from the network cable up to the agents.**
Local inference measured to a verdict, a gateway that turns boxes into functions, a platform that keeps long-running
work alive, applications built for agents, and the agents themselves. Everything here is spare-time research on my own
machines, in my own time, with no work data. It is a notebook, not a product: every claim links to the measurement
behind it, including the ones that killed an idea of mine.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/stack-overview-dark.svg">
  <img alt="The lab as a building in four heights. Height 0, infrastructure: an isolated network behind two router and firewall pairs, with the DGX Spark, the M4 Max, a three-node Kubernetes cluster on a plinth of cluster foundations, a Jetson test box and the gateway iMac. Height 1: inference on two thirds of the floor (Qwen4 on the RTX 5090, Glimmer 1.5 on the Spark, helpers on the M4 Max, the LLM gateway) beside platform services (tool gateway, identity, durable execution, message bus, shared stores). Height 2: apps and data, with dmsLogics, the document system, as a labelled block of its own (documents and case file, fax, post, e-mail, a retrieval source and MCP tools). Height 3: agents and tools with memory and context. A teal riser carries model functions upwards, an orange line carries tool calls down to the tool gateway and across a bridge to the gateway iMac, drawn as a tower. Lock markers show where identity is checked." src="assets/diagrams/stack-overview-light.svg" width="100%">
</picture>

*The stack as a building, state of 2027-01-01. Same height means siblings: inference and platform services do not call
each other, both are used from above. The teal riser is "model functions", the orange line is "tools via MCP".*

## What runs today

| Where | What | Role |
|---|---|---|
| **RTX 5090** (32 GB) | **Qwen4-35B-A3B**, my own NVFP4 build with refusal steering, stock vLLM, 4-bit KV cache | the primary model: agents, code, tools, vision and video, **860,160 tokens per request** |
| **DGX Spark** (GB10, 128 GB unified) | **Glimmer 1.5** (Meta's Muse Glimmer 1.5, 30B dense) on Rob Tand's PrismaQuant 5-bit build, Meta's DFlash-2 drafter unchanged, my own refusal steering (fidelity 99.56 %) | the second model since 2027-01-01: judge, reviewer, auditor and text fallback, **1M tokens per request**, about four full 1M sequences in the KV pool, fair prefill scheduling |
| DGX Spark, standby | Inkling 2 Mini · Mistral 5 Nano · Qwen3.8 Flash-Next | kept with images, scripts and configurations; not routed |
| **M4 Max** | Codex, Claude Code, Hermes, Qwen Code, Coderplus; four embedders, two rerankers, speech on demand | the agent host, and a small inference box |
| **Gateway iMac** | MCP concentrator plus one MCP server per Apple-side application | the bridge into the Apple ecosystem |
| **Kubernetes** (three nodes) | LLM gateway, tool gateway, Keycloak, Temporal, NATS, n8n, [dmsLogics](stack/2-apps-and-data/dmslogics.md) (the document system), Bookmarks, CRM, registry, secrets, backup | everything that should be declarative |

Nothing above the gateway names a model. Clients call a function (`local-main`, `local-review`, `local-judge`, …); if
the box behind a strict function is down, the answer is an honest error, not a different model in the judge's chair.

## The map: one directory per level

The building is the table of contents. Each level has a page that describes **what runs now**, with its own drawing.

| Height | Level | What you find there |
|---|---|---|
| 3 | [**Agents and tools**](stack/3-agents-and-tools/README.md) | the agents on the M4 Max, [Hermes](stack/3-agents-and-tools/hermes.md) with its carry-patch line, [memory and context](stack/3-agents-and-tools/memory-and-context.md) (ByteRover memory, skill and tool lookup, lesson store), [Coderplus](stack/3-agents-and-tools/coderplus.md) |
| 2 | [**Apps and data**](stack/2-apps-and-data/README.md) | [dmsLogics](stack/2-apps-and-data/dmslogics.md) (document management with an electronic case file; fax, post and e-mail; CRM sync; retrieval; a full MCP tool set), Bookmarks, [Moneystar](stack/2-apps-and-data/moneystar.md), the [legal-source adapter](stack/2-apps-and-data/legal-sources.md), [knowledge adapters](stack/2-apps-and-data/knowledge-adapters.md) |
| 1 | [**Inference**](stack/1-inference/README.md) | [models](stack/1-inference/models.md), the recipes for [Qwen4 on the RTX](stack/1-inference/qwen4-on-the-rtx-5090.md) and [Glimmer 1.5 on the Spark](stack/1-inference/glimmer-15-on-the-spark.md), [standby models](stack/1-inference/standby-models.md), [gateways](stack/1-inference/gateways.md), [model supply](stack/1-inference/model-supply.md) |
| 1 | [**Platform services**](stack/1-platform-services/README.md) | tool gateway, identity, Temporal, NATS, n8n, shared stores, the [tool path](stack/1-platform-services/tool-path.md) to the Mac, [durable execution](stack/1-platform-services/durable-execution.md) |
| 0 | [**Infrastructure**](stack/0-infrastructure/README.md) | network, [hardware](stack/0-infrastructure/hardware.md), cluster foundations, GitOps, and the [backup chain](stack/0-infrastructure/backup.md) to offsite object storage |
| → | [**Roadmap 2027**](stack/roadmap-2027.md) | multi-user first, NATS as the backbone between agents, then autonomy; local and cloud; engines |

## Three things worth your time

**Inference.** One 32 GB card went from a 342k-token KV pool to 860k tokens per request with vision, and the Spark
serves a dense 30B model with a 1M-token window. The weights fit either way; the cache decides what a card can serve.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/charts/rtx-context-dark.svg">
  <img alt="Bar chart: tokens the RTX 5090 holds in its KV cache by milestone. August, Qwen3.8 AQUA with 24 GB weights: 342,604. August, a 20 GB artifact: 477,569. October, GridBook 13 GB with NVFP4 KV: 765,668. December, Qwen4 in our own NVFP4 build with vision: 860,160 per request; text only: about 992,000." src="assets/charts/rtx-context-light.svg" width="100%">
</picture>

→ [Inference](stack/1-inference/README.md) · [findings, newest first](notebook/FINDINGS.md)

**Infrastructure.** A small cluster run like a real one: GitOps, admission policies that refuse to delete storage, a
registry whose images are scanned by two engines through an adapter of my own, and a backup chain whose last stage cannot be deleted for thirty days, each
stage watched from outside the cluster.

→ [Infrastructure](stack/0-infrastructure/README.md) · [the backup chain](stack/0-infrastructure/backup.md)

**Agents.** Several hundred tools and hundreds of skills are reachable without putting their schemas into the prompt; the agent's
memory is a local, curated tree; the developer harness keeps lessons from its own runs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/charts/tool-context-dark.svg">
  <img alt="Bar chart: tokens of the prompt spent on tool definitions in Hermes. Every schema in the prompt, several hundred tools: roughly a quarter of a million tokens. With tool lookup, three bridge tools plus a listing: a few thousand tokens. Beside it: about 98 percent of the tool-schema cost removed, hundreds of skills indexed, thousands of files in the local memory tree." src="assets/charts/tool-context-light.svg" width="100%">
</picture>

→ [Agents and tools](stack/3-agents-and-tools/README.md) · [memory and context](stack/3-agents-and-tools/memory-and-context.md)

## How the repository is organised

| Directory | Holds | Rule |
|---|---|---|
| [`stack/`](stack/README.md) | **the state**: what runs now, one directory per level | rewritten when the state changes |
| [`notebook/`](notebook/README.md) | **the record**: dated chapters by month, [findings](notebook/FINDINGS.md), [changelog](notebook/CHANGELOG.md), [upstream contributions](notebook/upstream-contributions.md) | only ever added to |
| [`evidence/`](evidence/README.md) | raw results as measured, model-free probes, evaluation suites and build scripts | never edited after the fact |
| [`containers/`](containers/README.md) | images with serve commands | reference material with a stated date |
| [`archive/`](archive/README.md) | superseded recipes, node profiles, model pages and the September 2026 Kubernetes manifests ([`archive/deploy/`](archive/deploy/README.md)), each with a banner | kept because other pages and model cards cite them |
| [`assets/`](assets/README.md) | every figure, generated from code, light and dark | a build fails if a label is clipped or overlaps |

The folders of the earlier layout (`notes/`, `recipes/`, `nodes/`, `models/`, `harness/`, `platform/`, `articles/`,
`chronicle/`, `deploy/`, `results/`, `probes/`, `scripts/`) hold one-line redirects only, so that old links keep working.

If you own a 5090 or a Spark, start with [the two recipes](stack/1-inference/README.md#the-two-recipes-in-production).
If you build agents, start with [the tool path](stack/1-platform-services/tool-path.md) and
[memory and context](stack/3-agents-and-tools/memory-and-context.md). If you care about method, read
[how a verdict is reached](stack/1-inference/README.md#method) and then any chapter in the [notebook](notebook/README.md).

## Public companions

| Repository | What |
|---|---|
| [harness-gateway](https://github.com/TechPrototyper/harness-gateway) | the small gateway in front of the LLM proxy (Apache-2.0) |
| [mac-mcp-gateway](https://github.com/TechPrototyper/mac-mcp-gateway) | a spare Mac as a remote MCP gateway: concentrator plus app servers |
| [hermes-agent](https://github.com/TechPrototyper/hermes-agent) | fork of the Hermes agent with a maintained carry-patch line |
| [Hugging Face: TechPrototyper](https://huggingface.co/TechPrototyper) | the published builds and the [Glimmer 1.5 refusal-clamp adapter](https://huggingface.co/TechPrototyper/glimmer15-urtq5-refusal-clamp-adapter) |

## Credits

This lab stands on other people's work: the [vLLM](https://github.com/vllm-project/vllm),
[SGLang](https://github.com/sgl-project/sglang) and [FlashInfer](https://github.com/flashinfer-ai/flashinfer) projects;
Rob Tand's [PrismaQuant](https://github.com/RobTand/prismaquant) and [GridBook](https://github.com/RobTand/gridbook);
Meta for Glimmer 1.5 and the DFlash-2 drafter; the Qwen team; p-e-w's [Heretic](https://github.com/p-e-w/heretic) and
[OpenUncensored](https://huggingface.co/OpenUncensored) for the refusal-direction work;
[agentgateway](https://github.com/agentgateway/agentgateway), [LiteLLM](https://github.com/BerriAI/litellm),
[Temporal](https://github.com/temporalio/temporal), [Hermes](https://github.com/NousResearch/hermes-agent) and the
community overlays that make the Spark a serving machine at all. What I gave back is listed in
[upstream contributions](notebook/upstream-contributions.md).

---

*Personal research project, run on my own time and hardware; unrelated to my day job. Research only: nothing here is a
product or a recommendation for production use. Licensed Apache-2.0.*
