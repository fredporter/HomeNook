# Vault nightly snapshot + register guard

- Dell canonical: systemd user timer vault-snapshot.timer 02:30 daily, Persistent.
- Snapshot: ~/Vaults/Snapshots/vault-<stamp>.tar.gz + receipt.json sha256, retention 14.
- Roots: binders, published, shared/register, shared/receipts. Excludes 19G dedupe-archive.
- Register Dell-only guard refuses non-Dell hostname; Macs read/mirror only.
- Mirror verify: published _receipt.json checksums, vault_snapshot verify.
- First snapshot 2026-12-25 verified, mirrors 904 docs 0 mismatches.
