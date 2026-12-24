# Vault Publishing — Dell Source of Truth

Fred direction 2026-12-24: Dell-Mint is the always-on server and vault
publishing source of truth. MacBook/iMac are clients/workstations that sync
to Dell; they do not publish independently.

## Layout (canonical `~/Vault` view, physical `~/Vaults/User`)

`~/Vault` is a UnionFS merged view (branches `~/Vaults/{User,DevStudio,Shared,Global,Code}`,
double-mounted by old estate; direct writes denied). Canonical physical root is the
copy-on-write branch `~/Vaults/User`, visible immediately as `~/Vault/{binders,shared,published}`.
Retiring UnionFS to make `~/Vault` a plain directory is a Fred call, not done here.

- `binders/` — source binders, never served raw
- `shared/` — shared material; `shared/receipts/` publish receipts
- `published/` — clean editions only, Beacon read-only, tailnet-only
  https://dell-mint.tailc7bdeb.ts.net:8499/

Separate and **not** canonical: `~/Documents/Vault` is the empty MarkSmith
seed (index/Memory/Sandbox). The legacy `~/Vault/DevStudio` symlink is
untouched pending Fred's retire call. No real vault data has migrated yet;
migration is binder-by-binder with Fred approval.

## Pipeline seed

Config sheet: `config/vault-publishing.toml` ($Variables, env overrides).

    PYTHONPATH=src python3 -m uhome_server.vault_publisher init
    PYTHONPATH=src python3 -m uhome_server.vault_publisher publish <slug>
    PYTHONPATH=src python3 -m uhome_server.vault_publisher status

Publish strips `<!-- scaffold -->` blocks, fail-closed skips
`personal: true` documents, writes `_receipt.json` beside the edition and a
timestamped receipt in `shared/receipts/`. No auto-publish: explicit operator
run per binder. Heart advertises `vault-publisher` capability.

Beacon: systemd user unit `vault-beacon.service` serves `~/Vault/published`
loopback 8499; Tailscale Serve exposes it tailnet-only (never Funnel).

## Next (approval-gated)

1. Migrate first real binder from MacBook/iMac with register reconciliation.
2. Signed publish receipts via verification portal (:8496) for udo.guide/udo.space.
3. WordPress home (:8486) draft import from published editions (draft-only).
