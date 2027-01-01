# Archive: superseded pages

*Pages that described a state which no longer runs. They are kept because chapters, model cards and other
repositories cite them, and because the reasoning in them is still worth reading. Every page carries a banner with
the date it was archived and a pointer to what replaced it. Nothing here is current.*

| Directory | What it holds | State it describes | Replaced by |
|---|---|---|---|
| [`archive/recipes/`](recipes/) | serving recipes for the Qwen3.8-27B line on the RTX 5090 (sm120) and the DGX Spark (sm121), and the custom build stack | August to October 2026 | [Qwen4 on the RTX 5090](../stack/1-inference/qwen4-on-the-rtx-5090.md), [Glimmer 1.5 on the Spark](../stack/1-inference/glimmer-15-on-the-spark.md) |
| [`model-pages/`](model-pages/) | the background page of one model-and-configuration state, written for a model card | August 2026 | [models](../stack/1-inference/models.md) |
| [`node-profiles/`](node-profiles/) | one profile per box: production fleet of the time, model rationale, driver history, and the home-lab map | August to December 2026 | [hardware](../stack/0-infrastructure/hardware.md) |
| [`deploy/`](deploy/README.md) | Kubernetes objects of the serving line as they were: power-cap gate, engine switch, two-tier inference gateway, identity chain, memory safety net | September 2026 | [inference](../stack/1-inference/README.md), [gateways](../stack/1-inference/gateways.md), [platform services](../stack/1-platform-services/README.md) |
| [`tracks/`](tracks/) | the two "tracks" the repository had in August: harness engineering (the Hermes contribution record) and the agent platform (the cell architecture) | August to September 2026 | [Hermes](../stack/3-agents-and-tools/hermes.md), [platform services](../stack/1-platform-services/README.md) |

## What is still useful here

- **[`archive/recipes/rtx5090-sm120.md`](recipes/rtx5090-sm120.md)** and **[`archive/recipes/dgx-spark-sm121.md`](recipes/dgx-spark-sm121.md)**:
  the get-the-stack → model → serve → warm up → verify structure works for any model on these two architectures, and
  the images they name are still on the registry ([`containers/`](../containers/README.md)).
- **[`node-profiles/rtx-5090.md`](node-profiles/rtx-5090.md)**: the driver dead end and the power-supply story.
- **[`node-profiles/dgx-spark-gb10.md`](node-profiles/dgx-spark-gb10.md)**: the memory rules for unified memory.
- **[`tracks/agent-platform-2026-08.md`](tracks/agent-platform-2026-08.md)**: the cell architecture in its first written form.

The dated chapters are not archive material: they are the record and live in the [notebook](../notebook/README.md).
