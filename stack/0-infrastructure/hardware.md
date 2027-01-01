# Hardware: the boxes and their jobs

*State of 2027-01-01. The profiles written while each box was being brought up, with driver history and the
production fleet of the time, are in the [archive](../../archive/node-profiles/).*

| Box | What it is | Job | Why this box |
|---|---|---|---|
| **node-a** | a server with an **RTX 5090** (32 GB), Kubernetes control plane | the primary model, [Qwen4](../1-inference/qwen4-on-the-rtx-5090.md); also ingress and the gateways | fast decode; memory is the bottleneck, so the KV cache decides what it can serve |
| **node-b, node-c** | two 27-inch iMacs from 2014 running Talos Linux | storage workers: replicated volumes, databases, services that need RAM and uptime but no accelerator | twelve-year-old desktops are exactly right for what a GPU node should not do |
| **DGX Spark** | GB10, 128 GB unified memory, not a cluster node | the second model, [Glimmer 1.5](../1-inference/glimmer-15-on-the-spark.md); the research testbed | much memory, slower decode; memory is a budget pinned per service |
| **M4 Max** | a Mac laptop | host of the agents (Codex, Claude Code, Hermes, Qwen Code, Coderplus); four embedders, two rerankers, speech models on demand | the agent host is itself useful for inference |
| **Gateway iMac** | an iMac that stays on macOS | the [MCP concentrator and the app MCP servers](../1-platform-services/tool-path.md) | the Apple ecosystem does not containerize |
| **Jetson Orin Nano** | 8 GB, ARM64 | an **edge-AI test box with no fixed role**; not a cluster node, nothing depends on it | free for experiments with small models on a tiny GPU |

## Two boxes with opposite bottlenecks

| Box | Bottleneck order | Consequence |
|---|---|---|
| RTX 5090 | quality → **memory** → speed | The weights fit either way; the KV cache decides. With 13 GB weights and a 4-bit KV cache it carried a 765k-token pool for a 27B model. With my own 4-bit build of Qwen4 it carries 860k tokens per request, vision included. |
| DGX Spark | quality → **memory discipline** → speed | CUDA allocates only from physically free memory, and container limits do not see it. So memory is pinned per service. Speed comes from speculation: a drafter beside the model. |

Every decision in the notebook follows from this table.

## The 2014 iMacs as Kubernetes workers

Apple's Fusion Drive is a small SSD and a 1 TB disk that macOS presents as one volume. Linux sees two plain disks,
and that is how they are used: the SSD is the system disk, the disk is a data volume for Longhorn. A storage class
with one replica on each machine lets volumes follow pods between the two.

Measured before adopting: sequential writes fall from 149 to 103 MB/s, because synchronous replication hits the
1 GbE link. Reads rise to 197 MB/s, because both replicas serve. The abort criterion was about 50 MB/s, so
replicated is the default.

Fresh Talos 1.13 images hung on Intel Macs at boot
([talos#13579](https://github.com/siderolabs/talos/issues/13579), fixed upstream). That cost the first join attempt.

## Unified memory on the Spark: the safety net that was not there

Three things lined up one afternoon in October. They are worth knowing for anyone who serves on a GB10.

- The out-of-memory killer had been inert for two months, because its swap condition never became true.
- Container memory limits do not count CUDA memory.
- An autostart policy revived a memory-hungry experiment after the reboot.

CUDA allocates from *free* memory, not from *available* memory. The fixes are boring and they hold: kill thresholds
that do not depend on swap, a reserve of free memory, a watchdog instead of autostart for the main engine, and no
restart policy for experiments.

Today one engine runs on the Spark at a time. A guard stops only that engine when free memory or disk runs low, and
never starts one on its own.
Chapter: [off the fork](../../notebook/2026-10/vllm-stock-nightly-migration-2026-10.md#what-went-wrong-on-the-way).
