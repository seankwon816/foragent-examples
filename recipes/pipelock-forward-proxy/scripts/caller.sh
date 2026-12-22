#!/usr/bin/env bash
# Starts Claude Code (or any command you pass) behind the running proxy.
set -euo pipefail
cd "$(dirname "$0")/.."
export PIPELOCK_HOME="$PWD/.pipelock"
if [ "$#" -eq 0 ]; then set -- claude; fi
exec pipelock exec --config pipelock.yaml --require-intercept -- "$@"
