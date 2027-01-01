# The stack, from inference upwards

*Private research project: my own hardware, my own time, no work data. State of 2026-12-31. Nothing here is
a product; everything is something I run, with the measurements that say whether it works.*

The notebook started as a study of one bottleneck, the KV cache of a 32 GB card. Over time the stack grew
upwards: the engines below, a gateway that makes boxes into functions, an agent layer that uses them, and the
identity, data and flow plumbing that lets agents work on my own material. This section is the map.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/stack-overview-dark.svg">
  <img alt="The lab as a three-level building: a ground floor with an isolated network behind two router and firewall pairs, a three-node Kubernetes cluster, the DGX Spark and the M4 Max; level 1 with the inference engines and the LLM gateway; level 2 with agentgateway, the agents and the cluster applications; beside it the gateway iMac as a tower with the MCP concentrator, joined to level 2 by a bridge." src="../assets/diagrams/stack-overview-light.svg" width="100%">
</picture>

*The stack as a building. The same map as text is the Mermaid diagram below; one drawing per level sits on the
[infrastructure](0-infrastructure/README.md), [inference](1-inference/README.md) and [agents](3-agents-and-tools/README.md) pages.*

```mermaid
graph TB
    subgraph HOST["Mac (M4 Max): agent host and helper inference"]
        CX["Codex · Claude Code · Qwen Code"]
        H["Hermes (own fork)"]
        CP["Coderplus (developer harness)"]
        MC["embedders, rerankers, speech"]
    end
    subgraph L5["Flows"]
        T["Temporal flows"]
        DL["dmsLogics (post, fax, mail, CRM)"]
        N8["n8n (own SSO hook)"]
    end
    subgraph L4["Doors"]
        AG["agentgateway (MCP)"]
        KC["Keycloak (identity)"]
        MAC["MCP concentrator on the gateway iMac (+ app servers)"]
    end
    subgraph L3["Knowledge"]
        KA["Knowledge adapters"]
        MCPS["MCP servers (calendar, mail, notes, documents ...)"]
    end
    subgraph L2["Inference gateway"]
        LL["LiteLLM (functions, not models)"]
        HG["harness-gateway (guards, injection, loop rules)"]
    end
    subgraph L1["Engines"]
        RTX["RTX 5090: Qwen4 (vLLM)"]
        SP["DGX Spark: rotating second model (SGLang / vLLM)"]
    end
    subgraph L0["Model supply"]
        OL["olah (HF cache)"]
        OLL["olah-local (own builds)"]
    end
    H --> AG
    CX --> HG
    CP --> HG
    H --> HG --> LL
    LL --> RTX
    LL --> SP
    KA --> MC
    T --> DL
    AG --> MAC --> MCPS
    KC --> AG
    T --> KA
    OL --> RTX
    OLL --> SP
```

| Layer | What it is | Page |
|---|---|---|
| 0–1 Engines | Serving engines, quantization, KV cache, speculation, measured to a verdict | [inference](1-inference/README.md), [findings](../notebook/FINDINGS.md) |
| 1 Models | What runs where, the recipes, what I published | [models](1-inference/models.md) |
| 2 Gateway | One endpoint, functions instead of models, guards | [gateway](1-inference/gateways.md) |
| 3–4 Agents | The M4 Max as agent host, Hermes, Coderplus, agentgateway, MCP servers, the concentrator on the gateway iMac | [agents](3-agents-and-tools/README.md), [Coderplus](3-agents-and-tools/coderplus.md) |
| Apps | Moneystar: similar in scope to MoneyMoney, agent-friendly by design (OpenAPI, MCP, command line, headless) | [Moneystar](2-apps-and-data/moneystar.md) |
| 3 Data | Knowledge adapters, flows, dmsLogics, the legal-source adapter, what feeds the agents | [knowledge and flows](2-apps-and-data/README.md) |
| Plumbing | Cluster, model supply, identity, n8n, multi-user plan | [infrastructure](0-infrastructure/README.md) |
| Next | What 2027 is for | [outlook](roadmap-2027.md) |

## How to use this

- If you own a 5090 or a Spark: [`containers/`](../containers/) and [`recipes/`](../archive/recipes/) get you to a serve.
- If you build agents: [`harness-gateway`](https://github.com/TechPrototyper/harness-gateway) (Apache-2.0) and the
  [`mac-mcp-gateway`](https://github.com/TechPrototyper/mac-mcp-gateway) pattern are the two public pieces.
- If you care about method: every chapter in [`notes/`](../notebook/) states what was measured, how, and where it
  stayed unproven. [`chronicle/`](../notebook/) keeps the record in the order it happened.

## Public repositories that belong to this

| Repo | What |
|---|---|
| [local-ai-lab](https://github.com/TechPrototyper/local-ai-lab) | this notebook |
| [harness-gateway](https://github.com/TechPrototyper/harness-gateway) | the small gateway in front of the proxy |
| [mac-mcp-gateway](https://github.com/TechPrototyper/mac-mcp-gateway) | a spare Mac as a remote MCP gateway (experimental) |
| [hermes-agent](https://github.com/TechPrototyper/hermes-agent) | fork of the Hermes agent with a maintained carry-patch line |
| [vllm-sm12x](https://github.com/TechPrototyper/vllm-sm12x) | measured vLLM builds for consumer Blackwell |
| [agentgateway](https://github.com/TechPrototyper/agentgateway) | fork used for [#3393](https://github.com/agentgateway/agentgateway/pull/3393) (merged) |
| [minproxy](https://github.com/TechPrototyper/minproxy) | fault-tolerant OpenAI-format proxy for tool calling |
| [Hugging Face models](https://huggingface.co/TechPrototyper) | [list](1-inference/models.md#models-i-published) |
