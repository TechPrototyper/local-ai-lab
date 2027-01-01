# The edge node: Jetson Orin Nano

> **Archived 2027-01-01.** This page describes an earlier state of the lab and is kept for reference; it is not updated any more. Current: the [hardware page](../../stack/0-infrastructure/hardware.md). [About the archive](../README.md).

> **Status 2026-12-31:** the Jetson is an **edge-AI test box with no fixed role**: not a cluster node, free for
> experiments, and nothing in the cluster depends on it. Both embedders described below moved to a Mac behind the
> same gateway names on 2026-11-02
> ([note](../../notebook/2026-11/functional-routing-and-reviewer-search-2026-11.md)); the page describes the setup until then.

The lab's smallest box — 8 GB, ARM64, JetPack R36 — with a deliberately
narrow job: embeddings, always on, off the main GPUs' budgets.

## The box

- **Jetson Orin Nano (8 GB)**, aarch64, JetPack R36.5. Hangs off the same
  high-speed switch as everything else ([topology](homelab.md)).
- Not a cluster node — like the Spark, it runs bare: two `llama-server`
  instances, GPU-offloaded, nothing else competing for its 8 GB.

## Serving

- **BGE-M3** (F16 GGUF) — dedicated embeddings server, 8k context,
  full GPU offload.
- **nomic-embed-text-v1.5** (F16 GGUF) — second embedder, served from a
  multi-model preset that also keeps **Gemma-4-E4B** loadable as a small
  edge LLM (q4 KV cache on both).

The division of labor this buys: embedding queries never touch the RTX or
the GB10, so retrieval stays warm while the big boxes benchmark, reboot,
or serve at full memory budget. The switch makes the hop free in practice.

## An idea, not a job

The Orin is a candidate platform for an **out-of-band management
tool** — a controller that watches and manages the inference boxes from
*outside* their own failure domain. The lab has had exactly the incidents
that motivate one (PSU transients presenting as driver crashes, earlyoom
loops, a shutdown fired 14 minutes early); a box that never benchmarks is
the right place to put the thing that must survive the benchmark going
wrong. Design and build: not started.
