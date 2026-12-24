#!/usr/bin/env bash
# Installer prerequisite check, run from the one canonical venv per device
# (~/Code/MarkSmith/backend/.venv) via PYTHONPATH. Fail-closed: no per-repo
# or ~/.udos venv fallback is created or used.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
PYTHON_BIN="${UDOS_SHARED_PYTHON_BIN:-${REPO_ROOT}/../MarkSmith/backend/.venv/bin/python}"

if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Canonical family venv not found: ${PYTHON_BIN}" >&2
  echo "HomeNook runs from ~/Code/MarkSmith/backend/.venv via PYTHONPATH;" >&2
  echo "install/repair the family hosts with Sonic (sonic host plan|apply|check," >&2
  echo "Setup Story), then re-run. No per-repo venv is created." >&2
  exit 1
fi

PYTHONPATH="${REPO_ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}" \
  exec "${PYTHON_BIN}" -m uhome_server.cli installer check-prereqs "$@"
