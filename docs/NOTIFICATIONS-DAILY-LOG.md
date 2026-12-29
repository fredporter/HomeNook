# Notifications daily log — cleaned + summarised

Fred, 2026-12-24: "notifications and alerts to be cleaned and
summarised in daily log feeds."

## Shape
- Ingest: Gmail Notifications label + Promotions/Social/Updates/
  Forums categories. WordPress/Smart Plugin, FeedbackLink,
  Flicket/Promotix updates and billing/security alerts ride those
  labels and are recognised by sender/subject source patterns.
  Metadata + short snippet summary only; bodies never read.
- Dedupe by sender + subject pattern (dates/numbers/ids collapsed);
  worst severity in a group wins.
- Severity: `urgent` / `action` / `info` / `noise`; binder/topic tag
  per group (fst, baby-shark-live, barrel-well, agent-digital,
  general). Audiences tagged, never merged.
- Daily log: one markdown entry per day at
  `~/Vaults/User/shared/daily-log/YYYY-MM-DD-notifications.md`,
  frontmatter `personal: true` (fail-closed, excluded from published
  editions), counts, urgent first, noise collapsed to one line per
  sender. FeedMaster record via
  `feedmachine/notifications_feed.py` (`daily-log:notifications`).
- Summary: Apple Intelligence bridge first (iMac SnackMachine bridge
  `POST /op/summarise`, token from Linux age secret store),
  fail-closed to a deterministic extractive summary stated honestly
  in the entry (`summary_method`). No cloud fallback.

## Clean (gmail_reclaim integration)
A notification summarised into the daily log becomes clean-eligible:
archive/trash PLAN only, per-tranche Fred tap, 30-day recoverable,
receipt. Never clean urgent or unread-action items; show/legal
exclusions reuse `gmail_reclaim.exclusion`. No archive/trash/modify
code path in the tool (test-enforced).

## Hold
Work-notification hold until Jan 2027: the daily log is written
silently, no chat reports (`chat_report: false`).

## Tool
`src/uhome_server/notifications.py` + `tests/test_notifications.py`;
FeedMaster `feedmachine/notifications_feed.py` +
`tests/test_notifications_feed.py`.
CLI: `--from-json` metadata export, `--labels-json`, `--date`,
`--no-bridge`, `--write-log` (default print-only dry-run).

## Pilot 2026-12-24
40 recent notifications metadata (7 days, hello@agentdigital.com.au);
newest day 10 records -> 8 groups: 2 urgent, 1 action, 5 info.
Bridge returned 503 fail-closed (Apple Intelligence daily workflow
limit on the iMac), so the entry used the extractive summary and
says so. Clean plan: 5 groups / 6 messages eligible, 3 held
(2 urgent, 1 unread action). Nothing archived or trashed.
