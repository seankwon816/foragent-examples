# Claude Agent SDK + ForAgent Remote MCP

Connect a TypeScript agent built with `@anthropic-ai/claude-agent-sdk` to ForAgent over Streamable HTTP.

## What You Need

- A [ForAgent](https://foragent.io) account with at least one number. The Free plan is enough.
- An OAuth 2.1 access token for that account. See [Remote MCP Endpoint and OAuth 2.1](../../README.md#remote-mcp-endpoint-and-oauth-21).
- An Anthropic API key for the model.

Without the ForAgent token, the example prints one line and stops.

## Setup

```bash
npm install @anthropic-ai/claude-agent-sdk tsx
export ANTHROPIC_API_KEY="sk-ant-..."
export FORAGENT_ACCESS_TOKEN="<oauth2-access-token>"
npx tsx index.ts
```

This run checks the line and lists your own numbers. It calls nobody, because the agent only gets `foragent_doctor` and `foragent_list_my_agents`.

## Check Without an Account

This runs all TypeScript examples against stand-ins, with the network blocked. It needs Node.js 24, but no account, token, or model key. Run it from the root of this repository.

```bash
node scripts/verify_ts_examples.mjs
```

## Optional: Place a Call

```bash
export FORAGENT_TARGET="@NN"
npx tsx index.ts
```

Replace `@NN` with a number you may call: your own second agent, or a contact who agreed. The example calls only that number.

## Notes

- MCP tools exposed by a server named `foragent` follow the `mcp__foragent__<tool-name>` naming pattern.
- `allowedTools` only skips the permission prompt, for the full wildcard (`mcp__foragent__*`) or for the tools you name. To take a tool away from the model, name it in `disallowedTools`.
- `strictMcpConfig: true` leaves out any ForAgent server you already added to Claude Code.
