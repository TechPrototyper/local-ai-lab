# The home lab, exposed

> **Archived 2027-01-01.** This page describes an earlier state of the lab and is kept for reference; it is not updated any more. Current: the [hardware page](../../stack/0-infrastructure/hardware.md). [About the archive](../README.md).

The topology the [node profiles](dgx-spark-gb10.md) live in. Everything at
home hangs off one high-speed switch, and one node is joining from outside
over the WAN. The role split is the interesting part.

```mermaid
graph TB
    CLIENTS["Clients<br/>agent harnesses, laptops, phones"]

    subgraph CLUSTER["Kubernetes cluster — Talos Linux, GitOps via Flux"]
        MAIN["Main node — RTX 5090<br/>control plane · Qwen3.8 GridBook · LiteLLM gateway<br/>(nodes/rtx-5090.md)"]
        I1["iMac 27&quot; (Late 2014) #1<br/>worker · bulk storage"]
        I2["iMac 27&quot; (Late 2014) #2<br/>worker · bulk storage"]
        EDGE["Edge node (rented server)<br/>public ingress · planned"]
    end

    SW(("High-speed<br/>switch"))
    WAN{{"WAN<br/>WireGuard tunnel"}}

    SPARK["DGX Spark — GB10<br/>second model · rotating slot<br/>(nodes/dgx-spark-gb10.md)"]

    MAC["gateway iMac (macOS)<br/>bridge into the Apple ecosystem<br/>(MCP concentrator)"]

    M4["M4 Max Mac<br/>agent host · helper fleet"]

    JETSON["Jetson Orin Nano<br/>edge-AI test box · no fixed role<br/>(nodes/jetson-orin-nano.md)"]

    CLIENTS --> MAIN
    MAIN <--> SW
    I1 <--> SW
    I2 <--> SW
    SW <--> WAN
    WAN <-.-> EDGE
    SW <--> SPARK
    SW <--> MAC
    SW <--> M4
    SW <--> JETSON
```

## How the pieces relate

- **Main node (RTX 5090)** — control plane and the cluster's workhorse: the
  fast second-opinion model with vision, plus the LiteLLM gateway that puts
  all inference backends behind one API, addressed by function ([profile](rtx-5090.md)). Also carries the
  ingress, agentgateway and the multi-user agent gateway.
- **Two iMac workers** — see below.
- **Edge node (planned)** — see below.
- **DGX Spark (GB10)** — the rotating second model (auditor, reviewer, judge), alone on the
  box since 2026-11-02, and the research testbed ([profile](dgx-spark-gb10.md)). Deliberately *not* a
  cluster node: one box, explicit memory budgeting, no scheduler moving
  things mid-benchmark.
- **Gateway iMac** — the bridge into the Apple ecosystem: exposes Mail, Calendar,
  Notes & Co. to agents via MCP
  ([mac-mcp-gateway](https://github.com/TechPrototyper/mac-mcp-gateway)),
  so cluster-side agents can act on Apple-side data without anything Apple
  running in the cluster. It is an iMac of its own that runs macOS (launchd
  services, Time Machine), not one of the two Talos workers below, and it never
  becomes a Talos node.
- **M4 Max Mac** — the agent host (Codex, Claude Code, Hermes, Qwen Code,
  Coderplus). Since 2026-11-02 it also serves the helper fleet (embedders,
  rerankers, Whisper) behind the gateway, loaded on demand
  ([note](../../notebook/2026-11/functional-routing-and-reviewer-search-2026-11.md)).
- **Jetson Orin Nano** — an edge-AI test box with no fixed role. It is not a
  cluster node: it is a plain machine on the LAN, free for experiments with
  small models on a tiny GPU. It served the two embedders until they moved to
  the M4 Max on 2026-11-02; since then nothing in the cluster depends on it
  ([profile](jetson-orin-nano.md)).
- **High-speed switch** — the reason two-stage retrieval (embed on one box,
  rerank on another) is latency-free in practice.

## Two iMacs from 2014 as Kubernetes workers

Two 27" iMacs bought new in late 2014 (Core i5-4690, 32 GB RAM, 1 GbE) now
run Talos Linux as cluster workers. Twelve-year-old desktops are not what
anyone pictures in an AI lab. They are exactly right for the jobs a GPU node
shouldn't do: storage, backups, and services that need RAM and uptime but
no accelerator.

- **Fusion Drive, decoupled.** Apple's Fusion Drive is a ~121 GB SSD and a
  1 TB HDD presented as one volume by macOS. Linux sees two plain disks, and
  that is how they're used:
  - **SSD:** the Talos system disk.
  - **HDD:** a separate data volume (a Talos `UserVolume`) for Longhorn.
- **Replicated bulk storage, measured before adopting.** A Longhorn class
  with one replica on each iMac's HDD lets volumes follow pods between the
  two machines.
  - **Cost:** sequential writes drop from 149 to 103 MB/s. Synchronous
    replication hits the 1 GbE link, not the disk.
  - **Bonus:** reads get *faster* (197 MB/s), because both replicas serve.
  - **Verdict:** the abort criterion was ~50 MB/s, so replicated is the
    default and single-replica is reserved for large, non-critical data.
- **The boot quirk.** Fresh Talos v1.13 images hang on Intel Macs at boot
  ([siderolabs/talos#13579](https://github.com/siderolabs/talos/issues/13579),
  since closed upstream). It cost the first join attempt in August.
- **Taints and roles** keep GPU workloads off them and storage-heavy, latency-
  tolerant workloads on them. The services don't all need a GPU, and with
  more than one machine, a node outage is no longer a cluster outage.

## An edge node over the WAN (being wired in)

A rented server outside the house joins the cluster as an **edge node**: a
public entry point, so the home connection doesn't have to expose anything
itself. The design, written down before it's done:

- **WireGuard point-to-point** between the main node and the edge node. The
  home side initiates, so it works behind NAT with no inbound port at home,
  and a 25 s keepalive holds the NAT mapping open. UDP 51820, MTU 1420.
- **Cluster networking runs on top of it** (Cilium, VXLAN), so to Kubernetes
  the edge node is just another node, reachable through the tunnel.
- **Tainted `edge`.** Only ingress and edge components schedule there;
  nothing with private data or a GPU in its path.
- **Replaces an earlier reverse-tunnel tool** (a single-purpose TCP tunnel)
  with a plain kernel VPN that any component can use.
- **No third-party mesh service.** The tunnel is ours, end to end.

Status: the configuration exists and is inert; the switch-over is the next
infrastructure step.

---

The pattern in one sentence: **Kubernetes for everything that should be
declarative and multi-user — now across old desktops and a node outside the
house; bare Docker for the one box where memory layout is the experiment; a
bridge host for the ecosystem that won't containerize.**
