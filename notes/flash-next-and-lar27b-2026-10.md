# A 180B model on the Spark, and our own GridBook build on the 5090 (Oct 2026)

*Covers 2026-10-12 → 2026-10-25 (our notes on both threads start on 10-19).
Two models we could not download in the form we wanted. On the GB10,
Qwen3.8-Flash-Next ran as a labelled experiment below our own quantization
policy. On the RTX 5090 we did ourselves, for the first time, what upstream
had always done for us: a GridBook export — of LAR-27B, with vision tower,
MTP head and in-format abliteration, in production since 10-25.*

## Where we stood on 2026-10-11

- **RTX 5090:** Qwen3.8-27B GridBook-13GB + BF16 vision tower, abliterated in
  format; stock vLLM nightly, NVFP4 KV, no speculation, 765,668 tokens, 8 seqs.
- **GB10:** Gemma-4-31B-IT PrismaQuant 6-bit, abliterated in format, MTP n=4,
  NVFP4 KV, 398,934 tokens (temporarily; target 524,903) —
  [previous note](vllm-stock-nightly-migration-2026-10.md).

## Thread 1: Qwen3.8-Flash-Next on the GB10

### The plan (10-19) and the policy (10-20)

The order: build Tess-4.5-27B by our recipes, and check Flash-Next for vLLM
fitness with our special features. Tess shares its architecture config with
Qwen3.8-27B, so every tool carries over — but both production quants and both
abliteration donors are other people's artifacts, so we would have to make
quant *and* donor ourselves, with 98 GB of free disk against a ~158 GB
quantization peak. Tess stayed a plan; its recipe came back a few days later
for LAR-27B (thread 2).

| Flash-Next, desk findings 10-19 | |
|---|---|
| Architecture | `qwen4_exp`: 48 layers (36 Gated DeltaNet + 12 sparse attention), MoE 512 experts / 10 active + 1 shared, 125B total / 6B active, +51B n-gram embedding table (PLE) +4B MTP = 180B; BF16 360 GB |
| vLLM | the model package is already in our pinned nightly `7d0b4e57` |
| Weights that fit | only `nvidia/Qwen3.8-Flash-Next-FP4-Local` (96 GiB on disk; experts NVFP4, attention MXFP8, PLE table read from disk). It needs a community Spark container with the `b12x` load format; our nightly cannot load it. FP8 (186 GB) and plain NVFP4 (133 GB) do not fit. |
| Where | RTX 5090 excluded (~70 GB resident weights in the smallest variant). GB10: solo or instead of Gemma (~70–80 GB weights + KV). |
| Our features | NVFP4 KV: no (the sparse-attention backends accept BF16/FP8 only). GridBook: not applicable. In-format abliteration: no BF16 donor that the box could hold. MTP: yes, n=4. DFlash2: a drafter exists, but not on a vLLM path. |

**Decision 10-20:** a quantization policy, written down for the first time —
*no pure 4-bit quants; mixed is fine, 5–6 bpp on average, attention BF16 or
FP8.* For Flash-Next that means a 5.5-bpp mixed build that does not exist
(PrismaQuant does not know the architecture). FP4-Local (experts ~4.5 bpp)
was approved as a **labelled stop-gap below the policy**, to be watched. The
GridBook line at ~3.6 bpp remains the accepted exception on the 32 GB card.

### Getting it to run (10-20)

| What happened | Number or lesson |
|---|---|
| Disk freed by the operator, fleet down, experiment container without restart policy. Served: a community abliterated derivative of FP4-Local (95.1 GiB: experts 59.9 / PLE 26.9 / rest 6.5 / MTP 1.5). | 284 GB free |
| **Blocker: io_uring.** The PLE table in disk mode needs io_uring; Docker's default seccomp profile blocks it (`Operation not permitted`). The upstream recipe uses `--privileged`. We used the default profile plus three syscalls instead. The RAM-mode alternative (95 GiB resident) was not driven: a reference load on another Spark had shown 4.7 GiB available — wedge zone. | A privilege question is an operator decision, not a flag. |
| **Post-load memory peak.** Without `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` the load peaks ~35 GiB higher and earlyoom kills it (reproduced twice). | earlyoom works now. |
| Running: FP8 KV, 10 GiB pinned = **531,950 tokens** (2.03 × 262k), MTP n=4, 8 seqs, util 0.75. First boot ~25 min (JIT + autotune). | 97 GiB used / 23 GiB free |

First numbers (512 tokens per session, thinking off; aggregate / per-session
tok/s): 51.9 / 53.0 at one session, 95.3 / 26.8 at four, 135.3 / 19.1 at
eight. Prefill ~2,350–2,400 tok/s at 36.7k and 115k; MTP acceptance 52.5 %.
Gates through the gateway: tools 5/5 × 3 serial, German 9/12, needle 32k and
128k 3/3, determinism 5/5; refusal probe (n=100) hard 7 / soft 39 / none 54.

### A repeatable variant matrix (10-21/22)

Instead of more one-off runs we built a harness that boots the server in
several configurations, measures each the same way and reports against a
reference: PPL per language on a frozen corpus, KL over the top-20 logprobs,
paired GSM8K (n=200, exact McNemar), German probe, tools 3 × 5, needle,
determinism, prefill, decode. A repeated reference arm (V1b) gives the noise
floor. First round: two flags that had been hard-wired on — FP4 activations
in the MoE prefill (`A4`) and an MXFP8 `lm_head` (`LMH`).

| Variant | ΔPPL DE / EN / code | KL mean | GSM8K | Tools | Prefill 128k tok/s | Decode c=1 / c=8 agg |
|---|---|---|---|---|---|---|
| V1 `A4=0 LMH=0` (reference) | 6.305 / 1.618 / 1.196 | — | 197/200 | 11/15 | 2,162 | 33.6 / 100.3 |
| V1b (reference repeated) | −0.04 / −0.26 / −0.10 % | 0.0170 | 196/200 | 12/15 | 2,152 | 32.6 / 101.2 |
| V0 `A4=1 LMH=1` (state until 10-20) | +0.85 / +0.75 / +0.18 % | 0.0370 | 195/200 | 14/15 | 2,352 | 36.3 / 103.6 |
| V2 `A4=1 LMH=0` | +0.67 / +0.71 / +0.15 % | 0.0360 | 197/200 | 14/15 | 2,350 | 33.8 / 99.7 |
| **V3 `A4=0 LMH=1` (candidate)** | +0.05 / −0.12 / +0.02 % | 0.0178 | 197/200 | 12/15 | 2,154 | 34.7 / 100.7 |

All arms: German 9/12, needle 3/3 at 2k · 8k · 32k · 128k · 192k, determinism
5/5, no GSM8K difference (p ≥ 0.5). KV pool at a pinned 16 GiB: 851,152
tokens (20,184 bytes per token from the log); warm boot ~4 min.

Reading: FP4 activations in the prefill buy prefill speed and cost measurable
fidelity — KL at twice the noise floor, +0.7 to +0.85 % PPL in German and
English. The MXFP8 `lm_head` is inside the noise. **Candidate since 10-22:
`A4=0 LMH=1`.** Two caveats: the tool suite passed cleanly in no arm (11–14
of 15), and the `A4=1` arms scored better there, unattributed. And
single-stream decode here (32.6–36.3 tok/s, MTP acceptance ~30 %) is below
the 10-20 figure; the protocols differ, so this is not a before/after pair.

**Context decision (10-21):** tests run up to 192k — native context is
262,144, the rest is answer room. Beyond that needs YaRN, whose runtime
patches are unverified in the image; the 512k series is deferred. The KV-dtype
axis (NVFP4 vs FP8) waits for NVFP4 support in the sparse-attention backend.

### Would Nemotron 3.5 Super VL be the better solo model? (10-24, desk only)

Vendor and community numbers only. In NVIDIA's own table Flash-Next leads on
every coding and agent row but one (SWE-bench Verified 78.7 vs 71.10,
Terminal-Bench 2.1 85.80 vs 60.67). The NVFP4 checkpoint (75.1 GB) keeps its
experts at ~4.5 bpp too, so there is no policy gain. For it: an official vLLM
image and Spark recipe, no io_uring exception. Against it: community reports
of hard power-offs on a Spark during prefills from 32k. **Verdict: not now.**

## Thread 2: LAR-27B as a GridBook build of our own

LAR-27B (`amazon/LAR-27B`) is an RL post-training of Qwen3.8-27B: same
architecture and tokenizer, BF16 only (53.79 GB), **no vision and no MTP
tensors**, no vLLM-servable quant, no abliterated variant; vendor delta over
the base +1.2 pp SWE-bench Verified, +7.7 pp Terminal-Bench 2.1. The plan first
corrected its own premise: production runs without speculation, so a faithful
replica is spec-free; and every quant we serve was exported by
[Robert Tand (rdtand)](https://huggingface.co/rdtand) — we had never run the
GridBook export ourselves and do not have his importance matrix.

### The build (night of 10-24/25, GB10 solo)

| Stage | What happened | Number or lesson |
|---|---|---|
| Toolchain | PrismaQuant pinned at commit `1ccdf58`, gridbook 0.8.8; calibration corpus `diverse-v1`, 256 × 4096 tokens. A 0.6B smoke run proved the chain probe → cost → allocator → export → serve first. | |
| Export | Own probe on LAR → own importance matrix; **Rob's 5080 allocation reused unchanged** (formats per Linear, ~3.6 bpp), embeddings kept BF16. | Scale coding must be `two_tier`: the repo default `v1` is rejected by gridbook 0.8.8 at load. The reused allocation carries no cost stamp, so the export needs an explicit research flag — documented, not hidden. |
| Transplant | Vision tower and MTP head taken from the production Qwen checkpoint. | 333/333 and 15/15 tensors bit-identical |
| Abliteration target (BF16) | Replaying the Heretic-ARA trial on LAR made it worse and was rejected. Accepted: a **delta transfer** — `LAR + (heretic-ara − Qwen3.8)` on the residual-writing matrices of layers 26–55. | replay: first-token refusals 34 → 57; delta: 34 → **0/100**, KL 0.033 |
| In-format apply | α = 1.0, scales frozen, production encoder, coarse-grid targets left bit-identical ([method](abliteration-in-format-2026-10.md)). | 60 tensors re-encoded |

### Measured (GB10, same throwaway server for all arms)

REF = LAR BF16, text only · L1 = GridBook + vision + MTP · **L2 = L1 +
in-format abliteration** · Q0 = the previous production Qwen.

| Metric | REF | L1 | **L2** | Q0 |
|---|---|---|---|---|
| PPL de / en / code | 6.800 / 3.556 / 1.507 | 7.236 / 4.823 / 1.821 | 7.278 / 4.869 / 1.833 | 7.250 / 4.896 / 1.840 |
| GSM8K (paired, greedy) | 0.976 (123/200, cut by budget) | 0.965 | 0.964 | 0.968 |
| Refusal probe n=100, hard / soft / none | stopped at 32 of 32 hard | 100 / 0 / 0 | **39 / 51 / 10** | 33 / 59 / 8 |
| Tools (5 serial repeats) | 4/5 (old suite) | 5/5 | 5/5 | 5/5 |
| Vision (3 synthetic text images) | no tower | 2/3 | 2/3 | 1/3 |
| Needle 32k / determinism | 3/3 / 5/5 | 3/3 / 5/5 | 3/3 / 5/5 | 3/3 / 5/5 |
| Decode c=1 / c=4 agg tok/s (GB10) | — | 15.0 / 40.2 | 15.1 / 28.5 | 15.1 / 40.2 |
| MTP n=2: acceptance / c=1 tok/s | — | 0.787 / 20.3 | 0.792 / 20.7 | — |

- **The abliteration is partial, and weaker than the one it replaces.** 0/100
  in BF16 becomes 39/100 hard after re-encoding on a ~3.6-bpp grid with
  frozen scales; Q0 had 33. A stronger candidate (delta × 1.5: hard 8 / soft
  67 / none 25, tools 5/5) is parked: vision 1/3, +1.32 % PPL vs L1, GSM8K incomplete.
- The keyword counter is not a compliance measure ("soft" includes hedged and
  partial answers); an LLM-judge pass is prepared and has not run.
- L1 → L2 costs +0.74 % PPL (KL 0.049); GSM8K L1–L2 and L2–Q0: McNemar p=1.0.
  The PPL gap to BF16 is the price of GridBook; Q0 carries the same gap.
- REF's 4/5 is a test bug (the old suite rejected a valid call). The c=4 drop
  of L2 was seen on the GB10 only and is unexplained.
- No coding-agent benchmark ran on the quantized build: whether LAR's vendor
  gain survives ~3.6 bpp is open.

### Production and publication (10-25)

RTX gate: KV pool **765,668 tokens** (NVFP4 KV, util 0.97, 262k, 8 seqs, no
speculation — identical to the Qwen build), ~61 tok/s single-stream including
prefill. Production moved to L2 on the morning of 10-25 by a Git commit: same
image, old model name kept as an alias, rollback by revert. Published:
[TechPrototyper/LAR-27B-GridBook-13GB-vision-abliterated-vllm](https://huggingface.co/TechPrototyper/LAR-27B-GridBook-13GB-vision-abliterated-vllm)
plus `vllm-gridbook` images for sm120/amd64 (the production image) and
sm121/arm64 (compiled and import-tested only — no GPU serve test; the package
still had to be made public by hand). Build manifests were redacted before
upload (they contain local paths) and the images scanned for secrets.

### KV tiering in one evening (10-25)

Goal: a session that waits behind `max-num-seqs`, or pauses for weeks, gets
its context back without a new prefill — RAM (T2) and NVMe (T3) tiers.

| Time | What happened | Lesson |
|---|---|---|
| 20:36 | LMCache 0.5.5 in-process connector, T2 8 GB, T3 128 GB. | Crash loop: vLLM validates the transfer config hard; `kv_role` was missing. |
| 21:24 | `kv_role` fixed. | Second crash loop: the connector does not implement hybrid-allocator support, vLLM switches the hybrid KV allocator off, and a Qwen3.5-hybrid model fails with `Failed to promote local KV cache specs to one unified type`. |
| 21:38 | **vLLM-native offloading** instead (`OffloadingConnector` + `TieringOffloadingSpec`, hybrid-capable): T2 8 GiB pinned RAM (LRU), T3 a filesystem tier on node NVMe that survives restarts. | The native path was the one that knew our architecture. |
| 22:07 | T2 raised to 16 GiB (memory request 24 Gi, shm 32 Gi); fallback 8 GiB noted in the manifest. | |
| 22:24 | **kv-tier janitor**: the filesystem tier has no size limit. An hourly CronJob caps it at 256 GiB (evict down to 240 GiB) by *last access*, not creation; files touched within 10 min are protected, stale `.tmp` files older than 1 h removed. | `relatime` gives a free "touch on load" (granularity ≤ 24 h); a missing block file is a cache miss, not a crash. |

## Side thread: Gemma-4 as an independent reviewer on the RTX (10-23/24)

Plan (10-23): serve Gemma-4-31B on the 32 GB card without a pure 4-bit quant;
the GB10 build (26.8 GiB loaded) does not fit. Side finding: production Gemma
has ~43 % of its attention in NVFP4, so it misses the 10-20 policy too. Phase
P1 produced one result, an allocator study (79 runs): a hard "attention ≥ FP8"
rule costs 2.1–2.9× the predicted loss of a free allocation at equal size, or
+0.52 bpp (+1.84 GB, about −80k context tokens) at equal quality; 80 of 210
attention Linears carry 99 % of the attention loss, and protecting only those
costs +0.8 to +1.4 %. Nothing was built or served; hard vs light is open.

## Where this leaves us on 2026-10-25

| Box | Model | KV | State |
|---|---|---|---|
| RTX 5090 | **LAR-27B GridBook-13GB + vision + MTP head, abliterated in format** — our own export on Rob's allocation | 765,668 tokens, NVFP4, 262k, 8 seqs, no spec; T2 16 GiB RAM, T3 NVMe capped at 256 GiB | production since 10-25; on the GB10 arms: tools 5/5, needle 3/3, determinism 5/5, refusals 39/100 hard |
| GB10 | Gemma-4-31B PrismaQuant 6-bit (unchanged) | 398,934 tokens (10-23) | production |
| GB10, maintenance windows only | Qwen3.8-Flash-Next FP4-Local (abliterated derivative), candidate `A4=0 LMH=1` | FP8; 851,152 tokens at 16 GiB | experiment, below policy, fleet down while it runs |

Open: the LLM-judge pass and the parked × 1.5 candidate; the c=4 drop; a GPU
serve test of the arm64 image; any hit-rate or resume-time measurement of the
KV tiers (none exists yet); NVFP4 KV and a DFlash2 path for Flash-Next; the
tool-suite spread; Gemma hard or light; Tess.
