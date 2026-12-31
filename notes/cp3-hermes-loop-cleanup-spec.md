# CP-3 · Hermes loop-signal cleanup — apply-ready patch spec

Second part of the force-progress loop-breaker (complement to CP-2 in LiteLLM). Hermes
reads the out-of-band signal that LiteLLM sets on loop detection and **collapses
its OWN conversation history** (the repeated tool-call turns) → bloat removed at the
root. Described semantically (not line-number-fragile), since the repo is in the middle of
the consolidation. Fail-open, consume-once, never break the tool_call↔tool_result pairing.

## Signal contract (from CP-2/LiteLLM)
Response **header** `x-litellm-loop-intervention` = JSON:
`{"kind": "identical|cycle", "period": int, "reps": int, "dropped_turns": int, "signature": str}`
(Primary channel is the header, because Hermes streams and the raw httpx response with headers
is available there; body field `x_loop_intervention` as a fallback on the non-streaming path.)

## Edit 1 — read + stash the signal (run_agent.py, next to the `_capture_rate_limits` cluster ~4041)
Init next to `self._rate_limit_state = None`:
```python
self._loop_intervention_state = None
```
New method (pattern: `_capture_rate_limits`):
```python
def _capture_loop_intervention(self, http_response) -> None:
    """Parse x-litellm-loop-intervention header (out-of-band loop-breaker signal)."""
    if http_response is None:
        return
    headers = getattr(http_response, "headers", None)
    if not headers:
        return
    try:
        raw = headers.get("x-litellm-loop-intervention")
        if raw:
            import json
            self._loop_intervention_state = json.loads(raw)
    except Exception:
        pass  # never let header parsing break the loop
```

## Edit 2 — wire into the streaming capture (chat_completion_helpers.py, `_stream_created` ~3931)
Insert next to the existing captures:
```python
agent._capture_rate_limits(response)
agent._capture_credits(response)
agent._capture_loop_intervention(response)          # <-- NEW (CP-3)
```
(Optional non-streaming fallback: in `normalize_response`, read the body field
`x_loop_intervention` via `model_extra` into `provider_data["loop_intervention"]`.)

## Edit 3 — collapse own history (conversation_loop.py, in the post-tool prune block ~7378-7404)
After the existing `prune_tool_results_only` commit (`messages = _pruned_msgs`), NEW:
```python
_li = getattr(agent, "_loop_intervention_state", None)
if _li:
    try:
        messages = _collapse_loop_turns(messages, int(_li.get("dropped_turns", 0)))
        agent._session_messages = messages
        agent._persist_session(messages, conversation_history)  # or the atomic prune-persist discipline
    except Exception:
        logger.debug("loop-collapse skipped", exc_info=True)  # fail-open
    finally:
        agent._loop_intervention_state = None   # consume-once
```
Helper (next to the other history helpers, e.g. message_sanitization.py):
```python
def _collapse_loop_turns(messages, dropped_turns):
    """Removes the last `dropped_turns` COMPLETE assistant-tool_call groups
    (assistant turn with tool_calls + all associated role:tool rows) from the tail,
    keeps the first occurrence + a marker. Never breaks the pairing."""
    if not dropped_turns or dropped_turns < 1:
        return messages
    # indices of the assistant-tool_call turns (in order)
    a_idx = [i for i, m in enumerate(messages)
             if m.get("role") == "assistant" and m.get("tool_calls")]
    if len(a_idx) <= dropped_turns:
        return messages  # too few -> defensively do nothing
    # first assistant turn to remove = the (len-dropped_turns)-th
    cut = a_idx[len(a_idx) - dropped_turns]
    # NOTE: if the force-progress response (text, without tool_calls) is already
    # appended, it sits BEHIND the last tool row -> it is preserved,
    # since we only cut up to the last role:tool of the loop. Keep marker + tail after the loop.
    # Find the end of the loop (last role:tool after the last loop assistant)
    last_a = a_idx[-1]
    end = last_a + 1
    while end < len(messages) and messages[end].get("role") == "tool":
        end += 1
    kept_head = messages[:cut]
    marker = {"role": "user", "content": "[Loop-Breaker: wiederholte Tool-Aktion aus der Historie entfernt (Kontext-Rettung).]"}
    tail_after_loop = messages[end:]   # e.g. the force-progress text response
    return kept_head + [marker] + tail_after_loop
```

## Invariants
- **Remove complete groups only** (every role:tool has its assistant parent in the removed span) → `close_interrupted_tool_sequence` (message_sanitization.py:296) stays consistent.
- **Consume-once** (`_loop_intervention_state=None` after application), gated on `signature` if duplicate signals are possible.
- **Fail-open** (try/except → no-op), like the existing prune block.
- **Persistence** via the existing atomic prune-persist discipline (archive_and_compact + _DB_PERSISTED_MARKER) instead of a naive double write.

## Test before deploy
Offline: run a loop `messages` sequence through `_collapse_loop_turns` (identical + cycle)
→ check: N groups gone, first + marker + post-loop tail remain, no dangling role:tool.
Then live against a real loop capture (with deployed CP-2), verify header reception.
