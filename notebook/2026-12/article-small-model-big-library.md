# A small model with a big library: why retrieval matters more than size for facts

*December 2026. A short read; the full record is in
[`notebook/2026-12/knowledge-injection-2026-12.md`](knowledge-injection-2026-12.md).*

![SimpleQA: correct and hallucinated answers by arm](../../assets/img/simpleqa.png)

## Reasoning is not knowing

A mixture-of-experts model with 3 billion active parameters per token reasons surprisingly well. What
it does not have is a large memory of facts: asked 492 short, hard fact questions from the public
SimpleQA set without help, Qwen4-35B-A3B got **10 %** right — and confidently guessed wrong on almost
half. That is not a flaw of this model; small active size simply stores less.

## Give it a library

We built a local knowledge base from two complete encyclopedias — Grokipedia and Wikipedia
(German and English), about 46 million passages — with keyword and meaning search and a reranker,
all on home hardware. Wikipedia passages on contested topics are only served after a model check
against our own editorial rules; unchecked means not served.

Then we compared two ways of using it:

- **Injection:** relevant passages are put into the prompt before the model sees the question.
- **A search tool:** the model decides itself what to look up, and how often.

| | Correct | Hallucinated |
|---|---|---|
| No library | 10 % | 49 % |
| Injection (Grokipedia) | 23 % | 26 % |
| Search tool (Grokipedia) | 28 % | 5 % |
| **Search tool (Grokipedia + Wikipedia)** | **58 %** | **4 %** |

Two effects stand out. Access to a library multiplies the hit rate by almost six. And a model that
can search learns to say "I don't know" instead of guessing: hallucinations fall from half to 4 %.
All differences between neighbouring rows are statistically significant on paired questions.

The same injection, applied to every request, also raised instruction following (IFEval) from
81 % to 87 % and did not hurt reasoning or code.

## What this suggests — and what it does not prove yet

For factual work, a small, fast model with a good library is a serious alternative to a large model
that knows more by heart and costs more per token. We have not yet run the direct comparison — a dense
27-billion-parameter model closed book against this one with retrieval, same questions. That is next.

Also next: personal bookmarks as a third source, weighted by date — newer sources win conflicts, and
an old one that contradicts the model triggers a fresh web search.
