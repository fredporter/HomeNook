from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"


def _run(code: str) -> str:
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(REPO_ROOT),
        env={"PYTHONPATH": str(SRC), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_homenook_server_alias_shares_module_objects() -> None:
    """Importing the canonical name first aliases every submodule once."""
    out = _run(
        "import homenook_server.config as hc; "
        "import uhome_server.config as uc; "
        "assert hc is uc, (hc, uc); "
        "import homenook_server; "
        "assert homenook_server.__version__; "
        "print('ok', homenook_server.__version__)"
    )
    assert out.startswith("ok ")


def test_uhome_server_still_imports_on_its_own() -> None:
    out = _run("import uhome_server; print('ok', uhome_server.__version__)")
    assert out.startswith("ok ")
