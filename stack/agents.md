# The agent layer

*What sits between the model and my own material: the agent, the door in front of the tools, the tools, and a
frank word about the message bus. Private research; state of 2026-12-31.*

## The Mac as the agent host

Most of the agents do not run in the cluster. They run on a Mac, an M4 Max: Codex, Claude Code, Hermes (a launchd
gateway), Qwen Code and Coderplus all live there next to the editor and the files they work on, and call the
inference functions of the [gateway](gateway.md) over the network. The same machine hosts the macOS-only MCP
servers described below, and it is also a small inference box: the embedders and rerankers that feed the
knowledge layer run on it, and in a squeeze so do the speech models. Others use a Mac mini for this role and live
with weak local inference; the point of an M4 Max is that the host is itself useful for inference. It is the
reason the Apple ecosystem is reachable at all, and the reason the [concentrator](#the-mac-mcp-concentrator) is
part of the core infrastructure rather than a convenience.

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
Full story: [`harness/`](../harness/README.md), registry: [`notes/carry-patches-registry.md`](../notes/carry-patches-registry.md).

Two honest lines. The running Mac gateway is at upstream v1.0.2 plus the patches (merged 2026-12-11); the public
fork was last pushed on 2026-08-31 and is behind. And the cluster pod still runs the pre-consolidation image of
August: the "two image lines" are still two.

## The door: agentgateway

Agents reach their tools through [agentgateway](https://github.com/agentgateway/agentgateway) (Apache-2.0, Linux
Foundation), running standalone with a flat hot-reloaded config. Why it won against fourteen other projects, and
the SSE keep-alive switch I contributed ([#3393](https://github.com/agentgateway/agentgateway/pull/3393), merged),
is in [the MCP gateway note](../platform/mcp-gateway.md).

What it does for us today: **MCP federation by path namespacing** (`/mcp/<collection>`), sixteen collections plus
two more, stateful sessions, `failClosed`, SSE keep-alive, a JSON access log with tool arguments and a
correlation id, a default-deny network policy. A second listener proxies one cloud API with a path allowlist and
an audit log. What it does **not** do yet: JWT/OIDC authentication, per-tool rules, rate limits, LLM routing
(that is the [LiteLLM layer](gateway.md)), A2A. The identity chain that turns a user token into the right agent
profile is consolidated onto it as well; JWT validation and claim routing are the first step of the [multi-user plan](infrastructure.md#multi-user-plan).

## The Mac MCP concentrator

Together with agentgateway, the concentrator is a core part of the infrastructure, and it is about to be written
into the security concept (the first item there is authentication on the Mac routes).


Ten of the servers are macOS-only: OmniFocus, Mail, Calendar and Reminders, Messages, Photos, iCloud Drive,
DEVONthink and a few of my own. They are child processes with AppleScript access and no network port, so
something on the Mac has to spawn them and give them an HTTP face. That is a [tbxark/mcp-proxy](https://github.com/TBXark/mcp-proxy)
instance under launchd, started through a small app bundle so that macOS privacy permissions attach to one
identity (the part that otherwise silently fails), health-checked and auto-repaired by a second launch agent,
and reached from the cluster as an external service. agentgateway now talks to it directly.

The pattern, without the private parts, is the public repo
[**mac-mcp-gateway**](https://github.com/TechPrototyper/mac-mcp-gateway) (experimental). Known weaknesses I have
not fixed: routes are registered only at start (a dead child stays `404` until a kick), there are no health
endpoints, and the listener has no authentication on the LAN. Which is why per-user authentication is the first
item of the multi-user plan.

## MCP servers in use

| Where | Servers | Notes |
|---|---|---|
| Mac | OmniFocus, Calendar/Reminders, Mail, Messages, iCloud Drive, Photos, DEVONthink, a bookkeeping REST server, a link feed for the bookmark pipeline | mostly upstream community servers ([OmniFocus](https://github.com/jqlts1/omnifocus-mcp-enhanced), [Apple Events](https://github.com/FradSer/mcp-server-apple-events), [Apple Mail](https://github.com/patrickfreyer/apple-mail-mcp), [DEVONthink](https://github.com/dvcrn/mcp-server-devonthink)); all coupled to personal data |
| Cluster | the bookmark system, a document pipeline, a GPU glossary, FPGA tool servers, a geo-services server, a tool-discovery server (tool RAG over a vector collection) | own code, except the FPGA servers, which repackage a vendor bundle |

I treat MCP as plumbing, not a product: 310 tools across thirteen collections in September, reachable
all-or-nothing per collection. That number is the reason the per-tool rules are on the list.

## The message bus: deployed, mostly idle

There is a NATS JetStream cluster with five streams, deployed in June 2026 as part of an "agent infrastructure
layer". Honest status on 2026-12-31: **only one stream carries traffic**, liveness heartbeats of an agent
registry (about 1,400 messages in the registry stream); the task, learning, skill and workflow-trigger streams
hold zero messages and have no consumers. Workflows run on Temporal ([knowledge and flows](knowledge-and-flows.md)),
not on the bus. It is a backbone in the sense of being there. Whether it earns a role in the 2027 agent layer is
an open question, not a claim.

## Coderplus

The developer agent has [its own page](coderplus.md).
