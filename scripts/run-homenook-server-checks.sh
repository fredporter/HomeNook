#!/usr/bin/env bash
# HomeNook validation entrypoint: run the pytest suite.
#
# One canonical venv per device (~/Code/MarkSmith/backend/.venv); family code
# runs from it via PYTHONPATH. This script never creates a per-repo venv on a
# family host. The only exception is an explicitly set UDOS_VENV_DIR (CI's
# ephemeral runner temp dir), where a throwaway venv is created there.

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"
export PYTHONPATH="$REPO_ROOT/src${PYTHONPATH:+:$PYTHONPATH}"

if [ -n "${UDOS_VENV_DIR:-}" ]; then
  # Explicit caller-directed ephemeral environment (CI). Not a family host.
  PYTHON_BIN="$UDOS_VENV_DIR/bin/python"
  if [ ! -x "$PYTHON_BIN" ]; then
    python3 -m venv "$UDOS_VENV_DIR"
    "$PYTHON_BIN" -m pip install --upgrade pip setuptools wheel
    "$PYTHON_BIN" -m pip install -e '.[dev]'
  fi
else
  PYTHON_BIN="${UDOS_SHARED_PYTHON_BIN:-$REPO_ROOT/../MarkSmith/backend/.venv/bin/python}"
  if [ ! -x "$PYTHON_BIN" ]; then
    echo "Canonical family venv not found: $PYTHON_BIN" >&2
    echo "HomeNook runs from the one canonical venv per device" >&2
    echo "(~/Code/MarkSmith/backend/.venv) via PYTHONPATH; no per-repo venv" >&2
    echo "is created. Install/repair the family hosts with Sonic" >&2
    echo "(sonic host plan|apply|check, Setup Story), then re-run." >&2
    exit 1
  fi
  if ! "$PYTHON_BIN" -c 'import uhome_server, pytest' >/dev/null 2>&1; then
    echo "Canonical venv cannot import uhome_server/pytest via PYTHONPATH=$PYTHONPATH" >&2
    echo "Family dependencies are managed in MarkSmith/backend (uv) / by Sonic;" >&2
    echo "this script does not pip-install into the shared canonical venv." >&2
    exit 1
  fi
fi

"$PYTHON_BIN" -m pytest tests "$@"
