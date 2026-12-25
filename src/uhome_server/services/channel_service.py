"""Channel service: Music Rewind registry, session controller, embed gateway.

Narrowed revival (docs/MUSIC-REWIND.md, audit
docs/MTV-REBIRTH-YOUTUBE-STREAMING-AUDIT.md): lean-back channels defined on
the config sheet config/music-rewind.toml, embed-first playback, launcher /
Steam tile session control.

Boundary: HomeNook owns local session orchestration, not channel ownership.
Upstream channels remain the source of truth, including their ads and
branding.  No extraction, download, relay or ad-free claim — linking and
embedding only.
"""

from __future__ import annotations

import os
import tomllib
import uuid
from pathlib import Path
from dataclasses import dataclass, field
from typing import Any, Optional

from uhome_server.config import get_logger

_log = get_logger("uhome.channels")

# ---------------------------------------------------------------------------
# Source adapter layer
# ---------------------------------------------------------------------------

MEDIA_MODE_VIDEO = "video"
MEDIA_MODE_AUDIO_VIDEO = "audio-video"
MEDIA_MODE_AUDIO_FIRST = "audio-first"

GATEWAY_MODE_PASSTHROUGH = "passthrough"
GATEWAY_MODE_PROXY_ASSISTED = "proxy-assisted"  # legacy descriptor, unused
GATEWAY_MODE_EMBED = "embed"

# Pre-rename id kept resolving so saved sessions/tiles do not break.
LEGACY_CHANNEL_ALIASES = {"channel.rewind.mtv": "channel.rewind.music"}


@dataclass
class ChannelAdapter:
    """Metadata descriptor for a single upstream channel source."""

    channel_id: str
    display_name: str
    upstream_url: str
    artwork_url: str
    media_mode: str
    policy_flags: list[str] = field(default_factory=list)
    notes: str = ""
    playback: str = "embed-first"
    launcher_label: str = ""
    launcher_surface: str = "steam-launcher"

    def to_dict(self) -> dict[str, Any]:
        return {
            "channel_id": self.channel_id,
            "display_name": self.display_name,
            "upstream_url": self.upstream_url,
            "artwork_url": self.artwork_url,
            "media_mode": self.media_mode,
            "policy_flags": list(self.policy_flags),
            "notes": self.notes,
            "playback": self.playback,
            "launcher_tile": {
                "label": self.launcher_label or self.display_name,
                "surface": self.launcher_surface,
                "action": "start-session",
                "channel_id": self.channel_id,
                "return": "end-session-restores-focus",
                "state": "descriptor-ready",
            },
        }


# Sheet-driven registry: config/music-rewind.toml is the source of truth.
# Disabled sheet entries are never served.  An unreadable sheet fails closed
# to the single built-in Music Rewind entry below, honestly labelled.
_BUILTIN_REGISTRY: list[ChannelAdapter] = [
    ChannelAdapter(
        channel_id="channel.rewind.music",
        display_name="Music Rewind",
        upstream_url="https://www.youtube.com/@MTVClassic/streams",
        artwork_url="",
        media_mode=MEDIA_MODE_AUDIO_VIDEO,
        policy_flags=["youtube-embed", "embed-only", "link-only",
                      "no-download", "no-relay", "upstream-ads-remain"],
        notes="Built-in fallback: config sheet not loaded. Embed/link only; "
              "upstream ads and branding remain.",
        launcher_label="Music Rewind",
    ),
]

_registry_cache: dict[str, Any] = {}


def _sheet_paths() -> list[Path]:
    paths = []
    env = os.environ.get("HOMENOOK_CHANNEL_SHEET")
    if env:
        paths.append(Path(env))
    paths.append(Path(__file__).resolve().parents[3] / "config" / "music-rewind.toml")
    paths.append(Path.cwd() / "config" / "music-rewind.toml")
    return paths


def _substitute(value: Any, variables: dict[str, str]) -> Any:
    if isinstance(value, str) and value.startswith("$"):
        return variables.get(value[1:], value)
    return value


def load_registry(sheet: Optional[Path] = None) -> list[ChannelAdapter]:
    """Load enabled channels from the config sheet (cached by mtime)."""
    candidates = [sheet] if sheet else _sheet_paths()
    for path in candidates:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        key = f"{path}:{mtime}"
        if _registry_cache.get("key") == key:
            return list(_registry_cache["channels"])
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except Exception:
            _log.warning("Music Rewind sheet unreadable: %s", path)
            continue
        variables = {k: str(v) for k, v in data.get("variables", {}).items()}
        channels: list[ChannelAdapter] = []
        for entry in data.get("channels", []):
            if not entry.get("enabled", True):
                continue  # retired / unreviewed: visible on sheet, not served
            entry = {k: _substitute(v, variables) for k, v in entry.items()}
            if not entry.get("id") or not entry.get("upstream_url"):
                continue
            flags = [f for f in entry.get("policy_flags", [])
                     if f != "ad-free-experience"]  # never claimable for embeds
            channels.append(ChannelAdapter(
                channel_id=str(entry["id"]),
                display_name=str(entry.get("display_name", entry["id"])),
                upstream_url=str(entry["upstream_url"]),
                artwork_url=str(entry.get("artwork_url", "")),
                media_mode=str(entry.get("media_mode", MEDIA_MODE_AUDIO_VIDEO)),
                policy_flags=flags,
                notes=str(entry.get("notes", "")),
                playback=str(entry.get("playback", "embed-first")),
                launcher_label=str(entry.get("launcher_label", "")),
                launcher_surface=str(entry.get("launcher_surface", "steam-launcher")),
            ))
        if channels:
            _registry_cache.update(key=key, channels=channels)
            return list(channels)
    return list(_BUILTIN_REGISTRY)


def resolve_channel_id(channel_id: str) -> str:
    """Canonicalise legacy ids (channel.rewind.mtv -> channel.rewind.music)."""
    return LEGACY_CHANNEL_ALIASES.get(channel_id, channel_id)


def list_channels() -> list[dict[str, Any]]:
    """Return metadata for all enabled registered channels."""
    return [a.to_dict() for a in load_registry()]


def get_channel(channel_id: str) -> Optional[dict[str, Any]]:
    """Return metadata for a single channel, or None if not found/disabled."""
    wanted = resolve_channel_id(channel_id)
    for adapter in load_registry():
        if adapter.channel_id == wanted:
            return adapter.to_dict()
    return None


def launcher_tiles() -> list[dict[str, Any]]:
    """Launcher/Steam tile descriptors; starting one creates a session."""
    return [c["launcher_tile"] for c in list_channels()]


# ---------------------------------------------------------------------------
# Session controller
# ---------------------------------------------------------------------------


@dataclass
class ChannelSession:
    """A per-room playback session bound to a channel."""

    session_id: str
    room: str
    channel_id: str
    state: str = "active"  # active | paused | ended
    device_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "room": self.room,
            "channel_id": self.channel_id,
            "state": self.state,
            "device_ids": list(self.device_ids),
        }


class SessionController:
    """In-memory registry of per-room channel sessions."""

    def __init__(self) -> None:
        self._sessions: dict[str, ChannelSession] = {}

    def create(self, room: str, channel_id: str, device_id: Optional[str] = None) -> ChannelSession:
        """Create a new session for a room on the given channel."""
        session_id = str(uuid.uuid4())
        devices = [device_id] if device_id else []
        session = ChannelSession(
            session_id=session_id, room=room,
            channel_id=resolve_channel_id(channel_id), device_ids=devices,
        )
        self._sessions[session_id] = session
        _log.debug("Created session %s for room=%s channel=%s", session_id, room, channel_id)
        return session

    def join(self, session_id: str, device_id: str) -> Optional[ChannelSession]:
        """Add a device to an existing session."""
        session = self._sessions.get(session_id)
        if session is None or session.state == "ended":
            return None
        if device_id not in session.device_ids:
            session.device_ids.append(device_id)
        return session

    def sync(self, session_id: str) -> Optional[dict[str, Any]]:
        """Return current session state for sync clients."""
        session = self._sessions.get(session_id)
        if session is None:
            return None
        channel = get_channel(session.channel_id)
        return {
            "session": session.to_dict(),
            "channel": channel,
        }

    def resume(self, session_id: str) -> Optional[ChannelSession]:
        """Resume a paused session."""
        session = self._sessions.get(session_id)
        if session is None or session.state == "ended":
            return None
        session.state = "active"
        return session

    def pause(self, session_id: str) -> Optional[ChannelSession]:
        """Pause an active session."""
        session = self._sessions.get(session_id)
        if session is None or session.state == "ended":
            return None
        session.state = "paused"
        return session

    def move(self, session_id: str, target_room: str) -> Optional[ChannelSession]:
        """Move a session to a different room."""
        session = self._sessions.get(session_id)
        if session is None or session.state == "ended":
            return None
        session.room = target_room
        _log.debug("Moved session %s to room=%s", session_id, target_room)
        return session

    def end(self, session_id: str) -> bool:
        """End a session."""
        session = self._sessions.get(session_id)
        if session is None:
            return False
        session.state = "ended"
        return True

    def list_sessions(self) -> list[dict[str, Any]]:
        return [s.to_dict() for s in self._sessions.values() if s.state != "ended"]

    def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        session = self._sessions.get(session_id)
        return session.to_dict() if session else None


# ---------------------------------------------------------------------------
# Local stream gateway
# ---------------------------------------------------------------------------


def resolve_gateway_mode(channel_id: str, client_hint: Optional[str] = None) -> dict[str, Any]:
    """Embed-first gateway descriptor for a channel.

    Honest placeholder shape: the upstream streams page is launched/embedded
    as-is (ads and branding remain upstream).  HomeNook never extracts,
    downloads, proxies or relays the stream.
    """
    channel = get_channel(channel_id)
    if channel is None:
        return {"error": f"Unknown channel: {channel_id}"}
    effective_mode = (
        client_hint
        if client_hint in (MEDIA_MODE_AUDIO_FIRST, MEDIA_MODE_VIDEO, MEDIA_MODE_AUDIO_VIDEO)
        else channel["media_mode"]
    )
    return {
        "channel_id": channel["channel_id"],
        "gateway_mode": GATEWAY_MODE_EMBED,
        "media_mode": effective_mode,
        "playback": channel["playback"],
        "upstream_url": channel["upstream_url"],
        "launch_url": channel["upstream_url"],
        "embed": {"state": "upstream-page", "ads": "upstream ads/branding remain"},
        "extraction": False,
        "download": False,
        "relay": False,
        "policy_flags": channel["policy_flags"],
        "launcher_tile": channel["launcher_tile"],
    }


# ---------------------------------------------------------------------------
# Public service facade
# ---------------------------------------------------------------------------

_controller = SessionController()


def get_channel_service() -> _ChannelService:
    return _ChannelService(_controller)


class _ChannelService:
    """Combines adapter registry, session controller, and gateway into one service."""

    def __init__(self, controller: SessionController) -> None:
        self._ctrl = controller

    # --- channel list ----------------------------------------------------------

    def list_channels(self) -> list[dict[str, Any]]:
        return list_channels()

    def launcher_tiles(self) -> list[dict[str, Any]]:
        return launcher_tiles()

    def get_channel(self, channel_id: str) -> Optional[dict[str, Any]]:
        return get_channel(channel_id)

    # --- gateway ---------------------------------------------------------------

    def resolve_gateway(self, channel_id: str, client_hint: Optional[str] = None) -> dict[str, Any]:
        return resolve_gateway_mode(channel_id, client_hint)

    # --- session lifecycle -----------------------------------------------------

    def create_session(
        self, room: str, channel_id: str, device_id: Optional[str] = None
    ) -> Optional[dict[str, Any]]:
        if get_channel(channel_id) is None:
            return None
        return self._ctrl.create(room, channel_id, device_id).to_dict()

    def join_session(self, session_id: str, device_id: str) -> Optional[dict[str, Any]]:
        session = self._ctrl.join(session_id, device_id)
        return session.to_dict() if session else None

    def sync_session(self, session_id: str) -> Optional[dict[str, Any]]:
        return self._ctrl.sync(session_id)

    def resume_session(self, session_id: str) -> Optional[dict[str, Any]]:
        session = self._ctrl.resume(session_id)
        return session.to_dict() if session else None

    def pause_session(self, session_id: str) -> Optional[dict[str, Any]]:
        session = self._ctrl.pause(session_id)
        return session.to_dict() if session else None

    def end_session(self, session_id: str) -> bool:
        return self._ctrl.end(session_id)

    def move_session(self, session_id: str, target_room: str) -> Optional[dict[str, Any]]:
        session = self._ctrl.move(session_id, target_room)
        return session.to_dict() if session else None

    def list_sessions(self) -> list[dict[str, Any]]:
        return self._ctrl.list_sessions()

    def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        return self._ctrl.get_session(session_id)
