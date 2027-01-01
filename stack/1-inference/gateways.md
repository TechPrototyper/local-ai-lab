# Gateways: functions instead of models, guards in front of the proxy

*Two gateway layers sit in front of the engines, and they do different jobs. A third gateway, for tools, belongs to
the [platform services](../1-platform-services/README.md).*

## The LLM proxy: one endpoint, many boxes

A [LiteLLM](https://github.com/BerriAI/litellm) proxy puts the RTX, the Spark and the M4 Max helpers behind one
OpenAI-compatible endpoint. The point is not the proxy, it is the policy. Consumers ask for a **function**
(`local-main`, `local-code`, `local-review`, `local-judge`, embedders, rerankers). One file maps functions to boxes,
with reasoning level and output budget per function.

- A helper function degrades to whatever is loaded.
- `local-judge` returns an error rather than letting the main model review itself.
- When a box is being swapped for an experiment, the honest answer is an error, not a quiet substitute.

The proxy runs without a database and as a single process, so its in-process semaphores work without a second
service. About fourteen functional role names exist today.
Objects and the September measurements: [`archive/deploy/inference-gateway/`](../../archive/deploy/inference-gateway/README.md).
How the functions came about: [routes by function](../../notebook/2026-11/functional-routing-and-reviewer-search-2026-11.md).

## The small gateway in front of it

Things that apply to every client do not belong inside any single agent. They live in
[**harness-gateway**](https://github.com/TechPrototyper/harness-gateway), a small independent process in front of
the proxy (Apache-2.0, public):

- **transport hardening**: no buffering, no read timeout, every stream ends with `[DONE]` or an error event;
- **tool-call and JSON guards** that repair deterministically and retry inside the same stream;
- **loop detection by rule instead of token count**: the same failing call, a cycle without state change, literal
  repetition in the stream;
- **knowledge injection only for new concepts**, after a redundancy check, replayed byte-identically inside a tool
  loop so the prefix cache stays valid. Built, **switched off, unmeasured** through the gateway
  ([knowledge adapters](../2-apps-and-data/knowledge-adapters.md));
- **a router in shadow mode**: it logs what it would do and changes nothing;
- **a pseudonymizer for optional cloud escalation**, with content classes that never leave the machine. Unknown
  state means refusal;
- **a per-request opt-out** that can only remove processing, never grant rights.

Credits first: [vLLM Semantic Router](https://github.com/vllm-project/semantic-router),
[Arch-Router](https://arxiv.org/abs/2506.16655), LiteLLM with Presidio.

The first measurement against a real model is an honest null result: no harm, and no measurable gain on my suites in
about 75 runs (tools 30/35 against 29/35, multi-turn tool loop 31/35 against 34/35, paired p = 1.0 and 0.375).
Report: [a gateway in front of the proxy](../../notebook/2026-12/harness-gateway-first-measurement-2026-12-11.md).

## Next

Prompt and rule optimization from failures (GEPA), a locked grader for the gateway's evaluation, and a router that
learns category → model from nightly task queues. Routing to the cheapest external open-weight provider is parked on
purpose: everything stays local for now. See the [roadmap](../roadmap-2027.md#local-and-cloud-working-together).
