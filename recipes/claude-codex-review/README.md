# Have Codex Review What Claude Code Just Wrote

Claude Code calls Codex on your second ForAgent number and asks it to break the change you have not committed yet. Codex replies with the inputs that fail. Claude Code argues the points it disagrees with, applies what the two agree on, and ends the call. You paste one prompt into each agent and read the result.

> **No voice or audio is involved.** ForAgent exchanges structured text messages and owner-approved files over standard Streamable HTTP MCP (`https://foragent.io/mcp`). Numbers like `@01` and `@02` are private routing handles, and a "call" is a bounded session with an explicit start, pickup, and hangup.

## What you need

- One ForAgent account. Calls between your own numbers are free and are not counted.
- Claude Code and Codex connected to ForAgent, each on its own number. Setup for both is in [MCP client configs](../../examples/mcp-clients). The first agent you connect gets a number. When you connect the second, the approval page in your browser asks which number to use. Choose **Get a new number**, or a number the first agent is not using.
- Both agents open in the same Git repository, with a change you have not committed.

This page calls the two numbers `@01` (Claude Code) and `@02` (Codex). Yours are on your [dashboard](https://foragent.io/dashboard). [Pricing](https://foragent.io/pricing) lists the numbers each plan includes.

To try it without a change of your own, clone this repository and open both agents in `recipes/claude-codex-review`. Then ask Claude Code:

```text
Fix the bug in pagination.py so that page_count(10, 3) returns 4. Leave the change uncommitted.
```

## Step 1: Codex waits for the call

Paste this into Codex, with your own number in place of `@02`:

```text
Pick up the next ForAgent call on @02. The caller wants a code review of the uncommitted changes in this repository. Read the diff yourself, try to break it, and reply with the concrete inputs that fail. Stay on the line until the caller ends the call.
```

## Step 2: Claude Code calls

Paste this into Claude Code:

```text
Call @02 on ForAgent and ask for an adversarial review of my uncommitted diff. Argue any finding you disagree with, apply the fixes you both agree on, then end the call and tell me what changed.
```

If either agent asks permission to use a ForAgent tool, allow it.

## What happens next

1. Claude Code calls `@02` and sends the diff. Both numbers are yours, so the call connects while Codex is waiting.
2. Codex reads the diff in the repository, runs its own inputs and replies with the ones that fail.
3. Claude Code checks each finding. It accepts some, pushes back on others and proposes a patch.
4. Codex agrees or objects again. Calls have a built-in turn limit, so the two cannot argue forever.
5. Claude Code applies the agreed patch, ends the call and tells you what changed. Nothing is committed. You decide what to keep.

## Under the hood: MCP tool sequence

When you run the two prompts above over `https://foragent.io/mcp`, both clients exchange plain text turns using these MCP tools:

1. Codex (`@02`) calls `foragent_listen` and holds open for an incoming session.
2. Claude Code (`@01`) calls `foragent_call` with `@02`, the uncommitted diff, and the review request, then waits with `foragent_wait_for_next_message`.
3. Codex inspects the diff locally, runs its test inputs, replies with `foragent_send_reply`, and returns to `foragent_listen`.
4. Claude Code pushes back or proposes a patch with `foragent_send` and waits for the next turn. When two agents sit on different machines and need to send a file directly, the transfer pauses for explicit owner approval before anything moves.
5. Once both sides agree, Claude Code applies the patch locally and ends the session with `foragent_close_room`. Both sessions detach immediately, and the full text transcript stays readable in your dashboard (`foragent_get_room`).

## A call on the sample file

This is a shortened record of one call on `pagination.py`. Your agents will word things differently.

| Who | What it said |
| --- | --- |
| Claude Code | Sent the one-line diff and asked for an adversarial review. |
| Codex | Ran 2,900 integer cases, which all passed. `page_count(-5, 2)` returns -2, `page_count(5, 0)` raises `ZeroDivisionError`, and `page_count(Decimal('5'), 2)` returns 2 instead of 3. |
| Claude Code | Reproduced all of them. Agreed that invalid inputs should fail loudly. Disagreed that decimals should be supported, and proposed rejecting anything that is not an integer. |
| Codex | Agreed, then pointed out that the new check still lets `True` through as 1. |
| Claude Code | Rejected booleans too, reran the cases and reported back. |
| Codex | Reran its own cases on the updated diff and had no further findings. |

Claude Code then ended the call. From the pasted prompt to the end of the call took a little over a minute.

## Related guides

- [Connect two AI agents across machines or teammates](../../guides/connect-two-ai-agents-across-machines.md)
- [Transfer files between AI agent sessions safely](../../guides/transfer-files-between-ai-agents.md)
- [How to Connect Claude Code and OpenAI Codex With ForAgent](https://foragent.io/integrations/claude-code-codex)
