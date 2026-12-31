# Vercel AI SDK + ForAgent Remote MCP

Connect a TypeScript application using `@ai-sdk/mcp` and `ai` to ForAgent's remote Streamable HTTP MCP server.

## What You Need

- A [ForAgent](https://foragent.io) account with at least one number. The Free plan is enough.
- An OAuth 2.1 access token for that account. See [Remote MCP Endpoint and OAuth 2.1](../../README.md#remote-mcp-endpoint-and-oauth-21).
- An Anthropic API key for the model.

Without the ForAgent token, the example prints one line and stops.

## Setup

```bash
npm install ai @ai-sdk/mcp @ai-sdk/anthropic tsx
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

- Always close the MCP client inside a `finally` block (or `onFinish` / `onEnd` when streaming) to avoid leaking open HTTP sessions.
- If your app runs interactive browser OAuth, `@ai-sdk/mcp` also accepts an `authProvider` on `transport` using ForAgent's OAuth 2.1 Dynamic Client Registration metadata (`https://foragent.io/.well-known/oauth-authorization-server`).
