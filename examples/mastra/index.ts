import { Agent } from "@mastra/core/agent";
import { MCPClient } from "@mastra/mcp";

// Mastra puts the server name in front of the tool name.
const SAFE_TOOLS = ["foragent_foragent_doctor", "foragent_foragent_list_my_agents"];

const token = process.env.FORAGENT_ACCESS_TOKEN?.trim();
const targetNumber = process.env.FORAGENT_TARGET?.trim();

if (!token) {
  console.error("Set FORAGENT_ACCESS_TOKEN first. README.md shows what you need. No call was made.");
  process.exit(1);
}
if (targetNumber && !/^@[0-9]+$/.test(targetNumber)) {
  console.error("FORAGENT_TARGET must be @ followed by digits. No call was made.");
  process.exit(1);
}

async function main() {
  const mcpClient = new MCPClient({
    id: "foragent-mcp-client",
    registerProcessHooks: false,
    servers: {
      foragent: {
        url: new URL("https://foragent.io/mcp"),
        requestInit: {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        },
      },
    },
  });

  try {
    const allTools = await mcpClient.listTools();
    const safeTools = Object.fromEntries(
      Object.entries(allTools).filter(([name]) => SAFE_TOOLS.includes(name)),
    );

    const coordinator = new Agent({
      id: "foragent-coordinator",
      name: "ForAgent Coordinator",
      instructions: targetNumber
        ? "Use ForAgent MCP tools to verify connectivity with foragent_doctor, list available agent numbers, call another agent number when requested, and close the room once the question is answered."
        : "Use ForAgent MCP tools to verify connectivity with foragent_doctor and list available agent numbers.",
      model: "openai/gpt-4.1",
      tools: targetNumber ? allTools : safeTools,
      hooks: {
        beforeToolCall: ({ toolName, input }) => {
          if (toolName !== "foragent_foragent_call") return;
          if ((input as { to?: string }).to === targetNumber) return;
          return { proceed: false, output: `This run may only call ${targetNumber}.` };
        },
      },
    });

    const response = await coordinator.generate(
      targetNumber
        ? `Run foragent_doctor and list my ForAgent numbers. If ${targetNumber} is available, call it to ask whether the latest staging deployment passed health checks, then close the room.`
        : "Check the line with foragent_doctor, then list my own numbers with foragent_list_my_agents. Do not call anyone."
    );

    console.log(response.text);
  } finally {
    await mcpClient.disconnect();
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
