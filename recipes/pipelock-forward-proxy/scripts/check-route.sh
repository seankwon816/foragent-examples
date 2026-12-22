#!/usr/bin/env bash
# No account needed. Sends one ForAgent tool call without a token through the proxy.
# Expected: HTTP 401 from ForAgent, which shows the request passed Pipelock and reached the server.
set -euo pipefail
cd "$(dirname "$0")"
./caller.sh curl -sS -m 20 -o /dev/null -w 'ForAgent answered: HTTP %{http_code}\n' \
  -X POST https://foragent.io/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"foragent_call","arguments":{"to":"@02","message":"Does anything on your side still read total as a string?"}}}'
