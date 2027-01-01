# Roadmap 2027

*What I have set out to do next. These are plans that are already written down, not results. Where an item has a
measurement behind it, it is linked. Written 2027-01-01.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/roadmap-2027-dark.svg">
  <img alt="Roadmap by quarter in four rows. Multi-user: identity chain on the tool gateway and Keycloak on Postgres in Q1; a pilot with authentication on the Mac routes and a proxy, routes and profiles per person in Q2; an allowlist per client and acceptance with negative tests in Q3. Message bus: a decision record in Q1; authentication, accounts per person and streams as code in Q2; a bridge to Temporal and a first pipeline in shadow mode in Q3; more pipelines in Q4. Autonomy: sandbox hardening in Q1 and Q2; a deterministic package executor in Q3; the orchestrator as a workflow, role adapters and a release gate in Q4. Apps and inference: capability suite and Glimmer follow-ups in Q1; Bookmarks as workflows in Q2; shadow mode in Q3; switch-over in Q4." src="../assets/diagrams/roadmap-2027-light.svg" width="100%">
</picture>

*The order of work is fixed: multi-user first, then the bus between agents, then autonomy. The quarters are the
plan's own for multi-user, the bus and Bookmarks; for autonomy only the orchestrator in Q4 is dated, the steps
before it are in order but not on a calendar.*

## Multi-user first

The model is decided: a **cell** is one specialist agent acting for one user
([platform services](1-platform-services/README.md#identity-and-access)). What 2027 adds is the data plane for
several people.

| Phase | Goal | Exit criterion |
|---|---|---|
| 0 (Q1) | hardening: the identity chain entirely on the tool gateway; the identity provider on Postgres with the realm as code | one cell runs end to end; a restore test of the identity provider has passed |
| 1–4 (Q2) | pilot: authentication on the Mac routes; one proxy per macOS user session; routes per person on the tool gateway; agent profiles per person | pilot users read their own calendar; a request for another person's data returns 403 (negative test) |
| 5–7 (Q3) | an inference allowlist per client; acceptance including negative tests and a credential-rotation drill | acceptance criteria met |

Rules agreed so far: the tool gateway checks that the person in the path is the person in the token; tokens live at
most ten minutes and streams close at expiry; each person has their own macOS session with their own permissions;
inference stays in the cluster. A small pilot comes first.

## The bus between agents

NATS is deployed and nearly idle today ([status](1-platform-services/README.md#the-message-bus-deployed-nearly-idle-with-a-plan)).
The plan gives it one job and one rule.

**One transport per kind of traffic.**

| Traffic | Transport |
|---|---|
| interactive calls, and anything from outside | HTTP and MCP through the tool gateway |
| asynchronous traffic between agents and services | NATS JetStream |
| long-running state | Temporal, the source of truth |

**NATS is transport, never the truth.**

| Step | What |
|---|---|
| N0 | a decision record: NATS as backbone |
| N1 | authentication and TLS |
| N2 | one account per person plus a service account; a negative isolation test |
| N3 | streams as code |
| N4 | the bridge to Temporal, and a first pipeline in shadow mode |
| N5 | commands and events for cells, in parallel with HTTP |
| N6 | more pipelines |
| N7 | asynchronous HTTP calls between services are removed |

**The bridge.** A small service consumes messages durably and maps a subject to a workflow type. The workflow
identifier comes from the business key, so a repeated message finds the existing workflow. A message is acknowledged
only after the call to Temporal has succeeded; transient errors are retried with delay, permanent ones go to a
dead-letter stream. Events are published by an activity, never by workflow code. Human decisions arrive as signals.
A wake-up subject starts heavy or rare workers only when their queue has work.

**Subjects and streams.** Commands, events and heartbeats per cell and agent; starts, signals and events per
workflow; ingest per source; a dead-letter stream. Retention runs from 24 hours for heartbeats to 90 days for dead
letters.

## Autonomy, behind a release gate

The agent level today is attended. The plan is goal-driven and partly unattended work: a coordinator that cuts a goal
into work packages, a deterministic orchestrator that runs the state machine and waits at no model cost, and role
adapters that launch a developer ([Coderplus](3-agents-and-tools/coderplus.md) and its siblings), an independent
reviewer and a verifier, each on its assigned model.

| Step | What |
|---|---|
| 1 | write down the program-control role |
| 2 | close four hardening points: a run time that does not depend on the controller, provenance telemetry, approval evidence, a digest check of the journal on resume |
| 3 | a deterministic package executor, with no extra thinking model |
| 4 | the orchestrator as a Temporal workflow (Q4) |
| 5 | role adapters: developer, independent review, verifier |
| 6 | **the release gate**: three real work packages, one of them dependent, plus a proven, bounded failure-and-resume path |

**Unattended operation is not approved** until the gate is passed.

The rules I am keeping: nobody approves their own work; evidence outranks agent prose; a missing source means
*blocked*, not a plausible reconstruction; publishing, spending and binding commitments always need explicit
approval.

**Security is part of the design.** The threat model is a worker that leaves its sandbox, keeps credentials, writes
outside its workspace or leaks over the network. The controls: containers with an egress allowlist that drops by
default, a non-root user without capabilities, short-lived credentials per worker, a lifetime watchdog that runs
outside the worker, and an audit triple (agent, person pseudonym, correlation id) carried in the access log and in
message headers.

## Apps and data

- **Bookmarks as workflows.** One workflow per bookmark, parking instead of silent failure, fourteen days of shadow
  mode with daily parity, switch-over by merge request, the old loop removed after four stable weeks
  ([design](2-apps-and-data/README.md#bookmarks)). First step: the source has to be versioned.
- **An offline knowledge corpus** on the [backup chain](0-infrastructure/backup.md)
  ([plan](2-apps-and-data/knowledge-adapters.md#next)).
- **Publications**: [Moneystar](2-apps-and-data/moneystar.md), [Coderplus](3-agents-and-tools/coderplus.md#publication),
  the n8n single-sign-on hook as a recipe.

## Inference engines

- **A capability suite for the second model**: German, tool-call chains, deep reasoning, reverse engineering.
- **A drafter for German prose.** Speculation acceptance is weakest on German text on every model tried.
- **A fused implementation of the refusal clamp**, to get back the 3–10 % of throughput it costs today.
- **Perplexity and KL of the Qwen4 build against BF16**; a bit-identical second build.
- **Dense closed book against sparse with a library**, and retrieval recall.

## Local and cloud, working together

The default stays: everything local, and a cloud model only through an explicit profile and only through a boundary.
Three things get better in 2027:

- a **capability ladder** from deterministic code through local models to frontier models, where work moves down a
  rung only on evidence, never on cost alone;
- the **pseudonymizing boundary** in the [gateway](1-inference/gateways.md): placeholders out, real entities back
  in, and content classes that never leave;
- a **router that learns** category → model from nightly task queues.

Routing to the cheapest external provider is parked. The price research exists; it comes back only with the locks in
place.

## Infrastructure

- An edge node outside the house over a tunnel the home side initiates.
- etcd and secret-store snapshots offsite; a scheduled restore probe per backup stage.
- An out-of-band controller for the inference boxes.
- Roles and rights across all cluster services, with the identity provider as the single source and the tool gateway
  as the enforcement point.

## The unglamorous list

A durable-workflow implementation of the processing chains; finishing the move from the earlier API-management gateway to the
tool gateway, with authentication and per-tool policies; bringing the public Hermes fork up to date; one image line for Hermes instead of two; the central
lesson store.
