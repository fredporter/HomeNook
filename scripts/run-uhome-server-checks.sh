#!/usr/bin/env bash
# Deprecated alias for scripts/run-homenook-server-checks.sh (Round 2).
# Kept so existing callers keep working; forwards all arguments unchanged.
set -eu
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec bash "$SCRIPT_DIR/run-homenook-server-checks.sh" "$@"
