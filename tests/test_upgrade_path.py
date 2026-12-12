"""Round 2 upgrade validation (REVIVAL-PLAN-2026-09): a pre-rename
installation and a clean install both boot the canonical package, and
media startup works with the gateway disabled."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"

BOOT_SCENARIO = """
import json, os, sys
from pathlib import Path

from fastapi.testclient import TestClient

mode = sys.argv[1]
repo_root = Path(sys.argv[2])
if mode == "legacy":
    # Pre-Round-2 fixture (D2-Q5): settings only in uhome.json, state home
    # only in UDOS_HOME, no homenook.json yet.
    config_dir = repo_root / "memory" / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "uhome.json").write_text(json.dumps({
        "UDOS_HOME": os.environ["UDOS_HOME"],
        "JELLYFIN_URL": "http://jellyfin.local:8096",
    }), encoding="utf-8")

from uhome_server.app import create_app
from uhome_server.config import JSONConfigStore, get_runtime_settings

settings = get_runtime_settings(repo_root)
client = TestClient(create_app())

# Media/thin surface boots regardless of the gateway.
thin = client.get("/api/runtime/thin/home/index")
assert thin.status_code == 200, thin.status_code

ha = client.get("/api/ha/status")
print(json.dumps({
    "thin_status": thin.status_code,
    "ha_status": ha.status_code,
    "config_path": str(settings.config_path),
}))

if mode == "legacy":
    # First canonical write migrates the legacy payload, legacy file intact.
    store = JSONConfigStore(path=settings.config_path)
    store.set("UPGRADED", True)
    canonical = json.loads(
        (repo_root / "memory" / "config" / "homenook.json").read_text(encoding="utf-8")
    )
    assert canonical["JELLYFIN_URL"] == "http://jellyfin.local:8096"
    assert canonical["UPGRADED"] is True
    legacy = json.loads(
        (repo_root / "memory" / "config" / "uhome.json").read_text(encoding="utf-8")
    )
    assert "UPGRADED" not in legacy
    print("legacy-migration-ok")
"""


def _run_boot(mode: str, repo_root: Path, env: dict[str, str]) -> str:
    full_env = {
        "PYTHONPATH": str(SRC),
        "PATH": "/usr/bin:/bin",
        **env,
    }
    result = subprocess.run(
        [sys.executable, "-c", BOOT_SCENARIO, mode, str(repo_root)],
        cwd=str(REPO_ROOT),
        env=full_env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_upgrade_from_legacy_installation_boots_and_migrates(tmp_path):
    repo_root = tmp_path / "repo"
    env = {"UDOS_HOME": str(tmp_path / "udos_home")}
    out = _run_boot("legacy", repo_root, env)

    assert '"thin_status": 200' in out
    # Gateway disabled by default: routes are not mounted.
    assert '"ha_status": 404' in out
    assert "legacy-migration-ok" in out
    canonical = repo_root / "memory" / "config" / "homenook.json"
    assert canonical.is_file()
    assert "homenook.json" in out


def test_clean_install_boots_without_gateway(tmp_path):
    repo_root = tmp_path / "repo"
    env = {"UDOS_HOME": str(tmp_path / "udos_home")}
    out = _run_boot("clean", repo_root, env)

    assert '"thin_status": 200' in out
    assert '"ha_status": 404' in out
