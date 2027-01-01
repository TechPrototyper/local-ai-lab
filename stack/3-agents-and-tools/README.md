# Height 3 · Agents and tools

*Who acts, what lands in the prompt, and what is reachable. State of 2027-01-01.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-3-agents-and-tools-dark.svg">
  <img alt="The top floor in three zones. Agents: Codex, Claude Code, Hermes, Qwen Code and Coderplus on the M4 Max, and a small block for the first multi-user cells in the cluster. Memory and context: the agent memory (a local curated context tree, ByteRover), skill and tool lookup that loads schemas on demand, and the lesson store of Coderplus. Tool collections: what an agent can reach; one of them, highlighted, is dmsLogics, the document system, both a tool collection and a retrieval source. Two lines leave the floor downwards: a teal one to the LLM gateway for model functions, an orange one to the tool gateway for tools via MCP." src="../../assets/diagrams/level-3-agents-and-tools-light.svg" width="100%">
</picture>

## On this level

| Page | What |
|---|---|
| this page | the agents, their host, and the three zones of the floor |
| [Hermes](hermes.md) | the general-purpose agent: how it is used, the carry-patch line |
| [Memory and context](memory-and-context.md) | ByteRover memory, skill and tool lookup, the lesson store: context economy |
| [Coderplus](coderplus.md) | the developer harness that learns from its own runs |

## Three zones

An agent is a model plus tools plus memory plus configuration. The floor is drawn in that order.

| Zone | Question it answers | What is there |
|---|---|---|
| **Agents** | who acts? | Codex, Claude Code, Hermes, Qwen Code, Coderplus; each with a profile, skills and a mapping from function to model |
| **Memory and context** | what lands in the prompt? | what the agent knows permanently, what it loads on demand, what a run taught it |
| **Tool collections** | what is reachable? | MCP collections as the agent sees them, one path per collection; the largest application behind them is [dmsLogics](../2-apps-and-data/dmslogics.md), a tool collection and a retrieval source at once |

Two lines leave the floor: **model functions** to the [LLM gateway](../1-inference/gateways.md), and **tools via
MCP** to the [tool gateway](../1-platform-services/tool-path.md).

## The agents

| Agent | Role | Model functions |
|---|---|---|
| **[Hermes](hermes.md)** | the general-purpose agent, used heavily every day; own fork with a carry-patch line | `local-main`; the second model on explicit choice; helper functions for vision, summaries, approvals and reviews |
| **[Coderplus](coderplus.md)** | the developer: a harness that drives a local coding agent against hard gates | a coder and an auditor from different model families |
| **Qwen Code** | the coding CLI that Coderplus drives | `local-main` |
| **Codex**, **Claude Code** | frontier coding agents, used for hard tasks, reviews and as teachers on explicit escalation | cloud models, through an explicit profile only |

The default is local. A cloud model is used only through an explicit profile, never as a silent fallback.

## The M4 Max as the agent host

Most agents do not run in the cluster. They run on a Mac, next to the editor and the files they work on, and call
the model functions over the network. The M4 Max is also a small inference box: the embedders and rerankers that
feed the knowledge level run on it, and in a squeeze so do the speech models. Others use a small desktop for this
role and live with weak local inference. The point of an M4 Max is that the host is itself useful for inference.

The macOS-only MCP servers do not run here. They live on a second Mac, the gateway iMac
([tool path](../1-platform-services/tool-path.md)).

## Cells: the first step to several users

A few agents do run in the cluster: the first multi-user **cells**. A cell is one specialist agent acting for one
user, realized as one Hermes profile on a multiplexing gateway. Who is acting lives in the token. The first cell has
run end to end since August 2026. Making this real for several people is the first item of the
[roadmap](../roadmap-2027.md#multi-user-first).

## Next

The agent level today is attended: I give a task, the harness works, I look at the result. The plan for 2027 is
goal-driven and partly unattended work, with a message bus between agents and a release gate that has to be passed
first. → [Roadmap](../roadmap-2027.md#autonomy-behind-a-release-gate)
