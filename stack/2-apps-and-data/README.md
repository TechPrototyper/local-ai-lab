# Knowledge and flows

*How my own material gets to the agents, and how long-running processing is kept alive. Everything here runs
on private data, so this page describes shapes and states, not content.*

## Knowledge adapters (briefly)

A knowledge adapter is a uniform, read-only service that the [gateway](../1-inference/gateways.md) can ask for passages. The
contract is small (search, source list, titles, a taint check) and every hit carries its source class and
provenance, so that content which must not leave the machine can be recognised downstream. Examples of sources
behind the same contract:

- **my own world views**: offline encyclopedia corpora (Wikipedia, Grokipedia) with BM25, dense vectors and a
  reranker; the [knowledge-injection chapter](../../notebook/2026-12/knowledge-injection-2026-12.md) measured a small model
  going from 10 % to 58 % on SimpleQA with such a library;
- **document management**: a personal document archive reachable as a search source;
- **other knowledge bases**: bookmarks, a note app such as DEVONthink, an Obsidian vault (kept as a link graph
  behind a read-only API).

**Build your own source.** A source for your own research, documents you have collected or open official data is
an adapter like any other: implement the four endpoints, give every hit a source class and a provenance mark, and
put the source in the class that decides whether its content may ever leave the machine. That is the whole recipe.

Status, honestly: the corpora and the glossary server run; the adapter contract exists; **injection through the
gateway is switched off and unmeasured** (the only measurement is the earlier prototype: 10.0 % to 22.8 %).
Private sources answer only when the query names their own case or title.

## dmsLogics: one document system, several channels

dmsLogics is my document system, and the interesting part is not storage but the **channels** into it. Every channel
ends in the same pipeline (text-layer duplicate check, OCR ensemble, entity and sender resolution, embedding,
rules for cases and deadlines), so a document is handled the same way however it arrived.

| Channel | State on 2026-12-31 |
|---|---|
| **Post** | running: incoming letters are pulled from a letter-service portal, outgoing letters are ingested and can be sent through the same service |
| **Fax** | running: received faxes are fetched from the router's fax box, copied, verified and only then deleted at the source, and enter as scans; sending exists as a workflow |
| **Scans** | running: a watcher on the scan share feeds the same pipeline |
| **E-mail** | **in development.** An ingest workflow and a design exist and it has run on a few messages; I do not count it as an automated channel yet |
| **CRM** | running: results are synchronized into a self-hosted [Twenty](https://github.com/twentyhq/twenty) CRM, which dmsLogics keeps up to date |

Everything runs as Temporal workflows (below) with an OCR worker and a vector database behind it. About 3,800 workflow
runs in the last three days is the honest size of it: a personal system, not a service.

## A unified model for legal sources

A second adapter family speaks to legal sources. I describe it at the level of design: it is private code, and
I publish no repository for it yet. It **concentrates only public, clean sources**: [NeuRIS](https://docs.rechtsinformationen.bund.de/) (the federal
legal information portal), [OpenLegalData](https://de.openlegaldata.io/) and the legal portals of the German
states. It also has an **import for your own research**: documents you have collected go in through an
own-documents source with OCR, metadata extraction and provenance per field, and are then found, ranked and merged like
any other source.

The strong part is the **unified data model**. Whatever a source delivers, it becomes one `LegalDocument`: a stable
identifier, the **ECLI** where there is one, file number, date, court and jurisdiction, document type (case law,
statute, regulation, commentary, literature), the content split into holding, facts, reasoning, headnotes and full
text with explicit truncation flags (a cut is never silent), cited laws and cited cases, and a **provenance block
that says, field by field, which source delivered what**, plus a per-source quality mark. On top of that:

- lookups by ECLI or file number are authoritative; free-text recall only adds context;
- the same decision from several sources is merged by ECLI, or by court, file number and date when a source has none;
  commentary and articles are never merged into the decision they discuss;
- each source sits behind one HTTP contract compatible with the NeuRIS API, so adding a source is writing an adapter;
- the front end is an MCP server and a CLI, with a local cache (full-text and vector search).

Standards, stated only where the code implements them: **ECLI** (identifier, lookup, deduplication) and the
**NeuRIS API contract**. Akoma Ntoso / LegalDocML is *not* implemented; I would add it as an export rather than as the
internal model.

## Flows

**Temporal** (server 1.25, Postgres-backed, in the cluster since early summer) runs the document pipeline: intake
from scans, mail, fax and a letter-service portal, a duplicate check on the text layer, an OCR ensemble, entity
resolution, embedding as a child workflow, then rules for cases and deadlines, with targets in a vector database,
a CRM and a document archive. About 3,800 workflow runs in the last three days, all workers polling, no backlog.

**Bookmarks do not use Temporal.** The bookmark system is a single pod with a web UI, an extractor loop with a
cursor, and an MCP server: link feed from the Mac → fetch and archive → tagging by a local model → embedding →
files. Moving it to a workflow is on the list.

**The durable-execution principle** (every chain is a workflow; retries unbounded with backoff; permanent errors
park and wait for a signal; task queues as per-resource semaphores) is [written down](../1-platform-services/durable-execution.md)
and decided. **Implementation status: not yet.** The pipeline still uses bounded retries; the durable branch is
not merged. I keep this line here so nobody reads the principle as a description of what runs.

**n8n** handles glue workflows. It runs the stock image, pinned by digest, with a home-made OIDC login hook
(see [infrastructure](../0-infrastructure/README.md#n8n-with-single-sign-on)). Argo, Airflow and Flowise are not in use.
**Nightly guards:** an hourly job reads the existing alarms and judges them in dry-run mode, deliberately without
write rights.
