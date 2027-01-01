# Coderplus, pair comparison v2: the same coder with two auditors (2026-12-30)

*Covers 2026-12-29 and 2026-12-30. The harness is described on [its page](../../stack/3-agents-and-tools/coderplus.md).
This chapter first appeared as a section of that page on 2026-12-31 and was moved here unchanged in content on
2027-01-01.*

## Setup

The coder is the same in both arms (Qwen4). Only the **auditor** differs: Mistral 5 Nano against Inkling 2 Mini.
Twelve runs per arm on harness v2 and v2.1, learning stores frozen, runs that broke isolation discarded and
repeated. Three generic tasks with hidden acceptance suites: a Rust packet-capture browser (53 hidden tests), a small
shooter game in two languages (24 hidden tests each), and two audit replays with seeded defects and decoys.

## Result

| Arm (auditor) | Mean hidden acceptance | Iterations | False blockades | Wall time |
|---|---|---|---|---|
| Mistral 5 Nano (own build) | **98.7 %** | 2.2 | 3 of 28 checked | 7,107 s |
| Inkling 2 Mini | **96.5 %** | 2.3 | 4 of 12 checked | 6,150 s |

- Most of the gap comes from one task: 52/53 and 52/53 for Mistral against 51/53 and 46/53 for Inkling. On the two
  shooter tasks both arms land at 23–24 of 24.
- On the audit replay with seeded defects the picture reverses. Mistral raised four to six blocking cases, nearly
  all false. Inkling raised none and found one to three of eleven defects. Inkling is two to three times faster as
  an auditor.
- Refusal steering made no measurable difference against the original Nano.

## Caveats

In the report's own words: n = 2 per cell, no significance, and the wall times are not comparable because the
parallelism differed. A first comparison ran without lessons because the learning store had come loose; that is why
the store is now stable and local.

## Decision

On 2026-12-30: Mistral is not worse and in doubt better, so it became the default auditor, and Inkling stayed for
many parallel sessions. Harness v2.2 stays switched off: on one task with Inkling it did not help. The decision held
for two days; the [harness tendency with Glimmer 1.5](glimmer-15-on-the-spark-2026-12-31.md#update-2027-01-01-the-second-model-in-production)
moved the auditor role again.
