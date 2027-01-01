# Deploy — reference manifests

> **Archived 2027-01-01. Reference extract, state of September 2026.** The objects show how the serving line was wired then: the power-cap gate, the engine switch, the memory safety net, the two-tier gateway with its callbacks. The model named in `node-a/` is the GridBook line of that time; today's models and functions are described in [`stack/1-inference/`](../../stack/1-inference/README.md). The identity chain in `identity/` runs on the earlier API-management gateway, which is being replaced by agentgateway ([platform services](../../stack/1-platform-services/README.md)).

The lab's production serving line, as Kubernetes objects. Everything in
[`archive/node-profiles/`](../node-profiles/), [`archive/recipes/`](../recipes/) and
[`containers/`](../../containers/) describes *what* runs and *why*; this
directory is *how it is wired*: the Flux-managed manifests for the RTX 5090
node (`node-a`) and the two-tier inference gateway in front of it and the GB10.

These are extracted from the private GitOps repository that Flux reconciles
against the live cluster — not a mirror of it. The private repo carries dozens
of namespaces, an operational diary in every comment, and the network. This
directory carries one readable reference: the objects that make local
inference production-grade, with the reasoning kept and the diary cut.

## What is generalized

| In the cluster | Here | Why |
|---|---|---|
| Node-local IPs (the GB10, the Jetson, the LoadBalancer VIP) | DNS-style placeholders under `example.internal`; the VIP commented out | network layout is not the point |
| Private registry image tags | the public GHCR tags from [`containers/`](../../containers/) — the same serving line | anyone can pull these |
| Internal domain and CA | `example.internal`, `internal-ca` | yours will differ |
| Secret *names* | kept (`hf-token`, `litellm-secrets`, …) | the pattern matters; no value ever appears |
| Date-stamped operational comments (who flipped what, when) | replaced by the technical rationale | the *why* is reference material; the *when* is the private repo's git log |
| Downstream consumers by name | `downstream-worker` | the backpressure pattern is the point, not the tenant |
| Model names hard-coded in callbacks | env-configurable, same defaults | so the gate is reusable without editing Python |

`node-a` is a neutral label for the RTX node. A `nodeSelector` without a key
is not a reference, so the label is kept; set it to your node's hostname.

## Trust boundary

This is a single-operator LAN. The inference gateway in `inference-gateway/`
is **keyless on purpose**: it is reachable only from inside the cluster
network, and every caller that can reach it has already been admitted
somewhere else. Authentication lives at the two places where an identity
actually enters the system — the gateway (JWT validation against the IdP, now agentgateway) and
the cell identity chain in `identity/`, which turns a token into exactly one
profile. Nothing between those hops and the model server re-checks who is
calling; the model server sees a request, not a person. Keyless-internal is
therefore a scoping decision, not an oversight: the boundary is drawn at the
entrance, and the reference documents where. What a deployment with a
regulated perimeter adds on top of this is spelled out in
[`identity/README.md`](identity/README.md#what-a-regulated-deployment-adds).

## What is deliberately not here

- The other namespaces: identity, storage guardrails, monitoring, the
  document pipelines, the tenants' applications. Those are the cluster, not
  the serving reference.
- Talos machine config, the Flux bootstrap, the vault and secret-operator
  wiring.
- The llama.cpp fallback stack (passive, 0 replicas). The `llm-active`
  switch in `node-a/` shows where it plugs in.
- Anything with a value that should not leave the house. Every file here was
  reviewed line by line for that before it landed.

## Layout

```
deploy/
├── flux-kustomization.yaml     the Flux Kustomization that reconciles this tree
├── kustomization.yaml          → node-a + inference-gateway
├── node-a/                     the RTX 5090 serving line (vLLM on Kubernetes)
├── inference-gateway/          LiteLLM: two boxes, one endpoint, measured routing
└── identity/                   the cell identity chain, verified with a first cell
                                (other namespaces; built alone, not from the root)
```

Apply order is Flux's business (`dependsOn`, `wait: true`). By hand it is
`node-a` first — namespace, PVC, power-cap DaemonSet, serve — then the
gateway. `identity/` lives in the platform's namespaces and is reconciled
by a different Flux Kustomization in the cluster; it is here because the
[platform page](../tracks/agent-platform-2026-08.md) claims the chain works, and a claim
without the objects is what this directory exists to end. Each
subdirectory's README says what every object does and which incident put it
there.
