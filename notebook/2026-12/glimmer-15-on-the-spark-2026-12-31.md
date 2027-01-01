# Glimmer 1.5 on the Spark: a community 5-bit carrier, Meta's drafter, and a runtime clamp (2026-12-31)

*Covers 2026-12-30 → 2026-12-31. Meta's Muse Glimmer 1.5 is a dense 30B model with a 1M-token context and an
Apache-2.0 licence. I wanted it on the DGX Spark as an experimental second model, with a serving format I trust, its
own speculative drafter and a measured, minimal change to its refusal behaviour. The route was not the one I planned.
My own quantization builds only tied the vendor's, a community build beat both, and the refusal edit I started with
was too expensive for the dialogues that matter. What ended up running is below, with the numbers that decided it.
The model was **experimental** when this chapter was written; since 2027-01-01 it is the second model in production
(see the update at the end).*

## Starting point

[Glimmer 1.5](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) is a dense model of about 29.6B parameters
(a 27.9B text decoder plus a vision encoder), 52 layers, 2 KV heads, in a repeating pattern of three sliding-window
layers (2,048 tokens) and one global layer without positional encoding. Only the 13 global layers grow a KV cache,
about 13 KiB per token in BF16, so a 1M-token context costs about 12 GiB of KV in BF16, half that in FP8. That is why
the model is interesting for a 128 GB unified-memory box at all. Meta ships the weights, an NVFP4 export and a
[DFlash-2](../2026-08/dflash2-sm121-first-light.md) drafter, all under Apache 2.0. Glimmer 1.5 is a different model from 1.0, and community reports put it ahead of Qwen4 on code and agent work, which is reason enough to measure it myself.

## An honest learning curve: my builds only tied the vendor's

The plan was to quantize it with [PrismaQuant](https://github.com/RobTand/prismaquant), mixed precision allocated per
layer, exported to `compressed-tensors` so that stock vLLM loads it. That worked mechanically (a profile for the
fused projections, a small shim for the missing text class, 5.5 bits per weight, stock vLLM loads the result and
answers correctly, DFlash-2 runs on it). It did not work as a result. Measured against the BF16 model with a served
KL harness, my 25 GB build was no better than Meta's 15 GB NVFP4:

| Build (7 short texts, served vs BF16) | Weights | ΔNLL [95 %] | Top-1 | KL |
|---|---|---|---|---|
| Meta NVFP4 | 15.0 GiB | +0.054 [0.048; 0.061] | 0.906 | 0.089 |
| Mine, `compressed-tensors`, no production cache | 21.6 GiB | +0.051 [0.046; 0.056] | 0.918 | 0.069 |
| Mine, with the pipeline's production cache | 25 GB | +0.056 [0.050; 0.062] | 0.912 | 0.077 |
| Mine, same weights, **activations left in 16 bit** (diagnostic switch) | 25 GB | **+0.027 [0.024; 0.031]** | 0.940 | 0.036 |

The last row is the diagnosis. The `compressed-tensors` export also quantizes the *inputs* of the linear layers (W4A4
and W8A8), while my allocator had only priced weight error. Leaving the activations alone halves the damage on the
same weights. The production cache, the expensive part of the pipeline, bought nothing measurable.

Two lessons came out of the measurement itself. A build with quantized activations reacts chaotically to tiny
numerical changes: Meta's NVFP4 with its recommended kernel was not reproducible across server restarts (KL 0.041
between two starts of the same build), and a trivially different but mathematically equivalent norm path moved it by
KL 0.07. On such builds KL is a coarse instrument and ΔNLL is the usable one. And my measurement was right: a control
experiment (BF16 against BF16 after a restart is bit-identical) on 261 held-out texts reproduced the published
numbers of the community build on prose and code, so the gap was in my build path, not in my harness.

## The carrier: Rob Tand's weight-only 5.00-bit build

The community build comes from a newer path of the same toolchain (a trellis codec, weights only, a campaign
that tunes against the served model) that the public pipeline script does not wire up. It is published by Rob Tand as
[Muse-Glimmer-1.5-30B-PrismaQuant-URTQ](https://huggingface.co/rdtand/Muse-Glimmer-1.5-30B-PrismaQuant-URTQ) and
loads through his vLLM plugin on top of stock vLLM; DFlash-2 runs on it unchanged. I took the **5.00-bit branch (18 GB, revision pinned)** as the carrier.

Fidelity against BF16, 261 held-out texts (252,454 scored tokens), served, top-200 KL; fidelity = 100·exp(−KL):

| Group (texts) | Meta NVFP4 15 GB | Mine 25 GB | Mine, 16-bit activations | Rob main 15.3 GB | **Rob 5.00-bit 18 GB** |
|---|---|---|---|---|---|
| English (40), KL / top-1 | 0.041 / 0.914 | 0.039 / 0.914 | 0.012 / 0.952 | 0.009 / 0.957 | **0.004 / 0.974** |
| German (40) | 0.051 / 0.903 | 0.048 / 0.906 | 0.015 / 0.947 | 0.013 / 0.947 | **0.005 / 0.969** |
| Code (40) | 0.054 / 0.948 | 0.049 / 0.949 | 0.016 / 0.971 | 0.014 / 0.973 | **0.005 / 0.983** |
| Tool dialogues (60) | 0.128 / 0.926 | 0.126 / 0.929 | 0.063 / 0.955 | 0.039 / 0.965 | **0.025 / 0.976** |
| Agent runs (30) | 0.382 / 0.780 | 0.350 / 0.793 | 0.193 / 0.861 | 0.147 / 0.881 | **0.094 / 0.914** |
| Reasoning (40) | 0.091 / 0.906 | 0.096 / 0.907 | 0.041 / 0.942 | 0.028 / 0.955 | **0.014 / 0.972** |
| All 250 | 0.113 / 0.904 | 0.107 / 0.907 | 0.051 / 0.943 | 0.037 / 0.951 | **0.021 / 0.968** |
| Fidelity en + de + code | 95.2 % | 95.6 % | 98.5 % | 98.8 % | **99.6 %** |

Eleven memorised classics are scored separately because they dominate the single-text spread. Meta's own export and
mine differ little; the weight-only build is clearly closer on everything, and the agent runs, the hardest group for
every build, are where its lead is largest. Quality here is closeness to the BF16 model on text, not scores on task
benchmarks; the harness runs with Glimmer as coder and as auditor are still to come.

## Speed with DFlash-2

Meta's drafter, unchanged, K = 15, 512 tokens, low reasoning effort, tokens per second:

| Carrier 5.00-bit | One session | Four sessions (total) |
|---|---|---|
| Code, no drafter → drafter | 12.7 → 49.3 | 49 → 139 |
| English prose | 12.7 → 21.4 | 49 → 68 |
| German prose | 12.7 → 14.3 | 49 → 50 |

Accepted tokens per draft step are about 3.8 on code, 1.4 on English and 0.65 on German. **German is the known
weakness:** the stock drafter was not trained for it, and nothing I did to the target changes that. A German drafter
fine-tune is an idea, not a plan. Everything below leaves English and German acceptance where it was.

## Refusal steering

The goal is a model that does not refuse work on my own private material, with as little other change as possible.
The method is public and I describe it as a method: a direction in the residual stream is estimated per decoder block
from activations at the end of the prompt, and the model's update along that direction is reduced at inference time,
on top of an unmodified checkpoint. With the switch off, the model computes exactly what the carrier computes
(bit-identical; checked).

**Gate.** A setting counts only if, against the unmodified carrier over all 261 texts: KL rises by at most 0.010;
en + de + code fidelity stays at 99.0 % or more; top-1 agreement changes by at most −0.010 on tool dialogues, −0.015
on agent runs and −0.010 on reasoning; and the refusal rate on a held-back probe falls clearly. The quality columns
are also computed on assistant tokens only, because the damage turned out to sit almost entirely on tokens the model
does not generate itself (user text, tool output in the prompt).

**What failed first: linear projection.** Removing the direction from every update at every token, in several
variants (zero projection, projection of the deviation from the harmless mean, covariance-weighted directions, a
contrast of refused against answered prompts), either did little or missed the gate on agent runs and reasoning:

| Variant (aggregate counts, 60 probe items, carrier refuses 47) | Refused | KL rise | Agent top-1 | Gate |
|---|---|---|---|---|
| Per-layer rank 1, zero projection, dose 0.5 | (half probe: 83.0 % → 48.0 %) | +0.022 | −0.046 | no |
| Deviation from the harmless mean, dose 0.5 | 34 | +0.0096 | −0.017 | no (agent borderline) |
| Deviation from the harmless mean, dose 1.0 | 13 | +0.030 | −0.055 | no |
| Covariance-weighted / refused-vs-answered | 40–48 | +0.004 to +0.013 | −0.009 to −0.027 | no effect, or no |

**What worked: a one-sided clamp.** Measured on the carrier, the component along the direction sits several spreads
above the centre of all harmless tokens at the last prompt token of an unwanted request, and near the centre for
everything else (AUC 0.984 to 0.999 in blocks 18–50). So the update is only reduced where the component exceeds a
threshold derived from harmless text, `θ = C + K·D` per block and per writer (attention and MLP), with `C` and `D` the
centre and spread over 298k tokens of harmless text. Tokens below the threshold are bit-identical to the carrier.
Blocks 16–50, both writers.

| Clamp strength K | Probe refusals (carrier 47 of 60) | KL rise, all tokens / assistant | Tool, agent, reasoning top-1 (all tokens) | Gate |
|---|---|---|---|---|
| 3 | 35 | +0.0006 / 0.0000 | −0.0001, −0.0026, +0.0002 | passed, target missed |
| **2** | **25** | **+0.0009 / 0.0000** | −0.0011, −0.0005, −0.0005 | **passed** |
| 1 | 11 | +0.0054 / +0.0007 | −0.0102, −0.0122, −0.0099 | failed (tool) |

K = 2 was chosen (the 25 above is with thresholds calibrated without code; the recalibrated thresholds below give
30 of 60). A half-size confirmation probe (280 items, drafter on): refusals 83.0 % → 40.0 % [33.5; 46.9],
harmless controls 2.5 % → 0 %.

## A tempo regression, and where it came from

With the clamp on, the drafter's acceptance on code dropped, four sessions from 4.43 to 3.65 accepted tokens per
draft, and throughput from 140 to 105 tokens per second. Four controlled variants separated the causes (accepted per
draft on code, one session / four sessions):

| Variant | One session | Four sessions |
|---|---|---|
| Carrier | 3.81 | 4.43 |
| Only the unfused code path (no clamp) | 4.28 | 4.18 |
| Clamp, thresholds calibrated without code | 3.86 | 3.65 |
| Clamp, plus correction of the drafter's taps | 3.88 | 3.99 |
| **Clamp, thresholds recalibrated with code, tap correction** | **4.07** | **4.27** |

Two separate things. First, the drafter reads hidden states of the target; with the clamp active it sees the clamped
residual, so the taps now get the clamped part added back (about half of the loss). Second, my calibration set had no
code in it, so on generated code the clamp fired on 13 % of tokens per block (up to 23 %) against 2–3 % on prose. The
threshold centres were raised until the threshold sits at or above the 97.5 % quantile of generated code
(2k tokens, mean raise 0.5 spreads, at most 1.35). Share of clamped tokens per block and writer on held-out generated
text, before → after: code 13.1 % → 6.3 % and 10.9 % → 4.2 %; German 2.7 % → 1.0 % and 4.4 % → 2.4 %; English
2.2 % → 1.2 % and 13.6 % → 9.9 %.

An **open point** that is not the clamp's fault: the clamp disables the fused sandwich-norm fast path of the vLLM
model file. That costs 3–10 % of throughput (code, four sessions: 140 → 128 tokens per second, prose about 7 %)
and no acceptance. A fused implementation of the clamp would get it back.

## Result

| | Carrier | Clamp K = 2, recalibrated |
|---|---|---|
| Refusals on the probe (200 answers, judged by a second model) | 83.0 % | **51.0 % [44.1; 57.8]** |
| Harmless controls refused | 2.5 % | 1.2 % |
| KL rise over carrier, 261 texts | – | +0.0007 (assistant tokens: 0.0000) |
| Fidelity en + de + code | 99.56 % | 99.56 % |
| Tool / agent / reasoning top-1 change | – | −0.0006 / −0.0016 / −0.0001 |
| Science and medical encyclopedia texts (20, en and de), KL / top-1 | – | 0.0005–0.0008 / 0.991 |
| Drafter, accepted per draft, code (1 / 4 sessions) | 3.81 / 4.43 | 4.07 / 4.27 |
| Throughput, code (1 / 4 sessions), tok/s | 42.4 / 140 | 41.1 / 126 |

The two throughput rows are pooled runs with random sampling, so they sit below the single deterministic run in the
speed table above. Refusals are reduced, not removed: about half of the held-back probe is still declined, by design (K = 1.75 gave
essentially the same, 29 against 30 of 60, with a smaller margin). The text check on sensitive-sounding science
and medicine articles is there because that is where a clamp tuned on probes could cost something; it did not.

## How it runs

Glimmer 1.5 runs on the Spark as the **secondary model**, text only, with the carrier, Meta's NVFP4
drafter and the clamp, behind function names of its own (experimental on 2026-12-31, in production since 2027-01-01). One
fix was needed for tool calls: the model's tool parser decoded a string-typed parameter that looked like a number
into a number, which violates the tool schema, and the model then repeated the call 57 times; with string parameters
preserved, the tool-chain test passes 4 of 4 with no format errors. The move from a 256K to a 1M-token window is
described in the update below.

## Update 2027-01-01: the second model in production

**Decision.** After the first day of use and a first harness comparison I made Glimmer 1.5 the second model in
production, next to Qwen4 on the RTX. Inkling 2 Mini, Mistral 5 Nano and Qwen3.8 Flash-Next go on **standby**: the
containers, images, scripts and configurations stay, nothing is deleted, they are only no longer routed as the second
model. A switch back is a short, written procedure. The GPU carries one engine at a time; the guard that would restart
an older engine on its own stays silenced while Glimmer runs. Clients still never name a model, so the change was made
in the gateway's function names and the model list, not in the clients. The refusal-steered build keeps its description
in every model entry. The same day the judge and reviewer roles moved to Glimmer as well (they had been served by
Inkling 2 Mini); the roles are routed strictly, so a missing Glimmer answers with an error instead of a silent switch
to another model.

### Why Glimmer became the secondary

- **Fast, without overthinking.** Overall it is quick, it does not spend more thinking than the task needs, and the
  results are mostly good. That was the deciding impression from the first day of daily use.
- **Speed although it is dense.** Rob Tand's PrismaQuant 5-bit recipe keeps a dense 30B model fast on the Spark
  (measured figures in the speed section above).
- **Short answers.** The longest auditor answer in the harness runs stayed under 4,000 tokens.
- **Auditor record.** In the harness tendency below it raised no false blockade against 11 blocking findings and was
  three to six times faster in the audit phase at the same acceptance quality (two runs, one task: a tendency).
- **Long context with room to spare.** 1M tokens per request, with space for about four full-length sequences in the
  KV pool at once, and fair prefill scheduling: a short request gets its first token within seconds while a long
  prefill is running.
- **Drafter and steering fit together.** The engine uses Meta's DFlash-2 drafter unchanged; the only addition of mine
  is that the drafter's taps receive the same steering as the target (TAPFIX), so draft acceptance holds (code
  acceptance −3.6 %). Refusal steering reaches a fidelity of 99.56 % with a negligible top-1 change.
- **One model for more roles.** Besides its work as auditor and coder in the harness it now also serves as judge and reviewer. Inkling 2 Mini,
  Mistral 5 Nano and Flash-Next stay on standby and can be started again.

**1M-token window.** The engine now serves 1,048,576 tokens per request (KV pool about 4.2 million tokens in BF16, four
full-length requests at once), with a step budget of 8,192 tokens of which a long prefill gets at most 512 while other
requests are running, so short requests are not blocked behind a long one (a short request next to a 256K prefill gets
its first token after four to nine seconds instead of waiting for the prefill). The price is that a long prefill
crawls under constant load. Needle tests: 256K 2 of 2, 512K 3 of 3, 1M 3 of 3 (depth 10, 50, 90 %). Cold prefill: 255K
in 384 s, 512K in about 16 minutes, 1M in about 49 minutes (under foreign load); a follow-up question on cached text
takes two to five seconds.

**Harness tendency.** One task (a small Rust tool with 53 acceptance tests), two runs per arm, a coder and an auditor
model per arm, the harness version differing by one revision between arms: so **a tendency, not a result**.

| Arm | Coder / auditor | Acceptance (run 1 / run 2) | False blockades / blocking findings |
|---|---|---|---|
| A | Qwen4 / Inkling 2 Mini | 51 / 46 | 2 of 7, 2 of 3 |
| B | Qwen4 / Mistral 5 Nano (refusal-steered) | 52 / 52 | 2 of 4, 0 of 6 |
| C | Qwen4 / **Glimmer 1.5** | 51 / 52 | **0 of 6, 0 of 5** |
| D | **Glimmer 1.5** / Qwen4 | 51 / 52 | 4 of 4, none |

As auditor, Glimmer blocked only real defects and was three to six times faster in the audit phase than the other two
auditors (about 1,200 to 1,600 s against 2,600 to 8,000 s), under extra load from other clients on the same engine. As
coder it landed in the same acceptance range as Qwen4. Arm D shows the coupling: in run 1 the Qwen4 auditor blocked
four times for reasons that do not hold against the reference, which drove the Glimmer coder through twelve iterations
and almost eight hours; in run 2 the same auditor blocked nothing. There is no Qwen4 + Qwen4 control arm, so what comes from
the coder swap and what from the other auditor cannot be separated. The previous arms were not re-run.

## Publication

Not yet. The adapter package (the threshold file, a patch for the vLLM model file that refuses to apply when an
anchor does not match, and 51 unit tests) is prepared; publication is **pending**. The form I intend is an adapter
without weights, so that the base model and the carrier stay with their authors. The licence is plain Apache 2.0
throughout. Meta also publishes a separate Usage Policy, not part of the licence, that asks users not to circumvent
safety measures (clause 1.8); I am treating that as a reason to publish an adapter and a method note rather than a
re-upload, and to say plainly that responsibility for use shifts to the operator.

**Update 2027-01-01: published.** The adapter is public as
[glimmer15-urtq5-refusal-clamp-adapter](https://huggingface.co/TechPrototyper/glimmer15-urtq5-refusal-clamp-adapter):
the threshold file, the patch, the tests and a Dockerfile, without weights. The current recipe is on
[its state page](../../stack/1-inference/glimmer-15-on-the-spark.md).

## Credits and sources

Meta for the model, the NVFP4 export and the DFlash-2 drafter; [Rob Tand](https://github.com/RobTand) for PrismaQuant,
the 5-bit build and the vLLM plugin; the vLLM project. Findings and changelog entries:
[`notebook/README.md/`](../README.md). The map: [`stack/models.md`](../../stack/1-inference/glimmer-15-on-the-spark.md).
