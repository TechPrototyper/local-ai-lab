# Containers

The lab's serving images, in one place. **Unofficial / experimental** — a
pre-merge carry line for consumer Blackwell (sm120 = RTX 5090, x86_64;
sm121 = DGX Spark / GB10, arm64). When a serving line merges upstream, prefer
an official image; the tags here stay pullable for reproducibility.

> **State of 2027-01-01.** The images on this page reproduce the serves of August to October 2026 (the
> Qwen3.8-27B line). The two models in production today need no image of mine: Qwen4 runs on the stock vLLM image
> and Glimmer 1.5 on stock vLLM with the carrier's plugin and a small adapter. Their recipes are in
> [`stack/1-inference/`](../stack/1-inference/README.md#the-two-recipes-in-production).

## Stock vLLM nightly + one cherry-pick (2026-10-11 to December 2026)

Both boxes left the carry line on 2026-10-11. Production then ran a thin
layer over an **unmodified vLLM nightly**: FlashInfer 0.7.1,
[vllm#46558](https://github.com/vllm-project/vllm/pull/46558), and the
GridBook plugin on the RTX. Build context, serve commands for both boxes and
the pitfalls are in **[`stock-nightly/`](stock-nightly/)**. The story is in
[`notebook/2026-10/vllm-stock-nightly-migration-2026-10.md`](../notebook/2026-10/vllm-stock-nightly-migration-2026-10.md).

Everything below is the **historical carry line** (August 2026). It stays
pullable for reproducing the August measurements and the upstream PRs
#53977–#53979. None of it is in production anymore.

All carry-line images are public on GHCR:
[`ghcr.io/techprototyper/vllm-sm12x`](https://github.com/users/TechPrototyper/packages/container/package/vllm-sm12x).

## Published images (2026-08-28)

| Tag | Arch | What it is | Provenance |
|---|---|---|---|
| `sm120-nvfp4-e2446da2-prod` | sm120 (x86_64) | RTX production until 08-31 — NVFP4-KV serving, `use_trtllm_attention:false` load-bearing | vllm#46329 head `e2446da2` + flashinfer main |
| `sm120-v4-2cf8b8a-validation` | sm120 (x86_64) | The **reproduction image** for the upstream PRs — main ∪ #46329@`7a5cf14` ∪ #53977/#53978/#53979 | fork branch `integrate/dflash2-nvfp4-v4` @ `2cf8b8ae0`, flashinfer main @ `09da2e70` |
| `sm121-dflash2-f4c27c0da` | sm121 (arm64) | GB10 DFlash2 line, self-contained (tree + FlashInfer + warm caches baked) | base `f4c27c0da` |
| `sm121-dflash2-pc50897-dd02ed4d` | sm121 (arm64) | GB10 production until early Sept — the above + #53122 fused-KV pick (`58f998f84`) + the vllm#50897 prefix-cache fix (`dd02ed4da1`) | see [`notebook/2026-08/night-2026-08-28-pc50897-scout-h2h.md`](../notebook/2026-08/night-2026-08-28-pc50897-scout-h2h.md) |

### 2026-08-31 — RTX drafter-free MTP-on-GridBook (new line)

| Tag | Arch | What it is | Provenance |
|---|---|---|---|
| [`vllm-sm120:gridbook-mtp-088`](https://github.com/users/TechPrototyper/packages/container/package/vllm-sm120) | sm120 (x86_64) | RTX production 08-31 → 09-10 — drafter-free **MTP-on-GridBook**: GridBook-13GB + native MTP@2, NVFP4-KV, prefix-cache under speculation (~77% hit), **~624k KV pool**. Quality-equivalent to no-spec (n=1319, p=0.83), full tool battery green. | image = #50897 prefix-cache + GridBook-Plugin 0.8.8 + #53977–79-Seam (`sm120-pc50897-gridbook-088`); checkpoint = GridBook-13GB + bit-exact AQUA BF16 embed swap (`gridbook-13gb-mtpfix`). |

Serve command + the embed swap: **[`archive/recipes/rtx-5090-sm120-gridbook-mtp.md`](../archive/recipes/rtx-5090-sm120-gridbook-mtp.md)** ·
Cutover write-up: [`notebook/2026-08/rtx-gridbook-mtp-cutover-2026-08-31.md`](../notebook/2026-08/rtx-gridbook-mtp-cutover-2026-08-31.md).
*(This image lives in the separate GHCR package `vllm-sm120`, not in `vllm-sm12x`.)*

All four are fully baked — **no source mounts needed**. One honest caveat:
GB10 production has since moved to NVFP4-KV, which the baked sm121 image
does not yet carry (it also surfaced a FlashInfer-autotune cache issue under
some serve shapes) — the current production state serves via the validated
source-tree path while a refreshed image is queued. Full copy-paste serve commands, with every
flag and the model/drafter checkpoints, live in the recipes:

- **sm120 (RTX):** [`archive/recipes/rtx5090-sm120.md`](../archive/recipes/rtx5090-sm120.md)
- **sm121 (Spark):** [`archive/recipes/dgx-spark-sm121.md`](../archive/recipes/dgx-spark-sm121.md)

Pull:

```bash
docker pull ghcr.io/techprototyper/vllm-sm12x:sm120-nvfp4-e2446da2-prod         # RTX
docker pull ghcr.io/techprototyper/vllm-sm12x:sm121-dflash2-pc50897-dd02ed4d    # Spark
```

## Building

The sm121 images are built from [`Dockerfile.fullstand`](Dockerfile.fullstand)
— it copies the (public) DFlash2 vLLM tree, FlashInfer, and warm JIT/compile
caches onto a compiled base, so the result carries no runtime mounts. The tree
is a build-arg, so each new serving state is one build:

```bash
docker build -f Dockerfile.fullstand \
  --build-arg VLLM_TREE=vllm-dflash2-pc50897 \
  -t ghcr.io/techprototyper/vllm-sm12x:sm121-dflash2-pc50897-dd02ed4d .
```

The sm120 images are built on the RTX host from the #46329-carrying vLLM line;
image lines, pins, and provenance are in
[`archive/recipes/build-stack.md`](../archive/recipes/build-stack.md). Both were mirrored to
GHCR via an in-cluster `skopeo copy` (amd64-correct, registry-to-registry).

## Sunset

Each image exists only because its serving line is not yet upstream:

| Upstream piece | State |
|---|---|
| [flashinfer#3684](https://github.com/flashinfer-ai/flashinfer/pull/3684) — sm12x NVFP4 paged-prefill kernels | **merged** (flashinfer main, 2026-08-13) |
| [vllm#46329](https://github.com/vllm-project/vllm/pull/46329) — consumer-Blackwell NVFP4-KV enablement | open — the reason this line still needs carry-builds |
| [vllm#53977/#53978/#53979](https://github.com/vllm-project/vllm/pull/53979) — the non-causal-NVFP4 spec-decode package | open |
| [vllm#50897](https://github.com/vllm-project/vllm/pull/50897) — prefix cache under speculation | open (validated here) |

When these land and an official image ships NVFP4-KV for sm12x, this line
becomes obsolete. Upstream engagement is tracked in
[`notebook/upstream-contributions.md`](../notebook/upstream-contributions.md).
