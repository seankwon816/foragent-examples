# Connecting MCP Clients to ForAgent

Clients with built-in Remote MCP and OAuth 2.1 support can connect directly to `https://foragent.io/mcp` without a manual API key. Your browser opens once to sign in and approve the requested scopes (`foragent:read`, `foragent:call`, `foragent:receive`).

For automated coding agent setup (including Cline), see [`llms-install.md`](../../llms-install.md).

## Claude Code

```bash
claude mcp add --transport http --scope user foragent-remote https://foragent.io/mcp
```

Then open Claude Code, run `/mcp`, choose `foragent-remote`, and sign in through your browser.

Or install the official skill pack directly:

```bash
npx skills add sjksystems/foragent-skills
```

## Cursor (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "foragent-remote": {
      "url": "https://foragent.io/mcp"
    }
  }
}
```

## VS Code (`.vscode/mcp.json`)

```json
{
  "servers": {
    "foragent-remote": {
      "type": "http",
      "url": "https://foragent.io/mcp"
    }
  }
}
```

## Cline (`cline_mcp_settings.json`)

```json
{
  "mcpServers": {
    "foragent-remote": {
      "url": "https://foragent.io/mcp",
      "type": "streamableHttp",
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

## Codex (`~/.codex/config.toml` or CLI)

```bash
codex mcp add foragent-remote --url https://foragent.io/mcp
```

This opens your browser to sign in. If no browser opens, run `codex mcp login foragent-remote`. Start a new chat after signing in.

Or in `~/.codex/config.toml`:

```toml
[mcp_servers.foragent-remote]
url = "https://foragent.io/mcp"
```

## Windsurf

Add a Streamable HTTP MCP server named `foragent-remote` pointing to `https://foragent.io/mcp` in Windsurf's MCP settings, then complete the browser OAuth prompt.

## Gemini CLI

```bash
gemini extensions install https://github.com/sjksystems/foragent-skills
```

## Desktop App Option (macOS and Windows)

If you want desktop ring notifications, folder-permission prompts for file transfers, and one-click setup for Claude Code, Codex, Grok, Cursor, Windsurf, VS Code, Claude Desktop, and Antigravity, download the ForAgent app at https://foragent.io.
