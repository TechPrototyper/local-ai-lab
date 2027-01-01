# Knowledge adapters: one contract for every source

*How my own material gets to the models. State of 2027-01-01.*

A knowledge adapter is a uniform, read-only service that can be asked for passages. The contract is small: search,
source list, titles, and a taint check. Every hit carries its **source class** and its **provenance**, so that
content which must not leave the machine can be recognized downstream.

## Sources behind the same contract

- **Offline encyclopedias**: Wikipedia and Grokipedia corpora with BM25, dense vectors and a reranker.
- **Document management**: the [dmsLogics](dmslogics.md#retrieval-the-archive-as-a-knowledge-source) archive, reachable as a search source.
- **Other knowledge bases**: [Bookmarks](README.md#bookmarks), a note application, a vault of linked notes behind a
  read-only API.

**Build your own source.** Implement the four endpoints, give every hit a source class and a provenance mark, and put
the source in the class that decides whether its content may ever leave the machine. That is the whole recipe.

## What a library is worth

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/charts/knowledge-library-dark.svg">
  <img alt="Two bar charts for Qwen4-35B-A3B on SimpleQA. Correct answers: closed book 10 percent, automatic injection 22.8 percent, library as a search tool 58 percent. Hallucinated answers: closed book 49 percent, library as a search tool 4 percent." src="../../assets/charts/knowledge-library-light.svg" width="100%">
</picture>

A model with 3B active parameters and a local library of about 46 million passages goes from 10 % to 58 % correct on
SimpleQA, and from 49 % to 4 % hallucinated answers. The 58 % belongs to **active tool use**: the model searches when
it decides to. Chapter: [knowledge injection](../../notebook/2026-12/knowledge-injection-2026-12.md).

## Status, honestly

| Part | State |
|---|---|
| Corpora and the glossary server | run |
| The adapter contract | exists |
| The library as a search tool | measured: 58 % |
| **Automatic injection through the gateway** | **built, switched off, unmeasured**; the only measurement is the earlier prototype at 22.8 % |

Private sources answer only when the query names their own case or title.

Injection is context mechanics, not an application: it acts on the model call, at the
[gateway](../1-inference/gateways.md#the-small-gateway-in-front-of-it). What an agent itself remembers and looks up
is one level up, in [memory and context](../3-agents-and-tools/memory-and-context.md).

## Next

- **An offline knowledge corpus** as a managed asset: replicated volumes, the offsite
  [backup chain](../0-infrastructure/backup.md), a readable mirror and portable copies; search with BM25, binary
  vectors, rescoring and a reranker, each index tagged with the model version that built it.
- **Retrieval recall** before anything else is tuned.
- **Bookmarks as a dated knowledge source**, once they run as [workflows](README.md#bookmarks).
- **Injection through the gateway**, measured, before it is switched on.
