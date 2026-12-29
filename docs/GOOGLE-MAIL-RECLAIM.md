# Gmail Reclaim — Linux lane, metadata-only scan + plan

> Account (Fred, 2026-12-24): reclaim uses user Gmail fredporterpr@gmail.com only; hello@agentdigital.com.au removed from this scope. Verified Dell rclone gdrive-dell: 33 objects, 258MiB personal Drive — uDOS zips / My Mac / Archive-dev-feb-15 audited earlier are NOT in this account (they were hello-held); archives paused pending Fred decision on that account. Historical audit figures below remain as measured.

Fred, 2026-12-24: Drive dedupe built; Gmail/Photos are the big quota
slice (~387GB of 449GB; Gmail est. 90–110GB, Photos ~280GB). This is
the Gmail sibling of GOOGLE-DRIVE-DEDUPE.md. Photos needs Takeout
(separate lane; Photos API cannot export the full library).

## Shape (mirrors drive_dedupe)
- `scan` — metadata only: id/thread, sizeEstimate, labels, date,
  From, attachment part metadata (filename/mime/size/hash when an
  export carries it). Snippets and bodies are dropped in normalise()
  and never read, stored or reported.
- `plan` — largest-first tranche under a byte cap, dry-run always,
  single binder audience per pick (audiences never merged).
- Consolidate (future, per-tranche Fred tap): archive attachments to
  the Dell dedupe store hash-verified, then trash the message
  (30-day recoverable, never permanent delete) + receipt JSONL in
  Vault receipts. No trash/delete/modify code path in the scan tool.

## Tranches
1. `large_attachments` — >=5MB messages (audit: 3,834 msgs, ~40GB).
   Archive-to-Dell then trash. Plain metadata exports carry no
   attachment parts, so sizeEstimate is the honest proxy until an
   export with part metadata (Thunderbird/mbox) is used; the report
   states `attachment_metadata_present`.
2. `self_sent_duplicates` — same attachment (hash when present, else
   filename+size) across 2+ messages incl. a self-sent copy; keep
   earliest, hash-verify before any trash.
3. `category_sweep` — Social/Promotions/Updates/Forums older than
   1 year, IMPORTANT excluded.
4. `trash_spam` — already trashed/spam; emptying is permanent and
   Fred-tap only, never automated.

## Safety contract
- Dry-run default; scan/plan only.
- Show/legal labels excluded from automatic tranches: FST,
  BABYSHARK, PARTNER, TASKED, MEDIAPR, MARKETING; starred excluded.
- Binder audiences tagged and reported separately, never merged.
- Never permanent delete; trash only with the 30-day window in the
  receipt. Work-notification hold honoured: metadata only, no
  bodies, no tagging/drafting/archiving by this tool.

## Tool
`src/uhome_server/gmail_reclaim.py` + `tests/test_gmail_reclaim.py`.
Input: `--from-json` metadata export, `--labels-json` labels export,
`--own-address`, `--min-mb`, `--older-days`.
Scan receipt: `~/Vaults/User/shared/receipts/<stamp>-gmail-reclaim-scan.json`.

## Conversation -> contact mapping + centralised records (2026-12-24)
Fred: reclaim also maps/summarises old conversations to contacts and
centralises user contact records by topic/binder/all.
Tool: `src/uhome_server/gmail_contacts.py` + tests, plan/render only.
1. Map: threads -> participants, org/domain, labels, binder/topic
   (label first, subject hint second, general), first/last, counts,
   bytes. Metadata first.
2. Summarise per contact/topic via Apple Intelligence iMac SnackMachine
   bridge (`POST /op/summarise`, Serve 8490, bearer injected from
   Secret Store). Fail-closed, no cloud fallback. Nuggets markdown
   frontmatter v2 `personal: true`, thread ids referenced, bodies
   never copied wholesale.
3. Centralise: Google Contacts-first (hello@agentdigital.com.au,
   dedupe by email, create/update only, never delete), then Vault
   views rendered from one record set: per-binder
   `CONTACTS-centralised.md`, topic views, Fred-only
   `shared/contacts/ALL-CONTACTS.md` (Dell ~/Vaults/User canonical).
   Binder audiences never merge in binder views.
4. Reclaim gate: thread eligible only when summarised + contact
   centralised + attachments archived hash-verified; trash
   recoverable, per-tranche Fred tap, show/legal exclusions hold.

Pilot 2026-12-24 (dry-run, no Contacts writes, no trash): 25 messages
older than 2y / 20 threads / 25 contacts, all general binder in this
oldest sample; Google Contacts diff vs first 100 of 988 contacts =
25 create (full export needed before any write tranche). Summaries
0/25: bridge fail-closed 503, Apple Intelligence daily workflow
limit reached on iMac — nuggets rendered pending, retry next day.
Plan + views + nuggets: Dell
`~/Vaults/User/shared/receipts/gmail-contact-pilot-20261224/`.
Reclaim eligible 0/20 until summary + centralise + archive proofs.
