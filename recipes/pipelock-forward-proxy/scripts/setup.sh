#!/usr/bin/env bash
# Creates a CA and a receipt signing key inside this folder. The system trust store is not touched.
set -euo pipefail
cd "$(dirname "$0")/.."
export PIPELOCK_HOME="$PWD/.pipelock"
mkdir -p "$PIPELOCK_HOME" evidence
[ -f "$PIPELOCK_HOME/ca.pem" ] || pipelock tls init
if [ ! -f "$PIPELOCK_HOME/receipt-signing.json" ]; then
  pipelock signing key generate --purpose receipt-signing --out "$PIPELOCK_HOME/receipt-signing.json"
  pipelock signing pubkey --key-file "$PIPELOCK_HOME/receipt-signing.json" --out "$PIPELOCK_HOME/receipt-signing.pub"
fi
pipelock check --config pipelock.yaml
