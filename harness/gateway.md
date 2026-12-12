# A gateway in front of the proxy: guards, injection, pseudonymization, and an honest null result (2026-12-11)

*Covers 2026-12-10 → 2026-12-11. All our clients talk to one OpenAI-compatible proxy. We put a small
gateway of our own in front of it. It checks and repairs tool calls and JSON, stops destructive loops by
rule instead of by token count, adds local knowledge only when a conversation brings a concept that is
new to it, and can pseudonymize personal data before anything leaves the house. The code is public:
[**TechPrototyper/harness-gateway**](https://github.com/TechPrototyper/harness-gateway) (Apache-2.0).
The first measurement against a real model says: it does no harm, and on the suites we have, it
changes nothing we can measure. That is the result; the rest of this page is what it is for and what
is still unproven.*

## Related work first

None of the ideas here is new, and several projects are further along. Please look at them before
this one:

- [vLLM Semantic Router](https://github.com/vllm-project/semantic-router)
  ([arXiv:2603.04444](https://arxiv.org/abs/2603.04444)): semantic routing in front of vLLM, with
  PII-aware routing.
- [Arch-Router](https://huggingface.co/katanemo/Arch-Router-1.5B)
  ([arXiv:2506.16655](https://arxiv.org/abs/2506.16655)): preference-aligned routing by a small
  generative router model.
- [LiteLLM](https://github.com/BerriAI/litellm) with
  [Presidio PII masking](https://docs.litellm.ai/docs/proxy/guardrails/pii_masking_v2): PII masking as a
  guardrail inside the proxy we sit in front of.

We do not claim to be first or better. What is different is only the combination and the place: a
small independent process in front of the proxy, so that guards and enrichment can be switched per
request and nothing is forked. Contributing individual pieces to those projects is an option we have
not decided on.

## What it does

The gateway streams every `/v1/*` call through without buffering and never sets a read timeout (only a
connect timeout), so a model that thinks for an hour is not cut off. Every stream ends with `[DONE]` or
an explicit error event. The rest is a chain of stages, each one switchable:

- **Tool-call guard and JSON guard.** Validate tool calls and `response_format` output, repair
  deterministically, retry inside the same client stream, reject otherwise. Error-free traffic costs no
  extra upstream call.
- **Loop guard.** Rule-based detection of destructive loops instead of token limits (next section).
- **Knowledge injection, only for new concepts.** A block from a local knowledge adapter goes in front of
  the last user turn only if that turn brings a concept new to the conversation, and only after a
  redundancy check (a ledger, lexical coverage, embedding windows, an optional reranker) finds the passage
  not already in the context. Inside a tool loop the same block is replayed byte for byte so the prefix
  cache stays valid. The thresholds are **not yet calibrated on real data**.
- **Router in shadow mode.** Hard rules, a dominance table that allows a redirect only with paired
  non-inferiority evidence, and an optional small learned model. It logs what it would do and changes
  nothing.
- **Pseudonymizer and escalation guard.** For optional cloud escalation: local PII detection (a separate
  process), consistent surrogates per session, back-translation including streams and tool arguments, a
  "carrying entity" check (rejects when masking would remove what the request depends on, and
  rejects by default), and a session taint: content from licensed sources with usage restrictions, and clients of the sensitivity class
  `confidential`, never leave the machine. Unknown state means refusal.
- **Opt-out per request.** `X-Gateway-*` headers or a `gateway` body field (`Bypass`, `Disable`, `Enable`,
  `Session`, `Escalate`, `Unmaskable`, `Sensitivity`). Switching off can only remove processing, never
  grant rights; the transport core, the content-free log and the confidentiality locks cannot be switched
  off.

## The loop guard: no token limits

The design rule is that there are **no token limits**: a gateway that counts how much a model writes
cuts off exactly the long, legitimate answers that are the point of a local model with a large context.
Either a loop is detected by what the model writes and does, or nothing is stopped. A destructive loop
is:

- a failing tool call `e`, then `e`, `e`, `e` again;
- a correct call `c` without progress: `c`, `c`, `c`;
- a pattern `c1 … cn` that repeats with no change of state;
- text without tool calls that repeats literally.

The occasion was a GSM8K run on the Spark ([note](../notes/inkling-on-the-spark-2026-12-11.md)): one
task ran past 80,000 tokens in a loop at temperature 0 while the speculative drafter accepted 7.8 of 8
tokens. The text was almost fully predictable, and nothing ended it. The guard runs for every client
in `observe` mode (it reports); in `enforce` mode a tool loop gets one last turn without tools, and a
looping stream is ended with a finish reason. We run `enforce` for the agent clients.

It stands on published work, which we took thresholds and ideas from (our thresholds are derived from
these sources and tested on synthetic cases; **not calibrated on real runs**):

- Pipis et al., "Wait, Wait, Wait… Why Do Reasoning Models Loop?"
  ([arXiv:2512.12895](https://arxiv.org/abs/2512.12895)): the criterion "a 30-gram occurs at least 20
  times", and the finding that looping is common at low temperature and under greedy decoding.
- Duan et al., "Circular Reasoning: Understanding Self-Reinforcing Loops in Large Reasoning Models"
  ([arXiv:2601.05693](https://arxiv.org/abs/2601.05693)): act only when the finding persists over time.
- Xie et al., "Word Salad Chopper" ([arXiv:2511.00536](https://arxiv.org/abs/2511.00536)): detection on
  hidden states. It reminds us that literal rules miss paraphrased loops and that the better detector
  sits in the engine.
- Bui, "Building Effective AI Coding Agents for the Terminal"
  ([arXiv:2603.05344](https://arxiv.org/pdf/2603.05344)): a fingerprint of tool name and arguments,
  detection from three occurrences in a window of 20 calls; a real halt is more robust than a hint.
- Roitman, "The Hitchhiker's Guide to Agentic AI"
  ([arXiv:2606.24937](https://arxiv.org/pdf/2606.24937)): stuck detection through lack of state change,
  and oscillation between states. We did not take over its hard caps on steps, tokens or time.
- Pydantic AI, ["Detect Loops"](https://pydantic.dev/docs/ai/harness/detect-loops/index.md): the four
  patterns, the threshold of 3, and care with blocks of few distinct characters.
- JetBrains, ["AI Agent Loops"](https://www.jetbrains.com/pages/ai-agents/architecture/ai-agent-loops/):
  polling is legitimate; a repetition is a loop only without a progress signal.

## The first measurement against a real model

Until 2026-12-11 the gateway had been tested against stubs only. The same suites ran on the same weights
(our [abliterated Qwen4 build](../notes/qwen4-abliterated-2026-12.md) on the RTX 5090), once straight to
the model and once through the gateway with the route pinned, knowledge injection **off**, tool guard and
JSON guard armed and the loop guard enforcing. No token or time limit anywhere.

| Suite | Direct | Through the gateway |
|---|---|---|
| Tool calls, 7 cases × 5, effort `xhigh` | 30 / 35 | 29 / 35 |
| JSON output, 5, effort `xhigh` | 5 / 5 | 5 / 5 |
| Multi-turn tool loop, 7 cases × 5, effort `low` | 31 / 35 | 34 / 35 |
| Median latency per request (suite) | 0.87 s | 1.25 s |
| Median wall time per run (loop) | 1.17 s | 1.41 s |
| Guard interventions (repairs, retries, loop breaks, escalations) | – | **0** |

Paired exact McNemar: tools and JSON, 1 vs 0, p = 1.0; loop, 1 vs 4, p = 0.375. **No difference is
significant, and the guards did not fire once.** Per case, the only differences are small: in the tool
suite one case went from 5/5 to 4/5; in the loop the "tool not offered" cases went from 4/5 to 5/5. One
of the four failures of the direct arm in the loop was an HTTP 502 from the proxy chain, not the model.
The case "the tool you would need is not offered" stays at 0 of 5 in the tool suite in both arms: the
model calls an offered tool with valid arguments for the wrong task, which a check of schema and syntax
cannot see.

What this means:

- The gateway does no harm, and costs about 0.25 to 0.4 s of median latency per request in our setup.
- With this model, at these reasoning levels, the guards had nothing to repair in about 75 runs through
  the gateway (40 suite requests, 35 loop runs). A guard
  against malformed output has no effect on a model that does not produce any. We read the guards as
  insurance for rarer events and for weaker or differently configured models, not as an improvement; we
  have **no evidence about rare events**, because we did not see any.
- What would show an effect is not measured yet: knowledge injection through the gateway (injection was
  off here), the router, PII recall on real text, a run long enough to meet a real loop.

The one measurement of injection we have is the earlier proxy prototype on stock Qwen4: SimpleQA n=492,
10.0 % closed book, 22.8 % with injection, and 58 % when the model searches the library itself as a tool
([note](../notes/knowledge-injection-2026-12.md)). That was not this gateway, and not the abliterated
checkpoint.

## Where it runs

The gateway sits in front of the LiteLLM proxy; clients keep calling functions, not models. Behind
them are two models: the abliterated Qwen4 on the RTX 5090 as the base model, and Inkling 2 Mini on the
DGX Spark as reviewer and judge (`local-judge` only there, `local-review` there first with the RTX card as fallback). The version in use is 0.1.2. The router stays in shadow mode, which is
how it will collect the evidence for "category → model" before it is allowed to redirect anything.

**Not done:** runs of the injection and the router against real models, calibration of the redundancy
thresholds and of the loop thresholds on real runs, PII recall on real text, and more than a few days
of production use. The repository's README says "tested against stubs"; the measurement above is the
first exception.
