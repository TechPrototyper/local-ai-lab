# Legal sources: one adapter family, one unified data model

*Design level only: this is private code and there is no public repository for it yet. State of 2027-01-01.*

A multi-source adapter for legal information. It **concentrates only public, clean sources**:

- [NeuRIS](https://docs.rechtsinformationen.bund.de/), the federal legal information portal;
- [OpenLegalData](https://de.openlegaldata.io/);
- the legal portals of the German states;
- an **import for your own research**: documents you have collected go in through an own-documents source with OCR,
  metadata extraction and provenance per field. They are then found, ranked and merged like any other source.

## The unified data model

Whatever a source delivers, it becomes one `LegalDocument`:

| Field group | Content |
|---|---|
| Identity | a stable identifier, the **ECLI** where there is one, file number, date, court and jurisdiction |
| Type | case law, statute, regulation, commentary, literature |
| Content | holding, facts, reasoning, headnotes and full text, with explicit truncation flags: a cut is never silent |
| References | cited laws and cited cases |
| Provenance | **field by field, which source delivered what**, plus a quality mark per source |

On top of that:

- lookups by ECLI or file number are authoritative; free-text recall only adds context;
- the same decision from several sources is merged by ECLI, or by court, file number and date when a source has
  none; commentary and articles are never merged into the decision they discuss;
- each source sits behind one HTTP contract compatible with the NeuRIS API, so adding a source is writing an adapter;
- the front end is an MCP server and a CLI, with a local cache for full-text and vector search.

## Standards

Stated only where the code implements them: **ECLI** (identifier, lookup, deduplication) and the **NeuRIS API
contract**. Akoma Ntoso / LegalDocML is *not* implemented; it would be added as an export, not as the internal model.
