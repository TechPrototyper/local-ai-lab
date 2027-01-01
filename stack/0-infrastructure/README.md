# Height 0 · Infrastructure

*Hardware, the isolated network, and the cluster foundations everything else stands on. State of 2027-01-01. Private
homelab; no addresses, hostnames or product names of network gear appear here, by design.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-0-infrastructure-dark.svg">
  <img alt="Ground floor: one isolated lab network behind an outer and an inner router and firewall pair with a transfer zone between them. In the lab zone the DGX Spark, the M4 Max, a three-node Kubernetes cluster on a plinth labelled cluster foundations (node-a with the RTX 5090, node-b and node-c as storage workers, a second disk for local backup copies), a Jetson Orin Nano as a free edge-AI test box and the gateway iMac. A dashed arrow leaves the cluster through both firewalls to an offsite object store: the backup, outbound only." src="../../assets/diagrams/level-0-infrastructure-light.svg" width="100%">
</picture>

## On this level

| Page | What |
|---|---|
| this page | the network, the cluster foundations, how a change lands |
| [Hardware](hardware.md) | the boxes and why each has the job it has |
| [Backup](backup.md) | the chain from a volume to an immutable offsite copy, and how each stage is checked |

## The network in one paragraph

One isolated lab network. From the Internet, traffic passes an outer router and firewall into a transfer zone and an
inner router and firewall into the lab zone. There is **no inbound path**: nothing in the lab is reachable from
outside. What leaves is outbound only: model pulls through the [model mirror](../1-inference/model-supply.md) and the
[offsite backup](backup.md). Every box hangs off one switch, which is why embedding on one machine and reranking on
another costs no latency worth measuring.

## Cluster foundations

The plinth under the three nodes: services nobody calls for their own sake, and when one fails everything stops.

| Function | What runs | Worth knowing |
|---|---|---|
| OS and orchestration | [Talos Linux](https://github.com/siderolabs/talos), Kubernetes, three nodes | immutable hosts, no SSH; two of the nodes are 2014 iMacs ([hardware](hardware.md)) |
| GitOps | [Flux](https://github.com/fluxcd/flux2) from one private repository, trunk only | 38 Flux kustomizations, 21 Helm releases; a change to the lab is a merge request |
| Networking | [Cilium](https://github.com/cilium/cilium) replacing kube-proxy, a load balancer, [Traefik](https://github.com/traefik/traefik) as ingress | network policies per namespace; default-deny where tools and labs live |
| Storage | [Longhorn](https://github.com/longhorn/longhorn) on five disks; a three-replica class across all nodes for databases that must move | replication measured before adopting: writes 149 → 103 MB/s over 1 GbE, reads faster |
| Databases and stores | [CloudNativePG](https://github.com/cloudnative-pg/cloudnative-pg) for Postgres, a vector database, an object store | used by apps and platform services alike |
| Secrets | [Vault](https://github.com/hashicorp/vault) behind the [external-secrets operator](https://github.com/external-secrets/external-secrets) | 31 external secrets; every backup stage has its own path and key |
| Certificates | [cert-manager](https://github.com/cert-manager/cert-manager) with an internal CA | 47 certificates, renewed automatically |
| Registry and builds | [Harbor](https://github.com/goharbor/harbor); images built in the cluster with Kaniko jobs | every project scanned on push by two engines through an adapter of my own |
| Observability | VictoriaMetrics, VictoriaLogs, Grafana | dashboards for GPU, certificates and the inference fleet |
| Backup | Longhorn backups, database dumps, a WAL stream, etcd snapshots | [its own page](backup.md) |

## Four mechanisms I would build again

**Storage cannot be deleted by accident.** Nine fail-closed admission policies refuse `DELETE` on volume claims,
volumes, storage classes and the storage system's own resources. They enforce the retain policy and lock automatic
orphan cleanup off. The only way past is a short-lived break-glass group with a written checklist that includes a
verified restore. The policies exist because GitOps pruning and storage are a dangerous pair; for the same reason
the deletion policy of the GitOps source is "orphan".

**Experiments are directories, not branches.** Switching an experiment on is a one-line addition to the parent
kustomization. Suspending the reconciler as a switch is not allowed. Branches are short-lived vehicles for a merge
request. CI validates the storage invariants in an ephemeral cluster and refuses commits without an authorship
trailer.

**The GPU is power-capped at boot.** A small daemon sets the limit on every start, below the value at which fast
load transients tripped the power supply's protection. A "driver crash" that is really a power event is not
something to debug twice.

**One scanner report from two engines.** The registry allows one scanner per project. An adapter merges two
vulnerability scanners into one report, so a finding from either is visible on every image.

## Guards

An hourly **night watch** collects the verdicts of the other watchdogs. A local model grades them against a casebook
of sixteen known patterns, and a second model writes the message. The night watch has eyes and a mouth and,
deliberately, no hands: it cannot change anything.

Two lessons went into it. The grader once invented numbers, so any number in its reasoning that does not appear in
the finding is now marked. And a job that reports "complete" has proven nothing, which is the whole idea behind the
[backup checks](backup.md#how-each-stage-is-checked).

## What is outside the cluster, and why

- The **DGX Spark** is deliberately not a node: one box, one engine, explicit memory budgets, no scheduler moving
  things in the middle of a benchmark.
- The **M4 Max** hosts the agents.
- The **gateway iMac** runs macOS because the Apple-side MCP servers need it.
- The **Jetson Orin Nano** is a free edge-AI test box with no fixed role.

Details: [hardware](hardware.md). The Kubernetes objects of the serving line, as of September 2026, are in [`archive/deploy/`](../../archive/deploy/README.md).

## Next

- An edge node outside the house, joining over a WireGuard tunnel that the home side initiates (configuration
  written, inert).
- etcd and secret-store snapshots offsite, and a restore probe per backup stage.
- An out-of-band controller that watches the inference boxes from outside their own failure domain.

The order is in the [roadmap](../roadmap-2027.md#infrastructure).
