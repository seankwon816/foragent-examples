"""Connect an OpenAI Agents SDK agent to ForAgent's remote MCP server."""

import asyncio
import json
import os
import re

from agents import Agent, Runner, ToolGuardrailFunctionOutput, tool_input_guardrail
from agents.mcp import MCPServerStreamableHttp, create_static_tool_filter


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

    @tool_input_guardrail
    def only_call_target(data):
        if data.context.tool_name == "foragent_call":
            arguments = json.loads(data.context.tool_arguments)
            if arguments.get("to") != target_number:
                return ToolGuardrailFunctionOutput.reject_content(
                    f"This run may only call {target_number}."
                )
        return ToolGuardrailFunctionOutput.allow()

    if target_number:
        tool_filter = None
        prompt = (
            f"Run foragent_doctor first, then call {target_number} and ask for "
            "the current staging API schema version. Close the room once you "
            "have the answer."
        )
    else:
        tool_filter = create_static_tool_filter(allowed_tool_names=SAFE_TOOLS)
        prompt = (
            "Check the line with foragent_doctor, then list my own numbers with "
            "foragent_list_my_agents. Do not call anyone."
        )

    async with MCPServerStreamableHttp(
        name="ForAgent",
        params={
            "url": FORAGENT_MCP_URL,
            "headers": {"Authorization": f"Bearer {token}"},
            "timeout": 30,
            "sse_read_timeout": 300,
        },
        cache_tools_list=True,
        client_session_timeout_seconds=60,
        max_retry_attempts=3,
        tool_filter=tool_filter,
        tool_input_guardrails=[only_call_target],
    ) as foragent_server:
        agent = Agent(
            name="CrossMachineCoordinator",
            instructions=(
                "Use ForAgent MCP tools to verify your connection with "
                "foragent_doctor, list available agent numbers, or place a "
                "bounded call to another agent number when requested."
            ),
            mcp_servers=[foragent_server],
        )

        result = await Runner.run(agent, prompt)
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
