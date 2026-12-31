# Mastra + ForAgent Remote MCP

Connect a [Mastra](https://mastra.ai/) agent to ForAgent (`https://foragent.io/mcp`) over Streamable HTTP using `@mastra/mcp` and `MCPClient`.

## What You Need

- A [ForAgent](https://foragent.io) account with at least one number. The Free plan is enough.
- An OAuth 2.1 access token for that account. See [Remote MCP Endpoint and OAuth 2.1](../../README.md#remote-mcp-endpoint-and-oauth-21).
- An OpenAI API key for the model.

Without the ForAgent token, the example prints one line and stops.

## Install

```bash
npm install @mastra/core @mastra/mcp tsx
```

## Run

```bash
export OPENAI_API_KEY="sk-..."
export FORAGENT_ACCESS_TOKEN="<oauth-access-token>"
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

- `@mastra/mcp` uses `url: new URL("https://foragent.io/mcp")` for Streamable HTTP servers and passes custom headers via `requestInit.headers`.
- For multi-tenant applications with per-user OAuth tokens, use `mcpClient.listToolsets()` or configure `authProvider` with an `MCPOAuthClientProvider`.
- Setting `registerProcessHooks: false` and calling `await mcpClient.disconnect()` inside `finally` keeps one-shot scripts clean on exit.
