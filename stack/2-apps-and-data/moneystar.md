# Moneystar: a money-management tool built agent-first

*A private project of mine, built from scratch with the same harnesses described in this notebook. Publication is
planned. This page describes the design and what exists in the code today; things that are only decided are marked
*planned*. No financial data, accounts or names appear anywhere in this repository.*

**Similar in scope to [MoneyMoney](https://moneymoney-app.com/), but agent-friendly by design: OpenAPI, MCP and
command-line tooling, headless.**

Moneystar manages accounts, transactions, categories, imports, reports and payments. MoneyMoney is named only as a
comparison of feature scope; Moneystar shares no code, plug-ins or assets with it and is unrelated to its maker. The
difference is the shape: Moneystar is built **in layers, headless, with an API-first contract**, so that an agent is
a first-class client, not an afterthought.

## Layers

```
 Tauri desktop shell  ·  TypeScript UI (also a PWA)  ·  MCP server (stdio)  ·  OpenAPI document
                              │
                    command registry  (one contract: every capability, once)
                              │
                 service layer: local HTTP/JSON service (localhost)
                       │                          │
            provider interface              database layer
       (bank connections, out of process)   (PostgreSQL with pgvector, migrations)
```

- **The command registry is the single source of truth.** Every capability (list accounts, categorize a transaction,
  draft a payment, ...) is declared once. The OpenAPI document and the MCP tool list are generated from it, and a
  test asserts that `tools/list` is *exactly* the registry. Today that is **69 capabilities**, so 69 MCP tools and 69
  OpenAPI operations.
- **Headless operation.** The service is its own binary, bound to localhost, started without any UI (`moneystar-service
  --bind … --port …`). The desktop app and the browser UI are clients of it. The MCP server is a separate small
  binary speaking JSON-RPC over stdin/stdout, which is how agent profiles (Hermes) use it.
- **Providers sit behind an interface, out of process.** A bank connection can be swapped without touching the app.
- **One database per tenant**, with PostgreSQL extensions for similarity search (pgvector) and fuzzy matching.

## What exists

Verified against the code (eight Rust crates in one workspace, 19 database migrations, 238 test functions):

| Area | What is implemented |
|---|---|
| Accounts and groups | create, edit, delete accounts and account groups; group passwords protected client-side (Argon2 and AES-GCM) |
| Transactions | create, edit, delete, duplicate, split, notes and done-marks; categorize by hand or automatically by rules |
| Categories and rules | category tree, rule creation and listing, automatic assignment |
| Import | MT940, CAMT.053, CSV and QIF parsers; selective import with mapping rules ("source and account to account group"); duplicate detection; import from a watched folder; a full import of another banking tool's export format |
| Export and print | CSV export, print list |
| Reports | balance report and category report (bar chart as inline SVG), dashboard |
| Payments | outbox with draft, release and cancel; transfers, standing orders, direct debits; templates in folders; sending through a bank connection |
| Bank connections | a PSD2 aggregator client and a mock provider; connect, list accounts, refresh |
| Security and settings | app lock, database backup, settings dialog, tenants |
| Integration | a `moneystar://` URL scheme and receipt filing |
| Command line | `moneystar-import` (format detection, mapping rules, dry run), `moneystar-db` (schema validation and migrations), `moneystar-service` (headless start); a single CLI over the whole capability registry is *planned* |
| Interfaces | HTTP/JSON service, OpenAPI document, MCP server, Tauri desktop shell, PWA, with ETag, pagination and polling backoff between UI and service |

## What is planned

- **A native FinTS/HBCI provider.** The interface and a named placeholder exist; the implementation does not.
- **Semantic search and context suggestions.** The schema and the contract have them (vector tables, `search` and
  `suggest` capabilities); I do not claim the handler exists yet.
- **Plug-in scripting** in TypeScript on a sandboxed engine, with a Lua-compatibility shim, behind the same capability
  interface.
- **AppleScript and App Intents**, generated from the registry like the other interfaces.
- **Multi-user** inside a tenant, with row-level security on account groups.
- **Publication.** The repository is private today.

## Why it is in this notebook

Moneystar is the clearest example in the lab of what the [agent layer](../3-agents-and-tools/README.md) needs from an application: a single
contract that humans (UI), scripts (OpenAPI) and agents (MCP) all go through, no business logic in the UI, and a
headless mode that makes it testable by machines. Two Hermes profiles drive it against different local models as part
of the [model comparisons](../1-inference/models.md). It is one of the "apps and data" in the [map](../README.md).
