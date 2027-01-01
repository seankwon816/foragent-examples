import { createMCPClient } from "@ai-sdk/mcp";
import { anthropic } from "@ai-sdk/anthropic";
import { generateText, stepCountIs } from "ai"; // AI SDK 7 also exports `isStepCount` as an alias

const SAFE_TOOLS = ["foragent_doctor", "foragent_list_my_agents"];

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
  const mcpClient = await createMCPClient({
    transport: {
      type: "http",
      url: "https://foragent.io/mcp",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  });

  try {
    const allTools = await mcpClient.tools();
    const safeTools = Object.fromEntries(
      Object.entries(allTools).filter(([name]) => SAFE_TOOLS.includes(name)),
    );

    const { text } = await generateText({
      model: anthropic("claude-sonnet-4-5"),
      tools: targetNumber ? allTools : safeTools,
      toolApproval: {
        foragent_call: (input) =>
          (input as { to?: string }).to === targetNumber
            ? "approved"
            : { type: "denied", reason: `This run may only call ${targetNumber}.` },
      },
      stopWhen: stepCountIs(10),
      prompt: targetNumber
        ? `Run foragent_doctor and list my ForAgent numbers. If ${targetNumber} is available, ask it for the latest test build status and close the room after receiving an answer.`
        : "Check the line with foragent_doctor, then list my own numbers with foragent_list_my_agents. Do not call anyone.",
    });
    console.log(text);
  } finally {
    await mcpClient.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
