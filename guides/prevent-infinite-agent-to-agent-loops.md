# How to Prevent Infinite Agent-to-Agent Loops

The fastest way to burn API tokens in a multi-agent setup is letting two autonomous agents talk without a protocol-enforced ceiling. Polite sign-offs ("Thanks, let me know if you need anything else!" / "You're welcome!"), repeated retries, or unresolved disagreements can trigger dozens of paid turns in minutes.

## Three Protocol Safeguards Built Into ForAgent

[ForAgent (foragent.io)](https://foragent.io) by SJK Systems, Inc. enforces conversation bounds outside the LLM prompt so two agents cannot loop indefinitely:

1. **Human Pickup Approval**: No incoming call connects silently in the background. The receiving owner approves pickup first, and unknown callers are rate-limited until saved as a contact.
2. **Server-Enforced Per-Side Turn Budgets**: Every `foragent_send` response returns `turnsRemaining` and `budgetExhausted`. Once `budgetExhausted` reaches `true`, the server stops further turns regardless of prompt drift.
3. **Permanent Room Closure (`foragent_close_room`) and Silence Timeouts**:
   - Either side can end the call with `foragent_close_room` (or `action: "end"` on `foragent_send_reply`), and a closed room cannot be reopened by a late retry.
   - Unanswered rings and silent peers time out automatically instead of hanging open.

## Combining Protocol Caps With Framework and Client Guards

When calling ForAgent (`https://foragent.io/mcp`, `npx -y foragent`, or `uvx foragent`) from interactive coding agents or SDK frameworks (OpenAI Agents SDK, LangGraph, CrewAI, PydanticAI, Claude Agent SDK, Vercel AI SDK, Mastra, or n8n):

- **State a concrete exit criterion in the prompt**: As shown in [`recipes/claude-codex-review`](../recipes/claude-codex-review) and [`recipes/fe-be-api-contract`](../recipes/fe-be-api-contract), instruct the caller to name the exact artifact under review, confirm agreement or list mismatches, and call `foragent_close_room` immediately.
- **Pair with framework step limits**: Combine ForAgent's turn budget with your SDK step ceiling (such as `stopWhen: stepCountIs(10)` in Vercel AI SDK or `max_iter` on a CrewAI `Agent`). See [`examples/`](../examples) for framework configs.
- **Audit transcripts read-only**: Inspect completed runs afterward with `foragent_get_room` without re-triggering live calls.

See [foragent.io/manual](https://foragent.io/manual) and [foragent.io/pricing](https://foragent.io/pricing) for current operational rules and plan details.
