# local-ai-lab

**A private research lab, from inference upwards.** Making local AI *measurably* excellent on hardware people
actually own, and then building what grows on top of it: a gateway that turns boxes into functions, an agent layer
that works on my own material, and the plumbing to run it for more than one person. Everything here is spare-time
research on my own machines, in my own time, with no work data; it is a notebook, not a product.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/stack-overview-dark.svg">
  <img alt="The lab as a three-level building: a ground floor with an isolated network behind two router and firewall pairs, a three-node Kubernetes cluster, the DGX Spark and the M4 Max; level 1 with the inference engines and the LLM gateway; level 2 with agentgateway, the agents and the cluster applications; beside it the gateway iMac as a tower with the MCP concentrator, joined to level 2 by a bridge." src="assets/diagrams/stack-overview-light.svg" width="100%">
</picture>

*The stack as a building: infrastructure on the ground floor, inference on level 1, agents on level 2, and the
gateway iMac with the Apple-side MCP servers as a tower beside it. Dashed means pilot or 2027 plan. One page per
level: [infrastructure](stack/0-infrastructure/README.md), [inference](stack/1-inference/README.md), [agents](stack/3-agents-and-tools/README.md).*

The repository began as one question (what limits a 32 GB card) and became a stack. The map:

```
agent host (Mac)     Codex · Claude Code · Hermes · Qwen Code · Coderplus   ← an M4 Max, also a small inference box
agents and flows     Hermes (own fork) · Coderplus · Temporal · n8n · dmsLogics (document channels)
doors                agentgateway (MCP) · Keycloak · MCP concentrator on a gateway iMac
knowledge            knowledge adapters · MCP servers
inference gateway    LiteLLM (functions, not models) · harness-gateway
apps and data        Moneystar (money management, agent-friendly by design) · dmsLogics · bookmarks · knowledge adapters
engines              RTX 5090 · DGX Spark · Mac helpers      ← the bulk of the measurements
model supply         olah (HF cache) · olah-local (own builds)
```

**→ [The stack, from inference upwards](stack/README.md)** · [Models and recipes](stack/1-inference/models.md) ·
[Gateways](stack/1-inference/gateways.md) · [Agent layer](stack/3-agents-and-tools/README.md) · [Coderplus](stack/3-agents-and-tools/coderplus.md) ·
[Knowledge and flows](stack/2-apps-and-data/README.md) · [Infrastructure](stack/0-infrastructure/README.md) ·
[Outlook 2027](stack/roadmap-2027.md) · **[Chronicle](notebook/README.md)** (chapters, findings, changelog).

## What runs now (2026-12-31)

| Box | Model | Role |
|---|---|---|
| RTX 5090 (32 GB) | **Qwen4-35B-A3B**, our own NVFP4-W4A16 build with a published refusal edit ([HF](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm); the [unedited build](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-vllm)), stock vLLM, NVFP4 KV | the base model since 2026-12-11: agents, code, tools, vision and video, 860,160 tokens per request |
| DGX Spark (GB10, 128 GB) | **Glimmer 1.5**, the second model in production since 2027-01-01 (Inkling 2 Mini, Mistral 5 Nano and Qwen3.8 Flash-Next on standby: kept, not routed) | the second opinion from another model family: auditor and second coder |
| Mac (M4 Max) | host of the agents (Codex, Claude Code, Hermes, Qwen Code, Coderplus); four embedders, two rerankers, speech models when needed | agent host, retrieval and audio |

Clients call a function (`local-main`, `local-review`, `local-judge`, …), not a model; the [gateways](stack/1-inference/gateways.md)
map functions to boxes, and answer with an honest 503 when the box behind a function is being swapped.

## Try it

If you own a 5090 or a Spark, [`containers/stock-nightly/`](containers/stock-nightly/) has the build context and serve
commands, and a ready-made image reproduces the October serve (Qwen3.8-27B GridBook 13 GB, vision, NVFP4 KV, 262k):
`docker run … ghcr.io/techprototyper/vllm-sm12x:sm120-stock-7d0b4e57` →
[copy-paste command](containers/stock-nightly/README.md#quickstart-pull-and-run-rtx-5090-sm120). The Qwen4 serve is
described in [its chapter](notebook/2026-12/qwen4-on-the-5090-2026-12.md) and rebuildable from
[`scripts/qwen4-eval/`](evidence/scripts/qwen4-eval/). The Kubernetes side is in [`deploy/`](deploy/).
Public companions: [harness-gateway](https://github.com/TechPrototyper/harness-gateway),
[mac-mcp-gateway](https://github.com/TechPrototyper/mac-mcp-gateway),
[hermes-agent fork](https://github.com/TechPrototyper/hermes-agent),
[models on Hugging Face](https://huggingface.co/TechPrototyper).

## The framing

Every serving system has one bottleneck that matters most, and the art is to
optimize *that* — not the technology you happen to like:

| Box | Bottleneck order | Consequence |
|---|---|---|
| [**RTX 5090**](archive/node-profiles/rtx-5090.md) (32 GB consumer GPU) | quality → **memory** → speed | The weights fit either way; the KV cache decides what the card can serve. With 13 GB weights and a 4-bit KV cache (NVFP4) it carried a **765k-token pool** for a 27B model; with our own 4-bit build of Qwen4-35B-A3B it carries **860k tokens per request, vision included**. |
| [**DGX Spark / GB10**](archive/node-profiles/dgx-spark-gb10.md) (128 GB unified) | quality → **memory discipline** → speed | Unified memory is shared by the main LLM *and* a fleet of embedders, rerankers and transcribers. CUDA allocates only from physically free memory, and cgroup caps don't see it. So memory is a budget, pinned per service, not left to `gpu-memory-utilization`: Inkling 2 Mini's 1M-token serve takes 103 of the 121.6 GiB Linux sees and leaves 11.5. Speed comes from speculation: the model's own MTP head (n=4) for Flash-Next, a small separate drafter for Inkling. |


## Method

Measure, then believe. Screening at n=250 is triage only (±2.7 pp on GSM8K);
verdicts take the full n=1319 split and paired statistics. Mechanisms get
model-free kernel round-trips so they stand independent of any benchmark.
When a result kills a nice idea, the idea stays dead and the numbers stay up.


## Next up

The working set, updated 2026-12-31. Items graduate into the [findings](notebook/FINDINGS.md) when the numbers
are in.

- **Glimmer 1.5 on the Spark.** Chapter written: carrier, drafter, refusal steering and the tempo regression with its
  fix. Open: the 256K to 1M window, German drafter, publication of the adapter package.
  [The chapter](notebook/2026-12/glimmer-15-on-the-spark-2026-12-31.md).
- **A capability suite for the second model** (German, tool-call chains, deep reasoning, reverse engineering):
  dry run only so far.
- **Coderplus siblings** on a shared core, after the pair comparison; a central lesson store with confidentiality
  scopes. [Coderplus](stack/3-agents-and-tools/coderplus.md#next).
- **The gateway on real data.** Injection through the gateway, calibration of the redundancy and loop thresholds,
  PII recall on real text; a router that learns category → model.
- **A drafter for German prose.** Speculation acceptance is weakest on German text on every model we tried.
- **Multi-user.** Authentication on the Mac routes first, then per-user proxies and agent profiles on
  agentgateway. [Plan](stack/0-infrastructure/README.md#multi-user-plan).
- **Dense closed book vs sparse with a library**; **bookmarks as a dated knowledge source**; **perplexity and KL of
  the Qwen4 build against BF16**; **retrieval recall** (dense vectors for Wikipedia first).

Closed since 2026-12-06: MTP on Qwen4 (measured, stays off); the Flash-Next coder run; Inkling on the Spark; a first
run of the gateway against a real model; Mistral 5 Nano on the Spark (evaluated, not promoted); pair comparison v2.

## Layout

- **[`stack/`](stack/)**: the map of the whole stack, one page per layer
- **[`chronicle/`](notebook/)**: chapters, findings and changelog, only ever added to
- **`harness/`**, **`platform/`**: the harness-engineering and agent-platform tracks (Hermes carry patches, the MCP
  gateway note)
- **`deploy/`**: the serving line and the identity chain as Kubernetes objects
- **`models/`**: one background page per model-and-config state (the page a model card links to)
- **`nodes/`**: the machines: production setup, model selection, what each box does besides research
- **`probes/`**: model-free kernel round-trip studies
- **`results/`**: raw JSON exactly as measured
- **`benchmarks/`**, **`recipes/`**, **`scripts/`**, **`containers/`**: end-to-end benchmarks, serving recipes, suites
  and build scripts, images
- **`notes/`**: findings and decisions that are not a probe, benchmark or recipe on their own
- **`articles/`**: short reads with figures

## Context

Kernel and serving work this builds on: FlashInfer sm12x kernels
([flashinfer#3684](https://github.com/flashinfer-ai/flashinfer/pull/3684),
[FI PR 5189](https://github.com/flashinfer-ai/flashinfer/pull/5189)),
vLLM consumer-Blackwell NVFP4-KV enablement
([vllm#46329](https://github.com/vllm-project/vllm/pull/46329), which carried
this lab through the summer, and the merged
[vllm#46963](https://github.com/vllm-project/vllm/pull/46963) it now runs on),
Gemma-4 image spans on FlashInfer ([vllm#46558](https://github.com/vllm-project/vllm/pull/46558)),
Robert Tand's [PrismaQuant](https://github.com/RobTand/prismaquant) and
[GridBook](https://github.com/RobTand/gridbook), p-e-w's
[Heretic](https://github.com/p-e-w/heretic), and the
calibration discussion in
[llm-compressor#2936](https://github.com/vllm-project/llm-compressor/issues/2936).

---

*Personal project, run on my own time and hardware; unrelated to my day job.
Licensed Apache-2.0.*
