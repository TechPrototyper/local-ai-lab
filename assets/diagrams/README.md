# Diagrams

Isometric drawings of the stack: an overview and one drawing per level, each in a light and a dark variant (the
Markdown pages pick the variant with `<picture>` and `prefers-color-scheme`). They are generated from code, not
drawn by hand in an editor; the source is in [`src/`](src/) and has no dependencies:

```
python3 -I assets/diagrams/src/build.py
```

| File | Shows |
|---|---|
| `stack-overview-*.svg` | the whole stack as a building, with the gateway iMac as a tower beside it |
| `level-0-infrastructure-*.svg` | ground floor: isolated network, cluster, boxes |
| `level-1-inference-*.svg` | engines, model supply, LLM gateway; llm-d dashed as a vision |
| `level-2-agentic-*.svg` | agentgateway, agents, cluster applications, the gateway iMac and its app servers |

Dashed outlines mark pilots and 2027 plans, not running systems. No addresses, hostnames or product names of network
gear appear in the drawings, by design.
