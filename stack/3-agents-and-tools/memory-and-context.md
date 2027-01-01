# Memory and context: context economy

*What an agent knows permanently, what it loads on demand, and what a run taught it. State of 2027-01-01.*

A long context window is not a licence to fill it. The primary model serves 860,160 tokens per request; putting
every tool schema and every skill into the prompt would spend a third of that before the first word of the task.
This page is about the mechanisms that keep the prompt small.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/tool-context-dark.svg">
  <img alt="Bar chart: tokens of the prompt spent on tool definitions in Hermes. Every schema in the prompt, several hundred tools: roughly a quarter of a million tokens. With tool lookup, three bridge tools plus a listing: a few thousand tokens. Beside it: about 98 percent of the tool-schema cost removed; hundreds of skills indexed with full text loaded on demand; thousands of files in the local memory tree with a few thousand tokens active." src="../../assets/charts/tool-context-light.svg" width="100%">
</picture>

*Orders of magnitude, read from the agent log on 2027-01-01.*

## Three places, not one service

There is no central memory service in the lab, and that is deliberate. The test is: **who owns the state?**

| Mechanism | Owner | Where it acts |
|---|---|---|
| Agent memory | the agent | in the agent, before and after a turn |
| Skill and tool lookup | the agent | in the agent, when it needs a capability |
| Lesson store | the developer harness | in every prompt of a run |
| Tool discovery | a service for all | [platform services](../1-platform-services/README.md) |
| Document retrieval | an application | [dmsLogics](../2-apps-and-data/dmslogics.md#retrieval-the-archive-as-a-knowledge-source): every document embedded, semantic and hybrid search as MCP tools; runs |
| Knowledge injection | the gateway | on the model call ([knowledge adapters](../2-apps-and-data/knowledge-adapters.md)); built, switched off |

Claude Code and Codex do not share Hermes' memory. Each agent has its own, and the separate memories are the
interesting point.

## Agent memory: a local, curated tree

Hermes uses **ByteRover** as its memory provider: a hierarchical tree of Markdown files on the M4 Max, managed by a
command-line tool, with no cloud account behind it.

| When | What happens |
|---|---|
| Before the first model call of a turn | a query against the tree; the result is injected as a context block |
| Always | a pinned file of rules goes into the system prompt and overrides similarity hits |
| After each substantive turn | background curation: what was learned is written into the tree |
| Before compression | the last messages are flushed into the tree, so compression does not lose them |
| Periodically | a consolidation run condenses the tree into summaries |

The size of it: thousands of Markdown files in dozens of top-level domains, in use since October 2026. What is active
at any time is a manifest of a few thousand tokens. The top-level summary condenses its input to a few per cent of its
size. Consolidation has run a couple of dozen times so far.

Why a tree and not a vector store alone: a curated hierarchy can be read, corrected and pinned by a person. Memory
that cannot be inspected cannot be trusted with rules.

## Skill and tool lookup

**Tools.** Plugin tools, MCP tools and rarely used built-ins are not in the prompt. Three bridge tools stand in for
them: *search* for a tool, *describe* it, *call* it. The search is a keyword ranking over a catalogue rebuilt on
every request. The arguments of a call are checked against the hidden tool's schema before it runs. Five to sixteen
core tools stay visible. Several hundred tools are deferred this way. Their schemas would cost roughly a quarter of a
million tokens; the listing that replaces them is capped at a few thousand.

**Skills.** Hundreds of skills are indexed; an agent sees the index and loads the full text of a skill when it needs it. A
curator runs weekly when the agent is idle: it marks skills stale after 30 days without use, archives them after
90, and keeps backups. The curator has run dozens of times; more than a hundred skills are archived.

**Other agents.** Claude Code has its own deferred tool loading built in. Codex runs with a handful of MCP servers
and no lookup.

## The lesson store

[Coderplus](coderplus.md) keeps what its runs taught it.

- **Selection:** six pinned lessons go into every prompt, one more when a pattern matches the task, then the three
  best keyword matches.
- **Writing:** after every run, rule-based sentences are taken from the run journal without a model call: gates,
  verification, auditor findings, iteration patterns, escalations. A generalized lesson counts only after three
  runs, and each sentence keeps its origin.
- **Promotion:** a candidate is never retrievable until it is promoted with an approval record.
- **Nothing is trained.** Self-optimization is prompt-, skill- and gate-based.

In late December the store was found to have come loose: it was resolved relative to the working directory, and
after a move the harness silently created an empty one and ran without lessons. The fix is one store location, a
startup diagnosis, and a hard stop: a run now exits if the store or a pinned lesson is missing. A first pair
comparison had to be repeated because of it.

## Next

- **A central lesson store with confidentiality scopes**: global, per language, per project, with a confidentiality
  mark. Confidential scopes are excluded by default. Self-evolving memory never carries case data from one context
  into another.
- **Per-person memory** with the [multi-user work](../roadmap-2027.md#multi-user-first).
- **Injection through the gateway**, measured before it is switched on.
