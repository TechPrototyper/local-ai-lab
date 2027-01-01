# Chronicle

The notebook keeps its original rule: **commits are chronological, and the author date of a commit is the
date of the events it records.** The front page is a portal that is rewritten as the state changes; this directory
is the record that is only ever added to.

- [**Chapters**](#chapters): the story in the order it happened
- [**Findings**](FINDINGS.md): every result with its evidence, newest first
- [**Changelog**](CHANGELOG.md): what changed in this repository and why

## Chapters

Eight months, sixteen chapters and pages:

1. **[Making it boring](2026-09/making-it-boring-sep-2026.md)** (September):
   the August measurements turned into two serves that stay up. Vision tower
   reattached to GridBook, Gemma-4 with MTP as the German model, KV pools
   pinned, a fleet incident that produced the drift checker.
2. **[Abliteration in format](2026-10/refusal-edit-in-format-2026-10.md)**
   (early October): both production models abliterated *inside* their existing
   quantization. Only the residual-writing matrices are transplanted from
   Heretic-ARA donors onto the frozen production grid; the file size is the
   same, and every other tensor stays bit-identical. Hard refusals 100 → 36
   (Gemma) and 100 → 29 (Qwen), primary gates held.
3. **[Off the fork](2026-10/vllm-stock-nightly-migration-2026-10.md)**
   (2026-10-11): from a hand-assembled vLLM with up to thirteen carried patch
   lines to an unmodified nightly + one cherry-pick. Prefill +29 to +68 % at
   long context on the GB10, KV pools unchanged or larger — plus an afternoon
   of wedges that taught us more about unified memory than the whole summer.
4. **[A 180B model on the Spark, and our own GridBook build](2026-10/flash-next-and-lar27b-2026-10.md)**
   (late October): Qwen3.8-Flash-Next runs on the GB10 as a labelled
   experiment below our own quantization policy, measured with a repeatable
   variant matrix. On the RTX we ran the GridBook export ourselves for the
   first time, for LAR-27B, with vision tower, MTP head and in-format
   abliteration, and added RAM and NVMe tiers to the KV cache.
5. **[Routes by function, helpers on a Mac, the search for a second opinion](2026-11/functional-routing-and-reviewer-search-2026-11.md)**
   (early November): consumers stop naming models. The embedders, rerankers
   and transcribers leave the GB10 so it can serve one model only. The RTX
   goes through a day of candidate trials to get an independent reviewer, and
   the reviewer misses a real historical defect four times before it finds it.
6. **[Inkling 2 Mini on the 5090](2026-11/inkling-on-the-5090-2026-11-22.md)**
   (2026-11-22): the reviewer is replaced by a model that is 2.5 times as fast
   and no worse. Against the main model there is no clear quality winner at
   equal reasoning levels; at the highest level the main model gets better and
   Inkling gets worse. We found that out by first comparing them wrongly.
7. **[Qwen4 on the 5090](2026-12/qwen4-on-the-5090-2026-12.md)** (2026-12-06):
   our own NVFP4 build of Qwen4-35B-A3B — experts 4-bit, everything else
   byte-identical — matches Qwen's FP8 release and runs on stock vLLM. A
   one-lever-at-a-time KV round goes from 440k to 992k tokens; capping image
   size keeps vision at 860k. As a coder it passes 97 % of our hidden tests,
   and as its own auditor it does less damage than an outside one.
8. **[Knowledge injection](2026-12/knowledge-injection-2026-12.md)** (2026-12-06):
   a local library from two encyclopedias, given to the 3B-active model as a
   search tool, takes it from 10 % to 58 % correct on SimpleQA and from 49 % to
   4 % hallucinated answers.
9. **[Qwen4, abliterated inside its 4-bit build](2026-12/qwen4-refusal-steered-2026-12-09.md)**
   (2026-12-09): OpenUncensored's refusal directions, written into our NVFP4
   weights; five variants screened. Refusals 97–99 → 6–10 of 100, capability
   benchmarks unchanged, code review and tool abstention worse.
10. **[Flash-Next against Qwen4, and who runs where](2026-12/flash-next-vs-qwen4-and-the-lineup-2026-12-11.md)**
    (2026-12-11): the paired evidence, no clean winner (IFEval for Flash-Next,
    the coder run for Qwen4), and the line-up decided on it.
11. **[Inkling 2 Mini on the DGX Spark](2026-12/inkling-on-the-spark-2026-12-11.md)**
    (2026-12-11): community overlays and a small drafter give a 1M-token
    context at 87 / 136 / 199 tok/s on code, with unchanged quality. The memory
    budget is the other half of the story.
12. **[A gateway in front of the proxy](2026-12/harness-gateway-first-measurement-2026-12-11.md)** (2026-12-11):
    guards, loop detection by rule, injection for new concepts only, with
    related work credited first. The first measurement against a real model is
    a null result.

Two short reads go with them: [one card, 860,000 tokens](2026-12/article-one-card-860k-tokens.md)
and [a small model with a big library](2026-12/article-small-model-big-library.md).

Two notes sit beside the chapters: the
[durable-execution principle](../stack/1-platform-services/durable-execution.md) (how
applications survive a lab that keeps taking its GPUs away) and an
[llm-d setup sketch](2026-09/llm-d-setup-sketch-2026-09-17.md) (planned, not
deployed).

13. **[Mistral 5 Nano on the Spark](../stack/1-inference/models.md#mistral-5-nano-on-the-spark)** (2026-12-25 to 12-30):
    a 95B-A7B preview model with a 1M-token context, five serving configurations compared by paired
    next-token loss, a dose search for a partial refusal edit, and a controlled switch that serves the original
    model through the identical compute path.
14. **[Coderplus: pair comparison v2](../stack/3-agents-and-tools/coderplus.md)** (2026-12-29/30): the same coder with two
    different auditors on hidden-test tasks, 98.7 % against 96.5 %, and the audit replay where the picture
    reverses. Harness v2, v2.1 and v2.2 with every new switch off.
15. **[Glimmer 1.5 on the Spark](2026-12/glimmer-15-on-the-spark-2026-12-31.md)** (2026-12-30/31): my own
    quantization builds only tie the vendor's, a community weight-only build is the carrier, Meta's drafter runs
    unchanged, and refusal steering works as a one-sided runtime clamp. Numbers for every step.
16. **[The stack from inference upwards](../stack/README.md)** (2026-12-31): the map of everything above the
    engines: gateway, agents, MCP, flows, model supply, identity, multi-user plan and the 2027 outlook.

