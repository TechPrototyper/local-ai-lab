# Inference: engines, formats, measurements

*The bottom of the stack and the original reason for the notebook.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/level-1-inference-dark.svg">
  <img alt="Level 1: engines standing on the ground-floor hardware. Qwen4-35B-A3B under vLLM on the RTX 5090, a rotating second model on the DGX Spark, embedders, rerankers and speech on the M4 Max, olah and olah-local as model supply, and LiteLLM with harness-gateway on top. A dashed arc marks the llm-d pilot from the Spark to the RTX." src="../../assets/diagrams/level-1-inference-light.svg" width="100%">
</picture>

*Level 1. Each engine stands on its box: Qwen4 on the RTX in node-a, the rotating second model on the Spark, the
retrieval and speech helpers on the M4 Max. LiteLLM maps functions to boxes, harness-gateway puts its guards in
front. llm-d is drawn dashed because it is a vision, not a deployment: disaggregated serving with prefill on the
Spark (much memory, quick at prefill) and decode on the RTX (quick at decode), a pool that further GPUs could join.
The [setup sketch](../../notebook/2026-09/llm-d-setup-sketch-2026-09-17.md) has the details.*

**Two boxes with opposite bottlenecks.** The [RTX 5090](../../archive/node-profiles/rtx-5090.md) is memory-bound: weights fit, the KV
cache decides what the card can serve. The [DGX Spark](../../archive/node-profiles/dgx-spark-gb10.md) has memory but is slower, and
its unified memory is a budget that has to be pinned per service. Every decision in the notebook follows from that
table ([framing](../../README.md#the-framing)).

**What was done, in the order of leverage.**

1. *4-bit KV cache on a consumer card.* NVFP4 KV on sm120/sm121 took the 5090 from a 342k-token pool (August) to
   765k for a 27B model and **860k tokens per request** for Qwen4 with vision. Kernel work and validations went upstream
   ([FlashInfer #3684](https://github.com/flashinfer-ai/flashinfer/pull/3684),
   [vLLM #46963](https://github.com/vllm-project/vllm/pull/46963), see [upstream contributions](../../notebook/upstream-contributions.md)).
   Calibrating KV scales turned out to *hurt* at 4 bit; that finding is a probe, not an opinion.
2. *Our own quantization builds.* An NVFP4 build of Qwen4 with an MSE-searched block-scale search that matches
   the vendor's FP8 release, byte-identical elsewhere, rebuildable from pinned revisions. Earlier: the GridBook
   13 GB line, in-format edits that keep the quantization grid.
3. *Speculation, judged per path.* DFlash2 block-diffusion drafting on the Spark and on the 5090, MTP where it
   pays, and where it does not (Qwen4: it costs more context than it earns).
4. *Off the fork.* From up to thirteen carried patch lines to stock vLLM nightly plus one cherry-pick.
5. *Unified-memory discipline.* The safety nets that were not there, and the ones that are now.

**Method.** Screening at n = 250, verdicts at the full split with paired statistics, a same-config repeat as the
noise floor, and model-free probes for mechanisms. When a result kills an idea of mine, the idea stays dead and
the numbers stay up. Several of the chapters are corrections of my own earlier claims.

Start with the [findings table](../../notebook/FINDINGS.md); run it yourself from [`containers/`](../../containers/).
Upstream projects this stands on: [vLLM](https://github.com/vllm-project/vllm),
[SGLang](https://github.com/sgl-project/sglang), [FlashInfer](https://github.com/flashinfer-ai/flashinfer),
[PrismaQuant](https://github.com/RobTand/prismaquant) and [GridBook](https://github.com/RobTand/gridbook).
