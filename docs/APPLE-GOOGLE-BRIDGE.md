# Apple <-> Google Bridge via Mint Server (2026-12-24)

Fred idea: Dell/Mint is the missing link syncing Apple contacts,
reminders and docs to Google — one cloud per host role (Macs iCloud,
Dell Google), Mint normalises in the middle. Seed is dry-run only;
no real account reads/writes in this scaffold.

## Existing pieces
- SnackMachine collections/Messages + sync rules (Apple PIM surface, Mac side)
- iMac SnackMachine bridge + AI Shortcuts (tailnet, token, fail-closed)
- Google Contacts/Tasks/Docs/Drive/Gmail connectors (Muse, 3 accounts)
- FeedMaster NNTP/relay, rest_api snacks, age secret store on Dell
- Sync topology: Documents/Shared iCloud Macs, Public Dell publisher

## Standards / routes assessed
- Contacts: vCard 3/4 <-> Google People API shape. Apple route: iMac
  export/bridge first (no iCloud password on Dell); iCloud CardDAV
  (app-specific password in Secret Store) as later option. Google
  CardDAV exists but People API is richer; CardDAV simpler, lossier.
- Reminders: ICS VTODO <-> Google Tasks shape. iCloud CalDAV carries
  VTODO; Google CalDAV does NOT expose Tasks (Tasks API only) — bridge
  must translate, cannot just proxy CalDAV. Due/status/notes map;
  recurrence/location/attachments lossy, flagged in plan.
- Docs: markdown vault <-> Drive text/markdown (rclone mirror lane,
  uCoreGoo review Option A); Google Docs is editing view, markdown
  remains source of truth. No Docs-native round-trip of vault files.

## Seed built
- `src/uhome_server/apple_google_bridge.py`: vCard/VTODO/markdown
  parsers, People/Tasks/Drive transforms, `plan_sync` dry-run planner
- `config/apple-google-bridge.toml`: config sheet, $UPPER_SNAKE,
  credential `snackbar://` references only
- `tests/test_apple_google_bridge.py`: fixtures, personal fail-closed,
  keep-both conflict, receipt hash

## Safety contract
Dry-run default; personal:true/CATEGORIES:personal skipped fail-closed;
conflict keep-both (never overwrite either side); receipt per plan;
credentials only via SnackMachine Secret Store references; real lane enable
needs Fred per-lane tap (contacts, reminders, docs separately), pilot
one small list/folder first, verify counts both sides, rollback = stop
lane (no deletes either side by bridge).

## Gaps / next
1. iMac export op (Contacts/Reminders via Shortcuts/EventKit helper)
   feeding Dell spool over tailnet, like /feeds.
2. Google write client behind rest_api snack, OAuth/app-password in store.
3. Identity matching beyond UID (email/phone) with Fred review queue.
4. Cronova shadow job: daily dry-run plan receipt, alert on conflicts.
