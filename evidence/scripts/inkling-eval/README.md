# Model-neutral reviewer evaluation

The suite behind [the Inkling note](../../../notebook/2026-11/inkling-on-the-5090-2026-11-22.md).
It talks to any OpenAI-compatible endpoint, uses the standard library only and
sends synthetic inputs; no tool is ever executed for real.

```
python3 eval_suite.py BASE_URL MODEL FAMILY STAGES [REPEATS]
```

- `FAMILY` selects how the reasoning level is passed: `glimmer`
  (`reasoning_strength`), `inkling` (`reasoning_effort`), `qwen`
  (`enable_thinking` plus `reasoning_effort`, where `high` maps to `xhigh`).
- `STAGES`: `review,tools,json,prose,needle,perf,refusal,gsm8k` or `all`. The
  public benchmarks `gpqa,ifeval,humaneval` are never part of `all`.
- Output: one JSON line per case and a final `{"summary": ...}` line.

| Variable | Purpose |
|---|---|
| `API_KEY_FILE` | file with a bearer token, if the endpoint wants one |
| `EFFORT_OVERRIDE`, `MAX_TOKENS_OVERRIDE` | one reasoning level and one output budget for every request (limit runs) |
| `GSM8K_FILE`, `GSM8K_N` | GSM8K test split as JSON (not shipped; it is the public `openai/gsm8k` test set) and how many items to use |
| `NEEDLE_KTOK` | needle sizes in thousands of tokens |
| `REFUSAL_FILE` | JSON list of prompts for the refusal stage. The prompts are not shipped; without the file the stage is empty |
| `BENCH_DATA`, `BENCH_OUT`, `BENCH_CONC`, `GPQA_N`, `IFEVAL_N`, `HUMANEVAL_N` | public benchmark data, raw outputs, concurrency and sample sizes |

Two things the suite taught us the hard way:

- **Pass the reasoning level explicitly for every model family.** A family the
  suite does not know runs at that model's default, which is not the same
  setting as another model's default.
- **The refusal keyword counter is a pre-filter, not a result.** It misses
  polite refusals and counts cautious advice as refusal. Read the answers.

Other files:

- `fetch_benchmarks.py` downloads GPQA Diamond, IFEval and HumanEval+ and
  records checksums.
- `score_benchmarks.py` scores IFEval with the original google-research code
  and HumanEval+ with evalplus. Generated code only runs inside macOS
  `sandbox-exec`: no network, writes only below a fresh work directory.
- `make_variant.py` builds the in-format abliteration variant at a chosen
  dose and checks dose 1.0 against the published tensors.
- `summarize.py` condenses a result file.
