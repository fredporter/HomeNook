"""The scripted install path consumes a verified bundle and touches no media.

These exercise the real ``scripts/install.sh`` in dry-run mode against a copy of
an example bundle, which is the same shape a Depot copy has. No network, no
root, no host wiring.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from uhome_server.config import get_repo_root

REPO_ROOT = get_repo_root()
INSTALL_SH = REPO_ROOT / "scripts" / "install.sh"
# One canonical venv per device; the installer runs from it via PYTHONPATH
# and never creates a per-repo venv.
CANONICAL_PYTHON = REPO_ROOT.parent / "MarkSmith" / "backend" / ".venv" / "bin" / "python"

pytestmark = pytest.mark.skipif(
    not CANONICAL_PYTHON.exists(),
    reason="scripts/install.sh requires the canonical ~/Code/MarkSmith/backend/.venv",
)


def _copied_bundle(tmp_path: Path) -> Path:
    bundle = tmp_path / "depot" / "bundles" / "standalone"
    shutil.copytree(REPO_ROOT / "examples" / "installer" / "bundles" / "standalone", bundle)
    return bundle


def _run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["HOMENOOK_MEDIA_ROOT"] = str(tmp_path / "media-vault")
    return subprocess.run(
        ["bash", str(INSTALL_SH), *args],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
        env=env,
    )


def test_install_script_dry_run_plans_without_writing_or_touching_media(tmp_path):
    bundle = _copied_bundle(tmp_path)
    work = tmp_path / "work"

    result = _run(
        tmp_path,
        "--dry-run",
        "--allow-synthetic",
        "--bundle-dir",
        str(bundle),
        "--work-dir",
        str(work),
    )

    assert result.returncode == 0, result.stderr
    assert "Dry run complete" in result.stdout

    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    assert plan["ready"] is True
    assert plan["verify"]["valid"] is True

    # Nothing staged or promoted, and no media vault invented.
    assert not (work / "stage").exists()
    assert not (work / "target").exists()
    assert not (tmp_path / "media-vault").exists()


def test_install_script_refuses_a_synthetic_bundle_without_opt_in(tmp_path):
    bundle = _copied_bundle(tmp_path)

    result = _run(
        tmp_path,
        "--dry-run",
        "--bundle-dir",
        str(bundle),
        "--work-dir",
        str(tmp_path / "work"),
    )

    assert result.returncode == 1
    assert "synthetic repository fixture" in result.stderr
    assert "never install it as a release" in result.stderr


def test_install_script_fails_closed_without_canonical_venv(tmp_path):
    env = dict(os.environ)
    env["HOMENOOK_PYTHON_BIN"] = str(tmp_path / "no-such-python")
    result = subprocess.run(
        ["bash", str(INSTALL_SH), "--dry-run", "--allow-synthetic",
         "--bundle-dir", str(_copied_bundle(tmp_path)),
         "--work-dir", str(tmp_path / "work")],
        capture_output=True, text=True, cwd=str(REPO_ROOT), env=env,
    )
    assert result.returncode == 1
    assert "Canonical family venv not found" in result.stderr
    assert "Sonic" in result.stderr
    assert not (REPO_ROOT / ".venv").exists()


def test_install_script_requires_a_bundle_dir(tmp_path):
    result = _run(tmp_path, "--dry-run")

    assert result.returncode == 2
    assert "--bundle-dir is required" in result.stderr
