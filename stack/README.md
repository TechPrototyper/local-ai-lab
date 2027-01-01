# The stack: what runs now

*State of 2027-01-01. Private research project: my own hardware, my own time, no work data. These pages describe the
current state and are rewritten when it changes; how it got here is in the [notebook](../notebook/README.md).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/stack-overview-dark.svg">
  <img alt="The lab as a building in four heights: infrastructure at the bottom, inference beside platform services on height 1, apps and data on height 2, agents and tools on height 3, and the gateway iMac as a tower beside the stack. A teal riser carries model functions upwards; an orange line carries tool calls down to the tool gateway and across a bridge to the tower." src="../assets/diagrams/stack-overview-light.svg" width="100%">
</picture>

## How to read the building

Four heights, five areas, and three rules.

1. **Same height means siblings.** Inference and platform services share height 1 because neither calls the other;
   both are used from above. Inference gets two thirds of the floor because it is two thirds of the work.
2. **Pillar colour says what something runs on.** Kubernetes, the DGX Spark, the M4 Max. Two of the three inference
   boxes are not Kubernetes, and the drawing does not pretend otherwise.
3. **Two lines say who calls whom.** Teal is *model functions*: from the LLM gateway up to apps and agents, with no
   branch to the platform services. Orange is *tools via MCP*: from the agents down to the tool gateway, and on to
   the apps and to the gateway iMac. An agent is a model plus tools plus memory plus configuration.

Identity and access has no floor of its own. It is a chain (identity provider → token → tool gateway → agent profile
→ Mac routes → allowlist at the LLM gateway), drawn as lock markers where it is checked today and dashed where the
check is planned.

## The levels

| Height | Area | What it is | Runs on | Page |
|---|---|---|---|---|
| 3 | **Agents and tools** | the agents with profile and skills; memory and context; the tool collections an agent can reach | M4 Max, a few cells in the cluster | [3-agents-and-tools](3-agents-and-tools/README.md) |
| 2 | **Apps and data** | applications that own content: [dmsLogics](2-apps-and-data/dmslogics.md) (documents, case file, fax, post, e-mail), bookmarks, money, legal sources, knowledge | Kubernetes, one app on the Mac | [2-apps-and-data](2-apps-and-data/README.md) |
| 1 | **Inference** | engines, model supply, and the gateway that turns boxes into functions | RTX 5090 in the cluster, DGX Spark, M4 Max | [1-inference](1-inference/README.md) |
| 1 | **Platform services** | tool gateway, identity, durable execution, message bus, automation, shared stores | Kubernetes | [1-platform-services](1-platform-services/README.md) |
| 0 | **Infrastructure** | hardware, the isolated network, cluster foundations, backup | the ground | [0-infrastructure](0-infrastructure/README.md) |
| beside | **Gateway iMac** | the MCP concentrator and the app MCP servers | its own Mac | [tool path](1-platform-services/tool-path.md) |

Three test sentences decide where a service belongs. *Nobody calls it for its own sake; when it fails, everything
stops*: cluster foundations, height 0. *It exists only so that models run*: part of inference. *Apps and agents use it
and it has no content of its own*: platform services. Everything with its own content and data is an app.

## Two paths from an agent

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/request-path-dark.svg">
  <img alt="Flow diagram with two lanes. A model call: the agent asks for a function such as local-main; harness-gateway guards the stream; the LiteLLM proxy maps the function to a box; Qwen4 on the RTX 5090, Glimmer 1.5 on the DGX Spark or the M4 Max helpers answer; a strict function that is down returns 503 instead of a stand-in. A tool call: the agent calls a collection path; agentgateway routes and logs; the call reaches an app MCP server in the cluster or the MCP concentrator on the gateway iMac, which proxies an app MCP server there." src="../assets/diagrams/request-path-light.svg" width="100%">
</picture>

A model call names a function; a tool call names a collection. Neither names a machine, which is what lets a box be
swapped for an experiment without touching a client.

## Where to go next

- **[Roadmap 2027](roadmap-2027.md)**: the plans that are already written down, by quarter.
- **[Notebook](../notebook/README.md)**: the chapters in the order they happened, and the
  [findings](../notebook/FINDINGS.md) with their evidence.
- **[Evidence](../evidence/README.md)**: raw results, probes and suites.

## Public repositories that belong to this

| Repo | What |
|---|---|
| [local-ai-lab](https://github.com/TechPrototyper/local-ai-lab) | this notebook |
| [harness-gateway](https://github.com/TechPrototyper/harness-gateway) | the small gateway in front of the proxy |
| [mac-mcp-gateway](https://github.com/TechPrototyper/mac-mcp-gateway) | a spare Mac as a remote MCP gateway (experimental) |
| [hermes-agent](https://github.com/TechPrototyper/hermes-agent) | fork of the Hermes agent with a maintained carry-patch line |
| [vllm-sm12x](https://github.com/TechPrototyper/vllm-sm12x) | measured vLLM builds for consumer Blackwell (consolidated into [`containers/`](../containers/README.md)) |
| [agentgateway](https://github.com/TechPrototyper/agentgateway) | fork used for [#3393](https://github.com/agentgateway/agentgateway/pull/3393) (merged) |
| [minproxy](https://github.com/TechPrototyper/minproxy) | fault-tolerant OpenAI-format proxy for tool calling |
| [Hugging Face models](https://huggingface.co/TechPrototyper) | [list](1-inference/models.md#published-on-hugging-face) |
