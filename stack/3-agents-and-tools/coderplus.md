# Coderplus: a coding harness that learns from its own runs

*Private research project. The code is not public yet; a public version is prepared. This page describes the design,
the journey and the measurements. State of 2027-01-01.*

Coderplus is an *adaptive coding harness*: a standalone Python program that drives a local coding agent (the
qwen-code CLI against a local model), checks every result against hard gates, and only asks a larger model for help
when the local one is stuck. It is not built on Hermes. [Hermes](hermes.md) is the general-purpose agent; Coderplus
is the developer.

## What it does

- **A loop that stops on stagnation, not on the clock.** Task → local coder → evaluate → progress? → go on.
- **A hard verification gate.** Tests, build and lint profiles, declared gate commands and an artefact-change
  check. One completion validator decides; "unknown" never counts as success.
- **An adversarial phase.** A fresh-context auditor from a different model family writes black-box cases from the
  specification, with oracles. The harness runs them; failures feed the next iteration.
- **An escalation ladder, local-first.** First hints from a local model, then, only through an explicit profile, a
  frontier CLI as a teacher. The default is local-only.
- **A lesson store.** [Pinned lessons plus the best matches](memory-and-context.md#the-lesson-store) are injected
  into every prompt. Nothing is trained.
- **Isolation and honesty checks.** A sandbox for the coder process, a model pin with a preflight negative control,
  a served-model guard, tool-call loop detection.

The prompts and handover templates live in versioned files, not in code.

A caution that belongs to the story: every "flash" result in the first benchmark series up to 2026-10-23 was
invalid, because the CLI had silently kept using a different model. The model pin and the served-model guard are the
fix, and the series was re-run.

## Where the design comes from

The harness began on 2026-08-25 as a control plane that could hand a task to a local model and escalate to a
frontier CLI. On 2026-10-23 I read *HarnessDev* (ByteDance Seed, arXiv:2609.01437) end to end and mapped it onto the
harness. The paper treats the **harness, not the answer, as the object being evaluated**, splits it into six
components (execution loop, tools, context, state, lifecycle, verification), and reports that of 64 evolution
changes only two were clearly positive inside the noise. Both findings stayed: externalize the components so that
they can be changed and measured one at a time, and be suspicious of any improvement you did not measure.

## The journey

| Date | Step |
|---|---|
| 2026-08-25 | Control plane v0.1: escalation endpoints |
| 2026-09 | Four-reviewer audit; telemetry, trace corpus, evaluation framework, externalized components, lesson injection; success gate, budgets, stagnation exit; first self-optimization |
| 2026-10-23/24 | Adversarial phase, lint profiles, model pin, escalation ladder, loop detection; six external review rounds; benchmark suite created |
| 2026-11 | Reviewer prompt strategies, nightly self-optimization run, escalation default set to local-only |
| 2026-12-28 | Auditor hardening; the lesson store made stable |
| 2026-12-29 | **v2** and **v2.1**: an output-cap watchdog, a fixed auditor rule, a stricter sandbox, a pinned agent version |
| 2026-12-30 | **v2.2**: a threat-model step and an arbiter pass for the auditor, history detectors that propose skill candidates for review; 1,017 tests. All new switches default **off** |

The flagship build: a multi-provider chat gateway in Go, about 26,000 lines and 217 tests, built in twelve work
packages with no escalation in 25 runs. Run telemetry up to mid-December: 215 runs, 157 successful, 154 of them
without any escalation.

## The benchmark suite

Each task has a visible development test and a **hidden acceptance suite** the model never sees: a browser game, a
`find` clone written three times (Rust, Go, Python) against one hidden suite of 86 tests, a small compare tool, an
FPGA LED chaser, a Rust packet-capture browser (53 hidden tests), a small shooter game in two languages, and audit
replays with seeded defects and decoys.

## Harness tendency with Glimmer 1.5

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/harness-tendency-dark.svg">
  <img alt="Dot plot: hidden acceptance tests passed out of 53, two runs per arm. Arm A, Qwen4 coder with Inkling 2 Mini auditor: 51 and 46, false blockades 4 of 10. Arm B, Qwen4 with Mistral 5 Nano: 52 and 52, 2 of 10. Arm C, Qwen4 with Glimmer 1.5 auditor: 51 and 52, 0 of 11. Arm D, Glimmer 1.5 coder with Qwen4 auditor: 51 and 52, 4 of 4." src="../../assets/charts/harness-tendency-light.svg" width="100%">
</picture>

**Two runs per arm on one task: a tendency, not a result.** The harness version differed by one revision between
arms, and there is no control arm with Qwen4 in both roles.

What the tendency says: as auditor, Glimmer 1.5 blocked only real defects (no false blockade against 11 blocking
findings) and was three to six times faster in the audit phase than the other two auditors. As coder it landed in
the same acceptance range as Qwen4. Arm D shows how coder and auditor are coupled: in one run the auditor blocked
four times for reasons that do not hold against the reference, and that drove the coder through twelve iterations.

The earlier comparison with twelve runs per arm (Mistral 5 Nano 98.7 % against Inkling 2 Mini 96.5 % of hidden tests,
also without significance) is a [chapter of its own](../../notebook/2026-12/coderplus-pair-comparison-v2-2026-12-30.md).

## Publication

A public version is prepared: a fresh history, an Apache-2.0 licence, an English README, 1,023 passing tests, results
as aggregates only, and synthetic examples in place of the real lessons. Open before it goes out: the name, an
English handbook, and a comparison essay with the paper the harness is modelled on.

## Next

- **Siblings.** Coderplus stays the developer. On a shared core, other agents (research reports, concepts, hardware
  plans, model work) get their own roles; the gateway supplies roles, budgets and telemetry.
- **A capability suite** for the second model: German, tool-call chains, deep reasoning, reverse engineering.
- **Optimization from failures** (GEPA) for prompts and rules, with a locked grader.
- **A central lesson store** with [confidentiality scopes](memory-and-context.md#next).

→ [Roadmap](../roadmap-2027.md)
