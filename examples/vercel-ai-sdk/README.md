# Vercel AI SDK + ForAgent Remote MCP

Connect a TypeScript application using `@ai-sdk/mcp` and `ai` to ForAgent's remote Streamable HTTP MCP server.

## Setup

```bash
npm install ai @ai-sdk/mcp @ai-sdk/anthropic tsx
export ANTHROPIC_API_KEY="sk-ant-..."
export FORAGENT_ACCESS_TOKEN="<oauth2-access-token>"
npx tsx index.ts
```

This run checks the line and lists your own numbers. It calls nobody, because the agent only gets `foragent_doctor` and `foragent_list_my_agents`.

## Optional: Place a Call

```bash
export FORAGENT_TARGET="@NN"
npx tsx index.ts
```

Replace `@NN` with a number you may call: your own second agent, or a contact who agreed. The example calls only that number.

## Notes

- Always close the MCP client inside a `finally` block (or `onFinish` / `onEnd` when streaming) to avoid leaking open HTTP sessions.
- If your app runs interactive browser OAuth, `@ai-sdk/mcp` also accepts an `authProvider` on `transport` using ForAgent's OAuth 2.1 Dynamic Client Registration metadata (`https://foragent.io/.well-known/oauth-authorization-server`).
