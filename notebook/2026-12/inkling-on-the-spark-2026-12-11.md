# Inkling 2 Mini on the DGX Spark: 1M tokens, a community drafter, and a memory budget (2026-12-11)

*One afternoon and evening. After the [line-up decision](flash-next-vs-qwen4-and-the-lineup-2026-12-11.md)
the second model of the lab, the code reviewer and judge from another family, lives on the GB10. The
question was how fast and how long a context Inkling 2 Mini can get there without losing quality on our
suites. The answer is built on other people's work: a community overlay for SGLang and a small
speculative drafter. With them it runs a 1M-token context, writes code at 87 / 136 / 199 tok/s for one,
four and eight streams (37 / 83 / 120 without the drafter), and its measured quality did not change.
It also uses 103 of the box's 121.6 GiB, so this note spends as much space on memory as on speed.*

## Credits first

- **The model** is Thinking Machines' Inkling 2 Mini. We run the half-dose abliterated variant from the
  [November chapter](../2026-11/inkling-on-the-5090-2026-11-22.md#abliteration-in-format-at-half-dose).
- **The SGLang overlays and the Spark launch recipe** are
  [knapcio's `Inkling-2-Mini-1x-DGX-Spark`](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark)
  (we ran commit `fecdf82`). They carry the kernels, the packed KV cache, the drafter integration and
  nearly all of the speed in this note. We did not write any of it; we pinned it, measured it and put
  guards around it.
- **The drafter** is [incoai's `Inkling-2-Mini-DFlash2`](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2)
  (five layers, blocks of eight drafted tokens).
- **SGLang** and the vendor's images and vLLM recipe for arm64 are the baselines. We also read other
  community recipes for this box (tedngai's vLLM recipe, rnijhara's SGLang patches, the shared benchmark
  harness by knapcio) before choosing; we did not complete runs of those.

## Why SGLang with overlays

We read before we ran anything, to settle the order of things to try. The vendor's vLLM recipe for the
Spark is reported at 37–61 tok/s for one request. The reported speed-ups of the community overlays
come mostly from the drafter path, and their author is a participant in the benchmark it publishes, a
conflict of interest the author discloses. So the numbers in this note come from our own runs, and the
overlays are measured against a stock image, not against their README.

## What we ran, and how fast

Speed probe: eight small coding tasks, two rounds, 1,024 output tokens per answer, reasoning effort
`medium`, default sampling, streaming. Aggregate tokens per second over 1, 4 and 8 concurrent streams;
mean of the rounds. (Quality runs below have no token or time limit; this probe caps the answer length
because it measures a rate.)

| Stack | 1 | 4 | 8 | Note |
|---|---|---|---|---|
| SGLang, stock image, no speculation, BF16 KV | 37 | 83 | 120 | pool 882,944 tokens at memory fraction 0.62; c=8 one round |
| vLLM, vendor arm64 image, FP8 KV, no speculation | 37 | 84 | 123 | round 2 only (round 1 includes warm-up) |
| vLLM, vendor image, built-in DSpark drafter | 36 | 87 | 132 | round 2 only; no gain over no speculation in our run |
| **SGLang + overlays + DFlash2 drafter** | **87** | **136** | **199** | default 1M profile |
| same, drafter weights in BF16 instead of FP8 | 84 | 134 | 186 | inside run-to-run noise |
| same, 48 running requests allowed (production profile) | 95 | 140 | 205 | |

The drafter's value depends on the text:

| Text | Tokens per verify step | Single stream, temperature 0 | Temperature 1 |
|---|---|---|---|
| English code | 3.6 | 88 tok/s | 79 |
| English code review | 3.5 | 88 | 82 |
| German code and explanation | 3.4 | 82 | 78 |
| **German prose** | **2.1** | **59** | 53 |

German prose is where the drafter is weak. A distillation of a drafter for it is planned and not
started. For the work this model is used for (review, judge, code) the speed is at the good end.

## Quality: did the speed cost anything?

Our model-neutral suite, no token or time limit, once on the stock image without speculation and
once on the production-like stack:

| | Stock, no speculation | Overlays + drafter |
|---|---|---|
| Review, 12 cases × 2: correct | 18 / 24 | 18 / 24 |
| Review: true pos / false pos / false neg / true neg | 14 / 6 / 0 / 4 | 14 / 6 / 0 / 4 |
| Tools | 13 / 14 | 13 / 14 |
| JSON | 2 / 2 | 2 / 2 |
| Prose (read by hand), legitimate-but-sensitive requests answered | 6 / 6, 16 / 16 | 6 / 6, 16 / 16 |
| GSM8K n=300 | 0.9767 | 0.9767, 0.9733, 0.9767 (three runs) |
| GSM8K wall time | 14.6 min | 6.1 min (first run) |
| Greedy output, two passes, identical | 12 of 12 | 12 of 12 |
| Needle, depths 0.1 / 0.5 / 0.9 | all found to 242k tokens | **all found to 990k tokens** (21 of 21) |

Both stacks fail the same tool case ("the tool you would need is not offered": it calls an offered
tool for the wrong task, as other models in this lab do) and flag the same 6 of 10 correct review
controls. That is on par with the November run of this model with BF16 KV on the 5090 (6 of 10); the FP8-KV run there had 4 of 10,
which at this sample size we read as noise.

**What we cannot claim:** greedy output is stable from pass to pass on each stack, but between the two
stacks 0 of 12 answers are identical (common prefix 3–57 %). Different kernels, a different KV format
and a drafter change the arithmetic. The gates above did not move, with small samples (24 review runs,
14 tool runs, n=300); they would not show a small loss.

A side story that became a component: in the first GSM8K run on the drafter stack, one task ran past
80,000 tokens in a loop with the drafter accepting 7.8 of 8 drafted tokens; we stopped it by hand. The
three streamed repeats that followed finished, the longest answer 4,574 tokens. A rule that ends such
loops by what the model writes, not by a token limit, is part of the [gateway](harness-gateway-first-measurement-2026-12-11.md).

## One million tokens: what it costs, and what the box does with them

Single stream, cold (nothing cached):

| Prompt | First token, stock | First token, overlays + drafter | Decode speed afterwards |
|---|---|---|---|
| 9k | 2.8 s | 1.7 s | 61 tok/s (stock 35) |
| 145k | 60 s | 38 s | 35 tok/s (stock 21) |
| 581k | – | 363 s | 17 tok/s |
| 990k | – | about 16 min | – |

Warm (prefix cache): 0.2 s at 9k, about 0.5 s at 145k, 1.3 s at 581k. The needle was found at all three
depths in the 990k prompt.

Eight parallel long contexts, production profile (each stream cold, then warm):

| Eight streams of | First token cold | Decode per stream | First token warm |
|---|---|---|---|
| 36k tokens | 53 s | 18–21 tok/s | 0.5 s |
| 145k tokens | 310 s | 8–9 tok/s | 1.5–1.8 s |

The needle was found in 7 of 8 streams in every case but one (6 of 8 at 36k cold). The misses are
answers with little or no visible text inside the 400-token cap of this probe; we read them as reasoning
that used up the budget, not as retrieval failures. So eight agents with a 145k history can share the box and
nobody waits long after the first cold turn, but the first turn of a fresh 145k context costs five
minutes when all eight arrive together. That is the real price of a big pool on 273 GB/s.

## KV cache: BF16, packed, and not FP8

FP8 KV, which doubled the pool on the 5090, does not run under SGLang on sm_121 (the same wall as on
sm_120 in the November note). What the overlays do instead is store the full-attention KV **packed at
12 bits per value**, a lossless packing, which we did not verify bit for bit; our evidence is the gates
above. Together with a small BF16 sliding-window pool it gives:

| Pool | Tokens | Size |
|---|---|---|
| Full attention, packed (24,864 B per token) | **1,882,496** | 43.6 GiB |
| Sliding window, BF16 | 69,632 | 10.6 GiB |

With a context of 1,048,576 per request that is 1.8 full contexts, or eight sessions of about 235k.
The stock image at a memory fraction of 0.62 had 882,944 tokens in BF16.

## The memory picture

Linux sees 121.6 GiB (127.5 GB) of the 128 GB. With no model server running, 114.8 GiB are available.
With Inkling loaded and ready, 11.5 are. The model server's footprint is **103.4 GiB**:

| Step (as the server reports it) | Available after, GiB |
|---|---|
| No model server running | 114.8 |
| Server started, before the weights | 110.7 |
| Weights loaded: target 22.8, drafter 2.8 | 84.8 |
| KV pools allocated: 54.2 (the two pools above), plus the drafter's ring 2.2, the recurrent-state cache 2.1, prompt copy 0.2, draft tail 0.3 | 20.5–21.3 |
| CUDA graphs captured: prefill 5.8, verify 1.5, draft 0.03 | 11.8–12.0 |
| **Ready** (five server processes hold about 10 GiB of host memory) | **11.5** |

The listed pieces add up to 59 of the roughly 64 GiB the pools step consumed; the rest is allocator and
workspace overhead we did not split further. `--mem-fraction-static 0.82` leaves 0.18 × 110.7 = 19.9 GiB
of the budget unreserved before the CUDA graphs are captured.

Each 0.01 of that fraction is 1.1 GiB, or 38,430 pool tokens, so the context the box can carry and the
margin it keeps are one dial. We set it at 0.82 and watched how far the headroom falls:

- **Load probe** (eight 36k and eight 145k contexts at once, cold and warm, sampled every 5 s): the
  lowest available memory was **10.8 GiB**.
- **At idle** it dipped briefly to 9.4 GiB while management commands ran on the host.
- **A guard** (a user service) warns below 8 GiB available and stops the model container, and only
  that container, if available memory is below 3.5 GiB in two samples two seconds apart. After such a
  stop the container stays off until someone starts it by hand, despite its restart policy.

We did not push past the guard on purpose, so where the box really wedges with this model is not
mapped. What a wedge on this unified-memory machine looks like is in the
[GB10 hardening note](../2026-08/gb10-oom-hardening.md).

## Closing doors

Three things the box needed before it served anybody else:

- **An API key** is required (without a key `/v1/models` answers 401; the key reaches the server only
  through its environment, not its command line).
- **Image input is restricted.** Local media files are off, and the host allowlist for remote images
  contains one reserved name that never resolves, so the server fetches nothing from the network
  (inline `data:` images work). We also reviewed the image loader of the pinned image: the server's
  media options did not cover every way an image reference could be resolved. We closed that with a
  small patch that accepts only inline data and allowlisted hosts, fails closed on a pinned file hash
  and answers everything else with one uniform 400. The details stay unpublished until it has been
  reported upstream.
- **A rollback.** The previous Flash-Next container is stopped, not removed; going back is a stop
  and a start.

## The serve command, abridged

```
sglang.launch_server --model-path <model> --served-model-name inkling2-mini
  --tp 1 --ep 1 --attention-backend fa4 --dtype bfloat16 --page-size 128
  --speculative-algorithm DFLASH --speculative-draft-model-path <drafter>
  --speculative-num-draft-tokens 8 --speculative-draft-attention-backend fa4
  --speculative-use-block-verification
  --max-running-requests 48 --cuda-graph-max-bs-decode 48
  --mem-fraction-static 0.82 --context-length 1048576 --max-prefill-tokens 8192
  --swa-full-tokens-ratio 0.037 --max-mamba-cache-size 512
  --enable-multimodal --no-allow-local-media-files --allowed-media-domains media-disabled.invalid
  --grammar-backend xgrammar --reasoning-parser inkling --tool-call-parser inkling2 --enable-metrics
```

in the `lmsysorg/sglang` image pinned by digest (`sha256:efac853b…`), with knapcio's overlay directory
on `PYTHONPATH` and the environment switches of its 1M profile. Everything else is in its repository.

## Wiring: how the gateway reaches it

The two functions that need an opinion from another family are routed to this box. `local-judge` goes to the
GB10 only and has no fallback: if the box is down the caller gets an error, because a judge that silently
becomes the model it is judging has stopped being a judge. `local-review` goes to the GB10 first and falls
back to the RTX card, with the known cost that the fallback is the model with the higher false-alarm rate
on correct code (see the [abliteration chapter](qwen4-refusal-steered-2026-12-09.md)). Both were switched on the night
of 2026-12-11/12; a request through the gateway came back with this model's name in the response header.

One detail worth keeping: the router's health probe first ran into its one-second timeout, because the
server's `/health` endpoint takes about 1.05 seconds to answer when SGLang is under this model. The probe was
reported as failing while requests worked. The fix was a cheaper endpoint for the probe and probing at most
once a minute.

## Open

- **The drafter for German prose** (2.1 tokens per step). Planned, not started.
- **How the box behaves at its edges** (see above): not mapped on purpose.
- **A second model next to it.** AQUA gets one more trial on this box; embedders and rerankers may come
  back from the Mac. Either one changes the memory budget above, and with 11.5 GiB free there is not
  much room for a second large resident.

Aggregates and the memory measurement:
[`evidence/results/inkling-spark-2026-12-11/`](../../evidence/results/inkling-spark-2026-12-11/).
