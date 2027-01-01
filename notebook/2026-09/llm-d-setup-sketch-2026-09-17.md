# llm-d on a three-box homelab — setup sketch (2026-09-17)

**Status:** sketch, nothing deployed yet. This note fixes the plan before the
first `kubectl apply`, so the eventual result note can be judged against what
was intended. Performance is explicitly *not* the goal of this exercise — the
lab has one GPU per box and no RDMA. The goal is to learn what llm-d's router
does with a heterogeneous fleet, document what maps onto consumer hardware and
what does not, and get real overhead numbers for the one configuration that
does apply here.

## What llm-d is, as of v0.9.0 (2026-08-17)

llm-d is Red Hat/Google/IBM's Kubernetes-native distributed vLLM stack. The
pieces that matter for this lab:

| Component | Version | Role |
|---|---|---|
| llm-d Router (formerly inference-scheduler) | v0.10.0 | the Endpoint Picker (EPP) behind a Gateway API `InferencePool`: prefix-cache-aware and load-aware scoring per request |
| Gateway API + Inference Extension (GAIE) | v1.5.1 / v1.5.0 | the CRDs: `Gateway`, `HTTPRoute`, `InferencePool`, `InferenceObjective` |
| Gateway implementation | agentgateway (preferred standalone), Istio, GKE; kgateway deprecated | the data plane that calls the EPP via ext-proc |
| llm-d-inference-sim | v0.11.2 | a vLLM look-alike: OpenAI API, latency curves, prefix-cache metrics, KV events over ZMQ — no GPU |
| llm-d-kv-cache | v0.9.0 | KV-event indexing for *precise* prefix-cache routing |
| `guides/no-kubernetes-deployment` | — | EPP + Envoy in Docker with a **file-based endpoint list** instead of pod discovery |

Two facts shape everything below:

1. **`InferencePool` selects Pods, only Pods.** There is no "bring your own
   endpoint" in GAIE. A backend outside the cluster (the DGX Spark, the Mac)
   can only join a pool through a proxy Pod, or via the no-Kubernetes path.
2. **agentgateway is llm-d's preferred gateway.** The keep-alive fix this lab
   sent upstream ([agentgateway#3393](https://github.com/agentgateway/agentgateway/pull/3393))
   is therefore already in llm-d's own data plane, and the MCP-gateway
   migration in the cluster ([platform/mcp-gateway.md](mcp-gateway-selection-2026-09.md))
   and this experiment can share one deployment.

## The fleet, honestly

| Box | Arch | Serving today | Kubernetes? |
|---|---|---|---|
| node-a — RTX 5090, 32 GB | sm120 / amd64 | vLLM Qwen3.8-27B NVFP4-KV, GridBook | yes, the single Talos node |
| DGX Spark GB10, 128 GB unified | sm121 / arm64 | vLLM Qwen3.8-27B, `:8010` | no — Docker host, cannot join a Talos cluster |
| Mac M4 Max, 64 GB | Apple Silicon | nothing; kind + Docker Desktop available | only as its own kind cluster |
| CPU (any box) | — | — | as simulator endpoints |

No two boxes share a GPU architecture. There is no RDMA. There is one GPU per
box. That rules out — not "for now", but structurally:

- **Prefill/decode disaggregation** (KV transfer via NIXL between prefill and
  decode workers): needs compatible KV layouts and a fast fabric; sm120 with
  NVFP4 pages and sm121 with the Spark's config do not exchange pages, and
  1 GbE is not a fabric.
- **Wide expert parallelism** (`wide-ep-lws`): 32 GPUs with all-to-all
  interconnect. Not a homelab topic.
- **Tiered / P2P KV cache sharing** across nodes: same fabric problem.

What is left is exactly the part a Forward Deployed Engineer meets at most
customers: **the router**. Which replica gets the request, on what evidence,
and what it costs.

## The plan, in three stages

### Stage 0 — the Mac as a classroom (kind, no GPU, one evening)

Purpose: learn the CRDs and watch the router make decisions, with zero risk
to production.

- Raise Docker Desktop from 3 CPU / 16 GB to 6 CPU / 24 GB (it is a 16-core,
  64 GB machine). `kind create cluster`.
- Install Gateway API v1.5.1 and GAIE v1.5.0 CRDs, agentgateway as the
  `GatewayClass`, llm-d Router v0.10.0 as the EPP.
- One `InferencePool` with **three `llm-d-inference-sim` Pods** (build the Go
  binary for arm64 if the ghcr image is amd64-only — unverified as of today),
  `--mode random`, different latency parameters per pod so the load scorer
  has something to see.
- Drive it with the same replay corpus used for the prefix-cache
  measurements (12.8k-token session, repeated) and read the EPP's decision
  metrics: does the prefix-cache scorer pin a session to one pod, does the
  load scorer move it when that pod is busy, what does `InferenceObjective`
  priority do under saturation.
- **Optional, the "play" item:** a fourth pool member that is a proxy Pod
  (`socat`/`nginx`) forwarding to `host.docker.internal:8000`, where
  [vllm-metal](https://github.com/vllm-project/vllm-metal) (MLX-backed) serves
  a small model on the Mac's GPU. There is no CUDA on Apple Silicon; the
  upstream vLLM macOS build is CPU-only and experimental. vllm-metal is the
  honest way to get a *real* third accelerator into the fleet. The proxy Pod
  must pass `/metrics` through, because the EPP scrapes queue depth and KV
  usage from each endpoint.

Deliverable: a page of "what the router actually does", with the
scorer configuration and one decision trace. This is the part of llm-d that
no amount of reading replaces.

### Stage 1 — node-a for real (experiment path, inert until enabled)

Purpose: the router in front of the production RTX 5090 serve, with a
measured number for what the extra hop costs.

- an `experiments/llm-d/` directory next to the inference manifests in the private GitOps repo,
  inert until one line in the kustomization enables it (the lab's rule 3 for
  experiments). Public reference copy under `deploy/llm-d/` afterwards.
- Gateway API + GAIE CRDs on Talos; agentgateway as the inference
  `Gateway` — Traefik stays the ingress, the new Gateway is internal only.
- `InferencePool` = the existing `vllm-qwen38` Pod (one label added) plus two
  `llm-d-inference-sim` Pods on CPU. CPU requests on node-a are at 99 %, so
  the sim Pods get `100m` each — they are decision fodder, not load.
- Two measurements, same replay corpus, same 30 runs:
  - **TTFT and p99 latency**: direct to the vLLM Service vs. through
    agentgateway + EPP. With a single real endpoint the router cannot make
    the result *better*; the number is the overhead floor.
  - **Session behaviour**: LiteLLM's session-based overflow (see
    `deploy/inference-gateway/`) routes by *conversation*; the EPP routes by
    *request* with prefix-cache affinity. Do the two agree on where a
    session lands? The disagreements are the interesting cases.

Deliverable: a note with the two tables and a sentence whether the router
stays in front of the RTX (probably not — one endpoint) or goes back to
inert.

### Stage 2 — three architectures, one router (the no-Kubernetes path)

Purpose: the configuration that makes this fleet unusual — sm120, sm121 and
Apple Silicon behind one llm-d router — using the mechanism llm-d itself
ships for endpoints that are not Pods.

- `guides/no-kubernetes-deployment`: EPP + Envoy in Docker, endpoints from a
  file of literal addresses. Run it on the Mac (Docker) or on the Spark.
- Endpoint file: node-a vLLM (NodePort or the LiteLLM upstream address), Spark
  `:8010`, Mac vllm-metal `:8000`. Same model family on all three
  where possible (Qwen3.8-27B on the two NVIDIA boxes; whatever fits MLX on
  the Mac — the router does not care, the `InferenceObjective` does).
- Alternative inside the cluster: proxy Pods on node-a for the Spark and the
  Mac, so the pool is a real `InferencePool`. Cleaner to show, uglier to
  explain; do the file-based one first.
- Measure: with real, unequal endpoints the load scorer finally has work.
  Send a mixed workload (short chat + long-context replay) and watch where
  the long sessions go. The Spark should win them (128 GB, 262k context);
  the RTX should win short bursts (GridBook throughput). If the router does
  that on its own evidence, that is the headline. If it needs
  `InferenceObjective` hints to get there, that is the finding.

Deliverable: the comparison against the lab's own two-tier gateway, which
does the same job today with session counting and hand-tuned overflow.
Either llm-d's router replaces it, or the note says precisely why a
per-request scorer is the wrong tool for a two-box overflow problem.

## What this does not claim

- No throughput or cost result transfers to a datacenter. One GPU per box,
  1 GbE, consumer parts — the numbers are about the router, not the fleet.
- The P/D and wide-EP paths are not "not tried"; they are inapplicable here,
  and the note will say so in one line each rather than pretend.
- The Red Hat posting that started this ("Forward Deployed Engineer, AI
  Inference, on the vLLM and llm-d team") is listed Remote-US; this note is
  lab work first and stands on its own either way.

## Sources checked 2026-09-17

- Releases: [llm-d v0.9.0](https://github.com/llm-d/llm-d/releases),
  [llm-d-router v0.10.0](https://github.com/llm-d/llm-d-router/releases),
  [llm-d-inference-sim v0.11.2](https://github.com/llm-d/llm-d-inference-sim/releases/tag/v0.11.2),
  [llm-d-kv-cache v0.9.0](https://github.com/llm-d/llm-d-kv-cache/releases)
- Guides: [guides/](https://github.com/llm-d/llm-d/tree/main/guides) —
  `optimized-baseline`, `pd-disaggregation`, `wide-ep-lws`,
  `no-kubernetes-deployment`
- [InferencePool API](https://gateway-api-inference-extension.sigs.k8s.io/api-types/inferencepool/)
  (selector is Pod labels only)
- [llm-d-infra archived 2026-06-20](https://github.com/llm-d-incubation/llm-d-infra),
  charts folded into the main repo; gateway support list from its README
- Unverified today: arm64 image for the simulator; current state of the vLLM
  macOS CPU page (fetch failed); whether the Red Hat posting is still open.
