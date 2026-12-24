# Sync Topology — Documents / Shared / Public mirror sites

Fred vision, 2026-12-24: all devices on the home network sync via
`~/Documents/`, `~/Documents/Shared/` and `~/Public/` mirror sites.
Mac users retain iCloud-synced `~/Documents/` with vault doc content
(user and shared). Dell is the public beacon publisher of `/Public`.

## Model

| Root | Canonical | Dell role | Mac role | Exposure |
|---|---|---|---|---|
| `~/Documents` | iCloud (Macs) | mirror target | edit + iCloud sync | tailnet-only |
| `~/Documents/Shared` | iCloud (Macs) | mirror target | shared vault content | tailnet-only |
| `~/Public` | **dell-mint** | **publisher** (Beacon/Funnel :10000) | mirror-site staging | public Funnel |
| `~/Vaults/User` (Dell) | dell-mint | vault publishing source of truth | — | tailnet Beacon :8499 |

Direction: Documents/Shared flow Macs → iCloud → Dell mirror (checksum
verified, keep-both conflicts, never auto-delete). Public flows Dell
canonical → Beacon/Funnel publish with manifest receipt; Macs stage
mirror-site content into Public, Dell publishes. Personal content
(`personal: true`, `Personal/`, `private/`) is fail-closed: never
mirrored to Public, never published.

## Audit 2026-12-24 (read-only)

- **dell-mint**: Documents 13M/18 files (seed Binder/Vault/Shared),
  Shared empty seed, **Public 411M/2,510 files** (global-knowledge,
  doc-sites, learning, assets) served by public-webhost Funnel :10000.
- **freddy-imac**: Documents 7.9G/12,402 files (iCloud placeholders),
  Shared 1,538 files, Public near-empty (Drop Box + seeds).
- **macbook**: Documents 19G/12,686 files materialised, Shared
  275M/1,538 files, Public 6M/593 files (udo.guide, udo.place,
  global-knowledge, editions). iCloud Documents symlink verified.

## Scaffold (seed, no data moved)

- `config/sync-topology.toml` — config sheet, `$UPPER_SNAKE` variables,
  roots per host, direction, conflict/delete/personal policies.
- `src/uhome_server/sync_topology.py` — `sync_status()`,
  `mirror_manifest()` (personal fail-closed), `publish_mirror_receipt()`
  (manifest + sha256 receipt to vault `shared/receipts/`, no copying).
- Heart `GET /sync` + capabilities `sync-topology`, `mirror-publisher`:
  https://dell-mint.tailc7bdeb.ts.net:8488/sync (tailnet-only).
- First receipt 2026-12-24: 1,179 publishable Public files, 285MB,
  1,331 skipped (mostly `.git` internals in Public clones + private).

## Next, approval-gated

1. Documents/Shared mirror job Macs→Dell (rsync checksum, keep-both,
   receipt per run; Cronova shadow first).
2. Public staging flow: Mac Public → Dell Public review queue → publish.
3. Dedupe/archive lane: binder parse on Dell, source removal only with
   reference stub + Fred approval per binder.
4. Signed publish receipts via verification portal (:8496).
