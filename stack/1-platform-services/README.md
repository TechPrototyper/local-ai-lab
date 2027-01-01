# Height 1 · Platform services

*Services without content of their own, used by apps and agents: the tool gateway, identity, durable execution, the
message bus, automation, shared stores. They stand beside inference, not above it: neither calls the other.
State of 2027-01-01.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-1-platform-services-dark.svg">
  <img alt="The platform services wing: Keycloak as the one identity provider, Temporal for durable execution, n8n for glue automation, tool discovery, shared stores (Postgres, a vector database, an object store), a NATS JetStream bus that runs today and is drawn with a dashed outline for its planned role as the backbone between agents, and agentgateway as the tool gateway. A bridge leads from the tool gateway to the gateway iMac, a tower with the MCP concentrator on top and ten app MCP servers below: Calendar and Reminders, Mail, Messages, Photos, iCloud Drive, OmniFocus, DEVONthink, a bookkeeping bridge, Moneystar and a link feed." src="../../assets/diagrams/level-1-platform-services-light.svg" width="100%">
</picture>

## On this level

| Page | What |
|---|---|
| this page | the services and what each one does for apps and agents |
| [The tool path](tool-path.md) | three layers to reach a tool: tool gateway → concentrator → app server |
| [Durable execution](durable-execution.md) | the design principle for processing chains, and its implementation status |

## The services

| Service | Job | State |
|---|---|---|
| [agentgateway](https://github.com/agentgateway/agentgateway) | **the tool gateway**: every agent reaches its tools through it. MCP federation by path, stateful sessions, an access log with agent and correlation id | runs; 20 routes |
| [Keycloak](https://github.com/keycloak/keycloak) | the one identity provider: people, services, one service account per agent | runs; signs people into n8n and the file cloud |
| [Temporal](https://github.com/temporalio/temporal) | durable execution: the document pipeline runs as workflows | runs; about 3,800 workflow runs in three days |
| [NATS](https://github.com/nats-io/nats-server) JetStream | message bus | runs, nearly idle; planned as the backbone between agents |
| [n8n](https://github.com/n8n-io/n8n) | glue automation, with a single-sign-on hook of my own | runs; 13 workflows |
| Shared stores | Postgres, a vector database, an object store | run |
| Tool discovery | search over a vector collection of tool descriptions | runs |

## The tool gateway

Agents reach their tools through agentgateway (Apache-2.0, Linux Foundation), running standalone with a flat,
hot-reloaded configuration. It is **taking over** from an API-management gateway that is being replaced: all MCP
traffic runs through agentgateway since December 2026, and moving the identity chain onto it is work in progress.

What it does today: MCP federation by path namespacing (`/mcp/<collection>`), stateful sessions, fail-closed
behaviour, SSE keep-alive, a JSON access log with tool arguments and a correlation id, and a default-deny network
policy around it. A second listener proxies one cloud API with a path allowlist and an audit log.

Why it won against fourteen other projects, and the keep-alive switch I contributed upstream
([#3393](https://github.com/agentgateway/agentgateway/pull/3393), merged), is in
[the selection chapter](../../notebook/2026-09/mcp-gateway-selection-2026-09.md).
The path from the gateway to a Mac application has [its own page](tool-path.md).

## Identity and access

Keycloak is the single source of identity: one realm for people and services, a per-user claim that selects an
agent's profile, and a service account per agent. Identity has no floor of its own in the building. It is a chain:

| Step | Where | Today |
|---|---|---|
| A person or service gets a token | Keycloak | runs |
| The token selects the agent profile | gateway → agent | runs for the first cell; moving onto agentgateway |
| Per-tool rules and rate limits | tool gateway | part of the security concept, being added |
| Person in the path equals person in the token | Mac routes on the concentrator | planned ([roadmap](../roadmap-2027.md#multi-user-first)) |
| Allowlist per client | LLM gateway | planned |

**Cells.** The multi-user model is decided: a *cell* is one specialist agent acting for one user, realized as one
Hermes profile on one multiplexing gateway. Who is acting lives in the token, not in a registry. Adding a user adds
data, not infrastructure. Each cell has its own service account whose scopes are the user's grants intersected with
the specialist's profile. The first cell has run end to end since August 2026.

## Temporal

Temporal (Postgres-backed) runs the [document pipeline](../2-apps-and-data/README.md#dmslogics-one-document-system-several-channels):
intake, duplicate check, OCR ensemble, entity resolution, embedding as a child workflow, rules for cases and
deadlines. All workers poll, there is no backlog.

The [durable-execution principle](durable-execution.md) is written down and decided: every chain is a workflow,
retries are unbounded with backoff, permanent errors park and wait for a signal, task queues act as semaphores per
resource. **Implementation status: not yet.** The pipeline still uses bounded retries. The line stands here so that
nobody reads the principle as a description of what runs.

## The message bus: deployed, nearly idle, with a plan

A NATS JetStream cluster with five streams has been deployed since June 2026. Honest status: **one stream carries
traffic**, the liveness heartbeats of an agent registry (about 1,400 messages). The other four hold nothing and have
no consumers. Workflows run on Temporal, not on the bus.

The plan for 2027 gives it a role: the backbone for asynchronous traffic between agents and services, with one rule.
**NATS is transport, never the truth.** Long-running state lives in Temporal; a bridge turns messages into workflow
starts and signals. → [Roadmap](../roadmap-2027.md#the-bus-between-agents)

## n8n with single sign-on

n8n runs the stock image, pinned by digest. Single sign-on is not in the community edition, so a small server-side
hook does an OIDC authorization-code login against Keycloak and then issues n8n's ordinary session cookie. It
matches by e-mail and creates unknown users as plain members. It uses only documented extension points plus the OIDC
client library already inside the image, and never touches licence checks. The hook calls internal modules and has
broken on upgrades before.

I will publish this as a **recipe**, not as an image: the hook, the preload patch and the init-container snippet,
pointing at the upstream image. n8n's [Sustainable Use License](https://docs.n8n.io/sustainable-use-license/) is the
reason: redistributing a modified image is not the same as sharing a recipe.

## Next

Multi-user first, then the bus, then autonomy: the order and the exit criteria are in the
[roadmap](../roadmap-2027.md).
