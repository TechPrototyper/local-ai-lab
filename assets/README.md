# Figures

Every figure in this repository is generated from code, in a light and a dark variant. The Markdown pages pick the
variant with `<picture>` and `prefers-color-scheme`, and every figure has an alt text that says what it shows.

```
python3 -I assets/src/build.py            # all figures
python3 -I assets/src/build.py rtx-context  # one figure
```

The source in [`src/`](src/) has no dependencies. **The build fails** if a label is clipped by the canvas, overlaps
another label, lies on drawn geometry or does not fit its box. Labels in the isometric drawings stand in gutters
beside the scene for that reason, and each scene is scaled into the space between the gutters automatically.

## Isometric drawings: the building

| File | Shows |
|---|---|
| `diagrams/stack-overview-*.svg` | the whole stack in four heights, with the gateway iMac as a tower beside it |
| `diagrams/level-0-infrastructure-*.svg` | hardware, the isolated network, cluster foundations, the backup leaving outbound |
| `diagrams/level-1-inference-*.svg` | engines on their boxes, standby models, model supply, the LLM gateway, the riser |
| `diagrams/level-1-platform-services-*.svg` | tool gateway, identity, Temporal, NATS, n8n, stores; the bridge and the tower with its app servers |
| `diagrams/level-2-apps-and-data-*.svg` | dmsLogics (case file, fax, post, e-mail, scans, CRM sync, retrieval, MCP), Bookmarks, Moneystar, legal sources, knowledge adapters |
| `diagrams/level-3-agents-and-tools-*.svg` | agents, memory and context, tool collections |

Reading rules: same height means siblings; pillar colour says what something runs on; teal is "model functions",
orange is "tools via MCP"; a lock marks a place where identity is checked (dashed: planned); a dashed outline is a
plan, a concept or a standby model; a dotted outline is built but switched off.

## Flow diagrams and timelines

| File | Shows |
|---|---|
| `diagrams/request-path-*.svg` | a model call and a tool call, from the agent to the box |
| `diagrams/backup-chain-*.svg` | the backup stages and the checks on each |
| `diagrams/inference-timeline-*.svg` | which model ran on which box, August 2026 to January 2027 |
| `diagrams/roadmap-2027-*.svg` | the plans by quarter |

## Charts

| File | Shows | Source of the numbers |
|---|---|---|
| `charts/rtx-context-*.svg` | tokens one 32 GB card holds in its KV cache, by milestone | [findings](../notebook/FINDINGS.md) |
| `charts/glimmer-fidelity-*.svg` | five builds of Glimmer 1.5 against BF16 | [Glimmer chapter](../notebook/2026-12/glimmer-15-on-the-spark-2026-12-31.md) |
| `charts/drafter-speed-*.svg` | speed with and without the drafter, by kind of text | same |
| `charts/long-context-*.svg` | cold prefill time at 255K, 512K and 1M tokens | same |
| `charts/harness-tendency-*.svg` | four coder and auditor pairs, two runs each | same |
| `charts/knowledge-library-*.svg` | SimpleQA with and without a local library | [knowledge chapter](../notebook/2026-12/knowledge-injection-2026-12.md) |
| `charts/tool-context-*.svg` | prompt tokens spent on tool schemas, with and without lookup | [memory and context](../stack/3-agents-and-tools/memory-and-context.md) |

Chart rules: one axis per chart, bars from a single baseline, one value label per bar in the text colour, a legend
whenever there is more than one series. The categorical colours are checked for colour-vision-deficiency separation
on both backgrounds.

## Text in figures

Figures carry labels, not prose: names, numbers and short captions. Explanations belong in the page that embeds the
figure. That keeps the pages translatable without redrawing anything.

[`img/`](img/) holds four PNG figures of the two December articles in the notebook.

No addresses, hostnames or product names of network gear appear in any figure, by design.
