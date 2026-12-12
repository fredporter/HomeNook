from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_first_run_launcher_script_exists() -> None:
    script = REPO_ROOT / "scripts" / "first-run-launch.sh"
    contents = script.read_text(encoding="utf-8")

    assert script.exists()
    assert "api/runtime/thin/automation" in contents
    assert "api/launcher/start" in contents
    assert "run-homenook-server-checks.sh" in contents


def test_first_run_command_wrapper_points_to_shell_script() -> None:
    wrapper = REPO_ROOT / "scripts" / "first-run-launch.command"
    contents = wrapper.read_text(encoding="utf-8")

    assert wrapper.exists()
    assert "first-run-launch.sh" in contents


def test_canonical_check_script_exists_and_legacy_wrapper_forwards() -> None:
    """Round 2: the canonical script runs the suite; the old name forwards."""
    canonical = REPO_ROOT / "scripts" / "run-homenook-server-checks.sh"
    wrapper = REPO_ROOT / "scripts" / "run-uhome-server-checks.sh"

    assert canonical.exists()
    assert "pytest tests" in canonical.read_text(encoding="utf-8")

    assert wrapper.exists()
    wrapper_text = wrapper.read_text(encoding="utf-8")
    assert "run-homenook-server-checks.sh" in wrapper_text
    assert 'exec bash' in wrapper_text


def test_validate_install_prefers_the_homenook_names() -> None:
    script = REPO_ROOT / "scripts" / "validate-install.sh"
    contents = script.read_text(encoding="utf-8")

    # Canonical command and service are probed first (D2 Round 2); the
    # deprecated names remain only as explicit fallbacks.
    assert "command -v homenook" in contents
    assert "for candidate in homenook-server uhome-server" in contents
    assert "uhome --version" not in contents
    assert "systemctl cat uhome-server" not in contents
