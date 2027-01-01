# Hermes: the general-purpose agent

*[Hermes](https://github.com/NousResearch/hermes-agent) is the agent I use every day. My changes live on a public
fork, [TechPrototyper/hermes-agent](https://github.com/TechPrototyper/hermes-agent). State of 2027-01-01.*

## How it is used

| | |
|---|---|
| Version | upstream v1.0.2 plus six carry patches (merged 2026-12-11) |
| Mode | a gateway under launchd on the M4 Max, multiplexing 17 profiles; an API server, task dispatch from a board, sub-agents one level deep |
| Primary model | `local-main` (Qwen4 on the RTX), window 860,160 tokens |
| Second model | Glimmer 1.5 on the Spark, window 1,048,576 tokens; chosen explicitly, never a fallback |
| Helper functions | `local-vision`; `local-summary` for compression, web extraction and session search; `local-fast` for approvals, titles and triage; `local-review` for background review and the skill curator |
| Compression | starts at 70 % of the window |
| Usage | about 37,000 sessions and 538,000 messages since April 2026; about 14,000 sessions on `local-main` in December alone |

Long context is used, not just configured: the largest sessions average more than half a million input tokens per
call. That only works because the prompt is not filled with tool schemas first
([memory and context](memory-and-context.md)).

## The carry-patch line

The fork is `upstream release + carry patches`, rebased or merged in place on every release. The Azure Foundry
provider landed upstream (committed with my authorship in April 2026).

| Patch | What it does | Status |
|---|---|---|
| CP-1 adaptive model routing | content-based choice of model profile; upstream declined it | carried; it leaves the gateway's functional roles (`local-*`) alone |
| CP-2 tool-call brake | caps on identical calls, cycle detection, escalation to steering instead of abort | carried; its refusals ride upstream's own *steer* action |
| CP-3 loop-signal cleanup | reads an out-of-band loop signal from the gateway and collapses repeated turns out of its own history | carried; live end-to-end validation open |
| CP-4 build portability | a build fix for in-cluster image builds | carried |
| CP-5 skill reconciliation | a real three-way merge for locally edited bundled skills instead of losing upstream improvements | carried; live merge test open |
| CP-6 Microsoft Graph e-mail channel | a Graph-only mail adapter where IMAP is disabled | carried, live since 2026-08-31 |

Seventeen invariant checks in the update wrapper verify that every patch is still present after an update.

Design documents from when the patches were written:
[registry](../../notebook/2026-08/carry-patches-registry.md),
[CP-3 specification](../../notebook/2026-08/cp3-hermes-loop-cleanup-spec.md),
[CP-5 design](../../notebook/2026-08/cp5-skill-reconciliation-design.md). The August track record, including the
upstream contributions, is in the [archive](../../archive/tracks/harness-engineering-2026-08.md).

## Two honest lines

The public fork was last pushed on 2026-08-31 and is behind the running gateway. And the cluster pod still runs an
older image than the Mac gateway: the two image lines are still two. Both are on the
[roadmap](../roadmap-2027.md#the-unglamorous-list).
