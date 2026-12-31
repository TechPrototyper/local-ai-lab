# Knowledge and flows

*How my own material gets to the agents, and how long-running processing is kept alive. Everything here runs
on private data, so this page describes shapes and states, not content.*

## Knowledge adapters (briefly)

A knowledge adapter is a uniform, read-only service that the [gateway](gateway.md) can ask for passages. The
contract is small (search, source list, titles, a taint check) and every hit carries its source class and
provenance, so that content which must not leave the machine can be recognised downstream. Examples of sources
behind the same contract:

- **my own world views**: offline encyclopedia corpora (Wikipedia, Grokipedia) with BM25, dense vectors and a
  reranker; the [knowledge-injection chapter](../notes/knowledge-injection-2026-12.md) measured a small model
  going from 10 % to 58 % on SimpleQA with such a library;
- **document management**: a personal document archive reachable as a search source;
- **other knowledge bases**: bookmarks, a note app such as DEVONthink, an Obsidian vault (kept as a link graph
  behind a read-only API).

**Build your own source.** A source for your own research, documents you have collected or open official data is
an adapter like any other: implement the four endpoints, give every hit a source class and a provenance mark, and
put the source in the class that decides whether its content may ever leave the machine. That is the whole recipe;
I do not publish adapters that scrape or that wrap licensed content.

Status, honestly: the corpora and the glossary server run; the adapter contract exists; **injection through the
gateway is switched off and unmeasured** (the only measurement is the earlier prototype: 10.0 % to 22.8 %).
Private sources answer only when the query names their own case or title.

## Flows

**Temporal** (server 1.25, Postgres-backed, in the cluster since early summer) runs the document pipeline: intake
from scans, mail, fax and a letter-service portal, a duplicate check on the text layer, an OCR ensemble, entity
resolution, embedding as a child workflow, then rules for cases and deadlines, with targets in a vector database,
a CRM and a document archive. About 3,800 workflow runs in the last three days, all workers polling, no backlog.

**Bookmarks do not use Temporal.** The bookmark system is a single pod with a web UI, an extractor loop with a
cursor, and an MCP server: link feed from the Mac → fetch and archive → tagging by a local model → embedding →
files. Moving it to a workflow is on the list.

**The durable-execution principle** (every chain is a workflow; retries unbounded with backoff; permanent errors
park and wait for a signal; task queues as per-resource semaphores) is [written down](../notes/durable-execution-principle.md)
and decided. **Implementation status: not yet.** The pipeline still uses bounded retries; the durable branch is
not merged. I keep this line here so nobody reads the principle as a description of what runs.

**n8n** handles glue workflows. It runs the stock image, pinned by digest, with a home-made OIDC login hook
(see [infrastructure](infrastructure.md#n8n-with-single-sign-on)). Argo, Airflow and Flowise are not in use.
**Nightly guards:** an hourly job reads the existing alarms and judges them in dry-run mode, deliberately without
write rights.
