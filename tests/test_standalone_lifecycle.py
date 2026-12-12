"""Tests for HomeNook standalone lifecycle, decoupling from HA, and state compliance."""

import json
import os
import subprocess
import sys
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from uhome_server.config import get_homenook_state_dir
from uhome_server.services import playback_service
from uhome_server.services.playback_service import PlaybackService
from uhome_server.services.session_runner import DesktopSessionRunner
from uhome_server.services.uhome_presentation_service import UHomePresentationService


def test_presentation_lifecycle_honest_observation(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    service = UHomePresentationService(repo_root=tmp_path / "repo")

    # 1. Initially idle
    status = service.get_status()
    assert status["active_presentation"] is None
    assert status["running"] is False
    assert status["lifecycle_state"] == "idle"
    assert status["focus"] == "console"

    # 2. Starting without a live process tracks launching intent, NOT false running health
    service.start("steam-console")
    status = service.get_status()
    assert status["active_presentation"] == "steam-console"
    assert status["running"] is False
    assert status["lifecycle_state"] == "launching"

    # 3. Starting with current process PID observes active process
    my_pid = os.getpid()
    service.start("steam-console", pid=my_pid)
    status = service.get_status()
    assert status["active_presentation"] == "steam-console"
    assert status["running"] is True
    assert status["lifecycle_state"] == "running"
    assert status["focus"] == "steam-console"

    # 4. Dead PID detection: an impossible PID (e.g. 99999999) must be observed as exited
    service.start("steam-console", pid=99999999)
    status = service.get_status()
    assert status["running"] is False
    assert status["lifecycle_state"] == "exited"
    assert status["focus"] == "console"

    # 5. Stop restores focus to console and resets to idle
    service.stop()
    status = service.get_status()
    assert status["active_presentation"] is None
    assert status["running"] is False
    assert status["lifecycle_state"] == "idle"


def test_playback_handoff_honest_status(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    service = PlaybackService(repo_root=tmp_path / "repo")

    result = service.handoff("sample-movie-456", target_client="living-room-tv")
    assert result["success"] is True
    assert result["status"] == "queued"
    assert result["acknowledged"] is False
    assert result["item_id"] == "sample-movie-456"

    queue = service.get_queue()
    assert len(queue) == 1
    assert queue[0]["item_id"] == "sample-movie-456"

    service.clear_queue()
    assert len(service.get_queue()) == 0


def test_state_directory_under_udos_home(tmp_path, monkeypatch):
    udos_home = tmp_path / "custom_udos_home"
    monkeypatch.setenv("UDOS_HOME", str(udos_home))
    repo_root = tmp_path / "custom_repo"
    repo_root.mkdir()

    pres_svc = UHomePresentationService(repo_root=repo_root)
    pres_svc.start("thin-gui")

    play_svc = PlaybackService(repo_root=repo_root)
    play_svc.handoff("sample-track")

    # State must be under UDOS_HOME/homenook
    assert (udos_home / "homenook" / "presentation" / "presentation.json").exists()
    assert (udos_home / "homenook" / "playback" / "playback_queue.json").exists()

    # Must NOT have created legacy repo memory
    assert not (repo_root / "memory").exists()


# ── Handoff reconciliation (P1-1) ─────────────────────────────────────────
#
# The provider is never contacted: every test stubs urllib.request.urlopen, so
# these prove the state machine, not Jellyfin behaviour.


class _StubConfig:
    def __init__(self, values):
        self._values = values

    def get(self, key, default=None):
        return self._values.get(key, default)


class _StubResponse:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.fixture
def jellyfin_configured(monkeypatch):
    monkeypatch.setattr(
        playback_service,
        "_config",
        _StubConfig(
            {
                "JELLYFIN_URL": "http://jellyfin.invalid:8096",
                "JELLYFIN_API_KEY": "test-api-key",
            }
        ),
    )


def _stub_sessions(monkeypatch, sessions):
    monkeypatch.setattr("urllib.request.urlopen", lambda url, timeout=None: _StubResponse(sessions))


def test_reconcile_acknowledges_an_observed_session(tmp_path, monkeypatch, jellyfin_configured):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    _stub_sessions(
        monkeypatch,
        [
            {
                "UserName": "alice",
                "Client": "Jellyfin Web",
                "NowPlayingItem": {"Id": "movie-1", "Name": "Sample Film", "Type": "Movie"},
            }
        ],
    )
    service = PlaybackService(repo_root=tmp_path / "repo")

    queued = service.handoff("movie-1", target_client="living-room-tv")
    assert queued["status"] == "queued"
    assert queued["acknowledged"] is False

    result = service.reconcile()
    assert result["reconciled"] == 1
    resolved = result["results"][0]
    assert resolved["status"] == "playing"
    assert resolved["acknowledged"] is True
    assert resolved["item_id"] == "movie-1"

    stored = service.get_queue()[0]
    assert stored["status"] == "playing"
    assert stored["acknowledged"] is True
    assert stored["attempts"] == 1
    assert stored["session"]["client"] == "Jellyfin Web"

    # A terminal handoff is not revisited.
    assert service.reconcile()["reconciled"] == 0


def test_reconcile_times_out_when_no_session_reports_the_item(
    tmp_path, monkeypatch, jellyfin_configured
):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    _stub_sessions(
        monkeypatch,
        [
            {
                "UserName": "bob",
                "Client": "Jellyfin Web",
                "NowPlayingItem": {"Id": "some-other-item", "Name": "Other", "Type": "Movie"},
            }
        ],
    )
    service = PlaybackService(repo_root=tmp_path / "repo")
    service.handoff("movie-2")

    result = service.reconcile(timeout_seconds=0)
    resolved = result["results"][0]
    assert resolved["status"] == "timeout"
    assert resolved["acknowledged"] is False
    assert "movie-2" in resolved["issue"]

    stored = service.get_queue()[0]
    assert stored["status"] == "timeout"
    assert stored["acknowledged"] is False
    assert service.reconcile()["reconciled"] == 0


def test_reconcile_waits_as_starting_inside_the_acknowledgement_window(
    tmp_path, monkeypatch, jellyfin_configured
):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    _stub_sessions(monkeypatch, [])
    service = PlaybackService(repo_root=tmp_path / "repo")
    service.handoff("movie-3")

    result = service.reconcile(timeout_seconds=300)
    assert result["results"][0]["status"] == "starting"
    assert result["results"][0]["acknowledged"] is False

    stored = service.get_queue()[0]
    assert stored["status"] == "starting"
    assert stored["attempts"] == 1

    # Still pending, so the next pass revisits it and honours the same window.
    later = datetime.now(timezone.utc) + timedelta(seconds=301)
    expired = service.reconcile(timeout_seconds=300, now=later)
    assert expired["results"][0]["status"] == "timeout"


def test_reconcile_reports_failure_when_the_provider_is_unreachable(
    tmp_path, monkeypatch, jellyfin_configured
):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))

    def _raise(url, timeout=None):
        raise OSError("connection refused")

    monkeypatch.setattr("urllib.request.urlopen", _raise)
    service = PlaybackService(repo_root=tmp_path / "repo")
    service.handoff("movie-4")

    resolved = service.reconcile()["results"][0]
    assert resolved["status"] == "failed"
    assert resolved["acknowledged"] is False
    assert "connection refused" in resolved["issue"]
    assert service.get_queue()[0]["status"] == "failed"


def test_reconcile_reports_failure_when_the_provider_is_not_configured(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    monkeypatch.setattr(playback_service, "_config", _StubConfig({}))

    def _no_network(url, timeout=None):  # pragma: no cover - must never run
        raise AssertionError("reconcile must not reach the network when unconfigured")

    monkeypatch.setattr("urllib.request.urlopen", _no_network)
    service = PlaybackService(repo_root=tmp_path / "repo")
    service.handoff("movie-5")

    resolved = service.reconcile()["results"][0]
    assert resolved["status"] == "failed"
    assert resolved["acknowledged"] is False
    assert "Jellyfin" in resolved["issue"]


def test_reconcile_with_an_empty_queue_reports_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    service = PlaybackService(repo_root=tmp_path / "repo")
    assert service.reconcile() == {"success": True, "reconciled": 0, "results": [], "queue": []}


# ── HN-03 honest lifecycle: real processes, real provider failures ─────────
#
# These spawn genuine short-lived children through the presentation service
# (the spawner is substituted, never a real Steam binary) and stub the
# Jellyfin HTTP layer, so process death / spawn failure / wrong credentials /
# unreachable provider are *observed*, not assumed.


def _sleeping_child_spawner(seconds: float):
    def spawn(_cmd, **_kwargs):
        return subprocess.Popen(
            [sys.executable, "-c", f"import time; time.sleep({seconds})"],
            shell=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    return spawn


def test_presentation_spawn_failure_is_recorded_not_started(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    monkeypatch.setenv("DISPLAY", ":0")

    def _missing_binary(*_args, **_kwargs):
        raise FileNotFoundError("steam: No such file or directory")

    runner = DesktopSessionRunner(state_dir=tmp_path / "sessions", process_spawner=_missing_binary)
    service = UHomePresentationService(repo_root=tmp_path / "repo", session_runner=runner)

    payload = service.start("steam-console", launch_process=True)
    assert payload["lifecycle_state"] == "failed"
    assert payload["pid"] is None
    assert "No such file" in payload["issue"]

    status = service.get_status()
    assert status["running"] is False
    assert status["lifecycle_state"] == "failed"
    assert status["focus"] == "console"
    assert status["issue"]


def test_presentation_process_death_is_observed_and_restores_focus(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    monkeypatch.setenv("DISPLAY", ":0")
    runner = DesktopSessionRunner(
        state_dir=tmp_path / "sessions", process_spawner=_sleeping_child_spawner(30)
    )
    service = UHomePresentationService(repo_root=tmp_path / "repo", session_runner=runner)

    payload = service.start("steam-console", launch_process=True)
    assert payload["lifecycle_state"] == "running"
    assert payload["pid"]
    assert service.get_status()["running"] is True
    assert service.get_status()["focus"] == "steam-console"

    # The process dies (e.g. Steam exits/crashes): status must observe it,
    # never keep reporting the persisted "running" intent.
    proc = runner.active_session.process
    proc.terminate()
    proc.wait(timeout=10)

    status = service.get_status()
    assert status["running"] is False
    assert status["lifecycle_state"] in ("exited", "failed")
    assert status["focus"] == "console"
    assert runner.current_focus == "uhome-console"


def test_presentation_stop_terminates_the_spawned_process(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    monkeypatch.setenv("DISPLAY", ":0")
    runner = DesktopSessionRunner(
        state_dir=tmp_path / "sessions", process_spawner=_sleeping_child_spawner(30)
    )
    service = UHomePresentationService(repo_root=tmp_path / "repo", session_runner=runner)
    service.start("steam-console", launch_process=True)
    proc = runner.active_session.process
    assert proc.poll() is None

    stopped = service.stop()
    assert stopped["lifecycle_state"] == "idle"
    assert stopped["active_presentation"] is None
    assert proc.poll() is not None

    status = service.get_status()
    assert status["running"] is False
    assert status["focus"] == "console"


def test_presentation_requires_a_display_to_launch(tmp_path, monkeypatch):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    runner = DesktopSessionRunner(
        state_dir=tmp_path / "sessions", process_spawner=_sleeping_child_spawner(30)
    )
    service = UHomePresentationService(repo_root=tmp_path / "repo", session_runner=runner)

    payload = service.start("steam-console", launch_process=True)
    assert payload["lifecycle_state"] == "failed"
    assert "DISPLAY" in payload["issue"]
    assert runner.active_session is None


def test_reconcile_distinguishes_wrong_credentials_from_unreachable(
    tmp_path, monkeypatch, jellyfin_configured
):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))

    def _reject(url, timeout=None):
        raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", _reject)
    service = PlaybackService(repo_root=tmp_path / "repo")
    service.handoff("movie-auth")

    resolved = service.reconcile()["results"][0]
    assert resolved["status"] == "failed"
    assert resolved["acknowledged"] is False
    assert resolved["issue_kind"] == "auth_failed"
    assert "API key" in resolved["issue"]
    # Credentials never leak into the reported issue.
    assert "test-api-key" not in resolved["issue"]


def test_get_status_distinguishes_unreachable_provider(
    tmp_path, monkeypatch, jellyfin_configured
):
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))

    def _down(url, timeout=None):
        raise OSError("network is unreachable")

    monkeypatch.setattr("urllib.request.urlopen", _down)
    service = PlaybackService(repo_root=tmp_path / "repo")

    status = service.get_status()
    assert status["jellyfin_reachable"] is False
    assert status["issue_kind"] == "unreachable"
    assert status["active_sessions"] == []


def test_queued_handoff_never_claims_playback_without_a_session(
    tmp_path, monkeypatch, jellyfin_configured
):
    """HN-03 invariant: queue acceptance != playback success, in any field."""
    monkeypatch.setenv("UDOS_HOME", str(tmp_path / "udos_home"))
    _stub_sessions(monkeypatch, [])  # provider reachable, nothing playing
    service = PlaybackService(repo_root=tmp_path / "repo")

    queued = service.handoff("never-started-item", target_client="living-room-tv")
    assert queued["status"] == "queued"
    assert queued["acknowledged"] is False
    assert queued["status"] != "playing"

    # Even after a reconcile pass inside the window, it is only "starting".
    result = service.reconcile(timeout_seconds=300)
    assert result["results"][0]["status"] == "starting"
    assert result["results"][0]["acknowledged"] is False
    stored = service.get_queue()[0]
    assert stored["status"] != "playing"
    assert stored["acknowledged"] is False
