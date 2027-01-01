# Keeping the Qwen4 build rebuildable: pins, proofs, and a second copy (2026-12-07)

Follow-up to [Qwen4 on the 5090](qwen4-on-the-5090-2026-12.md). That note describes the build and
its measurements. This one is about a duller question that came up one day later: if the
checkpoint were lost, could we get exactly this one back?

## What happened

On 2026-12-07 upstream pushed "Update MTP weights" to both `Qwen/Qwen4-35B-A3B` and
`Qwen/Qwen4-35B-A3B-FP8`. In each repository the README and shards 31–33 changed. Our build is
from the state of 2026-12-04. The checkpoint in production is unaffected — it is a set of files,
and the production profile runs without MTP anyway. But a rebuild from `main` would now produce a
different model.

Taking stock that day:

| | State |
|---|---|
| Checkpoint on the serving node | present, 53 files, 45,731,618,422 bytes |
| BF16 source (113.7 GB on the hub, PLE table included) | deleted after the build; the build machine never held all of it at once |
| Local copy of the FP8 release | deleted |
| Build directory with the log | deleted |
| Build script | in this repo, with the BF16 revision pinned — but the FP8 release came from a local directory whose revision the script did not record |

So the weights existed in one place we control, and the recipe had one unpinned input.

## What the build is (unchanged)

Routed experts of `Qwen/Qwen4-35B-A3B` from BF16 to NVFP4 W4A16: group size 16, FP8 E4M3 block
scales chosen per block from 17 candidates (0.70 … 1.10 × amax/6) by squared error after E2M1
rounding, one FP32 global scale per expert, shared by gate and up projection. Everything else
stays BF16, byte-identical. The PLE/Engram table is copied byte-identical from the FP8 release.
Packing with ModelOpt's `NVFP4QTensor`, no calibration data. The shards are streamed one at a
time: download, quantize, write, delete.

Measured results are in the first note and not repeated in full here: relative RMS error over
all expert weights 0.0858 against 0.0946 for plain max rounding; on our suite the build lands on
the same numbers as Qwen's FP8 release (GSM8K n=300: 294 and 294, the same items; review 21 and
21; tools 14/14); 860,160 tokens per request with image and video on one RTX 5090.

## Pins

| Input | Pin |
|---|---|
| BF16 source | `Qwen/Qwen4-35B-A3B` @ `849378c8db0d4537b7c6731738147378729d8920` |
| PLE table and non-weight files | `Qwen/Qwen4-35B-A3B-FP8` @ `4d35041fcd017a5608bd83bb65388757919d029c` |
| Packing library | `NVIDIA/Model-Optimizer` @ `378888145a223a03c99df4658449d92507da6177` (0.48.0rc1.dev167) |
| PyTorch | 2.14.1, CUDA 13.0 build, Python 3.12.3, aarch64 |
| safetensors / huggingface_hub / numpy | 0.8.0 / 2.3.0 / 2.5.4 |
| Serving image | `vllm/vllm-openai@sha256:5db74326d369be645e368454e81e0fd46e5bc0b383996254838bd776ebcd88ae` (amd64) |

The two model revisions are certain (next section). The library versions were read from the
build machine's only environment that contains ModelOpt, two days after the build. That this
environment ran the build is likely and not logged.

[`evidence/scripts/qwen4-eval/q4q_build.py`](../../evidence/scripts/qwen4-eval/q4q_build.py) now carries both model
pins as defaults, takes paths and revisions as arguments or environment variables, refuses a
branch or tag name where a commit hash belongs, fetches the FP8 release at its pinned revision if
no local copy is given, and writes `build-info.json` (revisions, library versions) and
`SHA256SUMS.json` next to `quant-stats.json`. The quantization functions are the ones that
produced the build; only the plumbing around them changed. This version has not been run end to
end — the functions are compared by diff, the argument handling is tested with stubbed imports.

```bash
python q4q_build.py --work-dir /data/q4q-work                 # both pins from the script
python q4q_build.py --work-dir /data/q4q-work --fp8-dir /models/Qwen4-35B-A3B-FP8
```

About 115 GB of free disk without a local FP8 copy (FP8 release 60 GB, output 46 GB, one BF16
shard of up to 4 GB at a time). `HF_ENDPOINT` selects a mirror.

## Proving a pin after the fact

The FP8 revision was not in the script. It could still be established, because a file hash is an
address on the hub: the tree API returns the SHA-256 of every LFS object at a given revision.

| Check | Result |
|---|---|
| Checkpoint today against the manifest written when the build was moved to the serving node (2026-12-05) | 52 of 52 files identical |
| `ple-00001…00010-fp8.safetensors` and `tiktoken.model` against LFS objects of the FP8 release at `4d35041` | 11 of 11 identical (they are that release's shards 1–10) |
| All weight files against the public copy of this build ([HF](https://huggingface.co/TechPrototyper/Qwen4-35B-A3B-NVFP4-W4A16-vllm), commit `4fde5026`) | 36 of 36 identical |
| Error figure recomputed from the published `quant-stats.json` (984 expert blocks) | 0.08583 / 0.09460 — the numbers in the first note |
| Both pinned revisions still downloadable | yes, on 2026-12-07 |

The BF16 pin is written into the checkpoint itself (`quantization_config.producer.source` in
`config.json`), so that one was never in doubt.

What these checks do not show: that a rebuild is bit-identical. The computation has no random
element, but it runs on a GPU and through a library at a development commit. Nobody has built it
twice. Until someone does, a rebuild is a new checkpoint that has to pass the suite again, and the
hashes above are how to tell which parts came out the same.

## A second copy at home

The public copy on the hub is a backup we do not control. For a copy we do, we already run
[olah](https://github.com/vtuber-plan/olah) as a pull-through mirror of the hub. It also has a
"local mirror" mode for repositories that exist only on your side: point `mirrors-path` (config
file only, no command-line switch) at a directory laid out as `<type>/<org>/<repo>`, each a plain
git repository with large files as git-LFS pointers and their objects under `.git/lfs/objects`.
Clients keep using `huggingface_hub` with `HF_ENDPOINT`; branches, tags and commits work as
revisions.

Read against the source of version 0.5.1, that mode needed four things before it carried a
46 GB checkpoint:

1. Every route checks with the hub that the repository exists *before* it looks at the local
   mirror, unless the server runs in offline mode. A repository that exists only locally is "not
   found", and its name is sent upstream. Offline mode on the main instance would switch off the
   pull-through cache. So: a second instance, offline, with no outbound network at all, and a path
   rule on the reverse proxy that sends one organisation name (`local/…`) to it.
2. An LFS file is read into memory in full before it is streamed, and hashed in full on every
   HEAD request. With shards of up to 4 GB that is the end of the process. Replaced by streaming
   from disk and by taking the hash from the pointer, where it already is.
3. Listing the root tree of a local repository fails with a server error; current
   `huggingface_hub` lists exactly that tree in `snapshot_download`.
4. Behind a TLS-terminating proxy the redirect from `/tree/<rev>` to `/tree/<rev>/` is built with
   `http://`, and the client ends in a connect timeout. `FORWARDED_ALLOW_IPS` fixes it. This one
   also affects the ordinary pull-through instance and explains a timeout we had filed as "not
   reproducible" in September.

Points 2 and 3 are three replaced methods in a 90-line launcher around the unmodified server.
Range requests are not supported by the local mirror; an interrupted file starts over.

Tested first with a synthetic repository: one LFS file of 4.5 GiB of random data — larger than
the server's memory limit and than our largest shard — plus small files, one of them 132 bytes
long so that it could be mistaken for a pointer. `snapshot_download` from another machine through
the proxy: 4,837,082,058 bytes in 46 s (104 MB/s), every hash correct, 78 MiB of server memory.

Then the real checkpoint. The store's namespace is not allowed to mount host paths, and the
serving directory is one, so the files could not simply be copied across. They did not have to
be: the reference is a manifest of sizes and SHA-256 taken read-only on the serving directory,
and the importer accepts a file from any source as long as it matches that manifest exactly. 50
files came from the public copy, two from the FP8 release at its pin, one small one was supplied
with the job. After writing, every file was read back from the volume and hashed again.

| Check | Result |
|---|---|
| Import against the manifest from the serving node | 53 of 53 files, 45,731,618,422 bytes |
| Import against the manifest from build day | 52 of 52 |
| Full `snapshot_download` to a second machine (`huggingface_hub` 1.24.0), hashed there | 53 of 53 identical, 493 s, 93 MB/s |

The repository layout that came out of it: each build is one immutable repository named after
the directory it is served from, with a tag for the directory exactly as served and a `main`
branch that adds the model card, checksums and the build script.

## What we would do differently

- Keep the build directory's three small files — log, `quant-stats.json`, checksums — with the
  recipe, not with the scratch data. We deleted them with the 114 GB they sat next to; the
  statistics survived only because they had been published.
- Pin every input by commit hash in the script, including the ones that "are just lying there".
- Write the environment down at build time. Reading it off the machine two days later gives
  versions, not certainty.
- Check that the pinned revisions are still there from time to time, or mirror them. A rebuild
  depends on upstream keeping old commits.

## Open

- Bit-identity of a rebuild is untested.
- The pinned sources (114 GB and 60 GB) exist only upstream.
- The second copy sits on the same machine as the first. It protects against a deleted
  directory, not against a dead node; the public copy covers that case for now.
