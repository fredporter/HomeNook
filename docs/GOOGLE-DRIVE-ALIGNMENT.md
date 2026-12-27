# Google Drive Alignment — Documents format

> Account (Fred, 2026-12-24): reclaim uses user Gmail fredporterpr@gmail.com only; hello@agentdigital.com.au removed from this scope. Verified Dell rclone gdrive-dell: 33 objects, 258MiB personal Drive — uDOS zips / My Mac / Archive-dev-feb-15 audited earlier are NOT in this account (they were hello-held); archives paused pending Fred decision on that account. Historical audit figures below remain as measured.

Fred, 2026-12-24: Drive needs a good cleanup and aligning with the
iCloud/Documents format. Audit 2026-12-24 via Drive connector
(hello@agentdigital.com.au, owned files only): 54,015 items, 61.64GB.
No moves/trash in this lane; moves run per-tranche on Fred's tap.
Sibling docs: GOOGLE-DRIVE-MIRROR.md (Option A), GOOGLE-DRIVE-DEDUPE.md.

## Target format (Macs iCloud = Dell canonical = Drive)
```
Documents/            Dell ~/Vaults/User/     Drive My Mac/
  Vault/                binders/ (source)       Vault/
  Binder/<slug>/        binders/<slug>/         Binder/<slug>/  (6 slugs)
  Shared/               shared/                 Shared/
  Sandbox/              —                       Sandbox/  (seed pending, below)
  Public/ (~/Public)    published/              Public/
  Archive/              dedupe-archive/         Archived/ + Archive/ (root)
```
Six binders: fst, baby-shark-live, barrel-well, agdm-trust,
agent-digital-blog, aussie-rock-musical. Binder inboxes (FST Inbox,
BS Inbox, Marketing Inbox, BW Inbox) stay mirror/raw layer — daily
reports, exports, live Sheet links; Vault holds converted records.
One cloud per host role, never both syncing the same tree; rclone
mirror checksum/keep-both/receipts, personal fail-closed.

## Tree now (owned, top roots by size)
| Root | Size | Items | Map to |
|---|---:|---:|---|
| uDOS Code Development | 19.62GB | 165 | Archive (Pre April 2026 15.37GB = uDOS zip family, archive lane in flight; May 3.16GB, June 1.07GB) |
| My Mac | 19.55GB | 49,875 | **Already aligned** — see below |
| Musical | 6.82GB | 52 | Binder/aussie-rock-musical (Music Video 6.67GB) |
| v1-prompt-library | 4.32GB | 87 | Shared/knowledge-corpus (binder-aussie-musical 4.32GB) or Archive |
| Archive (shared) | 2.83GB | 1,129 | Archive — keep, already archive; shared, per-file care |
| Melbourne Opera (shared) | 1.96GB | 2 | Archive (single WP backup zip) |
| jose-training-fb-1080.mov (shared) | 1.24GB | 1 | Sandbox or Archive, Fred call |
| Developer | 1.15GB | 148 | Shared/Developer or Archive (WP themes/plugins/backups) |
| Music Beat SEO / 12 Sessions / Sara O'Connor (shared) | 0.90/0.89/0.83GB | 4/5/35 | Archive — client work, shared |
| Photos (shared) | 0.45GB | 32 | Shared or Archive |
| DV Live Prop V1.key | 0.40GB | 1 | Binder/fst |
| Administration | 0.30GB | 909 | Vault/agdm-trust or Shared/Admin |
| Lists | 0.05GB | 1,167 | Sandbox (exports) or Archive |
| Loose root files | 1.87GB | 195 roots (112 at My Drive root) | sort per binder/Sandbox below |
| Empty folders | — | 245 | Trash-candidate tranche |

### My Mac = Documents mirror, already aligned
Binder/ (1.59GB, all six slugs), Vault/ (5,557 items, 4MB — markdown),
Shared/ 0.28GB, Public/ 796 items, Agent Digital Blog 1.11GB,
FST Inbox 0.40GB, Marketing Inbox 0.40GB, BS Inbox 0.03GB,
BW Inbox, AGDM Trust, Archived/. The outlier inside it:
**Archive-dev-feb-15 15.70GB / 38,472 items** — dev snapshot, Archive
tranche, biggest single cleanup target after uDOS zips.
Missing at My Mac level: Sandbox/ (exists only as Vault/Sandbox).
Seed attempt 2026-12-24 via connector returned 400 — My Mac is a
Drive-for-Desktop sync root; seed Sandbox from the Mac
(~/Documents/Sandbox already exists locally) or via rclone once
gdrive-dell is authed. Do not create duplicate root Vault/Binder/
Shared/Public folders — that forks the tree.

## Move map (per-tranche Fred tap, ids/links preserved)
Moves within Drive keep file ids and sharing links; sharing itself is
inherited from the destination folder, so shared items (99 of 195 loose
roots; Archive/Melbourne Opera/client folders) move only after checking
destination sharing — never into a more-shared folder silently.
1. Musical -> My Mac/Binder/aussie-rock-musical/Musical (6.82GB)
2. v1-prompt-library -> My Mac/Shared/ (4.32GB)
3. Developer -> My Mac/Shared/Developer (1.15GB)
4. Administration -> My Mac/Shared/Administration (0.30GB)
5. Lists -> My Mac/Sandbox/Lists (0.05GB) once Sandbox seeded
6. Loose root show files (Footloose/ABBA/Baby Shark/FST sales, guest
   lists, proposals) -> matching Binder inbox (raw layer), audiences
   never merged; trust/dividend/super files -> Binder/agdm-trust;
   Untitled docs/sheets -> Sandbox for triage
7. Client/shared folders -> Archive/ (already root) or keep in place
   with Archive shortcut — Fred call per client

## Cleanup tranches, ordered
1. **uDOS zip family archive** (in flight) — keep newest in Drive,
   rest to Dell dedupe-archive hash-verified, then Drive trash.
   ~15GB+ prize.
2. **Duplicates** (GOOGLE-DRIVE-DEDUPE.md) — >=10MB 84 groups/4.21GB,
   tranche 1 2.0GB after rclone auth + tap.
3. **Archive-dev-feb-15** (15.70GB inside My Mac) — archive to Dell
   content-addressed, stub, trash; same shape as uDOS zips.
4. **Stale backups** — Melbourne Opera zip 1.96GB, Developer WP
   backups, *-archived.zip bundles 3.33GB: Dell archive + trash.
5. **Alignment moves** — move map above, largest first, sharing check
   per folder.
6. **Loose root sort** — 112 root items into Binder inboxes/Sandbox.
7. **Empty folders** — 245, trash (recoverable), receipt list first.
8. **Gmail/Photos reclaimers** — ~387GB of the 449GB quota is not
   Drive files; separate lanes, biggest quota prize.

## Auth gate
rclone `gdrive-dell` still pending Fred Setup Story
(GOOGLE-DRIVE-MIRROR.md). Connector audit/move/trash works today;
bulk archive download + mirror needs rclone auth.
