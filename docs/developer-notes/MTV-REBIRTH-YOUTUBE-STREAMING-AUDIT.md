# MTV-Rebirth / YouTube Channel Streaming Audit

Date: 2026-12-25 (Brisbane). Report-only at write time; implemented same day (see addendum).
Searched: Dell family repos + ARCHIVED-2026-12-24, vault binders, global-knowledge,
HomeNook docs; iMac search launched (results pending at write time — see caveats).

## Headline

There is no standalone "MTV-rebirth" spec document. The idea survives in two
places, both already inside HomeNook:

1. **Code (live): `channel.rewind.mtv` — "Music TV Rewind"** in
   `src/uhome_server/services/channel_service.py`, the uHOME-server local
   streaming channel ingestion lane (v2.0.7 Round A). Landed via
   `afe41f6` 2026-07-02 (homeauto/multimedia runtimes), restructured
   `2e4f0c0` 2026-07-08, formatted `2fa669d` 2026-11-24.
2. **Spec (draft): `docs/media-player/README.md`** (UDN-MEDIA-001, dated
   2026-04-21, last_updated 2026-05-20, 828 lines) — the "IWantMyMTV" OBF
   playlist sheet: 80s music videos by year segment, MTV-style VJ
   interstitials, "MTV Party Mode" Home Assistant scene.

Vault binders and global-knowledge: no MTV hits. Archive uCode3 holds an
identical copy of the media-player spec — nothing extra.

## What exists in code

`channel_service.py` (294 lines) + routes + tests (`test_channel_service.py`,
network-registry fixture):

- **Channel registry**: two hardcoded adapters —
  `channel.rewind.mtv` "Music TV Rewind" →
  `https://www.youtube.com/@MTVClassic/streams`, and
  `channel.rewind.cartoons` "Cartoon Rewind" →
  `https://www.youtube.com/@CartoonNetwork/streams`.
  Policy flags: `ad-free-experience`, `no-login-required`, `youtube-embed`.
- **Session controller**: per-room playback sessions (create/join/sync/
  pause/resume/move/end), in-memory only.
- **Stream gateway**: `resolve_gateway_mode` — passthrough/proxy-assisted
  descriptors, audio-first/video/audio-video modes. Baseline only;
  transcoded relay explicitly out of scope. It returns the upstream URL —
  no actual proxying, extraction or playback happens server-side.
- Boundary stated in-module: HomeNook owns local delivery orchestration,
  not channel ownership; upstream remains source of truth.

So the "channel" today is a registry entry + session bookkeeping + a URL
hand-off. The always-on lean-back experience is not built.

## What the spec wanted (UDN-MEDIA-001)

Subscription-free, local-first media hub; engines Jellyfin/Kodi/mpv/
yt-dlp/FFmpeg behind a playback router; unified catalog (SQLite) with
user-confirmed ownership/metadata; universal TV guide + DVR; YouTube via
yt-dlp+mpv replacing subscription apps; **OBF sheets** (Markdown playlist
format with segments, @ha triggers, @media/@delay directives) — the
IWantMyMTV sheet is the worked example. Success criteria all unchecked.

Note the tension: the spec's YouTube lane is yt-dlp extraction (ad-free by
construction), while the code's channel lane is YouTube embeds. Different
rights/ToS postures — see cautions.

## Steam / HomeNook fit (current)

- Steam is a **presentation/launcher** surface, not a streaming host:
  `steam-console` Big Picture mode (`steam -tenfoot`), UHOME-v1.5 spec,
  launcher API, revival sprint HN-03/HN-04 (media + Steam journey,
  controller navigation, exit-restores-focus). Dell Steam installed
  2026-12-24, first-run login is Fred's GUI step.
- Natural fit: a "Music TV Rewind" tile in the HomeNook/Steam-console
  launcher that starts a channel session and plays it full-screen
  (mpv or browser embed), controller back = end session. That is exactly
  the session controller's room/device model.
- Feedmachine fit: channel/playlist definitions as feeds — OBF sheets are
  Markdown, so a sheet is a binder doc; Feedmachine can poll channel
  sources (new uploads/streams) and emit FeedItems. Feeds belong to
  Feedmachine; playback/sessions belong to HomeNook.
- CogSocial fit: portable snack packaging of a channel definition
  (config-sheet.toml, drafts-only) — a shareable "channel card", not a
  player. Low priority.

## Rights / branding cautions

- **MTV is a Paramount trademark.** "Music TV Rewind" as an internal
  display name is lower-risk than "MTV Rebirth" as a product/channel name;
  do not ship public branding, logos, VJ interstitials or "I Want My MTV"
  trade dress. Rename before any public surface (udo.guide/space, Beacon).
  Suggested neutral name: "Rewind TV" / "Music Rewind".
- **YouTube embeds** of official channel streams are the sanctioned path;
  ads/branding remain YouTube's — the `ad-free-experience` policy flag is
  not achievable via embeds and should be dropped or reworded.
- **yt-dlp extraction** to bypass ads/subscriptions conflicts with
  YouTube ToS; keep it personal-use only, never a distributed feature,
  never proxy/redistribute streams to other households. The gateway must
  stay a local hand-off, not a relay.
- Music-video playlists of third-party uploads: linking/embedding only;
  no downloading/archiving into the vault, no re-uploading.

## Recommendation: revive, narrowed

Revive as a HomeNook lean-back channel feature, port nothing from archive
(the archive copy is identical):

1. Rename display/branding to neutral ("Music Rewind"); keep
   `channel.rewind.mtv` id internal or migrate to `channel.rewind.music`.
2. Make registry data-driven: channel definitions as Markdown/OBF sheets
   in the vault (sync-never-duplicate), parsed by HomeNook; Feedmachine
   polls sources for schedule/new-item FeedItems.
3. Playback: embed-first (official streams) in launcher/browser; mpv
   only for local/owned media. Drop the ad-free flag for embeds.
4. Wire session controller to launcher tile + Steam-console return path
   (HN-03/HN-04 acceptance: launch, play, back restores focus).
5. Retire: yt-dlp-as-YouTube-app framing in the spec, DVR/TV-guide scope
   creep, Cartoon Network upstream until rights posture is same-reviewed.

Effort: small-medium. The registry/session/gateway skeleton and tests
already exist; the work is sheet-driven registry, launcher tile, playback
surface, and honest policy flags.

## Caveats

- iMac full-text search was still running when this was written; Dell
  repos/archive/vault/global-knowledge were fully searched. MacBook
  offline. If the iMac sweep finds an older standalone spec, append it.
- Upstream handles (@MTVClassic, @CartoonNetwork streams pages) were not
  live-verified in this audit.

## iMac sweep addendum (2026-12-25)

iMac full-text search completed: only the same HomeNook
`channel_service.py` + media-player README, Electron framework binaries
(false positives), and agent-digital-blog vault docs (generic YouTube
mentions). No older standalone MTV-rebirth spec on iMac either.

## Implementation addendum (2026-12-25, Fred ALL tap)

Revived narrowed as **Music Rewind**: sheet-driven registry
(`config/music-rewind.toml`), `channel.rewind.music` with
`channel.rewind.mtv` alias, embed-first gateway with honest no-extraction/
no-download/no-relay flags and the ad-free flag dropped, Cartoon Rewind
disabled on-sheet pending rights review, launcher/Steam tile descriptors,
heart `music-rewind` capability + `/media` source. Detail:
`docs/MUSIC-REWIND.md`. Remaining: launcher/Steam-console tile rendering
and full-screen embed surface.
