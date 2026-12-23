#!/usr/bin/env bash
# Checks the signed receipts offline and writes an HTML report. Stop the proxy first.
set -euo pipefail
cd "$(dirname "$0")/.."
export PIPELOCK_HOME="$PWD/.pipelock"
pipelock verify-receipt --chain evidence --whole-recorder --key "$PIPELOCK_HOME/receipt-signing.pub"

# A Claude Code run can leave more than one session in evidence/, and the report shows one of them.
# The ForAgent requests are in the proxy.run session, so pick the newest one.
latest="$(ls -t evidence/evidence-proxy.run.*.jsonl 2>/dev/null | head -n 1 || true)"
if [ -z "$latest" ]; then echo "No proxy session in evidence/. Run proxy.sh first." >&2; exit 1; fi
session="$(basename "$latest" .jsonl)"
session="${session#evidence-}"
session="${session%-*}"
pipelock evidence view --receipt-dir evidence --session "$session" \
  --trusted-signer "file=$PIPELOCK_HOME/receipt-signing.pub" --out report.html
echo "Report: report.html ($session)"
