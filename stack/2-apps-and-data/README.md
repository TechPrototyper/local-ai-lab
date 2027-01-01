# Height 2 · Apps and data

*Applications that own content and data. Agents reach them through the tool gateway; they reach models through the
riser. Everything here runs on private data, so these pages describe shapes and states, not content.
State of 2027-01-01.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-2-apps-and-data-dark.svg">
  <img alt="The apps and data floor. dmsLogics, the document management system, is the largest block: an electronic case file with case notes on top, channel blocks for fax, post, e-mail and scans in front, an arrow to Twenty CRM, which it keeps in sync, a connector to the knowledge adapters because its documents are a retrieval source, and an orange line from the tool gateway that ends at its MCP server. Beside it: Bookmarks; Moneystar; the legal-source adapter; knowledge adapters and corpora; a file cloud. Orange tabs mark the apps that bring their own MCP server. A teal riser delivers model functions for OCR, tagging and embedding; a dotted line marks knowledge injection, built but switched off." src="../../assets/diagrams/level-2-apps-and-data-light.svg" width="100%">
</picture>

## On this level

| Page | What |
|---|---|
| [dmsLogics](dmslogics.md) | document management with an electronic case file, fax, post and e-mail, CRM sync, retrieval, a full MCP tool set; not public yet, shared on request, open source planned |
| this page | the overview, and Bookmarks |
| [Moneystar](moneystar.md) | a money-management tool built agent-first |
| [Legal sources](legal-sources.md) | one adapter family, one unified data model |
| [Knowledge adapters](knowledge-adapters.md) | one read-only contract for every knowledge source |

## The apps

| App | What it is | Agents reach it through | State |
|---|---|---|---|
| [**dmsLogics**](dmslogics.md) | document management with an electronic case file; fax, post, e-mail and scans; case notes; retrieval over every document | its own MCP server (more than seventy tools) | runs |
| **Twenty CRM** | a self-hosted [Twenty](https://github.com/twentyhq/twenty) CRM | kept in sync by dmsLogics | runs |
| **Bookmarks** | the bookmark and tech-news system | its own MCP server | runs |
| [**Moneystar**](moneystar.md) | money management: OpenAPI, MCP, command line, headless | its own MCP server (69 tools) | private, publication planned |
| [**Legal sources**](legal-sources.md) | public legal sources behind one data model | an MCP server and a CLI | private code |
| [**Knowledge adapters**](knowledge-adapters.md) | corpora, archives and note stores behind one contract | the adapter contract; tools | corpora run; injection is off |
| File cloud | files, signed in through Keycloak | — | runs |

## dmsLogics: the document system

dmsLogics is the largest application on this level and the one most of the rest connects to.

| | |
|---|---|
| **Documents and case file** | one pipeline for every document; cases, matters, deadlines and case notes on top |
| **Channels** | fax, post, e-mail and scans |
| **CRM** | keeps Twenty CRM in sync and links documents to companies and contacts |
| **Retrieval** | every document is embedded; semantic and hybrid search; a source for RAG |
| **Agents** | more than seventy MCP tools: search, file, annotate, draft and send |

→ [dmsLogics in detail](dmslogics.md)

## Bookmarks

A link that arrives in a message becomes a dated, searchable record.

| Step | What happens |
|---|---|
| Link feed | a small server on the Mac hands links from messages to the pipeline |
| Fetch and archive | the page is fetched and archived |
| Tagging | a local model (`local-fast`) tags it |
| Chunking and embedding | text is cut into chunks and embedded |
| Store | files plus vectors; a web UI and an MCP server on top |

Today Bookmarks is a single pod with an extractor loop and a cursor. It does **not** use Temporal: there is no status
per item and nothing can be parked.

**The plan** is written: one workflow per bookmark, with an identifier derived from the normalized URL, eight steps
from resolve to finalize, unlimited retries for transient errors, and **parking** for an expired login or a paywall
until a person decides. The rollout is at least fourteen days of shadow mode with daily parity checks, then a
switch-over by merge request. What it enables: every bookmark becomes a durable, dated record with provenance, and an
event tells downstream knowledge consumers that something new exists.
→ [Roadmap](../roadmap-2027.md#apps-and-data)

## What these apps need from the levels below

- **Model functions** for OCR, tagging and embedding, by function name ([inference](../1-inference/gateways.md)).
- **Durable execution** so that a chain stops where a service is missing and continues when it is back
  ([principle](../1-platform-services/durable-execution.md)).
- **Identity** for people, and the **tool gateway** for agents ([platform services](../1-platform-services/README.md)).
- **Backup** for everything they hold ([backup](../0-infrastructure/backup.md)).
