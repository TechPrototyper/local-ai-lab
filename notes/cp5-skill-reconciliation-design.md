# CP-5 · Base-skill reconciliation — design

Purpose: protect locally adapted **base skills** across Hermes updates **without**
losing upstream improvements to the same skills. Both together — not just
one (block) or the other (adopt blindly). Implemented as carry patch CP-5
(Hermes, branch `consolidation`, commit `9ce660653f`).

## The sync matrix (per base skill)
Three-way state: `origin` (last upstream version we shipped, baseline),
`ours` (currently on disk), `theirs` (new upstream version).

| Case | ours vs origin | theirs vs origin | ours vs theirs | Action |
|---|---|---|---|---|
| 1 | = | = | — | skip (nothing) |
| 2 | = | ≠ | — | auto-update (adopt upstream) |
| 3 | ≠ | = | — | keep ours (protect user edit) |
| **4** | **≠** | **≠** | **≠** | **RECONCILE** (3-way merge) |
| 4' | ≠ | ≠ | **=** | keep ours + re-baseline (converged, nothing to do) |

Before CP-5, case 4 fell under "keep ours, skip" → upstream innovation silently lost.
Case 4' (ours==theirs despite a stale baseline, e.g. the user reset to the current
bundled version) deliberately keeps the old behaviour (no reconcile).

## Flow
1. **Detection** (`tools/skills_sync.py::sync_skills`): case 4 → never overwrite *ours*,
   stage *theirs* to `~/.hermes/skill-reconcile/<name>/theirs/`, entry in
   `~/.hermes/skill-reconcile/pending.json`, message `reconcile_needed`.
2. **Baseline snapshot** (`~/.hermes/skill-baseline/<install_rel>/`): written along with
   **every clean write** (fresh install, auto-update, identical copy) — provides the
   common ancestor that the manifest (hash only) does not have.
3. **Reconcile** (`tools/skills_reconcile.py`, deferred, `hermes skills reconcile <name>`):
   per file, cheapest first — trivial (only one side ≠ base) → `git merge-file`/diff3 →
   **LLM** on conflict / SKILL.md prose / missing base. Result goes to `…/merged/`.
4. **Apply** (`--apply`, review-gated): backup (`<skill>.reconcile.bak`), *merged* → live,
   baseline := theirs, manifest origin := bundled_hash, pending entry removed. Afterwards the
   skill is case 3 (keep ours) — self-healing, no permanent flag.

## Backend (node-agnostic)
The operator's working pattern: the reconcile LLM runs on a **peer** — on the RTX update the
**Spark**, on the Spark update the **RTX**; on the Mac alternatively Codex/Antigravity/Claude.

    HERMES_SKILL_RECONCILE_BACKEND = http | cmd | none   (default none → diff3 only)
    http:  ..._URL (OpenAI-compatible /v1/chat/completions), ..._MODEL, ..._API_KEY
    cmd:   ..._CMD (shell command; prompt via stdin, merged file on stdout)

Fail-open: no/unreachable backend → diff3 conflict markers in `merged/`, apply blocked
until the conflict is resolved manually. Never a silent wrong merge.

## Safety / invariants
- The baseline and reconcile stores live **outside** `~/.hermes/skills/` → the skill
  loader never discovers a staged/half-merged SKILL.md.
- Own `_rmtree_reconcile` guard (mirrors the #48200 catastrophic-wipe protection of
  `_rmtree_writable`): deletes only strictly below the two store roots.
- Apply is never destructive (backup before replacing, restore on error).
- Only complete 3-way merges per file; binary files changed on both sides → keep ours + flag.

## Open
- Test a live merge against a real upstream skill bump with a configured peer backend
  (prompt quality, frontmatter preservation, large SKILL.md).
- Optional: hook the reconcile step into the `hermes update` report (today a separate command).
- Optional: multiple candidates/voting across the two peers (RTX+Spark) for critical skills.
