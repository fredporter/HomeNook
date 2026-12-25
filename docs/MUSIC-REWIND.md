# Music Rewind — narrowed lean-back channel

Revived 2026-12-25 per Fred's ALL tap, following
`docs/MTV-REBIRTH-YOUTUBE-STREAMING-AUDIT.md`. Neutral name only: no MTV
branding, logos, VJ interstitials or trade dress on any surface.

## What it is

- **Sheet-driven registry**: `config/music-rewind.toml` is the source of
  truth. Enabled `[[channels]]` entries are served; disabled entries stay
  visible on the sheet with their reason and are never served.
- **One channel**: `channel.rewind.music` "Music Rewind", embed/link to the
  official upstream stream. The pre-rename id `channel.rewind.mtv` still
  resolves as an alias so saved sessions/tiles do not break.
- **Embed-first playback**: gateway descriptor
  (`resolve_gateway_mode`) returns `gateway_mode: embed`, the upstream
  launch URL, and honest flags — `extraction/download/relay: false`,
  upstream ads and branding remain. There is no ad-free claim; the old
  `ad-free-experience` flag is stripped by the loader even if a sheet
  re-adds it.
- **Session controller**: existing per-room sessions
  (create/join/sync/pause/resume/move/end) unchanged; creating a session
  canonicalises legacy channel ids.
- **Launcher/Steam tile**: each channel carries a `launcher_tile`
  descriptor (`label`, `surface: steam-launcher`, `action: start-session`,
  `return: end-session-restores-focus`, `state: descriptor-ready`).
  Frontend/Steam-console wiring that renders the tile and plays the embed
  full-screen is the remaining surface work — backend descriptor and
  session lifecycle are ready for it.
- **Heart**: capability `music-rewind` when the sheet has enabled
  channels; `/media` lists the Music Rewind source plus a `music_rewind`
  block read from the sheet.

## Retired scope (do not revive without a fresh decision)

- yt-dlp-as-YouTube-app extraction, DVR, universal TV guide.
- Cartoon Rewind upstream: disabled on the sheet until its rights posture
  is reviewed the same way.
- Downloading/archiving third-party music videos, re-uploading, proxying
  or relaying streams to other households.

## Boundaries

Feeds belong to Feedmachine (it may poll channel sources later); playback
and sessions belong to HomeNook. Upstream remains source of truth.
