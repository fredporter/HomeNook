# Google Drive Dedupe + Space Reclaimer — Linux lane

> Account (Fred, 2026-12-24): reclaim uses user Gmail fredporterpr@gmail.com only; hello@agentdigital.com.au removed from this scope. Verified Dell rclone gdrive-dell: 33 objects, 258MiB personal Drive — uDOS zips / My Mac / Archive-dev-feb-15 audited earlier are NOT in this account (they were hello-held); archives paused pending Fred decision on that account. Historical audit figures below remain as measured.

Fred, 2026-12-24: local dedupe reclaimed 3.84GB; run the same on Google
Drive via the Linux connections. Dell is the Google lane (Option A,
GOOGLE-DRIVE-MIRROR.md); this is its reclaimer sibling.

## Shape (mirrors local dedupe_archive)
- `scan` — owned files only, group by md5Checksum + size, >=10MB floor.
  Sources: `rclone lsjson --recursive --hash gdrive-dell:` once authed,
  or a Drive API files.list export (`--from-json`) via the connector.
- `plan` — largest-first tranche under a byte cap, dry-run always.
- `consolidate` (future, per-tranche Fred tap): canonical kept in place;
  redundant copy -> Drive trash (30-day recoverable, never permanent
  delete) + shortcut/stub record naming canonical id/path + receipt
  JSONL in Vault/index/receipts. Shared-by-me redundant copies are
  per-file decisions, excluded from automatic tranches.
- `restore` — untrash by receipt id within 30 days; after that the
  canonical copy is the recovery source (content identical by md5).

## Safety contract
- Dry-run default; no trash/delete code path in the scan tool.
- Never files owned by others (shared-with-me costs no quota anyway).
- Never permanent delete; trash only, 30-day window stated in receipt.
- Binder audiences never merged; personal paths fail-closed excluded.
- OAuth never handled by agent: rclone token reference only
  `snackbar://snackbar/google-drive/rclone-token`.
- Quota honesty: Drive files are the small slice; Gmail/Photos dominate
  total usage and need their own reclaimers (separate lanes).

## Auth gate
`gdrive-dell` rclone remote does not exist yet. Fred Setup Story is in
GOOGLE-DRIVE-MIRROR.md (rclone config, name gdrive-dell, browser Allow,
verify `rclone lsd gdrive-dell:`). Until then scans run from connector
exports; consolidate waits for auth + tranche tap.

## Tool
`src/uhome_server/drive_dedupe.py` + `tests/test_drive_dedupe.py`.
Scan receipt: `~/Vaults/User/shared/receipts/<stamp>-google-drive-dedupe-scan.json`.
