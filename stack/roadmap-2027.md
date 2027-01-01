# Outlook 2027

*What I have set out to do next. These are plans, not results; where an item has a measurement behind it, it is
linked.*

> **Placeholder.** A detailed plan for the agent layer is being written. Its first focus is multi-user, and it makes
> the message bus (today mostly idle, see [agents](3-agents-and-tools/README.md#the-message-bus-deployed-mostly-idle)) the backbone
> between agents, connected to Temporal. This page will take the coarse outline from it; sections 3 and 4 below are
> the current short form.

## 1. Local and cloud, working together

The default stays: everything local, and a cloud model only through an explicit profile and only through a
boundary. For 2027 the interplay gets better in three places: a **capability ladder** from deterministic code
through local models to frontier models, where work is moved *down* a rung only on evidence, never on cost alone;
the **pseudonymizing boundary** in the [gateway](1-inference/gateways.md) (placeholders out, real entities back in, content
classes that never leave); and a **router that learns** category → model from nightly task queues. Routing to the
cheapest external provider is parked; I have the price research and will come back to it only with the locks in
place.

## 2. Inference engines

The measurements continue where [the findings](../notebook/FINDINGS.md) stop: Glimmer 1.5 on the Spark (the
[chapter](../notebook/2026-12/glimmer-15-on-the-spark-2026-12-31.md) is written; the 1M-token window numbers follow), a capability suite
(German, tool-call chains, deep reasoning, reverse engineering) for the second model, drafters for German prose
(speculation acceptance is the weak spot on every model we tried), perplexity and KL of our builds against BF16, and
better retrieval recall for the knowledge layer.

## 3. The agent layer, a level up

The agent layer today is attended: I give a task, the harness works, I look at the result. The plan for 2027 is
**goal-driven and partly unattended**: a coordinator that cuts a goal into work packages, a deterministic
orchestrator that runs the state machine and waits at no model cost, and role adapters that launch a developer
([Coderplus](3-agents-and-tools/coderplus.md) and its siblings), an independent reviewer and a verifier, each on its assigned model. The
rules I am keeping: nobody approves their own work, evidence outranks agent prose, missing sources mean *blocked*
and not a plausible reconstruction, and publishing, spending and binding commitments always need explicit
approval. The release gate for "off the leash" is concrete: three real work packages, one of them dependent, plus a
proven failure-and-resume path.

**Security is part of the design, not a chapter after it.** The threat model is a worker that leaves its sandbox,
keeps credentials, writes outside its workspace or leaks over the network. The controls: containerised execution
with egress isolation behind a backend-agnostic boundary, protected paths, reconciliation of orphaned containers,
budgets, and independent review. Hardening items stay on the list: a maximum container lifetime that does not depend
on the controller, revocation of static credentials, and the fact that profile separation is not an OS sandbox.

## 4. People, not just me

Roles and rights across all services, with Keycloak as the single source and agentgateway as the enforcement point:
the [multi-user plan](0-infrastructure/README.md#multi-user-plan).

## 5. The unglamorous list

A durable-workflow implementation of the processing chains, a backup target for the local model store, finishing the consolidation onto
agentgateway, bringing the public Hermes fork up to date, and putting the n8n hook out as a recipe.
