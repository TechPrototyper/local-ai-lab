# Gateways: functions instead of models, guards in front of the proxy

There are two gateway layers in the lab, and they do different jobs.

## The inference proxy: one endpoint, many boxes

A [LiteLLM](https://github.com/BerriAI/litellm) proxy puts the RTX, the Spark and the Mac helpers behind one
OpenAI-compatible endpoint. The point is not the proxy, it is the policy: consumers ask for a **function**
(`local-main`, `local-code`, `local-review`, `local-judge`, embedders, rerankers), and one file maps functions to
boxes, with reasoning level and output budget per function. A helper function degrades to whatever is loaded;
`local-judge` returns 503 rather than letting the main model review itself. When a box is being swapped for an
experiment, the honest answer is an error, not a quiet substitute.
Details and the September measurements: [`deploy/inference-gateway/`](../../deploy/inference-gateway/README.md).

## The small gateway in front of it

Things that apply to every client do not belong inside any single harness. They live in
[**harness-gateway**](https://github.com/TechPrototyper/harness-gateway), a small independent process in front of
the proxy (Apache-2.0, public, built on my own time):

- transport hardening: no buffering, no read timeout, every stream ends with `[DONE]` or an error event;
- tool-call and JSON guards that repair deterministically and retry inside the same stream;
- **loop detection by rule instead of token count**: the same failing call, a cycle without state change, literal
  repetition in the stream;
- **knowledge injection only for new concepts**, after a redundancy check, replayed byte-identically inside a tool
  loop so the prefix cache stays valid;
- a router in shadow mode: it logs what it would do and changes nothing;
- a pseudonymiser for optional cloud escalation, with content classes that never leave the machine: unknown state
  means refusal;
- a per-request opt-out protocol that can only remove processing, never grant rights.

Credits first: [vLLM Semantic Router](https://github.com/vllm-project/semantic-router),
[Arch-Router](https://arxiv.org/abs/2506.16655), LiteLLM with Presidio. The first real-model measurement is an
honest null result: no harm, no measurable gain on our suites in about 75 runs.
Report: [`harness/gateway.md`](../../notebook/2026-12/harness-gateway-first-measurement-2026-12-11.md).

## Where this goes

Prompt and rule optimisation from failures (GEPA), a locked grader for the gateway's evaluation, and a router that
learns category → model from nightly task queues. The idea of routing to the cheapest external open-weight
provider is parked on purpose: everything stays local for now.
