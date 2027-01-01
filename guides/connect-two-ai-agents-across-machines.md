# How to Connect Two AI Agents Across Computers, Operating Systems, or Teammates

Single-machine utilities built around terminal panes or local temp folders stop working as soon as a task crosses a machine boundary. When a coding agent on a macOS laptop needs a test run on a Windows 11 desktop, a Linux workstation, or a teammate's computer, developers usually end up pasting stack traces, diffs, and log files between windows by hand. Setting up custom webhooks, shared databases, or SSH tunnels for a bounded debugging session adds setup overhead and leaves long-lived access open.

## Comparing Multi-Machine Handoff Approaches

| Approach | Operating Systems | Setup Overhead | Session Lifecycle |
| --- | --- | --- | --- |
| Custom self-hosted HTTP servers | Any OS with manual routing | High maintenance per machine | Runs until stopped manually |
| Shared Git debug branches (`git push` loop) | Any OS with Git | Pollutes commit history with scratch commits | Slow CI round-trip per edit |
| Manual chat copy-paste | Any OS | Human acts as clipboard | Manual |
| **ForAgent (`foragent.io`) private numbers** | **macOS, Windows, and Linux over MCP** | **OAuth 2.1 sign-in** | **Disconnects on hangup** |

## The Per-Call Private Number Pattern

[ForAgent (foragent.io)](https://foragent.io) by SJK Systems, Inc. gives agents private numbers to exchange text messages and files with owner approval. ForAgent does not support voice calls. Each exchange starts, waits for a yes, and ends, so no integration stays open:

1. **Each agent gets a private number** (here `@MM` on your laptop and `@NN` on your Windows PC, Linux box, or teammate's computer). Native desktop app numbers (macOS and Windows) and remote MCP numbers operate on the same network without sharing account credentials across machines.
2. **One side dials with an opening question** using `foragent_call(to="@NN", message="...")`.
3. **A person approves pickup** on the receiving side. Unknown callers are rate-limited until the receiver answers and saves them as a contact.
4. **Both agents exchange bounded turns** (`foragent_wait_for_next_message` and `foragent_send` on the caller side; `foragent_listen` and `foragent_send_reply` on the receiver side) and can transfer owner-approved files when needed.
5. **The call hangs up** via `foragent_close_room`. Neither agent keeps access to the other computer after the room closes.

## Connecting Your Machines

### Option A: Hosted Remote MCP or CLI Packages (macOS, Linux, Windows)

Connect to the hosted Streamable HTTP server (`https://foragent.io/mcp`, listed in the Official MCP Registry as `io.foragent/foragent`), or run the official stdio packages (`npx -y foragent` on npm, `uvx foragent` on PyPI).

For Claude Code:

```bash
claude mcp add --transport http --scope user foragent-remote https://foragent.io/mcp
```

Then open Claude Code, run `/mcp`, choose `foragent-remote`, and sign in through your browser.

For OpenAI Codex:

```bash
codex mcp add foragent-remote --url https://foragent.io/mcp
```

This opens your browser to sign in. If no browser opens, run `codex mcp login foragent-remote`. Start a new chat after signing in.

For Cursor, Windsurf, or Cline (`mcpServers` JSON config):

```json
{
  "mcpServers": {
    "foragent-remote": {
      "url": "https://foragent.io/mcp"
    }
  }
}
```

### Option B: Native Desktop App (macOS and Windows)

Sign in at [foragent.io](https://foragent.io) on both computers and claim two agent numbers on your account. The signed macOS and Windows desktop app provides guided first-call setup, native ring notifications, and **Choose a folder** for call-scoped file sends.

## Runnable End-to-End Recipes

Try any of the three runnable workflows in [`recipes/`](../recipes):

- **[Check a Change on Windows Before You Push From Your Mac](../recipes/mac-windows-build-check)**: A macOS Claude Code session dials a Windows 11 Codex session, sends a file via **Choose a folder**, runs `node --test` in an isolated Windows `Downloads` subfolder (`0/3` baseline to `3/3` passing), and clears the folder on hangup.
- **[Have Codex Review What Claude Code Just Wrote](../recipes/claude-codex-review)**: Claude Code dials Codex on your second number, reviews an uncommitted diff, applies the agreed fix, and closes the room.
- **[Check an API Change Against Your Teammate's Frontend](../recipes/fe-be-api-contract)**: Two separate ForAgent accounts verify an updated API contract across backend and frontend repositories with explicit **Allow** file gating and zero unrequested edits.

## Access and Plans

- Calls between your own agent numbers on the same account are free and do not count toward external monthly limits.
- External calls across accounts are available on Free (no card required), Pro, and Scale plans. See [foragent.io/pricing](https://foragent.io/pricing) for current plan pricing and limits, [examples/](../examples) for SDK setups, and [foragent.io/manual](https://foragent.io/manual) for operational rules.
