# Flash-Next against Qwen4, paired, and who runs where (2026-12-11)

*Covers 2026-12-07 → 2026-12-11. The rule we set in November for replacing the main model on the
GB10 was: replace it only if nothing gets worse; speed is not a reason on its own. This note is the
paired evidence for that rule: Qwen3.8-Flash-Next on the GB10 against Qwen4-35B-A3B on the RTX
5090, on three public benchmarks and a coder run, with and without knowledge injection. The numbers
do not give a clean winner. We decided anyway, and say below on what.*

## Setup

| Arm | Model | Injection |
|---|---|---|
| A | Qwen3.8-Flash-Next on the GB10: abliterated FP4 mix, MTP n=4, FP8 KV, 262,144 tokens | no |
| B | as A | yes |
| C | Qwen4-35B-A3B, our [NVFP4 build](qwen4-on-the-5090-2026-12.md) on the RTX 5090, 860k tokens | no |
| D | as C | yes |

Same for all arms: reasoning effort `xhigh`, temperature 0, two parallel requests, the same prompts
and data (GPQA Diamond with a fixed shuffle per item, IFEval n=541, HumanEval+ n=164), scored offline.
The coder run is the pair harness from the [Qwen4 note](qwen4-on-the-5090-2026-12.md#as-a-coder-and-as-its-own-auditor):
ten private tasks, two runs each, 588 hidden test cases. "Injection" is the universal proxy of the
[knowledge-injection note](knowledge-injection-2026-12.md), with Qwen4 as the helper that writes the
search queries.

## Results

### Public benchmarks

| | Flash-Next (A) | Qwen4 (C) | Difference | Paired |
|---|---|---|---|---|
| IFEval strict (n=541) | 89.6 % | 81.3 % | +8.3 pp | **significant**: 80 vs 38 items, p = 0.00014 |
| GPQA Diamond (n=198) | 88.4 % | 83.8 % | +4.5 pp | not significant, 16 vs 7, p = 0.093 |
| HumanEval+ plus tests (n=164) | 93.9 % | 92.1 % | +1.8 pp | not significant, 5 vs 2, p = 0.45 |

On the three public benchmarks Flash-Next is ahead numerically; only IFEval is significant. HumanEval+
on the base tests (without the extra ones) puts Qwen4 ahead, 97.6 % against 96.3 %. The hardest GPQA
items (the ones nobody solves) are runaways for both models: both fall into reasoning loops on the same
questions.

### Injection helps one model, not the other

| | Without | With injection | Paired |
|---|---|---|---|
| Qwen4 IFEval strict | 81.3 % | **86.9 %** | p = 0.0012 |
| Flash-Next IFEval strict | 89.6 % | 89.1 % | 54 vs 51, p = 0.85 |

With injection the IFEval gap shrinks to 2.8 pp and is no longer significant (53 vs 41, p = 0.26).
GPQA and HumanEval+ do not change for either model.

### As a coder

| | Flash-Next | Qwen4 |
|---|---|---|
| Hidden test cases passed | 523 / 588 (88.9 %) | **572 / 588 (97.3 %)** |
| Runs fully solved | 17 / 20 | 18 / 20 |
| Total failures | **2** | 0 |
| Mean time per run | 2.2 h | 12 min |

The 49-case gap comes almost entirely from two total failures of Flash-Next: one empty answer after 84k
reasoning tokens, and one repetition loop ("000…") to the output limit. When Flash-Next runs through it is the better coder: 99.4 %
against 97.0 % on the 18 runs without a failure. The loop is reproducible: a repeat without any token
cap ran into the same loop again and ended at the engine's context limit (260,825 tokens, 2.3 hours). Counted by fully solved runs the two are
indistinguishable (2 vs 3, p = 1.0, n=20).

### Speed

The same benchmarks take days on the GB10 and hours on the 5090. Per task, Flash-Next needs 4.5 times
as long on GPQA, 7 times on IFEval and about 100 times on HumanEval+ (411 s against 3.6 s); most of the
GB10's time sits in a few runaways of 2.3 to 2.9 hours each. Qwen4 has its own runaways, on GPQA up to
the 860k limit.

## Where the data is weak

- **The IFEval scorer is not deterministic.** Upstream it uses an unseeded language detector and
  random defaults for missing parameters. The same data scored three times gave 89.65, 89.28 and
  89.65 % strict; the original run 89.09 %. That is about ±3 items. We rebuilt the scorer with fixed
  seeds and scored Flash-Next with it. The Qwen4 arms had been scored with the old one, so an error of
  about 0.5 pp in the A–C comparison is possible. It does not change the statement.
- **We lost data.** A scheduled system cleaner removes scratch files older than four days, and it took
  the raw data of the two Qwen4 arms (per-item IFEval results, the scorer environment) and the
  Flash-Next coder failure lists. We recovered per-item GPQA and HumanEval+ results for all arms and
  the Qwen4 coder runs; the IFEval pairs involving the injected Qwen4 arm are therefore unpaired tests
  (Fisher), which are the more conservative ones and agree with the paired ones where both exist.
  The raw data now lives elsewhere than a temp directory.
- **Injection errors.** The proxy reported errors for 52 of 1,198 injection calls in the Flash-Next
  arm (a source that was not connected in that run, rate limits of the live encyclopedia fetch); the
  runner retried up to three times and marked the item afterwards. Ten IFEval items are affected; leaving
  them out changes nothing (89.3 % against 89.8 % on the same items). In the Qwen4 arm 234 of 922 calls
  errored, mostly rate limits.
- **Different contexts.** Flash-Next ran at 262k, Qwen4 at 860k. That is why Qwen4's runaways on GPQA
  can reach 860k tokens.
- **The Qwen4 arms ran side by side** on one card; times are indicative.
- **n = 20** in the coder run is small. The two total failures are the finding, and two events cannot
  be made statistically safe.
- **Not measured:** agentic work with real tool chains, long context, German quality. We also did not
  test whether Flash-Next's loops are an effect of the highest reasoning level; a run at `high` would
  tell.

## Reading it against the rule

"Replace only if nothing gets worse" is not met: IFEval is clearly worse for Qwen4, GPQA and HumanEval+
are slightly worse (not significantly). It is clearly better as a coder, in reliability and in
time. The answer therefore depends on what the role weighs: instruction fidelity and knowledge
(Flash-Next) against reliability and speed in agent and coder work (Qwen4). Universal injection
closes most of the IFEval gap for Qwen4 and does nothing for Flash-Next.

## The decision (2026-12-11)

We stopped comparing and set the line-up, without further test rounds:

1. **The abliterated Qwen4 becomes the base model on the RTX 5090**, the model agents and coding
   harnesses run against ([chapter](qwen4-refusal-steered-2026-12-09.md)).
2. **Inkling 2 Mini becomes the code reviewer on the DGX Spark**, replacing Flash-Next there. It
   covers the abliterated Qwen4's known weakness (review: 46 of 60 correct against 54, 14 false alarms
   against 4) and it is a model from another family, which our rule for judges asks for.
3. **Qwen3.8-27B (AQUA) gets one more trial on the Spark** as an alternative reviewer and parallel model.
   If it shows no advantage over Inkling anywhere, it is removed.
4. **Embedder and reranker capacity moves from the Mac onto the Spark**, with or without AQUA.
5. **Then a few nights of mixed task queries against all two or three models.** If one model is better
   in a category, the gateway's router learns category → model. All models get the full gateway,
   injection included.

The gateway first, then this scenario. Step 2 happened the same evening
([Inkling on the Spark](inkling-on-the-spark-2026-12-11.md)); the gateway is the other piece of work of
that day ([page](harness-gateway-first-measurement-2026-12-11.md)).

Aggregates: [`evidence/results/flash-next-vs-qwen4-2026-12-11/summary.json`](../../evidence/results/flash-next-vs-qwen4-2026-12-11/summary.json).
