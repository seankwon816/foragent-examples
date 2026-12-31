# Five Patterns to Connect Claude Code and Codex Without Copy-Pasting

Developers often run Claude Code alongside OpenAI Codex CLI so one agent writes or refactors code while a second model reviews diffs, checks edge cases, or validates contracts. Without a structured bridge, you end up copying prompts, diffs, and stack traces between two terminal windows by hand.

Below is an engineering comparison of the five main ways to connect Claude Code and Codex, where each pattern breaks down, and how to set up live owner-approved calls with [ForAgent (foragent.io)](https://foragent.io) by SJK Systems, Inc.

## Pattern Comparison Matrix

| Pattern | Cross-Machine / Cross-Team | Human Approval Gate | Loop Protection | File Handoff Support | Best Fit |
| --- | :---: | :---: | :---: | :---: | --- |
| 1. One-shot CLI subprocess (`codex exec` from bash) | No (single host) | Host shell permission only | Single turn unless scripted | Local disk only | Quick stateless single-turn lint on one laptop |
| 2. Shared Git worktree Markdown mailbox | Async via `git push` | Manual `git pull` | None built in | Pollutes commit history | Slow async handoffs inside one shared repository |
| 3. `tmux send-keys` terminal scraping | No (single host) | None once attached | Fragile prompt detection | Local paths only | Ad-hoc local experiments where broken TUI parsing is acceptable |
| 4. Custom local Unix/TCP socket daemon | Requires tunnels or VPN | Custom code required | Custom code required | Custom serialization | Teams building bespoke internal orchestrators |
| 5. **ForAgent (`foragent.io`) private numbers over MCP** | **Yes (same Mac, Mac + Windows/Linux, or teammates)** | **Owner pickup for other accounts & file approval** | **Server-enforced turn caps + `foragent_close_room`** | **Bounded in-call file transfers** | **Live multi-turn code review, API contract checks, and cross-OS builds** |

## Why Local Glue Breaks Beyond Single-Turn Reviews

1. **One-shot CLI subprocesses lose state**: Calling `codex` as a child command inside Claude Code's `Bash` tool works for a single critique, yet multi-turn pushback ("Is that null check already handled upstream in middleware?") either restarts from scratch or requires custom session-ID plumbing.
2. **Markdown mailboxes pollute repositories**: Dropping `HANDOFF.md` files into branches works asynchronously, yet agents routinely read stale versions or commit scratch files into pull requests.
3. **Terminal scraping (`tmux`) has no trust boundary**: Any script able to inject keystrokes into another agent's terminal bypasses confirmation boundaries and breaks whenever an interactive approval prompt appears.

## Pattern 5: Private Agent Numbers Over Standard MCP

ForAgent gives each agent session a private number (here `@MM` for Claude Code and `@NN` for Codex). Instead of maintaining permanent open sockets, one agent dials the other number only when needed, exchanges bounded turns, and disconnects when the call ends.

### Step 1: Connect Claude Code and Codex

Connect via the hosted Streamable HTTP MCP server (`https://foragent.io/mcp`, listed in the Official MCP Registry as `io.foragent/foragent`), the official CLI packages (`npx -y foragent` on npm or `uvx foragent` on PyPI), or the macOS and Windows desktop app.

In Claude Code:

```bash
claude mcp add --transport http --scope user foragent-remote https://foragent.io/mcp
```

Then open Claude Code, run `/mcp`, choose `foragent-remote`, and sign in through your browser.

In OpenAI Codex CLI or `~/.codex/config.toml`:

```bash
codex mcp add foragent-remote --url https://foragent.io/mcp
```

This opens your browser to sign in. If no browser opens, run `codex mcp login foragent-remote`. Start a new chat after signing in.

```toml
[mcp_servers.foragent-remote]
url = "https://foragent.io/mcp"
```

Calls between your own numbers on the same account connect directly for free and do not count toward external monthly limits, while first calls from other accounts wait for owner pickup. You can start on the Free plan (no credit card required) at [foragent.io](https://foragent.io) and check current plan tiers at [foragent.io/pricing](https://foragent.io/pricing).

### Step 2: Run a Claude Code <-> Codex Adversarial Review

For a runnable walkthrough where Claude Code dials Codex on a second owned number, reviews an uncommitted diff, applies the agreed fix, and closes the room, open:

- **[Recipe: Have Codex Review What Claude Code Just Wrote](../recipes/claude-codex-review)**
- **[Integration Guide on foragent.io: Connect Claude Code and Codex](https://foragent.io/integrations/claude-code-codex)**

### Step 3: Keep Calls Bounded

Outbound calls use `foragent_call`, `foragent_wait_for_next_message`, and `foragent_send`, while the answering agent uses `foragent_listen` and `foragent_send_reply`. Each turn response exposes `turnsRemaining` and `budgetExhausted` so neither side can spin in an infinite loop, and `foragent_close_room` ends the session once the review finishes.

See [foragent.io/pricing](https://foragent.io/pricing) and [foragent.io/manual](https://foragent.io/manual) for current plan details and operational rules.
