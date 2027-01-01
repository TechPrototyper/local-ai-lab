# Coderplus: a coding harness that learns from its own runs

*Private research project, built on my own hardware in my own time. The code is not public yet; this page
describes the design, the journey and the measurements. Status: 2026-12-31.*

Coderplus is an *adaptive coding harness*: a standalone Python program that drives a local coding agent
(the qwen-code CLI against a local model), checks every result against hard gates, and only asks a larger
model for help when the local one is stuck. It is not built on Hermes; Hermes is the general-purpose
agent in [the agent layer](README.md), Coderplus is the developer.

## Where it started

The harness predates the paper that shaped its second half. Coderplus began on 2026-08-25 as a control plane
that could hand a task to a local model and escalate to a frontier CLI. On 2026-10-23 I read
*HarnessDev* (ByteDance Seed, arXiv:2609.01437) end to end and mapped it onto the harness. The paper treats the
**harness, not the answer, as the object being evaluated**, splits it into six components (execution loop, tools,
context, state, lifecycle, verification), and reports that of 64 evolution changes only two were clearly
positive inside the noise. Both findings stayed with us: externalise the components so that they can be
changed and measured one at a time, and be suspicious of any improvement you did not measure.

## What it does

- **A loop that stops on stagnation, not on the clock.** Task → local coder → evaluate → progress? → go on.
- **A hard verification gate.** Tests, build and lint profiles, declared gate commands and an artefact-change
  check. One completion validator decides; "unknown" never counts as success.
- **An adversarial phase.** A fresh-context auditor writes black-box cases from the specification, with
  oracles. The harness runs them; failures feed the next iteration.
- **An escalation ladder, local-first.** First hints from a local model, then, only through an explicit
  profile, a frontier CLI as a teacher. The default is local-only.
- **A lesson store.** Lessons are extracted after escalations and review findings, six pinned plus the best
  BM25 matches are injected into every prompt. Self-optimisation is prompt-, skill- and gate-based. Nothing is
  trained.
- **Isolation and honesty checks.** A sandbox for the coder process, a model pin with a preflight negative
  control, a served-model guard, tool-call loop detection.

The prompts and handover templates live in versioned files, not in code ("externalised components").

A caution that belongs to the story: every "flash" result in the first benchmark series up to 2026-10-23 was
invalid, because the CLI had silently kept using the 27B model. The model pin and the served-model guard are
the fix, and the series was re-run.

## The journey

| Date | Step |
|---|---|
| 2026-08-25 | Control plane v0.1: escalation endpoints, A2A protocol |
| 2026-09-03 | Four-reviewer audit; telemetry, trace corpus, eval framework, externalised components, lesson injection |
| 2026-09-05 – 09-27 | Success gate, budgets, stagnation exit; Go evaluator; review ingestion; first self-optimisation (hard gate plus end-to-end gate) |
| 2026-10-23/24 | Adversarial phase, lint profiles, model pin, escalation ladder, loop detection; six external review rounds, each fixing blockers; benchmark suite created |
| 2026-11 | Reviewer prompt strategies, nightly self-optimisation run, escalation default set to local-only |
| 2026-12-28 | Auditor hardening; the learning store made stable and local |
| 2026-12-29 | **v2**: signal parsing for one more test runner, an output-cap watchdog, a fixed auditor rule ("spec surface vs implementation"), stricter sandbox, pinned agent version; 929 tests |
| 2026-12-29 | **v2.1**: shared temp directory locked, per-run temp paths |
| 2026-12-30 | **v2.2**: a threat-model step and an arbiter pass for the auditor, history detectors that propose skill candidates for review, a progress status file, a lock against global installs; 1,017 tests. All switches default **off**. |

The flagship build: a multi-provider chat gateway in Go, about 26k lines and 217 tests, built in twelve work
packages with no escalation in 25 runs. Run telemetry up to mid-December: 215 runs, 157 successful, 154 of them
without any escalation.

## The benchmark suite

Each task has a visible development test and a **hidden acceptance suite** that the model never sees: a
browser game (TypeScript, Playwright), a `find` clone written three times (Rust, Go, Python) against one hidden
suite of 86 tests, a small compare tool, and an FPGA LED chaser (Verilator testbench). For the pair comparison
below, three generic tasks: a Rust packet-capture browser (53 hidden tests), a small shooter game in two
languages (24 hidden tests each), and two audit replays with seeded defects and decoys.

## Pair comparison v2 (2026-12-29/30)

The coder is the same in both arms (Qwen4). Only the **auditor** differs: Mistral 5 Nano against Inkling 2 Mini.
Twelve runs per arm on harness v2 and v2.1, learning stores frozen, runs that broke isolation discarded and
repeated.

| Arm (auditor) | Mean hidden acceptance | Iterations | False blockades | Wall time |
|---|---|---|---|---|
| Mistral 5 Nano (our build) | **98.7 %** | 2.2 | 3 of 28 checked | 7,107 s |
| Inkling 2 Mini | **96.5 %** | 2.3 | 4 of 12 checked | 6,150 s |

- Most of the gap comes from one task: 52/53 and 52/53 for Mistral against 51/53 and 46/53 for Inkling. On the
  two shooter tasks both arms land at 23–24 of 24.
- On the audit replay with seeded defects the picture reverses: Mistral raised four to six blocking cases, nearly
  all false; Inkling raised none and found one to three of eleven defects. Inkling is two to three times faster
  as an auditor. Refusal steering made no measurable difference against the original Nano.
- Caveats, in the report's own words: n = 2 per cell, no significance, wall times not comparable because the
  parallelism differed. A first comparison ran without lessons because the store had come loose; that is why
  the store is now stable and local.
- Decision on 2026-12-30: Mistral is not worse and in doubt better, so it becomes the default auditor; Inkling
  stays for many parallel sessions. Harness v2.2 stays switched off: on one task with Inkling it did not help.

## Next

- A capability suite, Mistral against Inkling: German, tool-call chains, deep reasoning, reverse engineering.
- Then the [Glimmer 1.5 chapter](../../notebook/2026-12/glimmer-15-on-the-spark-2026-12-31.md), already wired as a coder and as an auditor arm.
- **Siblings.** Coderplus stays the developer. On a shared core, other agents (research reports, concepts,
  hardware plans, model work) get their own roles; the [gateway](../1-inference/gateways.md) supplies roles, budgets and telemetry.
- Prompt and rule optimisation from failures with GEPA, a locked grader for the gateway evaluation, and a
  central lesson store with confidentiality scopes. Self-evolving memory never carries case data across clients.
