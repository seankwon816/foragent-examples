#!/usr/bin/env bash
# Runs Pipelock in the foreground. Stop it with Ctrl+C so the receipt chain is sealed.
set -euo pipefail
cd "$(dirname "$0")/.."
export PIPELOCK_HOME="$PWD/.pipelock"
exec pipelock run --config pipelock.yaml
