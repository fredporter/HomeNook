# uCoreGoo Review — MarkSmith Google Plugin for Linux (2026-12-24)

## What the concept was
Archived `fredporter/uCoreGoo`: optional Google Workspace plugin, no credential,
no OAuth, no mailbox/calendar reads, no Drive writes. Implemented: editor links
(docs.google.com built locally), DreamBeans briefing over supplied snapshot,
local Drive/Vault record boundary. Simulated without key: Gemini, Gems,
grounded search, Imagen, Notebook. OAuth delegated to Connections/Secret Store.

## Current Dell state (verified 2026-12-24)
- Chrome 159 + Muse extension, Firefox 162 (FeedMaster newsgroups)
- rclone 1.60 installed (no remote configured in this review)
- Thunderbird NOT installed; no google-drive-ocamlfuse/insync
- Gmail/Calendar/Drive/Docs already connected via Muse connectors (3 accounts)
- FeedMaster NNTP parser live; SnackMachine age store for secrets; heart/sync
  topology: Documents/Shared iCloud Macs canonical, Public Dell publisher

## What still fits
- Editor links + capability contract (state/reason/remedy) — perfect MarkSmith surface
- No-credential plugin, secrets in SnackMachine store, fail-closed simulated mode
- DreamBeans snapshot briefing fits Cronova/Wizard reports
- Drive boundary records fit dedupe-archive reference stubs

## Recommended architecture: Google as Dell's iCloud-equivalent, not a second vault
Principle: one cloud per host role. Macs = iCloud Documents. Dell = Google
mirror for Documents/Shared only; Dell remains canonical for Public/vault
publishing. Never both clouds syncing same tree (conflict/duplicate factory).

1. Drive sync: rclone (already installed, pinned in Depot) bisync/mirror
   ~/Documents + ~/Documents/Shared <-> Drive folder, checksum, keep-both,
   personal fail-closed, receipt per run via Cronova. No proprietary client.
2. Docs web apps: MarkSmith editor_links surface opens Docs/Sheets in Chrome
   app window; markdown remains source of truth, Docs is editing view/export.
3. Thunderbird: install from Mint repo, profile for Gmail IMAP (app password
   in age store) + NNTP newsgroups feeding FeedMaster parser; local-first
   mail cache, cloud Gmail remains label/fallback per standing rule.
4. Gmail: connector for Agent Digital tagging/reporting; Thunderbird for
   Fred's local reading on Dell. No draft automation change.
5. Plugin revival: new MarkSmith google surface reusing uCoreGoo contract,
   not unarchiving wholesale; Gemini/Imagen only if Fred wants, key in store.

## Risks
- Drive quota/conflicts if Macs also Drive-sync same folders: forbid.
- rclone bisync data loss if misconfigured: mirror-first, dry-run, receipts.
- Google account lock = Dell cloud down: local canonical copies remain.
- Privacy: personal/vault private never to Drive; checker gate before sync.
- Thunderbird profile bloat/IMAP vs Gmail labels divergence.

## Decision options
A. Revive as MarkSmith Google surface + rclone mirror + Thunderbird (recommended)
B. Drive mirror only, skip Thunderbird/plugin
C. Stay connector-only, no Dell Google sync
