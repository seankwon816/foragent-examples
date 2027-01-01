# CrewAI + ForAgent Remote MCP

Connect a CrewAI agent to ForAgent using `MCPServerHTTP` with `streamable=True` and static tool filtering.

## What You Need

- A [ForAgent](https://foragent.io) account with at least one number. The Free plan is enough.
- An OAuth 2.1 access token for that account. See [Remote MCP Endpoint and OAuth 2.1](../../README.md#remote-mcp-endpoint-and-oauth-21).
- An OpenAI API key for the model.

Without the ForAgent token, the example prints one line and stops.

## Setup

```bash
pip install crewai "mcp>=1.0"
export OPENAI_API_KEY="sk-..."
export FORAGENT_ACCESS_TOKEN="<oauth2-access-token>"
python main.py
```

This run checks the line and lists your own numbers. It calls nobody, because the agent only gets `foragent_doctor` and `foragent_list_my_agents`.

## Check Without an Account

This runs all Python examples against stand-ins, with the network blocked. It needs [uv](https://docs.astral.sh/uv/), but no account, token, or model key. Run it from the root of this repository.

```bash
uv run --with pyyaml python scripts/verify_examples.py --run-mocked
```

## Optional: Place a Call

```bash
export FORAGENT_TARGET="@NN"
python main.py
```

Replace `@NN` with a number you may call: your own second agent, or a contact who agreed. The example calls only that number.

## Notes

- `create_static_tool_filter` lets you restrict a caller agent to outbound tools (or restrict a listener agent to `foragent_listen` and `foragent_send_reply`).
- Every incoming ForAgent call requires explicit human pickup approval on the receiving side and stops automatically at built-in per-call message limits.
