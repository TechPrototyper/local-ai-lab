# qwen4-eval

Suite and build script behind [`notebook/2026-12/qwen4-on-the-5090-2026-12.md`](../../../notebook/2026-12/qwen4-on-the-5090-2026-12.md).

- `eval_suite.py` — the model-neutral suite from the Inkling chapter, extended: family `qwen4`
  (top-level `reasoning_effort`, no `medium`), public benchmark stages (GPQA Diamond, IFEval,
  HumanEval+; data via the Inkling chapter's `fetch_benchmarks.py`), `PERF_CONC` (e.g. `1,8,16`),
  `NEEDLE_KTOK`, `EFFORT_OVERRIDE` / `MAX_TOKENS_OVERRIDE`. Standard library only.
  Refusal prompts are not shipped (`REFUSAL_FILE`); their answers are withheld in the results.
- `score_benchmarks.py` — scores IFEval and HumanEval+ outputs.
- `q4q_build.py` — the NVFP4-W4A16 build of Qwen4-35B-A3B (routed experts only, MSE scale search,
  everything else byte-identical). Both upstream repositories are pinned by commit hash
  (`Qwen/Qwen4-35B-A3B` @ `849378c`, `Qwen/Qwen4-35B-A3B-FP8` @ `4d35041`); upstream `main` has
  moved since. `--work-dir` is the only path it needs; `--fp8-dir` reuses a local copy of the FP8
  release at the pinned revision, otherwise it is downloaded. Needs PyTorch with CUDA,
  `nvidia-modelopt`, `safetensors`, `huggingface_hub`. Pins, proofs and the version list:
  [`notebook/2026-12/qwen4-build-pinned-2026-12.md`](../../../notebook/2026-12/qwen4-build-pinned-2026-12.md).

```bash
python3 eval_suite.py http://localhost:8000 qwen4 qwen4 review,tools,json,refusal,gsm8k,needle 2
PERF_CONC=1,8,16 python3 eval_suite.py http://localhost:8000 qwen4 qwen4 perf
```

Results: [`evidence/results/qwen4-rtx-2026-12-06/`](../../results/qwen4-rtx-2026-12-06/). File names carry the
profile (`r13-production-…` is the one in production).
