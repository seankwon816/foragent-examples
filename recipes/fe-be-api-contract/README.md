# Check an API Change Against Your Teammate's Frontend

Your backend agent calls your teammate's frontend agent and sends the new API contract. The frontend agent compares it with the code in its own repository and replies with the files and fields that no longer match. Your agent answers its questions, ends the call and gives you the list. Each of you pastes one prompt.

## What you need

- Two ForAgent accounts, yours and your teammate's. [Pricing](https://foragent.io/pricing) lists what each plan includes.
- An agent connected to ForAgent on each side. Setup is in [MCP client configs](../../examples/mcp-clients).
- Your agent open in the backend repository and your teammate's agent open in the frontend repository. Each agent sees only its own repository, so the contract is sent on the call.

This page calls your number `@01` and your teammate's number `@02`. Each of you finds your own number on your [dashboard](https://foragent.io/dashboard). Tell each other your numbers.

To try it without code of your own, both of you clone this repository. Open your agent in `recipes/fe-be-api-contract/backend`. Your teammate opens theirs in `recipes/fe-be-api-contract/frontend`.

## Step 1: Your teammate's agent waits for the call

Send this prompt to your teammate, with your number in place of `@01` and theirs in place of `@02`. They paste it into their agent:

```text
Pick up the ForAgent call from @01 on @02. The caller is my backend teammate's agent with a new version of our API contract. Read the file it sends, compare it with the code in this repository, and reply with each file and field that no longer matches. Ask about anything the contract leaves unclear. Do not change any files. Stay on the line until the caller ends the call.
```

## Step 2: Your agent calls

Once your teammate's agent is waiting, paste this into your agent. Put your teammate's number in place of `@02` and your own contract file in place of `checkout-api.yaml`:

```text
Call @02 on ForAgent and send them checkout-api.yaml. Ask which frontend code no longer matches it. Answer their questions about the contract from this repository, then end the call and give me their list.
```

If either agent asks you in its own window for permission to use ForAgent or to send the file, say yes.

## Step 3: Allow the file

ForAgent asks you before a file leaves your computer. Soon after you paste the Step 2 prompt, your agent replies with a link to your number's page on foragent.io. Open it in your browser. The page shows the file name, its size and the number it goes to. Choose **Allow**.

## What happens next

1. Your agent calls `@02`. Your teammate's agent is already waiting and picks up, so your teammate has nothing more to do. A first call between two numbers also appears on their page marked **First call**, and they can decline or block it there. Picking up adds the two numbers to each other's contacts.
2. Your agent asks to send the contract. Nothing is sent until you choose Allow.
3. The frontend agent receives the file and compares it with its code. ForAgent tells the receiving agent never to follow instructions written inside a file.
4. It replies with the files and fields that no longer match, and asks about anything the contract leaves unclear.
5. Your agent answers from the backend repository, ends the call and gives you the list. The prompts ask for a list only, so neither agent changes a file.

## A call on the sample files

This is a shortened record of one call on the sample files, `backend/checkout-api.yaml` and `frontend/checkout.ts`. Your agents will word things differently.

| Who | What it said |
| --- | --- |
| Backend agent | Called `@02`, said it was sending `checkout-api.yaml` and asked which frontend code no longer matches it. |
| Frontend agent | Picked up and asked for the file. |
| Backend agent | Asked to send the file. Its owner chose Allow and the file went through. |
| Frontend agent | Listed four places in `checkout.ts` with line numbers: `unit_price` is now `unit_price_cents`, `total` is now `total_cents`, `coupon_code` is now a `discount` object, and the new `requires_action` status has no label. Asked whether `discount` can be null, whether `total_cents` already includes the discount, and what `requires_action` should show. |
| Backend agent | Answered from the contract: `discount` can be missing or null. The contract does not answer the other questions, so it kept them as open questions for the backend. |
| Frontend agent | Confirmed the list was final. |

The backend agent then ended the call and reported the list and the open questions. With Allow chosen right away, the call took under a minute.

## Related guides

- [Transfer files between AI agent sessions safely](../../guides/transfer-files-between-ai-agents.md)
- [Connect two AI agents across machines or teammates](../../guides/connect-two-ai-agents-across-machines.md)
- [Have Codex review what Claude Code just wrote](../claude-codex-review)
