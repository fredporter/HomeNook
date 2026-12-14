"""uHOME presentation workflow service."""

from __future__ import annotations

import os
import signal
import subprocess
from pathlib import Path
from typing import Any, Callable

from uhome_server.config import (
    get_homenook_state_dir,
    read_json_file,
    utc_now_iso_z,
    write_json_file,
)
from uhome_server.services.session_runner import (
    DesktopSessionRunner,
    DisplayEnvironmentError,
    DuplicateSessionError,
    SessionError,
    SessionHandle,
)
from uhome_server.workspace import get_template_workspace_service

SUPPORTED_PRESENTATIONS = ("thin-gui", "steam-console")
SUPPORTED_NODE_ROLES = ("server", "tv-node")

#: Environment variable that opts a deployment into spawning real desktop
#: processes. ``"1"`` enables it; anything else (including unset) records
#: launch intent only. See :meth:`UHomePresentationService.start`.
LAUNCH_PROCESS_ENV = "HOMENOOK_LAUNCH_PROCESS"

#: SessionHandle.status values that mean no process is running any more.
_TERMINAL_SESSION_STATUSES = ("exited", "failed", "stopped")

_PresentationLauncher = Callable[..., SessionHandle]


def _launch_process_requested() -> bool:
    return str(os.environ.get(LAUNCH_PROCESS_ENV, "") or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _default_session_runner() -> DesktopSessionRunner:
    return DesktopSessionRunner()


class UHomePresentationService:
    def __init__(
        self,
        repo_root: Path,
        state_dir: Path | None = None,
        session_runner: Any = None,
        process_spawner: Callable[..., subprocess.Popen] | None = None,
    ):
        self.repo_root = repo_root
        if state_dir:
            self._primary_state_dir = state_dir
        elif "UDOS_HOME" in os.environ or "HOMENOOK_HOME" in os.environ:
            self._primary_state_dir = get_homenook_state_dir() / "presentation"
        else:
            self._primary_state_dir = self.repo_root / ".udos" / "homenook" / "presentation"
        self._legacy_state_dir = self.repo_root / "memory" / "kiosk" / "uhome"
        # Optional injected runner/launcher (tests, embedding hosts). When
        # neither is given and LAUNCH_PROCESS_ENV is unset, start() records
        # intent only — it never spawns a process as a side effect.
        self._session_runner = session_runner
        self._process_spawner = process_spawner

    @property
    def state_path(self) -> Path:
        primary = self._primary_state_dir / "presentation.json"
        legacy = self._legacy_state_dir / "presentation.json"
        if primary.exists():
            return primary
        return legacy if legacy.exists() else primary

    def _read_state(self) -> dict[str, Any]:
        return read_json_file(
            self.state_path,
            default={
                "active_presentation": None,
                "updated_at": None,
                "node_role": "server",
                "lifecycle_state": "idle",
            },
        )

    def _write_state(self, payload: dict[str, Any]) -> None:
        target = self._primary_state_dir / "presentation.json"
        write_json_file(target, payload, indent=2)

    def _workspace_fields(self) -> dict[str, str]:
        return get_template_workspace_service(self.repo_root).read_fields("settings", "uhome")

    def _preferred_presentation(self) -> tuple[str, str]:
        workspace_value = (
            str(self._workspace_fields().get("presentation_mode") or "").strip().lower()
        )
        if workspace_value in SUPPORTED_PRESENTATIONS:
            return workspace_value, "template_workspace"
        if workspace_value:
            return SUPPORTED_PRESENTATIONS[0], "template_workspace_invalid"
        return SUPPORTED_PRESENTATIONS[0], "default"

    def _node_role(self) -> tuple[str, str]:
        workspace_value = (
            str(self._workspace_fields().get("node_role") or "").strip().lower().replace("_", "-")
        )
        if workspace_value in SUPPORTED_NODE_ROLES:
            return workspace_value, "template_workspace"
        if workspace_value:
            return SUPPORTED_NODE_ROLES[0], "template_workspace_invalid"
        return SUPPORTED_NODE_ROLES[0], "default"

    def _is_process_alive(self, pid: int | None) -> bool:
        if not pid or pid <= 0:
            return False
        try:
            os.kill(pid, 0)
            return True
        except PermissionError:
            # Exists but owned by someone else: proof of life, not death.
            return True
        except (ProcessLookupError, OSError):
            return False

    def _resolve_runner(self) -> Any:
        """Return an injected runner, or build one when process launch is on."""
        if self._session_runner is not None:
            return self._session_runner
        if self._process_spawner is not None or _launch_process_requested():
            self._session_runner = _default_session_runner()
            if self._process_spawner is not None:
                self._session_runner._process_spawner = self._process_spawner
            return self._session_runner
        return None

    def _runner_session(self) -> Any:
        """The runner's active session handle, or None (intent-only mode)."""
        runner = self._session_runner
        if runner is None:
            return None
        active = getattr(runner, "active_session", None)
        return active() if callable(active) else active

    def _launch(self, presentation: str) -> tuple[SessionHandle | None, str | None]:
        """Spawn ``presentation`` through the runner. Returns (handle, issue)."""
        runner = self._resolve_runner()
        if runner is None:
            return None, None
        try:
            handle = runner.launch_session(presentation, require_display=True)
        except (DisplayEnvironmentError, DuplicateSessionError, SessionError) as exc:
            return None, str(exc)
        except FileNotFoundError as exc:
            return None, str(exc)
        except OSError as exc:
            return None, str(exc)
        return handle, None

    def get_status(self) -> dict[str, Any]:
        state = self._read_state()
        preferred_presentation, preferred_presentation_source = self._preferred_presentation()
        node_role, node_role_source = self._node_role()

        active_presentation = state.get("active_presentation")
        pid = state.get("pid")
        lifecycle = state.get("lifecycle_state", "idle")

        issue = state.get("issue")

        # A live runner session is the most truthful source: it polls the
        # real child (including zombies) and restores focus on exit.
        session = self._runner_session()
        if session is not None and active_presentation is not None:
            session_pid = getattr(session, "pid", None)
            session_status = getattr(session, "status", None)
            if session_status == "running":
                running = True
                lifecycle = "running"
            elif session_status in _TERMINAL_SESSION_STATUSES:
                running = False
                lifecycle = "failed" if session_status == "failed" else "exited"
            else:
                running = False
            # Honour a runner session only for the presentation it launched.
            if getattr(session, "presentation_type", None) != active_presentation:
                running = False
            if session_pid is not None:
                pid = session_pid
            if lifecycle == "failed" and not issue:
                exit_code = getattr(session, "exit_code", None)
                issue = f"Session exited with code {exit_code}." if exit_code is not None else issue
        elif active_presentation:
            if pid is not None:
                if self._is_process_alive(pid):
                    running = True
                    lifecycle = "running"
                else:
                    running = False
                    lifecycle = "exited"
            else:
                running = lifecycle == "running"
        else:
            running = False
            lifecycle = "idle"

        return {
            "supported_presentations": list(SUPPORTED_PRESENTATIONS),
            "supported_node_roles": list(SUPPORTED_NODE_ROLES),
            "active_presentation": active_presentation,
            "running": running,
            "lifecycle_state": lifecycle,
            "pid": pid,
            "focus": "console" if not running else active_presentation,
            "preferred_presentation": preferred_presentation,
            "preferred_presentation_source": preferred_presentation_source,
            "node_role": node_role,
            "node_role_source": node_role_source,
            "state_path": str(self.state_path),
            "updated_at": state.get("updated_at"),
            "session_id": state.get("session_id") or (
                getattr(session, "session_id", None) if session is not None else None
            ),
            "exit_code": state.get("exit_code")
            or (getattr(session, "exit_code", None) if session is not None else None),
            "issue": issue,
        }

    def _intent_payload(
        self, presentation: str | None, node_role: str, action: str
    ) -> dict[str, Any]:
        launcher = presentation or self._preferred_presentation()[0]
        return {
            "intent": {
                "target": "uhome-console",
                "mode": "home",
                "launcher": launcher,
                "workspace": "uhome",
                "profile_id": node_role,
                "auth": {
                    "kiosk_local_session": True,
                    "wizard_mode_active": False,
                    "uhome_role": node_role,
                },
            },
            "action": action,
            "status": "ready" if action == "start" else "stopped",
        }

    def start(
        self,
        presentation: str,
        pid: int | None = None,
        launch_process: bool | None = None,
    ) -> dict[str, Any]:
        """Start a presentation, honestly.

        With an explicit live ``pid`` (adopted process) or when process
        launch is enabled (injected runner/spawner, or
        ``HOMENOOK_LAUNCH_PROCESS=1``), the process is spawned/adopted and
        the lifecycle reflects the observed process. Otherwise this records
        *intent only* (``launching``) — callers must not read that as a
        running Steam/console session. A failed spawn is persisted as
        ``failed`` with ``issue`` and returned, never raised away or dressed
        up as success.
        """
        normalized = (presentation or "").strip().lower()
        if not normalized:
            normalized, _ = self._preferred_presentation()
        if normalized not in SUPPORTED_PRESENTATIONS:
            raise ValueError(f"Unsupported uHOME presentation: {presentation}")
        node_role, _ = self._node_role()

        want_launch = _launch_process_requested() if launch_process is None else launch_process
        if want_launch and pid is None:
            handle_obj, issue = self._launch(normalized)
            if issue is not None or handle_obj is None:
                payload: dict[str, Any] = {
                    "active_presentation": normalized,
                    "lifecycle_state": "failed",
                    "pid": None,
                    "node_role": node_role,
                    "updated_at": utc_now_iso_z(),
                    "last_action": "start",
                    "session_id": None,
                    "exit_code": None,
                    "issue": issue,
                    "thin_gui": self._intent_payload(normalized, node_role, "start"),
                }
                self._write_state(payload)
                return payload
            pid = handle_obj.pid
            payload = {
                "active_presentation": normalized,
                "lifecycle_state": "running",
                "pid": pid,
                "node_role": node_role,
                "updated_at": utc_now_iso_z(),
                "last_action": "start",
                "session_id": handle_obj.session_id,
                "exit_code": None,
                "issue": None,
                "thin_gui": self._intent_payload(normalized, node_role, "start"),
            }
            self._write_state(payload)
            return payload

        is_alive = self._is_process_alive(pid) if pid else (pid is None)
        lifecycle = "running" if (pid and is_alive) else ("launching" if not pid else "failed")

        payload = {
            "active_presentation": normalized,
            "lifecycle_state": lifecycle,
            "pid": pid,
            "node_role": node_role,
            "updated_at": utc_now_iso_z(),
            "last_action": "start",
            "session_id": None,
            "exit_code": None,
            "issue": None if lifecycle != "failed" else f"Process {pid} is not alive.",
            "thin_gui": self._intent_payload(normalized, node_role, "start"),
        }
        self._write_state(payload)
        return payload

    def stop(self) -> dict[str, Any]:
        node_role, _ = self._node_role()
        old_state = self._read_state()
        old_pid = old_state.get("pid")

        # Prefer the runner: it owns the Popen handle, escalates
        # SIGTERM->SIGKILL, and reports failure instead of swallowing it.
        runner = self._session_runner
        if runner is not None:
            terminated = runner.terminate_session()
            if terminated.get("status") == "failed":
                payload = {
                    "active_presentation": old_state.get("active_presentation"),
                    "lifecycle_state": "running",
                    "pid": old_pid,
                    "node_role": node_role,
                    "updated_at": utc_now_iso_z(),
                    "last_action": "stop",
                    "focus": old_state.get("active_presentation") or "console",
                    "session_id": old_state.get("session_id"),
                    "exit_code": terminated.get("exit_code"),
                    "issue": terminated.get("issue"),
                    "thin_gui": self._intent_payload(
                        old_state.get("active_presentation"), node_role, "stop"
                    ),
                }
                self._write_state(payload)
                return payload
        elif old_pid and self._is_process_alive(old_pid):
            try:
                os.kill(old_pid, signal.SIGTERM)
            except PermissionError as exc:
                payload = {
                    "active_presentation": old_state.get("active_presentation"),
                    "lifecycle_state": "running",
                    "pid": old_pid,
                    "node_role": node_role,
                    "updated_at": utc_now_iso_z(),
                    "last_action": "stop",
                    "focus": old_state.get("active_presentation") or "console",
                    "session_id": old_state.get("session_id"),
                    "exit_code": None,
                    "issue": f"Permission denied sending SIGTERM to pid {old_pid}: {exc}",
                    "thin_gui": self._intent_payload(
                        old_state.get("active_presentation"), node_role, "stop"
                    ),
                }
                self._write_state(payload)
                return payload
            except Exception:
                pass
        payload = {
            "active_presentation": None,
            "lifecycle_state": "idle",
            "pid": None,
            "node_role": node_role,
            "updated_at": utc_now_iso_z(),
            "last_action": "stop",
            "focus": "uhome-console",
            "session_id": None,
            "exit_code": None,
            "issue": None,
            "thin_gui": self._intent_payload(None, node_role, "stop"),
        }
        self._write_state(payload)
        return payload

    def get_console_menu(self) -> dict[str, Any]:
        """Return an action-oriented launcher menu for console clients."""
        status = self.get_status()
        active = status.get("active_presentation")
        running = bool(status.get("running"))
        return {
            "menu_id": "uhome-console-main",
            "title": "uHOME Console",
            "running": running,
            "active_presentation": active,
            "preferred_presentation": status.get("preferred_presentation"),
            "node_role": status.get("node_role"),
            "items": [
                {
                    "id": "start-thin-gui",
                    "label": "Start Thin GUI",
                    "description": "Launch the thin GUI presentation lane.",
                    "enabled": active != "thin-gui",
                    "action": {
                        "method": "POST",
                        "path": "/api/launcher/start",
                        "body": {"presentation": "thin-gui"},
                    },
                },
                {
                    "id": "start-steam-console",
                    "label": "Start Steam Console",
                    "description": "Launch the Steam console presentation lane.",
                    "enabled": active != "steam-console",
                    "action": {
                        "method": "POST",
                        "path": "/api/launcher/start",
                        "body": {"presentation": "steam-console"},
                    },
                },
                {
                    "id": "stop-presentation",
                    "label": "Stop Active Presentation",
                    "description": "Stop any active launcher presentation session.",
                    "enabled": running,
                    "action": {
                        "method": "POST",
                        "path": "/api/launcher/stop",
                        "body": {},
                    },
                },
                {
                    "id": "open-playback-status",
                    "label": "Playback Status",
                    "description": "Inspect Jellyfin and active session state.",
                    "enabled": True,
                    "action": {
                        "method": "GET",
                        "path": "/api/playback/status",
                    },
                },
                {
                    "id": "open-network-capabilities",
                    "label": "Network Capabilities",
                    "description": "Inspect topology and registered client capability profiles.",
                    "enabled": True,
                    "action": {
                        "method": "GET",
                        "path": "/api/network/capabilities",
                    },
                },
            ],
            "metadata": {
                "state_path": status.get("state_path"),
                "updated_at": status.get("updated_at"),
            },
        }


def get_uhome_presentation_service(repo_root: Path) -> UHomePresentationService:
    return UHomePresentationService(repo_root=repo_root)
