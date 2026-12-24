# Google Drive Mirror — Dell Google Lane (Option A)

Fred approved Option A 2026-12-24: Google is Dell's iCloud-equivalent.
Macs keep iCloud `~/Documents`; Dell mirrors `~/Documents` +
`~/Documents/Shared` to Google Drive. One cloud per host role, never both
syncing the same tree. Dell stays canonical for Public/vault publishing.

## Safety contract
- Mirror-first one-way `rclone copy`, checksum, **dry-run default**
- Keep-both conflicts via dated `--backup-dir`; **no `--delete` ever**
- Personal fail-closed: `Personal/`, `private/`, `personal/` excluded
- Receipt JSON per run in vault `shared/receipts/`
- systemd timer installed **disabled** until auth proven + Fred tap
- OAuth credentials never handled by agent; token reference only:
  `snackbar://snackbar/google-drive/rclone-token`

## Setup Story (Fred, browser step)
1. On Dell open Terminal, run exactly: `rclone config`
2. Choose `n` new remote, name exactly: `gdrive-dell`
3. Storage type: choose Google Drive (`drive`)
4. Leave client_id/secret blank, scope choose full access or files-only
   (files-only preferred), root folder blank
5. Advanced config: `n`. Auto config: `y` — browser opens, sign in with
   the Google account for the Dell lane, Allow
6. Shared drive: `n`. Confirm `y`, quit `q`
7. Verify: `rclone lsd gdrive-dell:` lists Drive folders
8. Tell Agent Digital "drive auth done" — dry-run proof, then timer tap

## Commands
Dry-run: `python3 -m uhome_server.google_drive_mirror --local ~/Documents --remote gdrive-dell:uDOS-Dell-Mirror/Documents`
Apply (Fred tap): add `--apply`

## Units
`deploy/google-drive-mirror.{service,timer}` — copy to
`~/.config/systemd/user/`, timer stays disabled until auth + proof.
