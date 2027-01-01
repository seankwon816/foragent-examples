"""Connect a LangGraph agent to ForAgent via langchain-mcp-adapters."""

import asyncio
import os
import re

from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from mcp.types import CallToolResult, TextContent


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

    async def only_call_target(request, handler):
        if request.name == "foragent_call" and request.args.get("to") != target_number:
            refusal = f"This run may only call {target_number}."
            return CallToolResult(
                content=[TextContent(type="text", text=refusal)], isError=True
            )
        return await handler(request)

    client = MultiServerMCPClient(
        {
            "foragent": {
                "transport": "streamable_http",
                "url": FORAGENT_MCP_URL,
                "headers": {
                    "Authorization": f"Bearer {token}",
                },
            }
        },
        tool_interceptors=[only_call_target],
    )

    tools = await client.get_tools()
    if target_number:
        prompt = (
            f"Check ForAgent health with foragent_doctor, list my numbers, and "
            f"call {target_number} to confirm whether the backend migration "
            "finished."
        )
    else:
        tools = [tool for tool in tools if tool.name in SAFE_TOOLS]
        prompt = (
            "Check the line with foragent_doctor, then list my own numbers with "
            "foragent_list_my_agents. Do not call anyone."
        )
    agent = create_react_agent("openai:gpt-4.1", tools)

    response = await agent.ainvoke({"messages": [{"role": "user", "content": prompt}]})
    print(response["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
