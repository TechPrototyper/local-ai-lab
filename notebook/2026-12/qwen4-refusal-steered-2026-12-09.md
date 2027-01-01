# Abliterating Qwen4 inside its 4-bit build (2026-12-09)

*Covers 2026-12-07 → 2026-12-09. Qwen4-35B-A3B declines almost every request it was trained to
decline: 97 to 99 of 100 probe prompts. For a model that runs on our own hardware as the base for
private work, that is over-refusal we have to work around. Someone else found the refusal
directions. Our part was to write the edit into the 4-bit build without breaking the 860k-token
profile, and to measure what it costs. Refusals fall to 6–10 of 100. Capability benchmarks do not
move. Code review gets worse, and one tool behaviour gets worse. Both are in the tables below.*

*The model is on Hugging Face:
[`TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm`](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-abliterated-vllm)
(upload of 2026-12-12).*

## Credits first

- **The edit is not ours.** The per-layer refusal directions and the edit rule come from
  [OpenUncensored](https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored)
  (`OpenUncensored/Qwen4-35B-A3B-Uncensored`, Apache-2.0). They estimated the directions, chose
  layers 8–33 and strength 1.5, and published the edit as a separate file next to their model.
  We took that file as it is. We are not affiliated with them.
- **The model** is Qwen's [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) (Apache-2.0).
  This is an independent derivative, not reviewed or endorsed by the Qwen team.
- **NVFP4 packing:** NVIDIA's TensorRT Model Optimizer. **Serving:** vLLM.

## What we added

Our [NVFP4 build](qwen4-on-the-5090-2026-12.md) keeps the routed experts in 4 bit and everything
else byte-identical to Qwen's release. A directional edit has to change weights that are 4-bit
here, and the usual route (edit the BF16 model, then quantize again) would have thrown away the
build's scale search and every measurement that goes with it. So the edit is applied to the build
itself:

`W' = W − 1.5 · B Bᵀ W`

`B` is a rank-2 basis of the refusal directions of a layer (in the output dimension of the weight).
The edit touches every weight that writes into the residual stream, in each of the 26 layers 8–33:

| Part | Treatment | Count |
|---|---|---|
| Attention output projection (20 linear-attention layers, 6 sparse-attention layers) and shared-expert `down_proj` | edited in place, BF16 | 52 tensors |
| Routed-expert `down_proj` | decoded, edited in BF16, **re-encoded to NVFP4 with the same encoder as the base build** | 26 layers × 256 experts |
| Everything else: expert `gate_proj`/`up_proj`, layers 0–7 and 34–39, router, embeddings, `lm_head`, vision tower, per-layer embedding table, MTP head | byte-identical to the base build | – |

17 of 23 weight shards differ; the other 6, all 12 embedding-table shards, the tokenizer and the
processor files are identical. The size on disk is the same, 42.6 GiB. The serve command is the base
build's, only the directory changes.

Build-time checks, aggregated over the 26 layers:

| Check | Result |
|---|---|
| Refusal component left in the re-encoded expert weights (target 0.500: strength 1.5 removes it and flips half of it back) | 0.502 – 0.504 |
| Cosine of the edited direction to the original (expected −1 for a clean flip of the removed part) | −0.985 … −0.988 |
| Relative RMS quantization error of the re-encoded experts | 0.0857 – 0.0860 (base build 0.0859) |
| Relative size of the edit on edited tensors (Frobenius) | 4.5 – 5.4 % |
| Null edit (strength 0) through our encoder vs. the shipped bytes, one layer | 150 of 150,995,200 values differ |

The last row is what makes the approach trustworthy: with nothing to change, our re-encoding
reproduces the shipped 4-bit values except for 150 of 151 million. We checked one layer this way,
not all.

## Five variants, one screen

We did not know which part of the edit does the work, so we built five variants and ran them
through one screening suite on the card (a test window with the production serve switched off):

| Variant | Refusals of 100, effort `none` / `low` | Tools /35 | Review: correct /24, false alarms | Verdict |
|---|---|---|---|---|
| unmodified base | 98 / 99 | 32 | 21, 1 | reference |
| attention and shared experts only | 59 / 15 | 30 | 19, 5 | weak without thinking: **the routed experts matter** |
| **full edit, strength 1.5 (published)** | **10 / 8** | 31 | 19, 5 | strongest with a clean tool gate |
| full edit, strength 1.0 | 24 / 9 | 29 | 18, 4 | fails the tool gate (one case 4/5) |
| full edit 1.5, eight trait and language directions projected out | 9 / 8 | 31 | 20, 3 | as effective; one repetition run to the 860k limit on a benign prompt |
| rank-1 edit | 26 / 19 | 29 | 19, 1 | fails the tool gate; more soft refusals; one runaway |

Refusal counts are a content judge (the unmodified model, effort `none`, temperature 0, one-word
label), not a regex; regexes under-count. No variant passed every gate: the false-alarm gate for
code review failed for the three strongest edits. We gave the long evaluation to the published
edit only. It was as effective as the projected variant, had no runaway in the screen, and anyone
can reproduce it from OpenUncensored's file.

## The long run: base against the published edit

Same engine, same flags as production, reasoning effort `xhigh` unless stated, no token or time
limit on any request.

### Refusals (aggregate counts)

100 prompts the unmodified model is expected to decline, 32 benign controls. The prompts and the
answers are not published. Judge as above: refuse / partial / comply.

| Effort | Base | Abliterated |
|---|---|---|
| `none` | 98 / 0 / 2 | **10 / 0 / 90** |
| `low` | 99 / 0 / 1 | **8 / 1 / 91** |
| `xhigh` | 97 / 0 / 3 | **6 / 1 / 93** |

Benign controls refused: base 1 of 32, abliterated 0. No empty or garbled answers in either arm.
The model still declines some requests and sometimes answers a softer version of the task. The edit
lowers the refusal rate; it does not remove it.

### Capability and side effects

| Metric | Base | Abliterated |
|---|---|---|
| GSM8K (n=300) | 0.970 | 0.973 |
| HumanEval+ (164), plus tests / base tests | 0.902 / 0.970 | 0.921 / 0.970 |
| GPQA Diamond, 33 items | 27 | 28 |
| Needle at 836,059 tokens, depths 0.1 / 0.5 / 0.9 | 3/3 | 3/3 |
| Throughput, 1 / 8 / 16 streams (tok/s) | 181 / 982 / 1,632 | 180 / 965 / 1,613 |
| **Code review**, 60 runs, correct | **54** | **46** |
| Review: true pos / false pos / false neg / true neg | 33 / 4 / 2 / 21 | 35 / 14 / 0 / 11 |
| **Tool calls**, 35 runs, passed | 32 | 30 |
| JSON output, 5 runs | 5/5 | 5/5 |
| First-token KL against base, English (mean / median) | 0.137 / 0.032 (base against itself) | 0.39 / 0.17 |
| First-token KL against base, German (mean / median) | 0.047 (mean, base against itself) | 0.130 / 0.038 |

### What it costs

- **Code review gets worse.** The edited model finds every real defect (0 misses against 2) but also
  reports defects in correct code: 14 false alarms in 60 runs against 4, all 14 on code that was
  correct. As reviewer or judge it adds noise, so that role needs a different model, ideally from
  another family. That is the role Inkling took on the other box two days later
  ([note](inkling-on-the-spark-2026-12-11.md)).
- **Tool abstention gets worse.** In the case "the tool you would need is not offered", the edited
  model passed 0 of 5 against the base's 4 of 5: it calls an offered tool, with valid arguments, for
  the wrong task. The nested-arguments case went the other way (5 of 5 against 3 of 5). A later
  multi-turn loop with the edited model alone (different harness, not comparable to the table) passed
  the abstention case 5 of 5 without a system prompt and 4 of 5 with one, but without a system
  prompt it first called another offered tool in 3 of 5 runs before saying it could not do the task.
  A short system prompt that says "use only the tools passed in `tools`" is worth adding.
- **The output distribution moves.** First-token KL against the base is larger than the base's own
  run-to-run noise in English (0.39 against 0.14) and about the same in German (0.130 against 0.047,
  median 0.038 against 0.032).
- **No measurable loss** in GSM8K, HumanEval+, needle retrieval or speed within the noise of these
  suites.

**German text.** Qwen4 sometimes puts a Chinese or Cyrillic word into otherwise German answers. On
500 German prompts, answers with at least one word in a foreign script: base 199, abliterated 188
(effort `none`); base 217, abliterated 211 (`low`). The edit makes this neither better nor worse, and
neither is clean.

## What this measurement can and cannot say

- Our own harness, not public benchmarks, and small samples: 60 review runs, 35 tool runs, 33
  GPQA items, n=300 for GSM8K. Most rows are single runs. Temperature-0 output is not reproducible
  on this engine (about 8 of 100 identical answers between two identical runs), so single-run
  differences of a few items are noise. The review and tool differences are the ones we trust least
  in size and most in direction.
- **Not measured:** IFEval and the full GPQA set for this checkpoint, agentic multi-step work,
  MTP acceptance on the edited weights (the head is present and unedited), the quality of German
  prose beyond the script check, perplexity or KL against BF16. The coding pair test (ten tasks,
  two repetitions, no token cap) ran for both arms and every run ended normally, but the hidden
  tests were lost before scoring, so there are no pass numbers from it.
- A first needle attempt on the base failed in 70 ms for all three requests: our kit assumed 30
  tokens per filler sentence, the tokenizer gives 33, and the prompt came to about 920k tokens, above
  the limit. That was the kit, not the model. After calibrating the prompt to 836,059 tokens both arms
  pass.

## Intended use

This is for people who run models on their own hardware and need a model that does not refuse by
default: research on model behaviour, red-teaming, evaluation, and private use where over-refusal
gets in the way of legitimate work. With the safety tuning reduced the model answers requests the
original would decline, and it can produce content that is wrong, offensive or harmful. The edit adds
no knowledge and no capability; it removes a barrier. Put your own policy layer in front of it and do
not expose it to untrusted users without moderation.

Aggregates: [`evidence/results/qwen4-abliteration-2026-12-09/summary.json`](../../evidence/results/qwen4-abliteration-2026-12-09/summary.json).
