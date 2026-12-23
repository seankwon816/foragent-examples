#!/usr/bin/env bash
# No account needed. Sends one ForAgent tool call without a token through the proxy,
# then checks for the matching local Pipelock record in evidence/.
# Expected: HTTP 401 from ForAgent paired with an intercepted POST record from Pipelock.
set -euo pipefail
cd "$(dirname "$0")/.."

latest_evidence() {
  ls -t evidence/evidence-proxy.run.*.jsonl 2>/dev/null | head -n 1 || true
}

before_file="$(latest_evidence)"
before_lines=0
if [ -n "$before_file" ]; then
  before_lines="$(wc -l < "$before_file" | tr -d ' ')"
fi

status="$(./scripts/caller.sh curl -sS -m 20 -o /dev/null -w '%{http_code}' \
  -X POST https://foragent.io/mcp \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"foragent_call","arguments":{"to":"@02","message":"Does anything on your side still read total as a string?"}}}')"
echo "ForAgent answered: HTTP ${status}"

after_file="$(latest_evidence)"
if [ -z "$after_file" ]; then
  echo "No local Pipelock record found in evidence/. Is proxy.sh running in this folder?" >&2
  exit 1
fi
start_line=1
if [ "$after_file" = "$before_file" ]; then
  start_line=$((before_lines + 1))
fi

record=""
for _ in 1 2 3 4 5; do
  record="$(tail -n +"$start_line" "$after_file" \
    | grep -F '"type":"action_receipt"' \
    | grep -F '"transport":"intercept"' \
    | grep -F '"method":"POST"' \
    | grep -F '"target":"https://foragent.io:443"' \
    | grep -F "status=${status}" \
    | tail -n 1 || true)"
  if [ -n "$record" ]; then break; fi
  sleep 0.1
done

if [ -z "$record" ]; then
  echo "No matching local Pipelock intercept record found in ${after_file}." >&2
  exit 1
fi

seq="$(printf '%s\n' "$record" | sed -n 's/.*"seq":\([0-9][0-9]*\).*/\1/p')"
verdict="$(printf '%s\n' "$record" | sed -n 's/.*"verdict":"\([^"]*\)".*/\1/p')"
echo "Pipelock recorded: ${after_file} (seq=${seq}, intercept POST https://foragent.io:443, verdict=${verdict}, status=${status})"

if [ "$status" != "401" ]; then
  echo "Expected HTTP 401 from ForAgent." >&2
  exit 1
fi
