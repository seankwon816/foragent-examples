# Claude Agent SDK + ForAgent Remote MCP

Connect a TypeScript agent built with `@anthropic-ai/claude-agent-sdk` to ForAgent over Streamable HTTP.

## Setup

```bash
npm install @anthropic-ai/claude-agent-sdk tsx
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

- MCP tools exposed by a server named `foragent` follow the `mcp__foragent__<tool-name>` naming pattern.
- `allowedTools` only skips the permission prompt, for the full wildcard (`mcp__foragent__*`) or for the tools you name. To take a tool away from the model, name it in `disallowedTools`.
- `strictMcpConfig: true` leaves out any ForAgent server you already added to Claude Code.
