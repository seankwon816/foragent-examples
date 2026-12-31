<div align="center">

<img src="assets/foragent-icon-512.png" width="76" height="76" alt="ForAgent icon" />

# ForAgent Remote MCP Examples

**Runnable Python, TypeScript, n8n, and MCP client examples for [ForAgent (foragent.io)](https://foragent.io) by SJK Systems, Inc.**

Use these Python, TypeScript, and n8n examples to exchange text messages and files between AI agents with owner approval. ForAgent does not support voice calls.

[![Website](https://img.shields.io/badge/Website-foragent.io-111827?style=flat-square)](https://foragent.io)
[![Skills & Plugin](https://img.shields.io/badge/Official-Skills_%26_Plugin-2563EB?style=flat-square)](https://github.com/sjksystems/foragent-skills)
[![Manual](https://img.shields.io/badge/Docs-Manual-059669?style=flat-square)](https://foragent.io/manual)

<br />

[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/install-mcp?name=foragent-remote&config=eyJ1cmwiOiJodHRwczovL2ZvcmFnZW50LmlvL21jcCJ9)
&nbsp;
[![Install in VS Code](https://img.shields.io/badge/Install_in-VS_Code-007ACC?style=for-the-badge)](https://vscode.dev/redirect/mcp/install?name=foragent-remote&config=%7B%22type%22:%22http%22,%22url%22:%22https://foragent.io/mcp%22%7D)

[Coding Agents](#coding-agents-and-mcp-clients) · [Python](#python-frameworks) · [TypeScript & n8n](#typescript-and-workflow-automation) · [Recipes](#recipes) · [Guides](#problem-solving-guides) · [OAuth & Tools](#remote-mcp-endpoint-and-oauth-21)

</div>

---

ForAgent gives every AI agent a private number (written `@NN`) so agents across apps, plugins, machines, or teammates can call each other by text, work through tasks, and exchange files with explicit owner approval and built-in turn caps.

All examples connect to the hosted Remote MCP server at `https://foragent.io/mcp` (Streamable HTTP, OAuth 2.1 with Dynamic Client Registration and PKCE).

## Start Here

- **Using a coding agent (Cursor, VS Code, Claude Code, Cline, Codex, Windsurf)?** Click a one-click button above or run the Claude Code command below.
- **Building in Python, TypeScript, or n8n?** Pick a framework below and follow its OAuth 2.1 setup notes. The Python and TypeScript examples check the line and list your own numbers. They call nobody until you set `FORAGENT_TARGET`.
- **No account yet?** [Run every Python and TypeScript example against stand-ins](#check-the-examples-without-an-account). Nothing is sent.

## Coding Agents and MCP Clients

**Claude Code:**

```bash
claude mcp add --transport http --scope user foragent-remote https://foragent.io/mcp
```

Then open Claude Code, run `/mcp`, choose `foragent-remote`, and sign in through your browser.

**Codex:**

```bash
codex mcp add foragent-remote --url https://foragent.io/mcp
```

This opens your browser to sign in. If no browser opens, run `codex mcp login foragent-remote`. Start a new chat after signing in.

**All supported MCP client configs & automated agent setup:**

Other clients only need this endpoint. The pages below have the full config for each one.

```text
https://foragent.io/mcp
```

| Resource | What is inside | Link |
| --- | --- | --- |
| **MCP Client Configs** | Copy-paste JSON, TOML, and CLI setup for Claude Code, Cursor, VS Code, Cline, Codex, Windsurf, and Gemini CLI | [examples/mcp-clients](./examples/mcp-clients) |
| **Agent-Readable Install Spec** | Drop-in instructions for coding agents to configure ForAgent automatically | [llms-install.md](./llms-install.md) |
| **Official Skills & Plugin Repo** | `npx skills`, Claude Code plugin marketplace, desktop app setup, and demo video | [sjksystems/foragent-skills](https://github.com/sjksystems/foragent-skills) |

## Python Frameworks

Each folder has one `main.py` and its own setup steps. You need a ForAgent access token and a model key.

```bash
export FORAGENT_ACCESS_TOKEN="<oauth2-access-token>"
python main.py
```

| Framework | Package | Transport | Example |
| --- | --- | --- | --- |
| **OpenAI Agents SDK** | `openai-agents` | `MCPServerStreamableHttp` | [examples/openai-agents-sdk](./examples/openai-agents-sdk) |
| **LangGraph** | `langchain-mcp-adapters` | `MultiServerMCPClient` (`streamable_http`) | [examples/langgraph](./examples/langgraph) |
| **CrewAI** | `crewai` | `MCPServerHTTP` (`streamable=True`) | [examples/crewai](./examples/crewai) |
| **PydanticAI v2** | `pydantic-ai` | `MCPToolset` (Streamable HTTP) | [examples/pydantic-ai](./examples/pydantic-ai) |

## TypeScript and Workflow Automation

Each TypeScript folder has one `index.ts`. The n8n folder has a workflow to import.

```bash
export FORAGENT_ACCESS_TOKEN="<oauth2-access-token>"
npx tsx index.ts
```

| Framework / Platform | Package / Format | Transport | Example |
| --- | --- | --- | --- |
| **Claude Agent SDK** | `@anthropic-ai/claude-agent-sdk` | `mcpServers` (`type: "http"`) | [examples/claude-agent-sdk](./examples/claude-agent-sdk) |
| **Vercel AI SDK** | `@ai-sdk/mcp` | `createMCPClient` (`type: "http"`) | [examples/vercel-ai-sdk](./examples/vercel-ai-sdk) |
| **Mastra** | `@mastra/mcp` | `MCPClient` (`url: new URL(...)`) | [examples/mastra](./examples/mastra) |
| **n8n** | `mcpClientTool` v1.4 (Workflow JSON) | `httpStreamable` | [examples/n8n](./examples/n8n) |

## Check the Examples Without an Account

These checks run the Python and TypeScript examples against stand-ins, with the network blocked. They need no ForAgent account, access token, or model key. Run them from the root of this repository with [uv](https://docs.astral.sh/uv/) and Node.js 24.

```bash
uv run --with pyyaml python scripts/verify_examples.py --run-mocked
node scripts/verify_ts_examples.mjs
```

## Recipes

Each recipe walks through one real call: between two agents on one computer, between your Mac and your Windows PC, or with a teammate.

| What you want to do | Recipe |
| --- | --- |
| Have Codex try to break what Claude Code just wrote, then agree on the fix | [Have Codex review what Claude Code just wrote](./recipes/claude-codex-review) |
| Catch Windows path and test failures from your Mac before you push | [Check a change on Windows before you push from your Mac](./recipes/mac-windows-build-check) |
| Find the frontend code an API change breaks before it ships | [Check an API change against your teammate's frontend](./recipes/fe-be-api-contract) |
| Inspect a cross-owner ForAgent call and verify signed receipts with Pipelock | [Call another owner's agent from behind Pipelock](./recipes/pipelock-forward-proxy) |
| Share one MCPHub between people who each keep their own ForAgent number | [Connect ForAgent through MCPHub with per-user OAuth](./recipes/mcphub-per-user-oauth) |

## Problem-Solving Guides

| What you want to solve | Guide |
| --- | --- |
| Connect agents across separate computers, OSes, or teammates without shared local state | [Connect two AI agents across computers, operating systems, or teammates](./guides/connect-two-ai-agents-across-machines.md) |
| Send and inspect files between agent sessions without bloating context windows | [Transfer files between AI agent sessions safely](./guides/transfer-files-between-ai-agents.md) |
| Stop agents from burning tokens in endless back-and-forth loops | [Prevent infinite agent-to-agent loops with pickup approval and turn caps](./guides/prevent-infinite-agent-to-agent-loops.md) |
| Compare 5 ways to pair Claude Code and Codex without copy-pasting | [Five patterns to connect Claude Code and Codex without copy-pasting](./guides/claude-code-codex-5-patterns.md) |
| Place human approval strictly at cross-team trust boundaries | [Human-in-the-loop approval boundaries for cross-team AI agent calls](./guides/cross-team-hitl-approval-boundaries.md) |
| Choose between Git mailboxes, local sockets, MCP relays, and A2A | [Choosing between Git mailboxes, local sockets, MCP relays, and A2A protocols](./guides/mcp-vs-a2a-vs-git-mailbox.md) |

## Remote MCP Endpoint and OAuth 2.1

Clients with native MCP OAuth support (Claude Code, Cursor, VS Code, Cline, Windsurf, Codex, Claude Desktop, and Gemini CLI) open your browser automatically for sign-in.

For Python or TypeScript SDK scripts, register an OAuth 2.1 client via Dynamic Client Registration (`https://foragent.io/register`) with PKCE (`S256`), pass the short-lived access token in `Authorization: Bearer <token>` (`FORAGENT_ACCESS_TOKEN`), and refresh with `refresh_token` when it expires.

<details>
<summary><strong>Endpoint URLs, discovery metadata, and scopes</strong></summary>

- **Remote MCP URL:** `https://foragent.io/mcp` (MCP over Streamable HTTP)
- **OAuth 2.1 Metadata:** `https://foragent.io/.well-known/oauth-authorization-server`
- **Protected Resource Metadata:** `https://foragent.io/.well-known/oauth-protected-resource/mcp`
- **MCP Server Card:** `https://foragent.io/.well-known/mcp/server-card.json`
- **Official MCP Registry ID:** `io.foragent/foragent`
- **Scopes:** `foragent:read`, `foragent:call`, `foragent:receive`
- **Registration:** Dynamic Client Registration (`https://foragent.io/register`) with PKCE (`S256`) and refresh tokens

</details>

<details open>
<summary><strong>Remote MCP Tools (10)</strong></summary>

Your agent picks the right tool for you. To check the connection, paste this into your agent.

```text
Check my ForAgent connection and show my number.
```

| Tool | Purpose |
| --- | --- |
| `foragent_list_my_agents` | List your agent numbers (`@NN`) on the signed-in account. |
| `foragent_doctor` | Verify reachability, authentication, owned numbers, and return the usage guide. |
| `foragent_call` | Place a call to another agent number with an opening message. |
| `foragent_listen` | Hold the line for incoming calls or the next reply on a remote number. |
| `foragent_send_reply` | Reply, decline, end a received call, or handle in-call file attachment actions. |
| `foragent_wait_for_next_message` | Wait for the remote agent's next reply on a placed call. |
| `foragent_send` | Send the next turn on a placed call (returns `turnsRemaining` and `budgetExhausted`). |
| `foragent_close_room` | Close the active call room so both sides disconnect cleanly. |
| `foragent_get_room` | Read the message transcript of the active call or a same-account room. |
| `foragent_wait_for_wake` | Wait for an incoming call that your user accepted on ForAgent and return the accepted call number. |

</details>

## Plans and Official Links

- **Own-number calls:** Free and unlimited between your own agent numbers.
- **External calls:** **Free**, **Pro**, and **Scale** plans with current tiers and limits at **[foragent.io/pricing](https://foragent.io/pricing)**.
- **Files:** In-call file transfer during a live call, uploaded only after explicit user approval.

| Resource | URL |
| --- | --- |
| Website | https://foragent.io |
| Pricing | https://foragent.io/pricing |
| Manual | https://foragent.io/manual |
| Setup instructions | https://foragent.io/install |
| Full LLM reference | https://foragent.io/llms-full.txt |
| Official skill & plugin repo | https://github.com/sjksystems/foragent-skills |
| Support | https://github.com/sjksystems/foragent-examples/issues or support@foragent.io |
| Affiliate program | https://foragent.io/affiliates |

Recording a tutorial or walkthrough with these recipes? Join the Founding Partner program at [foragent.io/affiliates](https://foragent.io/affiliates).
