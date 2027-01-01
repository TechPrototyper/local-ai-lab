# pairbench

Coder + auditor harness behind the coding section of
[`notebook/2026-12/qwen4-on-the-5090-2026-12.md`](../../../notebook/2026-12/qwen4-on-the-5090-2026-12.md).

`run_pair.py code <coder> <runs>` generates code once per coder; `audit <coder> <auditor> <runs>` reviews,
revises and scores it against hidden tests; `report` prints the aggregates. `VERIFY=1` makes the auditor
state setup, call and expected value per finding; the harness executes them in a sandbox
(`sandbox-exec`, macOS) and forwards only real deviations. A revision guard rejects revisions that do not
compile or shrink below half the original.

**The ten tasks are not published** so that they stay uncontaminated. Each task is a directory with
`spec.md`, `reference.py` and `tests.py` (prints one JSON line `{"passed", "total", "failed"}`); bring your own.
Model endpoints via environment (`Q4RTX_BASE`, `FN_BASE`, `INK_BASE`, …).
