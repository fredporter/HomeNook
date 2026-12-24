# Dedupe Archive — Dell consolidates the home network

Fred vision, 2026-12-24: the Dell server consolidates duplicate files
across the home network. As it parses and archives data for binders it can
remove the duplicate from the source and reference it, saving space on
every device.

## Topology

- **Macs** retain iCloud-synced `~/Documents/` with vault doc content
  (user + shared). Editing surface stays Apple.
- **Dell** is always-on server, vault publishing source of truth, and
  public Beacon publisher of `~/Public/` mirror sites.
- **All devices** sync via three roots: `~/Documents/`,
  `~/Documents/Shared/`, `~/Public/`.
- **Dedupe archive** lives on Dell at
  `~/Vaults/User/shared/dedupe-archive/` (config sheet
  `config/dedupe-archive.toml`, $Variables).

## How consolidation works

1. `scan` registered roots, sha256 every file (no symlinks, stubs and
   hidden dirs skipped), group identical hashes.
2. `consolidate` is **dry-run by default** — report only.
3. With `--apply`, per duplicate group: copy canonical into the
   content-addressed store `objects/ab/cd/<sha256>`, verify hash,
   write reference stub, append receipt (`receipts.jsonl`), and only
   then remove the duplicate source. Any failure leaves source intact.
4. First copy (sorted path) is canonical and kept in place; later
   copies become stubs. `restore <sha256> <dest>` brings content back,
   hash-verified.

## Reference stub format

Markdown frontmatter, in place for `.md` sources, `<name>.ref.md`
alongside for other types:

    ---
    dedupe_archive: true
    archive_sha256: <hash>
    archive_bytes: <n>
    original_path: <path>
    canonical_path: <kept copy>
    archive_host: dell-mint
    ---

Binders reference the hash; Beacon/PublishSmith resolve stubs at
publish time so clean editions carry real content, not stubs.

## Safety gates before real files

- Pilot is sample duplicates only; no real user files removed.
- Per-root opt-in, Fred tap per root; iCloud roots need materialised
  files (dataless placeholders must never be hashed/removed).
- Nightly archive snapshot backup before first real consolidation.
- Cross-device removal happens on the device that owns the copy,
  receipted back to Dell — Dell never deletes remotely blind.

## Proof

`tests/test_dedupe_archive.py` — scan, dry-run no-op, apply
archive+stub+remove+restore. CLI:
`python3 -m uhome_server.dedupe_archive scan|consolidate|restore`.
