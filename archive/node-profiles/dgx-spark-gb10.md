# The sm121 node: DGX Spark (GB10)

> **Archived 2027-01-01.** This page describes an earlier state of the lab and is kept for reference; it is not updated any more. Current: the [hardware page](../../stack/0-infrastructure/hardware.md). [About the archive](../README.md).

> **Status 2027-01-01.** The slot carries one engine at a time. Since 2027-01-01 that is Glimmer 1.5, the second model in
> production. Inkling 2 Mini (in production since 2026-12-11), Mistral 5 Nano (evaluated 12-25 to 12-30, never
> promoted) and Qwen3.8 Flash-Next are on standby: kept, not routed. While the slot holds a different engine than a function
> expects, that function answers 503. Models: [`stack/models.md`](../../stack/1-inference/models.md).
> Sections below describe the profile as of the dates they carry.

The lab's German-language model, retrieval and transcription box, and its
research testbed. When it is not running experiments, this is what it does
for a living.

## Hardware & OS

- **GB10** (Grace-Blackwell, sm121): 20-core Arm + Blackwell GPU,
  **128 GB unified memory** (~121 GB usable), ~273 GB/s memory bandwidth.
- The bandwidth is the defining constraint: a dense 31B decodes at ~8 tok/s
  per stream without speculation, so speed comes from MTP. The other
  constraint is that the main LLM shares its 128 GB with a whole fleet
  ([framing](../../stack/0-infrastructure/hardware.md#two-boxes-with-opposite-bottlenecks)).
- DGX OS (Ubuntu-based), desktop enabled deliberately — it doubles as a
  workstation. Services run as a plain **Docker fleet**, not Kubernetes:
  one box, explicit memory budgeting, no scheduler that could move things.

### The driver story (so nobody repeats it)

NVIDIA's DGX OS OTA channel ships the **580 series** (currently
580.173.02, which brought OOM-handling fixes). The **595 series** exists
in Ubuntu's channels, and we tried it — without success; community reports
show sideloaded 590/595 drivers have bricked Sparks outright. Conclusion,
learned cheaply where others learned it expensively: **on this device,
stay on the OTA path.** The 595 features will arrive when DGX OS ships
them.

## Serving stack (since 2026-12-11)

**One model, and nothing else on the box: Inkling 2 Mini.**

| Service | Model | Precision | Why this one |
|---|---|---|---|
| Reviewer and judge | **Inkling 2 Mini** (half-dose abliterated), SGLang with [knapcio's overlays](https://github.com/knapcio/Inkling-2-Mini-1x-DGX-Spark) and [incoai's DFlash2 drafter](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2) | vendor mix (NVFP4 experts, MXFP8, BF16), KV packed at 12 bits | The second model, from another family than the base model on the RTX. 1,048,576 tokens per request from a pool of 1,882,496 tokens plus a 69,632-token window pool; up to 48 running requests. 87 / 136 / 199 tok/s on code at one, four and eight streams (37 / 83 / 120 without the drafter), quality unchanged on our suites. |

It uses **103.4 GiB of the 121.6 GiB Linux sees** and leaves 11.5; a user-level guard warns below 8 GiB
available and stops only this container below 3.5 GiB. FP8 KV does not run under SGLang on this chip.
The server needs an API key, and its image input is restricted to inline data. The whole story, with the
numbers: [Inkling on the Spark](../../notebook/2026-12/inkling-on-the-spark-2026-12-11.md). The previous main model's
container is stopped, not removed, for a rollback.

## Serving stack until 2026-12-11 (Flash-Next, since 2026-11-02)

**One model, and nothing else on the box.**

| Service | Model | Precision | Why this one |
|---|---|---|---|
| Main LLM | **Qwen3.8-Flash-Next**, an abliterated community derivative of [nvidia/Qwen3.8-Flash-Next-FP4-Local](https://huggingface.co/nvidia/Qwen3.8-Flash-Next-FP4-Local), MTP n=4 | experts NVFP4, attention MXFP8, FP8 KV | The main model for coding and agents. 180B parameters with 6B active; the 96 GiB checkpoint only fits when it has the box to itself. 262,144 tokens per request, eight sequences, KV pinned at 16 GiB = 1,011,569 slots. An SSD prefix cache brings a 259k-token context back in 5.4 s after an engine restart. 37 tok/s single-stream, 82 at four streams, 119 at eight ([measured 11-22](../../notebook/2026-11/inkling-on-the-5090-2026-11-22.md)). |

It runs in a community Spark container that can load the FP4-Local format;
our stock-nightly image cannot. The expert weights sit at about 4.5 bits,
below our own quantization policy of 5 to 6 bits mixed, and it is labelled as
such ([October note](../../notebook/2026-10/flash-next-and-lar27b-2026-10.md)). NVFP4 KV is
not available for this model's attention backend.

The helper fleet that used to live here (two embedders, two rerankers, two
Whisper transcribers) moved to a Mac on 2026-11-02, behind unchanged names on
the gateway ([how, and what drifted](../../notebook/2026-11/functional-routing-and-reviewer-search-2026-11.md)).
The German Gemma-4 build
([HF](https://huggingface.co/TechPrototyper/Gemma4-31B-IT-PrismaQuant-6bit-abliterated-vllm))
that ran here from September to the end of October is retired from this box;
the [stock-nightly image and serve command](../../containers/stock-nightly/)
remain the way to run it.

### Memory discipline on unified memory

What the box taught us, condensed. Each point has cost at least one outage.
The details are in the [September](../../notebook/2026-09/making-it-boring-sep-2026.md) and
[October](../../notebook/2026-10/vllm-stock-nightly-migration-2026-10.md) notes.

- **Pin every pool.** `gpu-memory-utilization` sizes against whatever else
  happens to be resident. Use `--kv-cache-memory` for the LLM and
  `--kv-cache-memory-bytes` for the small services.
- **CUDA allocates from *free* memory, not *available*.** A lazily loaded kernel
  or workspace at the first image request fails with an internal cuBLAS or
  CUTLASS error when free memory is low. `vm.min_free_kbytes` at 3 GiB keeps
  that headroom real.
- **cgroup caps don't see GPU memory.** They limit host-side RAM only, so a
  container's cap says nothing about what it costs the box.
- **earlyoom must be told to ignore swap** (`-s 100,100`). With low
  swappiness the swap never fills, and the default gate never opens.
- **No Docker autostart for the main LLM.** A watchdog starts it after boot or
  crash: staggered, memory-gated, at most three times an hour. Experiment
  containers never get a restart policy.
- **One start script per service, and a drift checker** that compares the
  running fleet against intent (flags, pools, earlyoom mode, restart
  policies, reserve).
- **Never two heavy loads at once.** A build next to a stress test, or two
  agents each "just quickly" using the box, is how it wedged.

## What it actually does (production use)

*Since 2026-12-11 the box is the reviewer and judge; the paragraphs below describe its time as the main model.*

- **The main model for agents and code.** Interactive agent sessions, coding
  harnesses and tool use arrive through the gateway's `local-main` and
  `local-code` functions. Several full-size contexts share the pool, and the
  prefix cache keeps a long session fast between turns.
- **Deep reasoning when the wait is acceptable.** At its highest reasoning
  level this model gets measurably better, at the price of minutes per answer.
- **Not here any more:** retrieval and audio (on the M4 Max), and the fast second
  opinion (on the RTX 5090, [`archive/node-profiles/rtx-5090.md`](rtx-5090.md)).

## Research on the same box

The same node hosts the experiment line documented across this repo
(NVFP4-KV calibration, quantization runtime, DFlash2 speculation,
in-format abliteration, the stock-nightly migration, the Flash-Next variant
matrix and the LAR-27B build).
Experiments run in separate containers against the same model files,
with scripted rollback to the production fleet — the notes tagged GB10
in the [findings table](../../notebook/FINDINGS.md) all came from here.
