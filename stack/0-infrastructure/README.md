# Infrastructure: cluster, model supply, identity

*The plumbing that makes the rest repeatable. Private homelab; state of 2026-12-31. The topology is in
[`nodes/homelab.md`](../../archive/node-profiles/homelab.md), the serving objects in [`deploy/`](../../deploy/).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-0-infrastructure-dark.svg">
  <img alt="Ground floor: the Internet, an outer router and firewall, a transfer zone, an inner router and firewall, and the isolated lab zone. Inside, a Kubernetes cluster with node-a (RTX 5090, control plane) and two storage workers, and on the same switch the DGX Spark, the M4 Max laptop and the gateway iMac." src="../../assets/diagrams/level-0-infrastructure-light.svg" width="100%">
</picture>

*Ground floor. One isolated lab network: from the Internet through an outer router and firewall into a transfer
zone, through an inner pair into the lab zone, with no inbound path. Inside, the three-node cluster (node-a carries
the RTX 5090 and the control plane, node-b and node-c hold the replicated volumes) and, on the same switch, the
DGX Spark, the M4 Max that hosts the agents, and the gateway iMac that hosts the Apple-side MCP servers.*

## The cluster

A small Kubernetes cluster on [Talos Linux](https://github.com/siderolabs/talos), reconciled by
[Flux](https://github.com/fluxcd/flux2) from a private GitOps repository, with
[Longhorn](https://github.com/longhorn/longhorn) volumes, the
[external-secrets operator](https://github.com/external-secrets/external-secrets) for secrets and
[Traefik](https://github.com/traefik/traefik) as ingress. The RTX 5090 sits in the main node; the DGX Spark is
deliberately not a cluster node (explicit memory budgets, no scheduler moving things mid-benchmark). A Jetson Orin Nano
is a free **edge-AI test box** on the LAN with no fixed job in the cluster. A change to
the lab is a merge request; the `deploy/` directory is a sanitized extract of that repository.

## Model supply: olah and olah-local

Two components make model files a managed supply chain instead of "whatever was downloaded last".

**olah, a Hugging Face pull-through mirror.** [olah](https://github.com/vtuber-plan/olah) (MIT) runs in the cluster
with a small patch for offline operation (it checked Hugging Face's reachability before serving cached content, so a
dead upstream turned a cache hit into a 504). Clients set `HF_ENDPOINT`, the first pull fills a 256 GiB volume, later
pulls come from the house. Pre-warming on 7 December loaded 150 GB in twelve repositories, sequentially and paced,
because parallel snapshot downloads ran into HF's rate limits.

**olah-local, an immutable store for our own builds.** A second olah instance, offline, with no token and no egress,
is addressed by path prefix at the same hostname. Our own quantized builds and the third-party models that must
stay rebuildable go in through an import job: each file is accepted only if size and SHA-256 match a reference
manifest, then read back and compared again. Repositories are immutable and dated (`local/<name>-<date>`, one tag per
import, the card and checksum list on the branch). Serving boxes pull from it with the normal Hugging Face tooling
and check the sums. What went wrong on the way is useful to anyone building the same:

- the image had no `git`: olah died at import, 68 restarts in five and a half hours;
- `SSL_CERT_FILE` replaces the trust store and breaks TLS to Hugging Face: use a combined bundle;
- behind a TLS-terminating proxy uvicorn ignores `X-Forwarded-Proto` and redirects to plain HTTP: set the
  forwarded-allow list;
- olah 0.5.1 reads whole LFS objects into memory and returns 500 for the root tree: patched in the local instance;
- no HTTP range support on the local mirror, so an interrupted file restarts from zero;
- one commit is one copy on disk: two revisions cost twice the space.

Open: a backup target for the local store, and merging the local instance's manifests into the main branch.

## Identity: Keycloak

[Keycloak](https://github.com/keycloak/keycloak) is the one identity provider: a single realm for people and
services, a per-user claim (`hermes_user`) that selects an agent's profile, per-agent service accounts. It signs
people into n8n and the file cloud. Planned: a Postgres backend, a declarative realm and a grants-to-Keycloak sync, so
that the realm is rebuilt from Git.

## n8n with single sign-on

[n8n](https://github.com/n8n-io/n8n) runs the stock image, pinned by digest. Single sign-on is not in the community
edition, so I wrote a small server-side hook that does an OIDC authorization-code login against Keycloak and then
issues n8n's ordinary session cookie, matching by e-mail and creating unknown users as plain members. It uses only
documented extension points (an external hook file) plus the OIDC client library already inside the image, and
never touches licence checks. Two more patches: a stall-timeout override for slow local models, and a task-runner
image with extra libraries behind a network policy. The hook calls internal n8n modules and has broken on upgrades
before.

I will publish this as a **recipe**, not as an image: the hook, the preload patch and the init-container
snippet, pointing at the upstream image. n8n's [Sustainable Use License](https://docs.n8n.io/sustainable-use-license/)
is the reason: redistributing a modified image is not the same as sharing a recipe, and I would rather not guess.

## Multi-user plan

The model is decided: a **cell** is one specialist agent acting for one user, realized as one Hermes profile on one
multiplexing gateway. Who is acting lives in the token, not in a registry; adding a user adds data, not
infrastructure; each cell has its own service account whose scopes are the user's grants intersected with the
specialist's profile. The first cell has run end to end since August.

What 2027 adds is the **Apple data plane for several people** (the app servers on the gateway iMac in the [agent layer](../3-agents-and-tools/README.md)):
one proxy port per macOS user session, the gateway checks that the path's person matches the token claim and
answers 403 otherwise, and swaps the user token for the upstream token. Rules agreed so far: tokens are valid per
request until expiry, streams close at expiry, access tokens live at most ten minutes, some household members get read-only
calendar access, a small pilot with a few household users comes first.

Next steps, in order: (1) authentication on the Mac routes, (2) per-user proxies, (3) routes per
person on agentgateway, (4) per-person agent profiles, (5) an inference allowlist per client, (6) Keycloak on
Postgres with a recovery plan, (7) acceptance gates. Roles and rights across all cluster services are the main
theme of the next release.
