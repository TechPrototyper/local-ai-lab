# Design principle: processing chains as durable workflows

> **Implementation status (2027-01-01): decided, not yet implemented.** The document pipeline still uses bounded
> retries. The first chain planned to follow this principle end to end is [Bookmarks](../2-apps-and-data/README.md#bookmarks).
> Context: [platform services](README.md#temporal).

*As of 2026-10-01 · Status: decided · Applies to every application in the lab
that calls inference or another service as part of a chain: the document
pipeline including its CRM sync, the
message-to-bookmark pipeline, and anything new.*

## Problem

Inference and other services go away: the GPU is needed for an experiment, a
node restarts, the gateway answers 4xx/5xx. Today the calling chain often just
carries on in that case, without the step having happened. Later a catch-up,
repair or check-up script has to restore order.

Goal: any service can be shut down at any time. Chains stop at the point where
a service is missing and continue when it is back. No catch-up scripts.

This is the application-side half of a research lab that keeps taking its own
GPUs out of production.

## The rules

### R1 — Every processing chain is a Temporal workflow

Business chains (document intake, CRM sync, message →
bookmark) run as workflows. The workflow is the truth about processing state.
Status columns in the application database are only projections of it.

Workflow code orchestrates and nothing else. All input and output (HTTP,
database, file system, inference) lives in activities. No randomness, no
clock, no I/O in workflow code.

### R2 — Activities throw, they do not swallow

An activity that catches an error and returns a result `status: failed` is a
success as far as Temporal is concerned. Nothing is retried and the chain
continues. That is forbidden.

Errors are classified:

| Class | Examples | Handling |
|---|---|---|
| Transient | connection error, timeout, HTTP 5xx, 429, the gateway's 503 from its routing semaphores, "no model loaded" | Throw. Retry without an attempt limit, exponential backoff up to 5 min |
| Permanent | broken input, validation, HTTP 400 with business content, 401/403 | `ApplicationError(non_retryable=True)` with an error type. The workflow decides deliberately |

The gateway wraps some routing problems as 400. Classification therefore looks
at the body, not only the status code, and it lives in exactly one shared
function per application.

Default retry policy for service calls: `maximum_attempts=0` (unlimited),
`initial_interval=5s`, `backoff_coefficient=2`, `maximum_interval=5min`,
`non_retryable_error_types=[...]` from the classification. Long inference
calls heartbeat. Time limits protect against hung workers (heartbeat), not
against slow work.

### R3 — Permanent errors park, they do not end

A permanent error does not quietly end the workflow with a partial result. The
workflow enters the state `parked`, sets a search attribute and waits for a
signal (`retry`, `skip`, `abort`). It stays visible, it can be resumed, and no
script has to restart it. An admin agent or a human decides; the ticket points
to the workflow ID.

### R4 — Idempotency on two levels

**Start level.** Workflow IDs are derived deterministically from the business
key, never from a timestamp or a random value:

```
ingest-{doc_id}
embed-{doc_id}-{content_sha12}
crm-sync-{doc_id}-{rev}
bookmark-{message_guid}
```

Workflows are started with `id_conflict_policy=USE_EXISTING` (already running:
return the handle) and `id_reuse_policy=REJECT_DUPLICATE` or
`ALLOW_DUPLICATE_FAILED_ONLY` (finished: not again). If an application fires a
hundred times, exactly one workflow exists.

**Execution level.** Activities can run more than once because of retries, so
they are idempotent themselves: upsert instead of insert, object-store put to
a fixed key, "result already there → skip", idempotency keys for external
systems.

If the content version is part of the ID (`content_sha`), a changed upstream
stage automatically triggers a new run of the downstream stage, and unchanged
content never triggers a second one.

### R5 — Dependencies are modelled in the workflow, not in the caller

This is the answer to "the core application fires, gets 'ok' back and fires
the next step".

1. **The answer to the caller is "accepted", not "done".** A start returns a
   workflow ID. The application must never conclude from it that the step has
   happened. It learns about completion through a query, a search attribute or
   a completion signal.
2. **A chain within one business entity is one parent workflow.** For a
   document: `ingest-{doc}` calls OCR, then `embed-{doc}-{sha}` as a child,
   then entity resolution, then the CRM. The order in the code *is* the
   dependency. Embedding cannot start before OCR has finished. Several
   preconditions are joined with `gather`.
3. **Only the parent workflow starts downstream stages.** No second entry
   point (a database upsert, for example) that triggers the same stage on the
   side. Whoever wants one stage again on purpose (repair, re-embedding)
   starts it with the same deterministic ID. If it is already running, the
   caller attaches to it.
4. **Dependencies between separately started workflows: push, not poll.**
   Preferably A starts B at its end (as a child, or `start_child` with
   `ABANDON`). If B has to exist independently, it is created with
   `signal_with_start` and waits for the signal "upstream done" that A sends
   at its end. A workflow never polls another workflow's state in a loop.
5. **Make backward dependencies explicit.** If an early stage needs results
   from a later one (sender resolution uses the embedding, which is then
   rebuilt with the sender), that is modelled as an explicit second stage with
   its own ID, not as a side effect.

### R6 — Service availability: task queues as semaphores

Every resource class gets its own task queue: `gpu-inference`, `cpu-embed`,
`crm`, `io-light`. Activities on a queue only run while its worker runs.

- **Taking the GPU away for research = stopping the worker of the
  `gpu-inference` queue.** Work backs up in the queue. Not a single attempt
  runs into the void and nothing is polled. Start the worker → work continues.
- **Optional semaphore** (a flag per service, like the down flags in the
  gateway's routing): a gate activity checks it before expensive calls. If the
  service is marked "off", the workflow sleeps on a durable timer and wakes on
  a signal "service is back". Sleeping workflows cost nothing.
- **Semaphore not set, service gone anyway:** R2 applies. The semaphore is an
  optimization, not a prerequisite.

### R7 — Long-lived workflows are versioned

Workflows run for hours to weeks. Code changes to running workflows only
through `workflow.patched(...)` or worker versioning. Permanent runners (inbox
watchers, sync loops) use `continue_as_new`.

### R8 — Temporal is a core component

Temporal itself must not fail: its own database with backup, monitoring of
schedule-to-start latency per queue (which shows backed-up work), search
attributes `pipeline`, `stage`, `parked` for the overview. A watch job reports
parked workflows as tickets (incident management instead of self-healing).

## Acceptance test per application

An application satisfies the principle when this test passes:

1. Feed in ten business objects. Have each one started twice.
2. During processing, stop the GPU worker and let the gateway return 503 for
   two hours.
3. Start the worker and the gateway again. Do nothing else.
4. Expected: every object processed completely exactly once, no duplicates in
   target tables, no object with a "failed" status, no script run.

## Order

1. The document pipeline including CRM sync (infrastructure is in place,
   largest damage so far).
2. Message to bookmark.
