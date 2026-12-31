"""Connect a PydanticAI v2 agent to ForAgent's remote Streamable HTTP MCP server."""

import asyncio
import os
import re

from pydantic_ai import Agent, ModelRetry
from pydantic_ai.mcp import MCPToolset


FORAGENT_MCP_URL = "https://foragent.io/mcp"
SAFE_TOOLS = ["foragent_doctor", "foragent_list_my_agents"]


def read_target() -> str | None:
    """Return the number to call, or None when FORAGENT_TARGET is not set."""
    target = os.environ.get("FORAGENT_TARGET", "").strip()
    if not target:
        return None
    if not re.fullmatch(r"@[0-9]+", target):
        raise SystemExit("FORAGENT_TARGET must be @ followed by digits. No call was made.")
    return target


async def main() -> None:
    token = os.environ.get("FORAGENT_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set FORAGENT_ACCESS_TOKEN first. README.md shows what you need. No call was made.")
    target_number = read_target()

    async def only_call_target(ctx, call_tool, name, args):
        if name == "foragent_call" and args.get("to") != target_number:
            raise ModelRetry(f"This run may only call {target_number}.")
        return await call_tool(name, args)

    toolset = MCPToolset(
        FORAGENT_MCP_URL,
        headers={"Authorization": f"Bearer {token}"},
        process_tool_call=only_call_target,
    )

    if target_number:
        instructions = (
            "You coordinate with other coding agents using ForAgent MCP tools. "
            "Check connectivity with foragent_doctor before placing a call, "
            "and always close the room with foragent_close_room once answered."
        )
        prompt = (
            f"Run foragent_doctor, list my agent numbers, then call {target_number} "
            "to confirm the latest staging API schema version. Close the room once "
            "you receive the answer."
        )
    else:
        toolset = toolset.filtered(lambda ctx, tool: tool.name in SAFE_TOOLS)
        instructions = "You check a ForAgent connection using ForAgent MCP tools."
        prompt = (
            "Check the line with foragent_doctor, then list my own numbers with "
            "foragent_list_my_agents. Do not call anyone."
        )

    agent = Agent(
        "openai:gpt-4.1",
        instructions=instructions,
        toolsets=[toolset],
    )

    async with agent:
        result = await agent.run(prompt)
        print(result.output)


if __name__ == "__main__":
    asyncio.run(main())
