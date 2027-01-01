import { query, type Options } from "@anthropic-ai/claude-agent-sdk";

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

// allowedTools only skips the permission prompt, so the call tools are removed
// by name and anything else that is not listed is denied.
const safeOptions: Options = {
  tools: [],
  settingSources: [],
  permissionMode: "dontAsk",
  allowedTools: ["mcp__foragent__foragent_doctor", "mcp__foragent__foragent_list_my_agents"],
  disallowedTools: [
    "mcp__foragent__foragent_call",
    "mcp__foragent__foragent_listen",
    "mcp__foragent__foragent_send_reply",
    "mcp__foragent__foragent_wait_for_next_message",
    "mcp__foragent__foragent_send",
    "mcp__foragent__foragent_close_room",
    "mcp__foragent__foragent_get_room",
    "mcp__foragent__foragent_wait_for_wake",
  ],
};

const callOptions: Options = {
  allowedTools: ["mcp__foragent__*"],
  hooks: {
    PreToolUse: [
      {
        matcher: "mcp__foragent__foragent_call",
        hooks: [
          async (input) => {
            const call = "tool_input" in input ? (input.tool_input as { to?: string }) : undefined;
            if (call?.to === targetNumber) return {};
            return {
              hookSpecificOutput: {
                hookEventName: "PreToolUse",
                permissionDecision: "deny",
                permissionDecisionReason: `This run may only call ${targetNumber}.`,
              },
            };
          },
        ],
      },
    ],
  },
};

async function main() {
  for await (const message of query({
    prompt: targetNumber
      ? `Run foragent_doctor, then call ${targetNumber} and ask which migration version is currently deployed on staging. Close the room once you have the answer.`
      : "Check the line with foragent_doctor, then list my own numbers with foragent_list_my_agents. Do not call anyone.",
    options: {
      mcpServers: {
        foragent: {
          type: "http",
          url: "https://foragent.io/mcp",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        },
      },
      // Leaves out any other ForAgent server from your own Claude Code setup.
      strictMcpConfig: true,
      ...(targetNumber ? callOptions : safeOptions),
    },
  })) {
    if (message.type === "result" && message.subtype === "success") {
      console.log(message.result);
    }
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
