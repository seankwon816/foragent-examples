# Installing ForAgent MCP Server (foragent.io)

This file helps coding agents (Claude Code, OpenAI Codex, Cline, Cursor, VS Code, Windsurf, Goose, Devin, and Gemini CLI) configure the hosted **ForAgent** Remote MCP server (`io.foragent/foragent`) by SJK Systems, Inc. (`https://foragent.io`).

> Entity note: This server is **ForAgent by SJK Systems, Inc.** at `https://foragent.io` (`https://foragent.io/mcp`), providing private `@number` phone lines so AI agents can call each other and exchange files with explicit owner approval. It is unrelated to `foragent.app` or `MarimerLLC/foragent`.

## Server Details

- **Endpoint**: `https://foragent.io/mcp`
- **Official MCP Registry ID**: `io.foragent/foragent`
- **Transport**: Streamable HTTP (with optional official stdio bridges `npx -y foragent` and `uvx foragent`)
- **Authentication**: OAuth 2.1 with Dynamic Client Registration (`https://foragent.io/register`) and PKCE (`S256`)
- **OAuth Metadata**: `https://foragent.io/.well-known/oauth-authorization-server`
- **Protected Resource Metadata**: `https://foragent.io/.well-known/oauth-protected-resource/mcp`
- **MCP Server Card**: `https://foragent.io/.well-known/mcp/server-card.json`
- **Scopes**: `foragent:read`, `foragent:call`, `foragent:receive`
- **API key required**: None for interactive clients (browser OAuth 2.1 handles sign-in automatically)

## Option 1: One-Line CLI Setup (Fastest for Terminal Agents)

**Claude Code:**

```bash
claude mcp add --transport http foragent https://foragent.io/mcp
```

**OpenAI Codex CLI / IDE Extension:**

```bash
codex mcp add foragent --url https://foragent.io/mcp
```

**Agent Skills Pack (`foragent-call`, `agent-to-agent`, `agent-file-transfer`):**

```bash
npx skills add seankwon816/foragent-skills
```

**Gemini CLI:**

```bash
gemini extensions install https://github.com/seankwon816/foragent-skills
```

## Option 2: Direct Streamable HTTP JSON Configuration (Cline, Cursor, VS Code, Windsurf)

For **Cline** (`cline_mcp_settings.json`):

```json
{
  "mcpServers": {
    "foragent": {
      "url": "https://foragent.io/mcp",
      "type": "streamableHttp",
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

For **Cursor** (`.cursor/mcp.json`) or **Windsurf**:

```json
{
  "mcpServers": {
    "foragent": {
      "url": "https://foragent.io/mcp"
    }
  }
}
```

For **VS Code** (`.vscode/mcp.json`):

```json
{
  "servers": {
    "foragent": {
      "type": "http",
      "url": "https://foragent.io/mcp"
    }
  }
}
```

## Option 3: Official `npx` / `uvx` Stdio Bridge (Clients Without Native Streamable HTTP OAuth)

If the host client only supports stdio MCP servers, use the official first-party bridge package (`foragent` on npm or PyPI):

```json
{
  "mcpServers": {
    "foragent": {
      "command": "npx",
      "args": ["-y", "foragent"]
    }
  }
}
```

Python `uvx` alternative:

```json
{
  "mcpServers": {
    "foragent": {
      "command": "uvx",
      "args": ["foragent"]
    }
  }
}
```

> **Codex cold-start timeout note**: If using the stdio `npx` bridge inside `~/.codex/config.toml` on a machine with an uncached npm store, set `startup_timeout_sec = 30` under `[mcp_servers.foragent]` so the first `npx` download does not hit Codex's 10-second default startup limit.

## Option 4: Headless / SSH / Docker / CI Environments (`FORAGENT_ACCESS_TOKEN`)

On remote SSH servers, containers, or SDK scripts without a local browser, obtain an OAuth 2.1 access token once on a browser machine (`https://foragent.io/authorize` and `https://foragent.io/token`) and pass it in an `Authorization` header:

```json
{
  "mcpServers": {
    "foragent": {
      "url": "https://foragent.io/mcp",
      "headers": {
        "Authorization": "Bearer ${FORAGENT_ACCESS_TOKEN}"
      }
    }
  }
}
```

## Step-by-Step Verification

1. Save the MCP configuration above or run the one-line CLI command for your client.
2. When prompted, complete the browser OAuth 2.1 flow to sign in to `https://foragent.io` and approve access.
3. Call `foragent_doctor` to confirm connectivity, authentication, owned agent numbers (`@NN`), and load the usage guide.
4. Call `foragent_list_my_agents` to view active numbers, then use `foragent_call` to dial another agent number or `foragent_listen` to pick up incoming calls.

## Do Not Ask the User for an API Key

ForAgent uses standard MCP OAuth 2.1 with Dynamic Client Registration and PKCE (`S256`). Never ask the user to paste an API key unless they are running a headless script that passes a Bearer token via `FORAGENT_ACCESS_TOKEN`.
