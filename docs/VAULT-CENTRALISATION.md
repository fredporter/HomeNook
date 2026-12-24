# Vault Centralisation — Dell Source of Truth

Fred direction 2026-12-24: clean up and centralise home-network vaults;
Dell-Mint is the always-on server and vault publishing source of truth.
Phase 1 is audit + plan only. No data moved or deleted. Companion:
`docs/VAULT-PUBLISHING.md` (publisher seed, parallel lane).

## Audit 2026-12-24 19:08 AEST

### Dell-Mint (linux, wizard, 135G free / 234G)
- `~/Documents/Vault` — empty MarkSmith seed (index/Memory/Sandbox, 0 files).
- `~/Documents/Binder` — 6 binder dirs, 0 files. `~/Documents/Shared` — 0 files.
- `~/Vault` — old-estate UnionFS-FUSE merged view, double-mounted, branches
  `~/Vaults/{User,DevStudio,Shared,Global,Code}` (all ~empty; User 60K holds
  new binders/shared/published seed). Legacy `DevStudio` symlink untouched.
- `~/Public` 411M — global-knowledge 411M, doc-sites, learning, assets;
  Funnel :10000 public webhost. Beacon :8495 serves global-knowledge (200).
- `~/Code/global-knowledge` 83f3714 clean, index 349. PublishSmith +
  wp-operations present. WordPress home :8486, verification :8496,
  heart :8488, rest_api :8498 — all tailnet-only except Funnel :10000.
- Vault-beacon :8499 documented but unit inactive at audit (seed lane).

### iMac (fredporter, 35Gi free / 228Gi, 83% full)
- iCloud Desktop & Documents ON, caught up 19:10. Vault/Binder/Shared are
  iCloud-backed: 6,395 Vault files are dataless placeholders — du lies
  (Vault 1.7M on disk, 6,481 files / 2,796 md logically).
- Central register `Vault/index/uid-register.tsv`: 1,010 rows + header,
  sha256 76036a24…, mtime 2026-12-21. Per-binder registers header-only stubs.
- Vault md per binder: fst 303, agent-digital-blog 305, baby-shark-live 169,
  aussie-rock-musical 88, agdm-trust 36, barrel-well 14. Demo/hello binders
  present (retire decision pending). Stale global-knowledge clone in Vault.
- Binder mirrors: 1,396 files. Shared: 1,538 files / 284 md. Public ~empty.
- global-knowledge 83f3714 clean (git-synced, not iCloud).

### MacBook (fredbook, online again, 117Gi free / 460Gi)
- Same iCloud Vault/Binder/Shared, materialised: Vault 115M, Binder 1.5G
  (agent-digital-blog 1.0G, fst 386M — media/binaries live in mirrors),
  Shared 275M (knowledge-corpus 271M). Public 6.0M (udo.guide/udo.place/
  editions/global-knowledge outputs).
- Register identical hash to iMac (76036a24…): iCloud convergence proven.
- Binder file counts slightly ahead of iMac (+4 fst, +4 baby-shark, +2
  barrel-well, +1 agdm, +1 blog, +3 aussie) — sync lag or local-only files,
  reconcile before migration. global-knowledge 83f3714 clean.

### Divergence summary
- Vault truth today = iCloud (MacBook materialised, iMac placeholders).
- Dell holds no vault data — only seeds. Publishing truth is split:
  Beacon/GK + WP + verification on Dell; udo.guide/place outputs on
  MacBook Public + PublishSmith contracts (udo.guide canonical,
  udo.place mirror, agentdigital.co graphics).
- Registers: central exact; per-binder stubs; binder.json refreshed 24 Dec.

## Target model

- **Dell canonical**: `~/Vaults/User/{binders,shared,published}` physical
  root (per VAULT-PUBLISHING.md), served read-only via Beacon tailnet-only.
  MarkSmith on Dell points at canonical roots. Dell publishes; Macs edit.
- **Macs mirror/edit**: iMac + MacBook keep working copies, sync to Dell
  over tailnet (rsync/Syncthing-class, checksum-verified). iCloud demoted
  to off-site backup of Mac copies, not the sync bus, once Dell is proven.
- **Sync direction**: Mac edit -> Dell canonical (push on save/session end);
  Dell -> Macs refresh (pull before edit). One writer per binder at a time;
  register writes only on Dell, Macs read-only register mirrors.
- **Conflict rules**: checksum manifest per binder; divergent file = keep
  both, `.conflict-<host>-<date>` suffix, librarian report, never silent
  overwrite. Register divergence halts migration of that binder.
- **Backup**: Dell canonical -> nightly snapshot (restic/borg-class) to
  second disk/USB + iCloud Mac copies retained until 2 clean restore
  proofs. Tomb/crypt capsule profiles for archival/encrypted sets.
- **Publishing**: Dell-only pipeline — clean edition (PublishSmith rules,
  personal:true fail-closed), signed receipt via verification portal
  :8496, Beacon tailnet preview, then udo.guide canonical / udo.space
  mirror deploy, WordPress home draft import. No Mac-side publishing.

## Migration steps (each gated on Fred tap)

1. Retire/keep UnionFS: plain `~/Vault` dir vs `~/Vaults/User` branch —
   Fred call; until then write via branch only.
2. Pilot binder (barrel-well, smallest): checksum manifest MacBook ->
   Dell, register reconciliation, MarkSmith Dell reads it, Beacon preview.
3. Remaining binders smallest-first; media-heavy mirrors (blog 1.0G,
   fst 386M) last, binaries stay out of git, manifest-tracked.
4. Shared + knowledge-corpus; demo/hello retire decision; stale Vault
   global-knowledge clone removal (git clone is canonical).
5. Cutover: Dell register writable, Macs mirror; iCloud to backup-only;
   vault-beacon :8499 enabled + heart capability verified.
6. Cleanup: empty Dell seed roots retired, old-estate Vault branches and
   DevStudio symlink decided, MacBook Public outputs archived to Dell.

Risks: iMac disk 83% full (materialising Vault there is not free);
iCloud placeholder reads during copy (use MacBook as source); UnionFS
double-mount; binder count drift above must reconcile first.
