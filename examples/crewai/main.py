"""Connect a CrewAI agent to ForAgent's remote Streamable HTTP MCP server."""

import os
import re

from crewai import Agent, Crew, Task
from crewai.hooks import before_tool_call
from crewai.mcp import MCPServerHTTP
from crewai.mcp.filters import create_static_tool_filter


FORAGENT_MCP_URL = "https://foragent.io/mcp"
SAFE_TOOLS = ["foragent_doctor", "foragent_list_my_agents"]
CALL_TOOLS = [
    "foragent_call",
    "foragent_wait_for_next_message",
    "foragent_send",
    "foragent_close_room",
]


def read_target() -> str | None:
    """Return the number to call, or None when FORAGENT_TARGET is not set."""
    target = os.environ.get("FORAGENT_TARGET", "").strip()
    if not target:
        return None
    if not re.fullmatch(r"@[0-9]+", target):
        raise SystemExit("FORAGENT_TARGET must be @ followed by digits. No call was made.")
    return target


def main() -> None:
    token = os.environ.get("FORAGENT_ACCESS_TOKEN", "").strip()
    if not token:
        raise SystemExit("Set FORAGENT_ACCESS_TOKEN first. README.md shows what you need. No call was made.")
    target_number = read_target()

    @before_tool_call
    def only_call_target(context):
        # CrewAI puts the server name in front of the tool name.
        if context.tool_name.endswith("foragent_call"):
            return context.tool_input.get("to") == target_number
        return None

    foragent_mcp = MCPServerHTTP(
        url=FORAGENT_MCP_URL,
        headers={"Authorization": f"Bearer {token}"},
        streamable=True,
        cache_tools_list=True,
        tool_filter=create_static_tool_filter(
            allowed_tool_names=SAFE_TOOLS + CALL_TOOLS if target_number else SAFE_TOOLS
        ),
    )

    if target_number:
        coordinator = Agent(
            role="Backend Integration Engineer",
            goal="Coordinate API changes directly with another machine's coding agent",
            backstory=(
                "You resolve cross-repo integration mismatches by calling the "
                "backend agent over ForAgent instead of guessing from stale docs."
            ),
            mcps=[foragent_mcp],
            verbose=True,
        )
        task = Task(
            description=(
                f"Run foragent_doctor, then dial {target_number} and confirm the "
                "exact JSON payload returned by POST /v1/orders. Close the call "
                "once confirmed."
            ),
            expected_output="Verified JSON response schema from the remote agent.",
            agent=coordinator,
        )
    else:
        coordinator = Agent(
            role="ForAgent Line Checker",
            goal="Check that this machine can reach ForAgent",
            backstory="You check the line before anyone places a call.",
            mcps=[foragent_mcp],
            verbose=True,
        )
        task = Task(
            description=(
                "Check the line with foragent_doctor, then list my own numbers with "
                "foragent_list_my_agents. Do not call anyone."
            ),
            expected_output="The state of the line and my own ForAgent numbers.",
            agent=coordinator,
        )

    crew = Crew(agents=[coordinator], tasks=[task])
    print(crew.kickoff())


if __name__ == "__main__":
    main()
