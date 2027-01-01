# dmsLogics: the document system

*Height 2 · apps and data. Document management with an electronic case file, several communication channels, a CRM
sync, retrieval over every document, and a complete tool set for agents. Private code on private data: this page
describes shapes and states, not content. State of 2027-01-01.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-2-apps-and-data-dark.svg">
  <img alt="The apps and data floor with dmsLogics as the largest block: an electronic case file on top of it, channel blocks for fax, post, e-mail and scans in front of it, an arrow to Twenty CRM, a connector to the knowledge adapters because its documents are a retrieval source, and an orange line from the tool gateway that ends at its MCP server." src="../../assets/diagrams/level-2-apps-and-data-light.svg" width="100%">
</picture>

> **Availability.** dmsLogics is not a public repository at the moment, but I am happy to share it. If you are interested, send me a message (for example via GitHub or LinkedIn). In the long run I would like to release the tool as open source.

## What it does

| Capability | What it means here |
|---|---|
| **Document management** | every document, however it arrived, goes through one pipeline and ends in one archive with its text, its metadata and its original |
| **Electronic case file** | documents are filed into cases and matters; a case has reference numbers, deadlines, attachments and case notes |
| **Case notes** | notes are written on a case or on a document, by a person or by an agent, and are part of the file |
| **Multi-channel communication** | fax, post and e-mail, plus scans; post and fax in both directions; one pipeline behind all of them |
| **CRM sync** | senders and recipients are resolved and synchronized into Twenty CRM; documents are linked to companies and contacts |
| **Retrieval (RAG)** | every document is chunked and embedded; semantic and hybrid search work over the whole archive, and documents can be loaded into a model call |
| **Agentic workflows** | an MCP server with more than seventy tools exposes all of the above to agents |

## The channels

The interesting part of a document system is not storage. It is the **channels** into it and out of it. Every channel
ends in the same pipeline, so a document is handled the same way however it arrived.

| Channel | In | Out |
|---|---|---|
| **Post** | incoming letters are pulled from a letter-service portal | outgoing letters are drafted, filed and sent through the same service |
| **Fax** | received faxes are fetched from the fax box, copied, verified and only then deleted at the source | sending runs as a workflow |
| **E-mail** | messages and their attachments enter the same pipeline and are filed like any other document | — |
| **Scans** | a watcher on the scan share feeds the pipeline | — |

## The pipeline

Duplicate check on the text layer → OCR ensemble → entity and sender resolution → embedding → rules for cases and
deadlines. The targets are the document archive, a vector store and the CRM. Every step is an activity in a
[Temporal](../1-platform-services/README.md#temporal) workflow, so a chain stops where a service is missing and
continues when it is back ([durable execution](../1-platform-services/durable-execution.md)). The models behind OCR,
tagging and embedding are called by function name through the [LLM gateway](../1-inference/gateways.md); the
pipeline does not know which model answers.

It is a personal system, not a service.

## The electronic case file

| Object | What it holds |
|---|---|
| Case | a title, a type, reference numbers, the linked documents |
| Matter | a unit of work inside a case |
| Deadline | a date with a status, created by hand or by a rule |
| Case note | free text on the case, dated |
| Attachment | a link or a document that belongs to the case |
| Case rule | a condition on sender, recipient or content that files a new document into the right case |

Rules do the routine filing. A person or an agent handles what the rules leave open.

## Retrieval: the archive as a knowledge source

Every document is embedded when it enters. On top of that sit three ways to use the archive:

| Way | Use |
|---|---|
| Semantic search | find documents by meaning |
| Hybrid search | combine full text, vectors and filters such as sender, recipient, date, category |
| Query over documents | load selected documents into a model call with a stored prompt template |

The archive is also one of the sources behind the [knowledge-adapter contract](knowledge-adapters.md): a hit carries
its source class and its provenance like a hit from any other corpus.

## Agents: the whole system over MCP

dmsLogics brings its own MCP server. Agents reach it as one tool collection through the
[tool gateway](../1-platform-services/tool-path.md); they never see a host name.

| Tool group | Examples of what an agent can do |
|---|---|
| Search and read | semantic and hybrid search, browse by sender or period, read a document with its notes |
| Cases | create and update cases and matters, add reference numbers, link documents |
| Notes and deadlines | write a case note, set or close a deadline |
| Outgoing mail | draft a letter, review it, send it |
| Senders and recipients | consolidate sender names, assign a recipient |
| Rules | create selection rules and case rules, run them |
| Pipeline | start a workflow for a document, follow its steps, cancel it |

With [tool lookup](../3-agents-and-tools/memory-and-context.md#skill-and-tool-lookup) the
schemas of these tools are not in the prompt; an agent finds the tool it needs by search and loads it on demand.

## Limits

- Private code and private data. Nothing of the content is published, and no counts of it.
- A personal system. Multi-user access is part of the [roadmap](../roadmap-2027.md#multi-user-first), not of today's state.
- Sending is always an explicit step: an agent drafts, and a letter leaves only through the send tool.

→ Back to [apps and data](README.md)
