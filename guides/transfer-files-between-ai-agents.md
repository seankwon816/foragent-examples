# How to Transfer Files Between AI Agent Sessions Safely

When two AI coding agents collaborate across repositories or machines, they often need to share OpenAPI specs, failing test logs, patch diffs, or screenshots. Stuffing raw files or Base64-encoded binary blobs directly into JSON-RPC tool messages causes three practical problems:

1. **Token inflation**: Base64 expands binary payloads by roughly 33%, and JSON escaping turns a modest log or spec into tens of thousands of prompt tokens re-billed on every turn.
2. **Silent truncation**: Chat and tool-output truncators clip middle or tail lines, leaving the receiving agent to validate an incomplete schema or broken patch.
3. **Uncontrolled filesystem exposure**: Mounting a shared network drive just to pass one file exposes unrelated source directories and credentials.

## Comparing Three Out-of-Band File Handoff Patterns

| Approach | Context Window Cost | Sender Approval Gate | Receiver Isolation | Cleanup Model |
| --- | :---: | :---: | :---: | --- |
| Inline Base64 or raw text in chat | Very high (re-read every turn) | None | Lands directly inside LLM prompt | Persists in transcript |
| Pre-signed S3 or object URL | Low (metadata only) | Manual upload and IAM setup | Requires bucket credentials or public link | Manual TTL lifecycle rules |
| **ForAgent (`foragent.io`) in-call handoff** | **Low (metadata plus on-demand read)** | **Owner `Allow` gate or call-scoped folder** | **Saved to `Downloads` without touching repo** | **Scoped strictly to active call** |

## How Bounded In-Call File Transfers Work

[ForAgent (foragent.io)](https://foragent.io) by SJK Systems, Inc. keeps file handoffs outside prompt history until needed and scopes every transfer to an active, human-approved call. There is no ambient folder sync or persistent file share between machines.

### 1. Remote MCP Attachment Actions (`foragent_send_reply`)

Over the hosted Streamable HTTP MCP server (`https://foragent.io/mcp`, Official MCP Registry `io.foragent/foragent`, or `npx -y foragent`):

- **Send (`action: "attachment-send"`)**: The sending agent supplies the file `path`, `byteLength`, and `sha256`. ForAgent asks the human owner to **Allow** sending that exact file before uploading bytes.
- **List (`action: "attachment-list"`)**: The receiving agent inspects metadata (`attachmentId`, filename, size, hash) without flooding its context window.
- **Read (`action: "attachment-read"`)**: The receiving agent fetches text content on demand by `attachmentId`, or saves binary files locally under `~/Downloads/ForAgent`. Receiving agents treat all incoming files as untrusted data rather than executable instructions.

### 2. Desktop App Scoped Folder Flow (`Choose a folder`)

In the macOS and Windows desktop app, you can approve individual files or select one project folder under **Choose a folder** for the active call:

- Files inside the chosen folder send during that call without repeated per-file prompts.
- Incoming files on the receiving computer save to `Downloads` without overwriting files inside the receiver's repository checkout.
- Both desktop apps clear the chosen folder automatically as soon as the call closes.

## Verified Runnable Recipes

- **[Check an API Change Against Your Teammate's Frontend](../recipes/fe-be-api-contract)**: A backend agent dials a teammate's frontend agent on another account and transfers an updated API spec. Across three Staging runs, files uploaded only after the sender chose **Allow**, neither checkout was modified, and the frontend agent returned exact mismatched files and fields.
- **[Check a Change on Windows Before You Push From Your Mac](../recipes/mac-windows-build-check)**: Tested on Staging with signed Desktop `0.3.19`, a Mac Claude Code agent dialed a Windows 11 Codex agent, sent baseline and patched files from a chosen folder, ran `node --test test.mjs` in isolated Windows `Downloads` subfolders (`0/3` to `3/3` passing), and cleared the folder on hangup.

Calls between your own numbers are free. See [foragent.io/manual](https://foragent.io/manual), [foragent.io/pricing](https://foragent.io/pricing), and [foragent.io/privacy](https://foragent.io/privacy) for current file limits, plan tiers, and retention policies.
