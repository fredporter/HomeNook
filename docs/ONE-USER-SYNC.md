# One-user home-network sync — Fred, 2026-12-29

No MarkSmith user auth yet (local WordPress login/user management planned),
so operate as **one user across the home network**: one vault, user
tasks/binders appear on all machines in Workflow.

## Topology

| Tree | Macs (agentdigital/wonderland) | everland (Linux) | Google Drive | Exposure |
|---|---|---|---|---|
| `Documents/Vault` | iCloud sync | mirror via tunnel rsync | mirror `My Drive/Vault` | tailnet |
| `Documents/Shared` | iCloud sync | mirror via tunnel rsync | mirror `My Drive/Shared` | tailnet |
| `Documents/Binder` | iCloud sync | mirror via tunnel rsync | **never** (originals) | tailnet |
| `~/Public` | mirror copy, local fallback serve | **canonical publisher**, Funnel :10000 | — | public via everland |

- Macs: iCloud Documents handles Vault/Shared/Binder between Macs.
- everland is the **Google handler**: `rclone copy` (checksum, no delete,
  dated `--backup-dir` conflicts) Vault→`gdrive-dell:Vault`,
  Shared→`gdrive-dell:Shared`. Drive is a mirror of the iCloud trees,
  not a second editor — one cloud per host role, never both syncing
  the same tree.
- Tunnels persist: LAN-direct first, Tailscale fallback (SSH mesh +
  Serve configs survive reboot; Funnel :10000 Public only).
- Public fallback: if everland is offline, Macs serve their mirrored
  `~/Public` tailnet-only (loopback static + Serve) for home reading;
  Macs do **not** host public content — public fallback is the cloud
  edition (GitHub Pages udo.guide/udo.place), everland resumes
  publishing on return. So yes, this works: Linux serves public,
  Macs are read-fallback, cloud is public-fallback.

## Binder originals rule (Fred, 2026-12-29)

- Originals live **inside their own binder**, one copy only:
  `Binder/<slug>/_originals/<uid>--<slug>.<ext>`.
- Originals sync on the home network (iCloud/tunnel) but **never to
  Google Drive or Public** (`_originals/`, `_archive/`, `_imports/`
  fail-closed excluded from Drive mirror).
- Filed layer is nuggets: `Binder/<slug>/nuggets/<uid>.md` — UID
  filename, frontmatter `uid/binder/original/sha256`, stripped content
  for publish/finalise. PublishSmith editions strip from nuggets only.
- Avoid multiple copies: exact-hash dedupe keeps one canonical copy
  (prefer `_originals/`), other copies move recoverably to Trash with
  receipt. `_imports/` is flat staging only: file = move into
  `_originals/` + nugget, never copy.

## Implementation

- `src/uhome_server/one_user_sync.py` — peer rsync legs (Vault/Shared/
  Binder pull, Public push), Drive mirror legs, receipt JSON to
  `~/Vaults/User/shared/receipts/`. Copy-only, no `--delete` anywhere,
  dry-run default, `--apply` hourly via `one-user-sync.timer`.
  Unreachable peer = queued leg, lands on wake.
- `src/uhome_server/binder_originals.py` — migration/dedupe above,
  dry-run default, receipt per run.
- First migration 2026-12-29: 53 root originals filed, 53 nuggets,
  149 duplicate copies (69MB) to Trash, receipt in shared/receipts.

## When WP auth lands

Per-user vaults split at the same seams: `Documents/Vault` becomes
per-user root, Drive mirror per user, Public stays publisher-canonical.
Nothing in this topology needs rework, only roots multiply.

## Stripped transport + compost (Fred, 2026-12-29)

Full Binder ~1.5G vs stripped nuggets+papertrail ~1.24M (archive 373K):
transport/backup is stripped only. `stripped_binder.py` builds per-binder
tar.gz (nuggets, operating md, _workflow, MANIFEST sha256), everland
`shared/backups/stripped-binders/`, mirrored Drive `Shared/stripped-binders`,
restore-proof verified. Originals reattach by UID+sha256 from home copies.

Nuggets are temporary in binders. `nugget_compost.py` retention sweep:
only finalised/published or >90d non-draft nuggets move to Linux compost
`shared/compost/<binder>/` tar.gz + UID manifest, stub left in place.
Drift guard: manifest verify + restore proof before stubbing; mismatch
aborts. First sweep 2026-12-29: 0 swept, 53 draft kept.

Nuggets local-tunnel-only (Fred, 2026-12-29): no Drive, no iCloud.
`nuggets/` excluded from Drive mirror and Mac rsync legs; stripped
archives stay on everland (Drive copy trashed, --drive off by default);
Macs read nuggets via tunnel/MarkSmith only. Compost monitor:
`compost_monitor` per-binder space/compress/WIP report in
shared/reports/, destroy select per binder keeps WIP.

Compost rules: archives named <binder>--<datetime>--v<N>--<hash8>.tar.gz;
hash duplicates keep one reference, duplicates to Trash; per binder+kind
keep session latest + one previous only, older to Trash; text diff of
manifests beside latest as .diff.txt. `compost_rules --apply`, receipted.
