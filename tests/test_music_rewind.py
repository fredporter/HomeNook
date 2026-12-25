"""Music Rewind narrowed revival: sheet registry, alias, embed gateway, tile."""
from pathlib import Path

from uhome_server.services.channel_service import (
    GATEWAY_MODE_EMBED, launcher_tiles, load_registry, resolve_gateway_mode,
)

SHEET = Path(__file__).resolve().parents[1] / "config" / "music-rewind.toml"


def test_sheet_registry_enabled_only_and_no_ad_free():
    channels = load_registry(SHEET)
    assert [c.channel_id for c in channels] == ["channel.rewind.music"]
    assert channels[0].display_name == "Music Rewind"
    assert "ad-free-experience" not in channels[0].policy_flags
    assert "upstream-ads-remain" in channels[0].policy_flags


def test_gateway_embed_first_honest_flags():
    g = resolve_gateway_mode("channel.rewind.mtv")  # legacy alias
    assert g["channel_id"] == "channel.rewind.music"
    assert g["gateway_mode"] == GATEWAY_MODE_EMBED
    assert g["extraction"] is False and g["download"] is False and g["relay"] is False
    assert g["embed"]["ads"] == "upstream ads/branding remain"


def test_launcher_tile_descriptor():
    tiles = launcher_tiles()
    assert tiles and tiles[0]["label"] == "Music Rewind"
    assert tiles[0]["action"] == "start-session"
    assert tiles[0]["return"] == "end-session-restores-focus"


def test_sheet_strips_ad_free_flag(tmp_path):
    sheet = tmp_path / "sheet.toml"
    sheet.write_text(
        '[[channels]]\nid="channel.x"\ndisplay_name="X"\n'
        'upstream_url="https://example.invalid/"\n'
        'policy_flags=["ad-free-experience", "youtube-embed"]\n')
    channels = load_registry(sheet)
    assert channels[0].policy_flags == ["youtube-embed"]
