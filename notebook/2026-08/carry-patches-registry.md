# Carry-patch registry

> **Numbering:** this registry numbers patches by the layer they were first written for (LiteLLM-side CP-1/CP-2 …). The Hermes-side patch line is numbered in [`archive/tracks/harness-engineering-2026-08.md`](../../archive/tracks/harness-engineering-2026-08.md); CP-3, CP-5 and CP-6 are the same in both (CP-1, CP-2 and CP-4 differ).

Running index of all **carry patches** — our local modifications that we forward-port across
updates/upgrades because they are not (yet) upstream or deliberately stay lab-specific. Every change to the
inference gateway (LiteLLM), agent (Hermes) or engine (vLLM) belongs here. Principle (operator): no fear
of carry patches — maintainability is a preference, not a veto against the optimal solution.

**Convention:** signals/meta travel **out-of-band** (header/metadata field), NEVER via
`msg.content` (lesson from the runaway of the overflow banner).

---

## Active / staged

### CP-1 · LiteLLM greedy-coerce  · Layer: LiteLLM · Status: **staged**
- **What:** cold sampling on qwen3.8 (client-set, temp≤0.1) is forced onto the anti-loop
  profile (temp0.7/top_p0.8/pp1.5) instead of merely being logged.
- **Why:** greedy is the documented endless-repetition anti-pattern on qwen3.8.
- **Where:** `overflow_notice.py` in the LiteLLM config of the cluster GitOps repo (`_greedy_check` → coerce in the pre_call_hook).
- **Can be disabled:** `GREEDY_COERCE=0`. **Re-apply:** extends the operator's 17.08. `_greedy_check`.

### CP-2 · LiteLLM loop-breaker (force-progress + debloat) · Layer: LiteLLM · Status: **DEPLOYED/LIVE** (2026-09-02)
- **What:** detects tool-call loops in the request tail (identical K≥3 **or** cycle
  of period 2–5, ≥2×) → (1) `tool_choice:"none"` + hard directive (forces progress),
  (2) prunes the repeated (assistant-tool_call + tool-result) pairs, (3) out-of-band
  signal `x_loop_intervention` for Hermes.
- **Why:** do not abort loops with an error but force them to make progress + rescue the
  bloated context. At the inference/steering level, not in behaviour.
- **Where:** `loop_breaker.py` in the LiteLLM config of the cluster GitOps repo (new). **Registration STAGED (2026-09-01):**
  in `kustomization.yaml` `configMapGenerator.files: + loop_breaker.py` AND in `config.yaml:670`
  `callbacks: [overflow_notice…, loop_breaker.proxy_handler_instance]`. **Can be disabled:** `LOOP_BREAKER=0`.
- **Signal contract VERIFIED:** header `x-litellm-loop-intervention` (loop_breaker.py:177) ==
  what Hermes CP-3 reads (`run_agent.py:4361`, consume-once `conversation_loop.py:7960`). CP-3 is
  in the running gateway (consolidation @ fa02bd44) → **no Hermes change/restart needed.** (The non-
  streaming body field `x_loop_intervention` is NOT read by CP-3 — streaming header only;
  open for subagents, irrelevant for the main path.)
- **Test:** offline green — detector + prune re-run on 2026-09-01 (identical×4 → detected,
  cycle A-B×3 → detected, batch-distinct×6 → **no FP**, short → negative; prune: 1 block remains,
  dropped=3, tool_choice=none, last turn=directive). Local `kubectl kustomize` green (new
  ConfigMap hash `gfdh2g5552`, loop_breaker.py in the generated CM). **Gate for the live deploy
  (`kubectl apply -k`): the operator's go and ideally a real loop capture** (confirms that the window fits
  the real loop shape). Side effect of the deploy: refreshes the stale deployed overflow_notice.py
  → **CP-1 greedy-coerce goes live with it** (deployed = bk24g2d9ch, 8d, had only `_greedy_check`
  without coerce).
- **DEPLOYED 2026-09-02** (the operator ran `kubectl apply -k`): ConfigMap `bk24g2d9ch`→`gfdh2g5552`,
  pod `litellm-6cdc695b76-m6zwd` 1/1, restarts=0, "Application startup complete" without errors
  → both callbacks imported (LiteLLM imports callbacks before startup-complete, a hard abort
  on error did not occur). **So LIVE: loop_breaker + CP-1 greedy-coerce.** Strategy deliberately
  left at `maxSurge:0/maxUnavailable:1` (operator: never 2 pods / no node wedge; a ~minute blip does not matter).
  **OPEN — only the end-to-end real test remains:** confirm on a real loop that (1) the
  detector window (K≥3/period 2-5) catches the real loop shape and (2) CP-3 in the gateway consumes the
  header + collapses the history. Canary import in the container was classifier-blocked;
  kill switch `LOOP_BREAKER=0` armed.

### CP-3 · Hermes loop-signal-cleanup · Layer: Hermes · Status: **IMPLEMENTED** (commit `eae7ea3d74`, branch `consolidation`)
- **What:** Hermes reads the header `x-litellm-loop-intervention` → permanently collapses the loop
  turns in its OWN history (bloat at the root, instead of re-sending every turn
  and having LiteLLM re-detect).
- **Where (current anchors, the repo was in the middle of the consolidation):** 5 edits —
  `agent/agent_init.py` (`_loop_intervention_state=None` init) · `run_agent.py`
  (`_capture_loop_intervention` + in the Anthropic header path) · `agent/chat_completion_helpers.py`
  (streaming `_stream_created` wiring) · `agent/message_sanitization.py`
  (`collapse_loop_turns` — complete groups only, first occurrence + marker + post-loop tail,
  never separates tool_call/result; in `__all__`) · `agent/conversation_loop.py`
  (consume-once, fail-open, in the post-tool prune block). Full spec: [[cp3-hermes-loop-cleanup-spec]].
- **Test:** offline 17/17 green (identical/cycle/multi-call pairing/no-op safety).
  **Open:** live validation against a real loop capture with deployed CP-2 (header reception).
- **Control-flow caveat:** LiteLLM's `tool_choice=none` produces a text response without
  a tool call → the post-tool block may not fire in exactly THAT turn; collapse is
  fail-open/delay-safe (at the latest at the next tool turn/resume, CP-2 prunes again anyway).
  Not an error, at most a delay.
- **Architecture note:** since the spec, upstream Hermes has its OWN identical-call handling
  (`observe_call` notice + debloat stub, now in `tool_guardrails.py` next to our
  cycle detection → merged keep-both). CP-2/CP-3 remain as a **gateway safety net** (they act
  model-/client-side, not only for Hermes) + root-cause persistence hygiene. No conflict:
  upstream *notices*, our net *forces progress* (tool_choice=none) + *collapses history*.

### CP-5 · Base-skill reconciliation (3-way instead of losing upstream) · Layer: Hermes · Status: **IMPLEMENTED** (commit `9ce660653f`, branch `consolidation`)
- **Problem:** `sync_skills` protected locally edited base skills by *skipping* — but when
  upstream improved the **same** skill (sync matrix **case 4**: ours≠origin **and**
  theirs≠origin **and** ours≠theirs), the upstream innovation was **silently lost**. Exactly
  the trap we must explicitly avoid.
- **Solution:** case 4 → never overwrite *ours*, **snapshot the common ancestor**
  (`~/.hermes/skill-baseline/`), stage *theirs* (`~/.hermes/skill-reconcile/`), 3-way merge
  into the queue. `hermes skills reconcile [name] [--apply]` (+ `/skills reconcile`).
- **Merge (cheapest first):** trivial (only one side changed) → `git merge-file`/diff3 →
  **LLM** on conflict/prose/missing base. **Review-gated apply** (backup, re-baseline,
  manifest advance). **Fail-open:** without a backend, diff3 conflict markers, apply blocked.
- **Backend node-agnostic** (the operator's pattern: on the RTX update drive the **Spark**, on the
  Spark update the **RTX**, on the Mac Codex/Antigravity/Claude): `HERMES_SKILL_RECONCILE_BACKEND`
  = `http` (OpenAI-compatible, `..._URL/_MODEL/_API_KEY`) | `cmd` (prompt via stdin) | `none`.
- **Safety:** the stores live **outside** the skills tree (the loader never sees a half-merged
  SKILL.md); own `_rmtree_reconcile` guard (mirrors the #48200 wipe protection). Self-healing:
  the queue is reduced to the current case-4 set on every sync.
- **Important (inventory correction):** upstream only had the **block** half
  (`.org-provenance`/`user_modified` skip). The "adopt + re-patch" half **never** existed
  as our code — the consolidation did not drop anything. CP-5 builds it for the first time.
  Full design context: [[cp5-skill-reconciliation-design]].
- **Test:** offline green (full case-4 cycle, LLM conflict path, no-backend block, trivial,
  self-heal); existing sync suite unchanged green. **Open:** live merge against a real
  upstream skill bump with a configured peer backend.

### CP-6 · Microsoft Graph API email adapter · Layer: Hermes (gateway plugin) · Status: **IMPLEMENTED / carried** (commit `82ef37a4d4`, branch `consolidation`)
- **What:** `plugins/platforms/email/graph_adapter.py` (`GraphEmailAdapter`, OAuth2/Graph API:
  Mail.ReadWrite/Mail.Send, polling, sendMail, attachments, whitelist) + `__init__.py`
  auth-mode selector (`EMAIL_AUTH_MODE=graph|imap`). For tenants where IMAP is blocked by MFA/tenant
  policy (M365 Business).
- **Why a carry patch:** the operator's own feature, **not in upstream** (origin/main only has the
  IMAP/SMTP `adapter.py`). **We always need it** (operator) → travels as a commit on `consolidation`
  across rebases. Originally cherry-picked from `hermes-agent-test1@feature/graph-api-email-adapter`.
- **Verified:** imports against consolidation, subclasses `BasePlatformAdapter`, all
  abstract methods implemented, interface has not drifted despite the old base.
- **Graph only, no IMAP/SMTP/POP** (operator 2026-08-31, "now and forever"): the original
  SMTP send fallback was **removed** (commit `39b54e0432`) — a Graph sendMail failure raises loudly
  instead of silently degrading to SMTP. `EMAIL_AUTH_MODE=graph` enabled (in `~/.hermes/.env`);
  the auth selector then registers only `GraphEmailAdapter`, the IMAP `adapter.py` stays inactive.
- **LIVE since 2026-08-31**: deploy checkout `~/.hermes/hermes-agent` is on `consolidation`,
  account `<agent-mailbox>` (token in `~/.hermes/mail_oauth_token.json`). A re-auth may
  become necessary — operator: "if we have to test that again, so be it."
- **Lifecycle caution:** if upstream ever ships its own Graph email adapter → keep-both/
  reconcile as with the other carry patches.

---

## Existing (inventory)

### CP-0a · `-tools`/`-no-think` model-name routing · Layer: LiteLLM(+Hermes) · Status: **partly inert**
- **What:** base=chat, `-tools`=tool calling, `-no-think`=oneshot — each with its own sampling profile.
- **Finding:** the `-tools` auto-swap does NOT reach the Hermes agent loop (it always runs
  base). And `-tools` = thinking-off/pp1.5 is **counterproductive** per the sweep → when
  re-wiring, recalibrate to **thinking-on**. See [[qwen38-tool-loop-rootcauses]].
- **Where:** `litellm/config.yaml` (profiles), the swap logic belongs in LiteLLM (to be built anew).

### CP-4 · GridBook+DFlash2 on the Spark · Layer: vLLM/checkpoint · Status: **EVALUATED → REJECTED (speed)**
- **Result:** works (self-serve 4-fix chain instead of the #52883 cherry-pick: prefix-strip
  + contract re-attest + BF16 embed swap + BF16 lm_head swap), quality ≈ AQUA, Whisper
  fits — **but ~35 % slower** (CB dequant vs. AQUA's NVFP4+FP8 on sm121). On the
  bandwidth-limited Spark, speed is the top criterion after quality → **not adopted.**
- **Consequence:** Spark stays on AQUA+DFlash2; Whisper → MacBook. Details:
  [[spark-gridbook-eval-2026-08-31]] (`notebook/2026-08/spark-gridbook-eval-2026-08-31.md`).
  The fix scripts live on the Spark; #52883 remains the clean upstream path *if* the
  kernel speed disadvantage ever disappears.

## In the serving line (image, no runtime patch)
The "vLLM upstream package" seam #53977/#53978/#53979 + prefix cache #50897 (pc50897)
+ GridBook plugin 0.8.8 are baked into the image `sm120-pc50897-gridbook-088` — not a
runtime carry patch, but part of the reproducible state (see recipe + cutover doc).
