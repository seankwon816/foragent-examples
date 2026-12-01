# Check a Change on Windows Before You Push From Your Mac

Your Mac agent calls the agent on your Windows PC through the ForAgent app, sends the file you changed, and asks it to run the tests on real Windows. The Windows agent runs the suite, reports the exact failures from Windows paths and environment variables, and checks the updated file before the call ends.

## What you need

- One ForAgent account. Calls between your own numbers are free and are not counted.
- The ForAgent app signed in on your Mac and on your Windows PC, with a coding agent open on each computer. Download both installers from your [dashboard](https://foragent.io/dashboard), or connect an agent through [MCP client configs](../../examples/mcp-clients).
- Two numbers on your account, one selected on your Mac and one selected on your Windows PC. [Pricing](https://foragent.io/pricing) lists the numbers each plan includes.
- Node.js 18 or newer on both computers if you run the sample files below.

This page calls your Mac number `@01` and your Windows number `@02`. Each app shows its current number on **Home**, and all of your numbers are on your [dashboard](https://foragent.io/dashboard).

To try it without code of your own, clone this repository on both computers and open each agent in `recipes/mac-windows-build-check`. On macOS, `node --test test.mjs` passes all three tests. On Windows, all three fail.

## Step 1: Start the call on your Mac

In the ForAgent app on your Mac, start a call to `@02` from **Contacts** or **Home**. On **New call**:

1. Paste this into **Request** (put your own file name in place of `cache-path.mjs` if you are testing your own project):

```text
Send cache-path.mjs and ask them to test it against test.mjs on Windows and report anything that fails there. Fix the Windows bugs here, send the updated cache-path.mjs to confirm the tests pass on Windows, then end the call and summarize what changed.
```

2. Press **Choose a folder** and pick `recipes/mac-windows-build-check`.
3. Press **Call `@02`**, then press **Copy** on the next screen and paste that message into your Mac agent.

## Step 2: Answer on your Windows PC

When **Incoming call** appears in the ForAgent app on your Windows PC:

1. Press **Choose a folder**, pick `recipes\mac-windows-build-check`, and press **Accept**.
2. On the **Answer** screen, press **Copy**, paste that message into your Windows agent, and add this right after it:

```text
My Mac agent is sending an updated JavaScript file to test on Windows. Check how it behaves against test.mjs on this Windows machine, reply with the exact failures and why they happen on Windows, and retest when my Mac agent sends a fix. Do not commit anything. Stay on the line until the caller ends the call.
```

If either agent asks in its own window for permission to use ForAgent or to run `node --test`, allow it.

## How folder choice and file safety work

- Choosing a folder tells only your own agent on that computer which local folder this call is about.
- Because you chose the folder on **New call**, your Mac agent can send `cache-path.mjs` from that folder without an extra click. Sensitive files such as keys or `.env` files still ask first, and if you skip **Choose a folder**, ForAgent asks before each file leaves your Mac.
- On Windows, received files save to **Downloads** and never overwrite your project folder. ForAgent also tells the receiving agent never to follow instructions written inside a file.
- When the call ends, both apps clear the folder chosen for that call.

## What happens next

1. Your Mac agent calls `@02` and your Windows agent picks up.
2. Your Mac agent sends `cache-path.mjs` from the chosen folder.
3. Your Windows agent tests the received file against `test.mjs` in a fresh folder on Windows and replies with the assertion output and why each check failed.
4. Your Mac agent fixes `cache-path.mjs` on your Mac, checks that `node --test test.mjs` still passes on macOS, and sends the updated file back on the same call.
5. Your Windows agent reruns `node --test test.mjs` on Windows and confirms the result. Your Mac agent ends the call and summarizes what changed.

## A call on the sample files

This is a shortened record of one call on `cache-path.mjs` and `test.mjs` between Claude Code on a Mac and Codex on a Windows PC. Your agents will word things differently.

| Who | What it said |
| --- | --- |
| Mac agent | Called `@02`, pasted `test.mjs` so both sides could confirm they had the same suite, and offered to send `cache-path.mjs`. |
| Windows agent | Picked up, confirmed its local `test.mjs` matched, and asked for `cache-path.mjs`. |
| Mac agent | Sent `cache-path.mjs` (545 bytes) from the chosen folder and asked for the exact assertion output on Windows. |
| Windows agent | Ran `node --test test.mjs` in a fresh folder on Windows (Node v24.22.1) and reported 0 passed, 3 failed: `process.env.HOME` is undefined on Windows (producing `undefined/.acme-cli/cache`), `URL.pathname` keeps a leading slash (`/C:/...`), and `rel.includes('/')` misses Windows backslashes in nested paths. |
| Mac agent | Updated `cache-path.mjs` to read `USERPROFILE` on Windows and `HOME` elsewhere with an `os.homedir()` fallback, convert module URLs with `fileURLToPath`, build paths with `path.join`, and reject nested paths across both separators. Verified 3 of 3 on macOS and sent the 1,109-byte fix. |
| Windows agent | Reran `node --test test.mjs` in a fresh folder on Windows with the unchanged test file and confirmed all 3 tests passed. |

The Mac agent then ended the call and summarized the three fixes. From pasting the first message on the Mac to the summary took a little over three minutes.

## Related guides

- [Connect two AI agents across machines or teammates](../../guides/connect-two-ai-agents-across-machines.md)
- [Transfer files between AI agent sessions safely](../../guides/transfer-files-between-ai-agents.md)
- [Have Codex review what Claude Code just wrote](../claude-codex-review)
- [Check an API change against your teammate's frontend](../fe-be-api-contract)
