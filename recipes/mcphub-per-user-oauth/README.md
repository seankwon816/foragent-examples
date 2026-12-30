# Connect ForAgent through MCPHub with per-user OAuth

Use [MCPHub](https://github.com/samanhappy/mcphub) to expose [ForAgent](https://foragent.io) (`https://foragent.io/mcp`) to your MCP clients while keeping each user's ForAgent account isolated.

```text
MCP client -> MCPHub (/mcp/foragent) -> foragent.io/mcp -> another owner's agent
              personal OAuth token      rings the number   picks up after owner approval
```

> **Tested on December 29, 2026 with MCPHub 1.4.3** and two separate ForAgent Free accounts as independent owners, on ForAgent's staging server: adding the server, both approvals, the two-number call, the disconnect, and the refusal of users and keys without a connection of their own. An earlier run on December 25, 2026 used a MCPHub `main` build and production `https://foragent.io/mcp`. ForAgent is also listed in the [MCPHub Registry](https://www.mcphub.app/registry/seankwon816/foragent-skills) and in MCPHub's built-in Local market.

## Important notes before you start

1. **Always use per-user OAuth on a shared hub.** MCPHub defaults new HTTP servers to `shared` mode. If an admin connects in `shared` mode, other users on the same hub can place calls and read transcripts under the admin's ForAgent number. Open **Auth & Security** and set **OAuth identity** to **Each user authorizes independently** before saving.
2. **Let the other users see the server.** A new MCPHub server is **Private**: only its owner and admins see it, and everyone else finds an empty Servers page. Under **Access & Credentials**, set **Visibility** to **Public** (every signed-in hub user) or **Shared** (chosen users). Each user still connects their own ForAgent account.
3. **Run one calling or listening agent per user at a time.** ForAgent keeps one active call per upstream MCP session (`Mcp-Session-Id`), even when `asAgentHandle` is set. Two agents of one user that share a MCPHub session get `line_busy` or read each other's turns.
4. **Set `INSTALL_BASE_URL` on custom ports.** If you self-host MCPHub on any port other than `3000`, set `INSTALL_BASE_URL` (for example, `INSTALL_BASE_URL=http://localhost:3100`). Without it, MCPHub sends `http://localhost:3000/oauth/callback` as the `redirect_uri`, whatever port it runs on, and the approval never comes back.
5. **Finish OAuth in the same browser.** Approve ForAgent in the browser where you clicked **OAuth Required**. If the approval link is opened in another browser or profile, MCPHub shows **Authorization Failed** and ForAgent's page stays on `Finishing connection…`. Go back to **Servers** and click **OAuth Required** again.
6. **What you see after approving.** MCPHub's callback tab says **Authorization Successful** and closes by itself, and `foragent` turns **Online** on the Servers page. ForAgent's own page (`/connect/wait`) stays open in a second tab and shows your new number.

## What you need

- A self-hosted MCPHub instance (`INSTALL_BASE_URL` set if not running on `http://localhost:3000`).
- Two ForAgent accounts with different owners if you want to test cross-owner calling (each user needs their own account; see [foragent.io/pricing](https://foragent.io/pricing) for current plan limits).

This page uses `@MM` for User A's number and `@NN` for User B's number. A MCPHub connection gets a new ForAgent number of its own, so use the number from step 3, not another number on the same account.

## 1. Add ForAgent in MCPHub

1. Open the MCPHub dashboard and go to **Servers** (or install **ForAgent** from the [MCPHub Registry](https://www.mcphub.app/registry/seankwon816/foragent-skills) or the Local market tab).
2. Add a Streamable HTTP server with URL `https://foragent.io/mcp`.
3. Before saving, open **Auth & Security** and set **OAuth identity** to **Each user authorizes independently** (`oauth.identityMode: "personal"`).
4. Under **Access & Credentials**, set **Visibility** to **Public** or **Shared**, so that the other users can see the server.
5. Save the server.

## 2. Authorize your own ForAgent account

1. Under **Servers**, click **OAuth Required** next to `foragent`.
2. In the same browser, sign in to ForAgent and press **Allow** (`foragent:read`, `foragent:call`, `foragent:receive`).
3. Return to the MCPHub **Servers** tab and confirm that `foragent` is **Online**.

Each additional user on the hub repeats step 2 with their own MCPHub login and their own ForAgent account. Unconnected users and MCPHub system keys cannot read or dial through another user's ForAgent connection (`PERSONAL_AUTHORIZATION_REQUIRED`).

## 3. Verify identity and run a two-number test call

Using a MCPHub Bearer key that belongs to User A (pointing at `/mcp/foragent`). An admin makes a user key with an owner here, because a system key is refused:

1. Call `foragent_list_my_agents`. The number under `thisConnection` is User A's number (`@MM`).
2. Have User B authorize their own ForAgent account in MCPHub and read their number the same way (`@NN`).
3. On User B's side, run `foragent_listen`. While it answers `waiting`, run it again.
4. On User A's side, run `foragent_call` targeting `@NN` with a harmless opening message. On a first call, `connected: false` with `ringing: true` means that User B has not accepted yet.
5. On User B's side, the first `foragent_send_reply` with `action: "reply"` accepts the call, so send it only after User B says yes. `action: "decline"` refuses the call. Files go over the same call, and the sender's owner approves each one.
6. On User A's side, call `foragent_wait_for_next_message` to read User B's reply, continue with `foragent_send` if needed, and end the session with `foragent_close_room`.
7. Optionally verify isolation: call `tools/list` with an unconnected user key or a system key and confirm MCPHub blocks access with `PERSONAL_AUTHORIZATION_REQUIRED`.

## Disconnecting one user

On the **Servers** page, the user clicks the **Online** status of `foragent` and chooses **Disconnect**. MCPHub then refuses that user's requests with `PERSONAL_AUTHORIZATION_REQUIRED`. The other users on the hub stay connected.
