# The tool path: three layers to reach a tool

*How an agent reaches an application on a Mac. State of 2027-01-01. The pattern is public as
[mac-mcp-gateway](https://github.com/TechPrototyper/mac-mcp-gateway) (experimental).*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/diagrams/request-path-dark.svg">
  <img alt="Flow diagram with two lanes. A model call goes from the agent through harness-gateway and the LiteLLM proxy to an engine. A tool call goes from the agent to agentgateway, the tool gateway, and from there either to an app MCP server in the cluster or to the MCP concentrator on the gateway iMac, which proxies an app MCP server on the Mac." src="../../assets/diagrams/request-path-light.svg" width="100%">
</picture>

Reaching a tool takes three layers, and it helps to keep their jobs apart.

| Layer | Where | Job |
|---|---|---|
| 1. **agentgateway** | Kubernetes | the gateway every agent uses to reach a tool: routing by path, sessions, access log; authentication and per-tool policies as they are added |
| 2. **MCP concentrator** | the gateway iMac | bundles all of that Mac's servers under one address and proxies them |
| 3. **App MCP servers** | the gateway iMac, or the cluster | one server per application or data source |

## Layer 2: the concentrator

Today it is [tbxark/mcp-proxy](https://github.com/TBXark/mcp-proxy) under launchd. It is started through a small app
bundle so that macOS privacy permissions attach to one identity, and a second launch agent health-checks and
repairs it. Two properties of the software are worth knowing: routes are registered only at start, so a dead child
stays unreachable until a restart, and there is no health endpoint of its own. The public repository adds a health
check with auto-repair.

The concentrator bundles and proxies. Access control as a role of the concentrator is the target picture in the
security concept, not what it does today.

## Layer 3: the app servers

Each Apple-side server is a child process with AppleScript or file access and no network port of its own. That is
why something has to spawn them and give them an HTTP face.

**On the gateway iMac** (coupled to personal data, and therefore never public as a service):

| Server | Purpose | Upstream |
|---|---|---|
| Calendar and Reminders | events and tasks through EventKit | [FradSer/mcp-server-apple-events](https://github.com/FradSer/mcp-server-apple-events) |
| Mail | search and read mail | [patrickfreyer/apple-mail-mcp](https://github.com/patrickfreyer/apple-mail-mcp) |
| Messages | read and send messages | [carterlasalle/mac_messages_mcp](https://github.com/carterlasalle/mac_messages_mcp) |
| Photos | read-only photo library | [maximbilan/photos-macos-mcp](https://github.com/maximbilan/photos-macos-mcp) |
| iCloud Drive | files in a folder tree | [@modelcontextprotocol/server-filesystem](https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem) |
| OmniFocus | task management | [jqlts1/omnifocus-mcp-enhanced](https://github.com/jqlts1/omnifocus-mcp-enhanced) |
| DEVONthink | document and note databases | DEVONthink's own MCP server; community alternative [dvcrn/mcp-server-devonthink](https://github.com/dvcrn/mcp-server-devonthink) |
| Bookkeeping bridge | an MCP server in front of a bookkeeping application | own code |
| [Moneystar](../2-apps-and-data/moneystar.md) | money management, agent-friendly by design | own code |
| Link feed | links from messages into the [Bookmarks](../2-apps-and-data/README.md#bookmarks) pipeline | own code |

**In the cluster**, next to agentgateway:

| Server | Purpose |
|---|---|
| [dmsLogics](../2-apps-and-data/dmslogics.md) | the document system as one tool collection: search and read, cases and case notes, deadlines, outgoing letters, rules, pipeline control (more than seventy tools) |
| Bookmarks | the bookmark and tech-news system |
| GPU glossary | a hybrid-search glossary with link-graph tools |
| FPGA tools | two servers around a vendor FPGA toolchain |
| Geo services | geocoding, routing, tiles |
| Tool discovery | search over a vector collection of tool descriptions |

## MCP is plumbing, not a product

Several hundred tools are reachable today. No agent sees several hundred schemas: what lands in the prompt is decided one level up, in
[memory and context](../3-agents-and-tools/memory-and-context.md#skill-and-tool-lookup).

## Next

Authentication on the Mac routes, then one proxy per macOS user session so that each person reaches only their own
data, then routes per person on agentgateway. → [Roadmap](../roadmap-2027.md#multi-user-first)
