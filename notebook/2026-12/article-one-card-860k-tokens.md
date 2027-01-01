# One 32 GB card, 860,000 tokens, images and video: quantizing only what can take it

*December 2026. A short read; the full record is in
[`notebook/2026-12/qwen4-on-the-5090-2026-12.md`](qwen4-on-the-5090-2026-12.md), the model on
[Hugging Face](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-vllm).*

![Context, throughput and fact accuracy of the build](../../assets/img/teaser.png)

## The wall

Consumer GPUs top out at 32 GB. Qwen4-35B-A3B in full precision needs about 70 GB; Qwen's own FP8
release still about 38 GB plus a 19 GB lookup table. A model that fills the card leaves no room for
what makes it useful at work: a long context, many requests at once, images.

So quantization is not optional here. The question is *how much of the model* has to give.

## Quantize the bulk, keep the brain

Qwen4 is a mixture-of-experts model: 35 billion parameters, of which each token uses about 3 billion.
Most of the size sits in the experts, and each expert only sees the tokens routed to it — they
tolerate 4-bit well. The parts every token passes through — attention, the router, the shared expert,
embeddings, the output head — are small and sensitive.

Our build follows that split. Experts: NVFP4 (4-bit weights, 16-bit activations). Everything else:
untouched, byte for byte as Qwen shipped it, including the vision tower. The 19 GB lookup table stays
in Qwen's FP8 and lives on disk. One detail of our own: the 4-bit scales are chosen by searching for
the smallest error instead of rounding from the maximum, which cuts the quantization error by 9 %.

That is what "mixed precision" buys: quality where it matters, a hard cap on memory where it is safe.
23 GiB of weights on the card, the rest free for the KV cache.

## Did it cost quality?

Against Qwen's official FP8 release on the same machine and settings, not measurably:

| | Qwen FP8 | Our build, production profile |
|---|---|---|
| GSM8K math (300 items) | 294 | 294 — the same 294 items |
| Tool calls | 14/14 | 14/14 |
| Code review (24 cases) | 21 | 21 |
| Finding a fact in 836,000 tokens | – | 3/3 |

As a coder in our own ten-task test it passed 97 % of the hidden test cases and solved 18 of 20 runs
completely, in about 12 minutes per task.

## Where the 860,000 tokens come from

Three levers, measured one at a time: a 4-bit KV cache (half the memory of 8-bit, no measurable
quality loss here), keeping the token embeddings in system RAM, and smaller prefill chunks.
Text only, that reaches 992,000 tokens. Vision first took it down to 634,000 — the engine reserves
memory for the largest image the model accepts, 16.7 megapixels. Capping images at 4.2 megapixels
brought back 232,000 tokens. Larger images are scaled down, not refused.

**Result: 860,000 tokens per request, images and video, 16 requests in parallel, 178 tokens per
second for one user and 1,551 for sixteen — on stock vLLM, no custom kernels.**
