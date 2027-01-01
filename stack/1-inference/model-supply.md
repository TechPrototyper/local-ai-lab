# Model supply: olah and olah-local

*Two components make model files a managed supply chain instead of "whatever was downloaded last". Both exist only
so that models run, which is why they belong to inference and not to the platform.*

## olah: a Hugging Face pull-through mirror

[olah](https://github.com/vtuber-plan/olah) (MIT) runs in the cluster with a small patch for offline operation: it
checked the reachability of Hugging Face before serving cached content, so a dead upstream turned a cache hit into an
error. Clients set `HF_ENDPOINT`. The first pull fills a 256 GiB volume; later pulls come from the house. A pre-warm
in December loaded 150 GB in twelve repositories, sequentially and paced, because parallel snapshot downloads ran
into rate limits.

## olah-local: an immutable store for own builds

A second instance, offline, with no token and no egress, addressed by path prefix at the same hostname. My own
quantized builds and the third-party models that must stay rebuildable go in through an import job:

- a file is accepted only if size and SHA-256 match a reference manifest, then it is read back and compared again;
- repositories are immutable and dated (`local/<name>-<date>`), one tag per import, with the card and the checksum
  list on the branch;
- serving boxes pull with the normal Hugging Face tooling and check the sums.

## What went wrong on the way

Useful to anyone building the same:

- the image had no `git`: olah died at import, 68 restarts in five and a half hours;
- `SSL_CERT_FILE` replaces the trust store and breaks TLS to Hugging Face: use a combined bundle;
- behind a TLS-terminating proxy the server ignores the forwarded protocol and redirects to plain HTTP: set the
  forwarded-allow list;
- olah 0.5.1 reads whole LFS objects into memory: patched in the local instance;
- no HTTP range support on the local mirror, so an interrupted file restarts from zero;
- one commit is one copy on disk: two revisions cost twice the space.

## A file hash is an address

One day after the Qwen4 build, upstream replaced files in both source repositories, and one input of the build had
not been pinned. The hub lists the SHA-256 of every large file per revision, so the pin could be proven after the
fact. The build script now pins both revisions and refuses branch names.
Chapter: [keeping the build rebuildable](../../notebook/2026-12/qwen4-build-pinned-2026-12.md).
