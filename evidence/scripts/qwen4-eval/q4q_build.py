"""Qwen4-35B-A3B -> RTX build: routed experts NVFP4 W4A16 (MSE FP8-scale sweep, from BF16),
everything else BF16 byte-identical, PLE/Engram table FP8 byte-identical from the official FP8 release.

Streams the BF16 shards one by one (download -> quantize -> write -> delete), so the build
machine never has to hold the full BF16 checkpoint (114 GB). Output layout follows the official
FP8 checkpoint (per-expert tensor names) with a ModelOpt W4A16_NVFP4 quantization_config for vLLM.

Both upstream repositories are pinned to full commit hashes. Upstream `main` moved on 2026-12-07
("Update MTP weights": README and shards 31-33 changed in both repositories); a build from `main`
is a different checkpoint.

    python q4q_build.py --work-dir /data/q4q-work [--fp8-dir /models/Qwen4-35B-A3B-FP8]

Without --fp8-dir the FP8 release is downloaded at its pinned revision into the work directory
(60 GB). A Hugging Face mirror is used if HF_ENDPOINT points to one. Needs a CUDA GPU, PyTorch,
nvidia-modelopt, safetensors, huggingface_hub. Every option can also be set through the
environment variable named in --help.

This parameterized version differs from the script that produced the build of 2026-12-05 only in
how paths and revisions are passed in and in the two files written at the end (build-info.json,
SHA256SUMS.json). The quantization functions are unchanged.
"""
import argparse, gc, hashlib, json, os, shutil, sys, time
from pathlib import Path
import torch
from safetensors import safe_open
from safetensors.torch import save_file
from huggingface_hub import hf_hub_download, snapshot_download
from modelopt.torch.quantization.qtensor.nvfp4_tensor import NVFP4QTensor

# Pinned upstream state of the 2026-12-05 build. Change only on purpose.
PIN_REPO, PIN_REV = "Qwen/Qwen4-35B-A3B", "849378c8db0d4537b7c6731738147378729d8920"
PIN_FP8_REPO, PIN_FP8_REV = "Qwen/Qwen4-35B-A3B-FP8", "4d35041fcd017a5608bd83bb65388757919d029c"


def parse_args():
    env = os.environ.get
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    ap.add_argument("--repo", default=env("Q4Q_REPO", PIN_REPO), help="BF16 source repository [Q4Q_REPO]")
    ap.add_argument("--revision", default=env("Q4Q_REVISION", PIN_REV),
                    help="full commit hash of the BF16 source [Q4Q_REVISION]")
    ap.add_argument("--fp8-repo", default=env("Q4Q_FP8_REPO", PIN_FP8_REPO),
                    help="official FP8 release, source of the PLE table and the non-weight files [Q4Q_FP8_REPO]")
    ap.add_argument("--fp8-revision", default=env("Q4Q_FP8_REVISION", PIN_FP8_REV),
                    help="full commit hash of the FP8 release [Q4Q_FP8_REVISION]")
    ap.add_argument("--fp8-dir", default=env("FP8_DIR"),
                    help="existing local copy of the FP8 release AT THE PINNED REVISION; "
                         "downloaded into <work-dir>/fp8 if not given [FP8_DIR]")
    ap.add_argument("--work-dir", default=env("WORK_DIR", "./q4q-work"), help="scratch and output root [WORK_DIR]")
    ap.add_argument("--out-name", default=env("Q4Q_OUT_NAME", "Qwen4-35B-A3B-NVFP4-W4A16-rtx"),
                    help="output directory name below the work directory [Q4Q_OUT_NAME]")
    ap.add_argument("--chunk", type=int, default=int(env("CHUNK", "32")),
                    help="experts quantized per GPU batch (memory only, no effect on the result) [CHUNK]")
    ap.add_argument("--device", default=env("Q4Q_DEVICE", "cuda"), help="torch device [Q4Q_DEVICE]")
    a = ap.parse_args()
    for name in ("revision", "fp8_revision"):
        v = getattr(a, name)
        if len(v) != 40 or any(c not in "0123456789abcdef" for c in v):
            ap.error(f"--{name.replace('_', '-')} must be a full 40-character commit hash, not a branch or tag: {v!r}")
    return a


ARGS = parse_args()
REPO, REV = ARGS.repo, ARGS.revision
FP8_REPO, FP8_REV = ARGS.fp8_repo, ARGS.fp8_revision
WORK = Path(ARGS.work_dir); TMP = WORK / "bf16"; OUT = WORK / ARGS.out_name
FP8 = Path(ARGS.fp8_dir) if ARGS.fp8_dir else WORK / "fp8"
CHUNK = ARGS.chunk
CANDS = torch.linspace(0.70, 1.10, 17)
E2M1 = torch.tensor([0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0])
BOUNDS = torch.tensor([0.25, 0.75, 1.25, 1.75, 2.5, 3.5, 5.0])
DEV = ARGS.device
STATS = []


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def is_ple(name):
    return ".ple.ple_embedding." in name


def fq(x, eff):
    """fake-quant x (…,16) with effective block scale eff (…,1) to E2M1."""
    y = (x / eff).clamp(-6, 6)
    idx = torch.bucketize(y.abs(), BOUNDS.to(x.device))
    return E2M1.to(x.device)[idx] * y.sign() * eff


def quant_chunk(w):
    """w: [E, R, C] bf16 on GPU (one gate/up/down family, gate+up already split by caller).
    Returns packed uint8, fp8 block scales, fp32 global scales [E], and errors."""
    x = w.float()
    E, R, C = x.shape
    xb = x.view(E, R, C // 16, 16)
    amax_b = xb.abs().amax(-1, keepdim=True)
    return x, xb, amax_b


def mse_scales(xb, amax_b, wsf2):
    """per-block FP8 scale sweep; wsf2 [E,1,1,1]. returns best fp8 scale (relative to wsf2)."""
    best_err = torch.full(amax_b.shape, float("inf"), device=xb.device)
    best = torch.ones_like(amax_b)
    base_err = None
    for c in CANDS.tolist():
        s = (amax_b / 6.0 * c / wsf2)
        s = torch.where(s == 0, torch.ones_like(s), s).clamp(max=448.0)
        s8 = s.to(torch.float8_e4m3fn).float()
        s8 = torch.where(s8 == 0, torch.full_like(s8, 2 ** -9), s8)
        err = ((fq(xb, s8 * wsf2) - xb) ** 2).sum(-1, keepdim=True)
        if abs(c - 1.0) < 1e-6:
            base_err = err.sum().item()
        upd = err < best_err
        best_err = torch.where(upd, err, best_err)
        best = torch.where(upd, s8, best)
    return best, best_err.sum().item(), base_err


def quantize_family(w, shared_amax=None):
    """w [E,R,C] bf16 cuda. shared_amax: per-expert global amax to use (gate/up share it)."""
    x = w.float(); E, R, C = x.shape
    xb = x.view(E, R, C // 16, 16)
    amax_b = xb.abs().amax(-1, keepdim=True)
    gamax = shared_amax if shared_amax is not None else x.abs().amax(dim=(1, 2))
    wsf2 = (gamax / (6.0 * 448.0)).clamp(min=1e-12).view(E, 1, 1, 1)
    s8, err, base = mse_scales(xb, amax_b, wsf2)
    sig = (x ** 2).sum().item()
    wsf = s8.squeeze(-1).to(torch.float8_e4m3fn)                     # [E,R,C/16]
    q, wsf_out, _ = NVFP4QTensor.quantize(w, 16, weights_scaling_factor=wsf,
                                          weights_scaling_factor_2=wsf2.view(E, 1, 1))
    packed = q._quantized_data                                       # [E,R,C/2] uint8
    return packed.cpu(), wsf_out.cpu(), wsf2.view(E).cpu(), err, base, sig


def emit_experts(prefix, gate_up, down, out):
    """prefix '...mlp.experts'; gate_up [E,2I,H], down [E,H,I]; writes per-expert tensors."""
    E, two_i, H = gate_up.shape; I = two_i // 2
    for lo in range(0, E, CHUNK):
        hi = min(E, lo + CHUNK)
        gu = gate_up[lo:hi].to(DEV)
        g, u = gu[:, :I].contiguous(), gu[:, I:].contiguous()
        shared = torch.maximum(g.float().abs().amax(dim=(1, 2)), u.float().abs().amax(dim=(1, 2)))
        for nm, t, sh in (("gate_proj", g, shared), ("up_proj", u, shared),
                          ("down_proj", down[lo:hi].to(DEV).contiguous(), None)):
            p, s, s2, err, base, sig = quantize_family(t, sh)
            STATS.append((prefix, nm, lo, err, base, sig))
            for j in range(hi - lo):
                e = lo + j
                out[f"{prefix}.{e}.{nm}.weight"] = p[j].contiguous()
                out[f"{prefix}.{e}.{nm}.weight_scale"] = s[j].contiguous()
                out[f"{prefix}.{e}.{nm}.weight_scale_2"] = s2[j].reshape(()).clone()
        del gu, g, u
        torch.cuda.empty_cache()


def check_order():
    """gate/up order of the fused BF16 tensor against the FP8 release (layer 0, expert 0)."""
    f = hf_hub_download(REPO, "model-00011-of-00033.safetensors", revision=REV, local_dir=TMP)
    with safe_open(f, "pt") as h:
        gu = h.get_tensor("model.language_model.layers.0.mlp.experts.gate_up_proj")[0].float()
    idx = json.load(open(FP8 / "model.safetensors.index.json"))["weight_map"]
    res = {}
    for nm in ("gate_proj", "up_proj"):
        k = f"model.language_model.layers.0.mlp.experts.0.{nm}.weight"
        with safe_open(FP8 / idx[k], "pt") as h:
            w = h.get_tensor(k).float(); si = h.get_tensor(k + "_scale_inv").float()
        w = w * si.repeat_interleave(128, 0)[: w.shape[0]].repeat_interleave(128, 1)[:, : w.shape[1]]
        I = gu.shape[0] // 2
        res[nm] = [torch.nn.functional.cosine_similarity(w.flatten(), gu[a:a + I].flatten(), 0).item()
                   for a in (0, I)]
    log("order check (cos vs first/second half):", res)
    assert res["gate_proj"][0] > 0.99 and res["up_proj"][1] > 0.99, res


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


def main():
    TMP.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    if not ARGS.fp8_dir:
        log(f"fetching {FP8_REPO}@{FP8_REV} -> {FP8}")
        snapshot_download(FP8_REPO, revision=FP8_REV, local_dir=FP8)
    log(f"source {REPO}@{REV}; FP8 release {FP8_REPO}@{FP8_REV} in {FP8}")
    idx_bf16 = json.load(open(hf_hub_download(REPO, "model.safetensors.index.json", revision=REV,
                                              local_dir=TMP)))["weight_map"]
    files = sorted(set(idx_bf16.values()))
    check_order()
    weight_map = {}
    pending = {}
    done = {p.name for p in OUT.glob("model-*.safetensors")}
    for n, fname in enumerate(files, 1):
        names = [k for k, f in idx_bf16.items() if f == fname and not is_ple(k)]
        if not names:
            log(f"[{n}/{len(files)}] {fname}: PLE only, skipped (FP8 table taken from release)")
            continue
        if fname in done:
            with safe_open(OUT / fname, "pt") as h:
                for k in h.keys():
                    weight_map[k] = fname
            log(f"[{n}/{len(files)}] {fname}: already built"); continue
        t0 = time.time()
        path = hf_hub_download(REPO, fname, revision=REV, local_dir=TMP)
        out = {}
        with safe_open(path, "pt") as h:
            fused = {}
            for k in names:
                if k.endswith("mlp.experts.gate_up_proj") or k.endswith("mlp.experts.down_proj"):
                    fused.setdefault(k.rsplit(".", 1)[0], {})[k.rsplit(".", 1)[1]] = k
                else:
                    out[k] = h.get_tensor(k)
            ready = []
            for prefix, parts in fused.items():
                slot = pending.setdefault(prefix, {})
                for part, k in parts.items():
                    slot[part] = h.get_tensor(k).clone()
                if set(slot) == {"gate_up_proj", "down_proj"}:
                    ready.append(prefix)
            for prefix in ready:
                slot = pending.pop(prefix)
                emit_experts(prefix, slot["gate_up_proj"], slot["down_proj"], out)
        save_file(out, OUT / fname, metadata={"format": "pt"})
        for k in out:
            weight_map[k] = fname
        os.remove(path); del out; gc.collect()
        log(f"[{n}/{len(files)}] {fname}: {len(names)} src tensors, {len(ready)} expert blocks emitted, {len(pending)} pending, {time.time()-t0:.0f}s")

    assert not pending, sorted(pending)
    # PLE / Engram: byte-identical FP8 table from the official release
    idx_fp8 = json.load(open(FP8 / "model.safetensors.index.json"))["weight_map"]
    ple_keys = [k for k in idx_fp8 if is_ple(k)]
    by_file = {}
    for k in ple_keys:
        by_file.setdefault(idx_fp8[k], []).append(k)
    for i, (f, ks) in enumerate(sorted(by_file.items()), 1):
        dst = OUT / f"ple-{i:05d}-fp8.safetensors"
        with safe_open(FP8 / f, "pt") as h:
            only = set(h.keys()) == set(ks)
        if only:
            if not dst.exists():
                os.link(FP8 / f, dst)
        else:
            with safe_open(FP8 / f, "pt") as h:
                save_file({k: h.get_tensor(k) for k in ks}, dst, metadata={"format": "pt"})
        for k in ks:
            weight_map[k] = dst.name
    log(f"PLE: {len(ple_keys)} tensors in {len(by_file)} files")

    total = sum(p.stat().st_size for p in OUT.glob("*.safetensors"))
    json.dump({"metadata": {"total_size": total}, "weight_map": dict(sorted(weight_map.items()))},
              open(OUT / "model.safetensors.index.json", "w"), indent=2)

    cfg = json.load(open(FP8 / "config.json"))
    cfg.pop("quantization_config", None)
    cfg["text_config"]["ple_embedding_dtype"] = "float8_e4m3fn"
    cfg["quantization_config"] = {
        "quant_method": "modelopt", "quant_algo": "W4A16_NVFP4", "group_size": 16,
        "kv_cache_quant_algo": None,
        "ignore": ["lm_head", "*visual*", "*embed_tokens*", "*self_attn*", "*linear_attn*",
                   "*shared_expert*", "*mlp.gate", "*mlp.gate.*", "*hyper_connection*",
                   "*.ple.*", "*mtp.fc*", "*mtp.norm*", "*mtp.layers.*.self_attn*",
                   "*mtp.layers.*.mlp.gate*", "*mtp.layers.*.mlp.shared_expert*",
                   "*mtp.hyper_connection*", "*mtp.layers.*hyper_connection*"],
        "producer": {"name": "q4q_build.py (MSE FP8-scale sweep, modelopt NVFP4QTensor packing)",
                     "source": f"{REPO}@{REV} (BF16) + {FP8_REPO}@{FP8_REV} PLE table"},
    }
    json.dump(cfg, open(OUT / "config.json", "w"), indent=4)
    for f in FP8.iterdir():
        if f.suffix != ".safetensors" and f.name not in ("config.json", "model.safetensors.index.json") and f.is_file():
            shutil.copy2(f, OUT / f.name)
    tot_err = sum(s[3] for s in STATS); tot_base = sum(s[4] for s in STATS); tot_sig = sum(s[5] for s in STATS)
    if STATS:
        log(f"expert rel. RMS error: MSE {((tot_err/tot_sig)**.5):.5f}  vs amax-RTN {((tot_base/tot_sig)**.5):.5f}")
    json.dump([list(s) for s in STATS], open(WORK / "quant-stats.json", "w"))
    import modelopt, safetensors, huggingface_hub
    json.dump({"source": {"repo": REPO, "revision": REV},
               "fp8_release": {"repo": FP8_REPO, "revision": FP8_REV},
               "chunk": CHUNK, "device": DEV, "candidates": CANDS.tolist(),
               "versions": {"python": sys.version.split()[0], "torch": torch.__version__,
                            "modelopt": modelopt.__version__, "safetensors": safetensors.__version__,
                            "huggingface_hub": huggingface_hub.__version__},
               "built_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
              open(WORK / "build-info.json", "w"), indent=1)
    sums = {p.name: [p.stat().st_size, sha256_file(p)] for p in sorted(OUT.iterdir()) if p.is_file()}
    json.dump(sums, open(WORK / "SHA256SUMS.json", "w"), indent=1)
    log("done", OUT, f"{total/2**30:.2f} GiB; build-info.json, quant-stats.json and SHA256SUMS.json in", WORK)


if __name__ == "__main__":
    main()
