# The agent layer

*What sits between the model and my own material: the agent, the door in front of the tools, the tools, and a
frank word about the message bus. Private research; state of 2026-12-31.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-2-agentic-dark.svg">
  <img alt="Level 2: agentgateway as the only door, the agents on the M4 Max (Codex, Claude Code, Hermes, Qwen Code, Coderplus), and the cluster applications: Temporal, dmsLogics, Twenty CRM, Keycloak, n8n, the legal-source adapter, knowledge adapters, bookmarks and cluster MCP servers; NATS dashed as a 2027 plan. A bridge leads to the gateway iMac, a tower with the MCP concentrator on top and nine app MCP servers below." src="../../assets/diagrams/level-2-agentic-light.svg" width="100%">
</picture>

*Level 2. agentgateway is the one door; the agents run on the M4 Max and call the inference functions of level 1.
The applications on the level are cluster services. The Apple-side MCP servers live on a second Mac, the gateway
iMac, drawn as a tower beside the stack: the concentrator on top, one app server per plate, joined to the door by a
bridge. NATS is dashed: deployed but nearly idle today, planned as the backbone between agents in 2027.*

## The Mac as the agent host

Most of the agents do not run in the cluster. They run on a Mac, an M4 Max: Codex, Claude Code, Hermes (a launchd
gateway), Qwen Code and Coderplus all live there next to the editor and the files they work on, and call the
inference functions of the [gateway](../1-inference/gateways.md) over the network. The M4 Max is also a small inference box: the
embedders and rerankers that feed the knowledge layer run on it, and in a squeeze so do the speech models. Others
use a Mac mini for this role and live with weak local inference; the point of an M4 Max is that the host is itself
useful for inference. The macOS-only MCP servers described below do not run here: they live on a second Mac, the
**gateway iMac**, which stands next to the cluster on the same lab network. The two Macs are the reason the Apple
ecosystem is reachable at all, and the [concentrator](#the-mac-mcp-stack-three-layers) on the gateway iMac is the
reason that counts as core infrastructure rather than a convenience.

## Hermes, with a carry-patch line

The general-purpose agent is [Hermes](https://github.com/NousResearch/hermes-agent), used heavily every day. My
changes live on a public fork, [TechPrototyper/hermes-agent](https://github.com/TechPrototyper/hermes-agent):
`upstream release + carry patches`, rebased or merged in place on every release. The Azure Foundry provider
landed upstream (the maintainers committed it with my authorship in April 2026). The patch line:

| Patch | What it does | Status |
|---|---|---|
| CP-1 adaptive model routing | content-based choice of model profile; upstream declined it | carried; since 2026-12-09 it leaves the gateway's functional roles (`local-*`) alone |
| CP-2 tool-call brake | caps on identical calls, cycle detection, escalation to steering instead of abort | carried; since 2026-12-09 its refusals ride upstream's own *steer* action |
| CP-3 loop-signal cleanup | reads an out-of-band loop signal from the gateway and collapses repeated turns out of its own history | carried; live end-to-end validation still open |
| CP-4 | build portability (kaniko-compatible chmod) | carried |
| CP-5 skill reconciliation | a real 3-way merge for locally edited bundled skills instead of losing upstream improvements | carried; live merge test still open |
| CP-6 Microsoft Graph e-mail channel | Graph-only mail adapter where IMAP is disabled | carried, live since 2026-08-31 |

Seventeen invariant checks in the update wrapper verify that every patch is still present after an update.
Full story: [`harness/`](../../archive/tracks/harness-engineering-2026-08.md), registry: [`notes/carry-patches-registry.md`](../../notebook/2026-08/carry-patches-registry.md).

Two honest lines. The running Mac gateway is at upstream v1.0.2 plus the patches (merged 2026-12-11); the public
fork was last pushed on 2026-08-31 and is behind. And the cluster pod still runs the pre-consolidation image of
August: the "two image lines" are still two.

## The door: agentgateway

Agents reach their tools through [agentgateway](https://github.com/agentgateway/agentgateway) (Apache-2.0, Linux
Foundation), running standalone with a flat hot-reloaded config. Why it won against fourteen other projects, and
the SSE keep-alive switch I contributed ([#3393](https://github.com/agentgateway/agentgateway/pull/3393), merged),
is in [the MCP gateway note](../../notebook/2026-09/mcp-gateway-selection-2026-09.md).

What it does for us today: **MCP federation by path namespacing** (`/mcp/<collection>`), sixteen collections plus
two more, stateful sessions, `failClosed`, SSE keep-alive, a JSON access log with tool arguments and a
correlation id, a default-deny network policy. A second listener proxies one cloud API with a path allowlist and
an audit log. Authentication, per-tool rules and rate limits are being added as part of the security concept; LLM routing
is the [LiteLLM layer](../1-inference/gateways.md)'s job, not the door's. The identity chain that turns a user token into the right agent
profile is consolidated onto it as well; JWT validation and claim routing are the first step of the [multi-user plan](../0-infrastructure/README.md#multi-user-plan).

## The Mac MCP stack: three layers

Reaching the tools takes three layers, and it helps to keep their jobs apart.

1. **agentgateway (cluster)** is the only door for all agents: routing today, authentication and policies as they
   are added.
2. **The MCP concentrator (on the gateway iMac)** bundles all of that Mac's servers under one address and proxies them. Today it
   is [tbxark/mcp-proxy](https://github.com/TBXark/mcp-proxy) under launchd, started through a small app bundle so
   that macOS privacy permissions (TCC) attach to one identity, health-checked and auto-repaired by a second launch
   agent. It sits behind agentgateway, which now talks to it directly. Together with agentgateway it is a core part of
   the infrastructure and is about to be written into the security concept; access control as a role of the
   concentrator is that target picture, not what it does today. Today it bundles and proxies.
3. **The app servers** are the many individual MCP servers, one per application or data source. Each is a child
   process with AppleScript or file access and no network port of its own, which is why something has to spawn them
   and give them an HTTP face.

The public repo [**mac-mcp-gateway**](https://github.com/TechPrototyper/mac-mcp-gateway) (experimental) contains
layers 2 and 3 as a pattern you can rebuild: the Mac MCP stack, app servers plus concentrator. Properties of the software
worth knowing: routes are registered only at start (a dead child stays `404` until a kick), and there is no health
endpoint of its own; the repo adds a health check with auto-repair, and recommends binding to localhost or putting an
authenticating gateway in front.

### The app servers

On the gateway iMac (layer 3), coupled to personal data and therefore never public as a service:

| Server | Purpose | Upstream |
|---|---|---|
| Calendar and Reminders | events and tasks through EventKit | [FradSer/mcp-server-apple-events](https://github.com/FradSer/mcp-server-apple-events) |
| Mail | search and read mail | [patrickfreyer/apple-mail-mcp](https://github.com/patrickfreyer/apple-mail-mcp) |
| Messages | read and send iMessages | [carterlasalle/mac_messages_mcp](https://github.com/carterlasalle/mac_messages_mcp) |
| Photos | read-only photo library | [maximbilan/photos-macos-mcp](https://github.com/maximbilan/photos-macos-mcp) |
| iCloud Drive | files in a folder tree | [@modelcontextprotocol/server-filesystem](https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem) |
| OmniFocus | task management | [jqlts1/omnifocus-mcp-enhanced](https://github.com/jqlts1/omnifocus-mcp-enhanced) |
| DEVONthink | document and note databases | DEVONthink's own MCP server, behind a small compatibility shim; community alternative [dvcrn/mcp-server-devonthink](https://github.com/dvcrn/mcp-server-devonthink) |
| Bookkeeping bridge | an own MCP server | own code |
| [Moneystar](../2-apps-and-data/moneystar.md) | money management, similar in scope to MoneyMoney but agent-friendly by design: OpenAPI, MCP (69 tools), command line, headless | own code, stdio server used from agent profiles; publication planned |
| Link feed | links from messages into the bookmark pipeline | own code |

In the cluster, next to agentgateway:

| Server | Purpose |
|---|---|
| Document pipeline | search and handle documents in [dmsLogics](../2-apps-and-data/README.md#dmslogics-one-document-system-several-channels) (about 70 tools) |
| Bookmarks | the bookmark and tech-news system |
| GPU glossary | a hybrid-search glossary with link-graph tools |
| FPGA tools | two servers around a vendor FPGA toolchain |
| Geo services | geocoding, routing, tiles |
| Tool discovery | tool RAG: search over a vector collection of tool descriptions |

I treat MCP as plumbing, not a product: 310 tools across thirteen collections in September, reachable all-or-nothing
per collection. That number is the reason per-tool policies are on the list.

## The message bus: deployed, mostly idle

There is a NATS JetStream cluster with five streams, deployed in June 2026 as part of an "agent infrastructure
layer". Honest status on 2026-12-31: **only one stream carries traffic**, liveness heartbeats of an agent
registry (about 1,400 messages in the registry stream); the task, learning, skill and workflow-trigger streams
hold zero messages and have no consumers. Workflows run on Temporal ([knowledge and flows](../2-apps-and-data/README.md)),
not on the bus. It is a backbone in the sense of being there. Whether it earns a role in the 2027 agent layer is
an open question, not a claim.

## Coderplus

The developer agent has [its own page](coderplus.md).
