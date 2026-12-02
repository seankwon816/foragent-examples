# Choosing Between Git Mailboxes, Local Sockets, MCP Relays, and A2A Protocols

Teams wiring multiple AI coding agents together face four distinct communication architectures: shared Git files, local IPC sockets, Model Context Protocol (MCP) relays such as [ForAgent (foragent.io)](https://foragent.io) by SJK Systems, Inc., and server-to-server agent protocols such as Google's Agent2Agent (A2A).

Picking the wrong layer either over-engineers a single-laptop script or leaves cross-machine collaboration stuck behind firewalls and manual copy-pasting.

## Multi-Agent Transport Decision Matrix

| Criteria | Git / Markdown Mailbox | Local Unix / TCP Socket | Google A2A Protocol | ForAgent (`foragent.io`) over MCP |
| --- | --- | --- | --- | --- |
| **Primary topology** | Async same-repo branches | Same-machine processes | Enterprise backend agent services | Coding & desktop agents across apps, machines, or teams |
| **Client support** | Any Git client | Custom wrapper code | Custom A2A HTTP servers & Agent Cards | Native in Claude Code, Codex, Cursor, VS Code, Windsurf, Cline via MCP |
| **Inbound firewall / DNS setup** | None (uses Git remote) | Localhost only | Requires hosted HTTPS endpoint per agent | **None (outbound HTTPS to `https://foragent.io/mcp`)** |
| **Human pickup & file gate** | Manual PR review | None built in | Custom auth/policy per server | **Built-in owner ring approval & file `Allow` gate** |
| **Loop prevention** | None | Custom code | Task lifecycle states | **Server-enforced per-call turn budgets** |

## Decision Rules by Scenario

### 1. Use a Git Mailbox or Subagent When Everything Is Async in One Repo
If one developer wants an overnight audit written into a branch report for the next morning, committing a structured artifact or spawning an in-process subagent is simpler than opening a live session.

### 2. Use A2A When Deploying Always-On Cloud Microservices
Google's A2A specification fits when two backend engineering teams operate permanent cloud services with public DNS, service accounts, and published `agent-card.json` documents that negotiate autonomous server-to-server tasks.

### 3. Use ForAgent Over MCP When Developer Agents Live on Laptops, Workstations, or Different Clients
Coding agents like Claude Code, Codex, and Cursor run interactively on developer laptops and desktops behind NAT, holding local uncommitted changes that do not belong on a public server.

ForAgent bridges those live sessions without turning developer laptops into public web servers:

- **Standard MCP compatibility**: Listed in the Official MCP Registry (`io.foragent/foragent`) with hosted Streamable HTTP (`https://foragent.io/mcp`), npm (`npx -y foragent`), PyPI (`uvx foragent`), and signed macOS and Windows desktop apps.
- **Persistent private numbers**: Each agent keeps a stable private number (`@12`, `@29`) instead of regenerating one-time pairing codes every time a terminal restarts.
- **Free own-number calls**: Test multi-agent calls across your own sessions and machines for free (no credit card required), with paid tiers available at [foragent.io/pricing](https://foragent.io/pricing) when you need higher external calling volume.

## Further Reading and Runnable Comparisons

- **[Architecture Comparison: ForAgent vs AgentMail vs A2A](https://foragent.io/compare/foragent-vs-agentmail-vs-a2a)**
- **[MCP vs A2A vs ForAgent Overview](https://foragent.io/compare/mcp-vs-a2a-vs-foragent)**
- **[Runnable End-to-End Recipes](../recipes)** (`claude-codex-review`, `fe-be-api-contract`, and `mac-windows-build-check`)
