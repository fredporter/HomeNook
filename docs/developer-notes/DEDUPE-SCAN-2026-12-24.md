# Dedupe scan — 2026-12-24 (dry-run)

Read-only hash scan. **No removals, no stubs, nothing archived.**

## Scope and method

- Dell (`dell-mint`): `~/Documents` (incl. `~/Documents/Shared`) + `~/Public`
- MacBook: materialised `~/Documents` (incl. `~/Documents/Shared`); iCloud dataless placeholders skipped, never hashed
- SHA-256 of file contents; hidden directories, `node_modules`, `__pycache__`, symlinks and zero-byte files excluded
- Saving estimate = keep one canonical copy per duplicate group, all other copies redundant (before stub overhead)
- Full per-file manifest stayed in `/tmp` on each host; this report aggregates only, no personal file paths

## Coverage

| Root | Files hashed | Bytes hashed |
|---|---:|---:|
| dell-documents | 1,275 | 19.1 MB |
| dell-shared | 1 | 3.4 MB |
| dell-public | 1,184 | 271.5 MB |
| macbook-documents | 9,975 | 18.9 GB |
| macbook-shared | 1,356 | 271.1 MB |
| **Total** | **13,791** | **19.4 GB** |

Skipped: 426 iCloud placeholders (MacBook), 24 zero-byte files, 0 read errors.

## Headline

- **2,057 duplicate groups**, 4,752 redundant copies
- **Estimated saving keeping one copy: 3.4 GB**
- Dell-internal duplicates: 39 groups, 62 redundant copies, 1.6 MB
- MacBook-internal duplicates: 295 groups, 2,860 redundant copies, 3.2 GB
- Cross-host groups (same content Dell + MacBook): 1,830; MacBook copies of content already on Dell total 168.9 MB
- Trivial small-file saving (<4 KB each): 1.5 MB — stub overhead would eat most of it; recommend a minimum-size threshold

## Where the redundant copies sit

Canonical priority assumed: Dell Public > Dell Shared > Dell Documents > MacBook Shared > MacBook Documents.

| Redundant root | Copies | Saving |
|---|---:|---:|
| macbook-documents | 4,042 | 3.2 GB |
| macbook-shared | 648 | 164.3 MB |
| dell-public | 10 | 1.5 MB |
| dell-documents | 52 | 120.8 KB |

## Saving by file type (top 15)

| Extension | Groups | Saving |
|---|---:|---:|
| .mov | 8 | 2.7 GB |
| .mp4 | 3 | 320.8 MB |
| .html | 628 | 162.9 MB |
| .pdf | 20 | 75.8 MB |
| .wav | 3 | 57.2 MB |
| .jpg | 67 | 45.8 MB |
| .ai | 7 | 29.7 MB |
| .png | 11 | 15.0 MB |
| .md | 1,152 | 9.2 MB |
| .csv | 22 | 5.6 MB |
| .docx | 5 | 1.9 MB |
| .xlsx | 44 | 1.6 MB |
| .jpeg | 2 | 1.5 MB |
| .swf | 9 | 1.4 MB |
| .tsv | 13 | 839.8 KB |

## Largest duplicate groups (top 25)

| SHA-256 (prefix) | Size each | Copies | Roots | Saving |
|---|---:|---:|---|---:|
| `ae7b705d4a25` | 1.0 GB | 3 | macbook-documents×3 | 2.1 GB |
| `467759e77be9` | 173.6 MB | 3 | macbook-documents×3 | 347.2 MB |
| `feff3455de3c` | 139.7 MB | 3 | macbook-documents×3 | 279.3 MB |
| `18b741c9a37c` | 165.4 MB | 2 | macbook-documents×2 | 165.4 MB |
| `e6ad22405146` | 25.9 MB | 3 | macbook-documents×3 | 51.9 MB |
| `7e49327e417f` | 39.3 MB | 2 | macbook-documents×2 | 39.3 MB |
| `fe9f11562cd5` | 18.6 MB | 3 | macbook-documents×3 | 37.1 MB |
| `1d3e58d73474` | 20.9 MB | 2 | macbook-documents×2 | 20.9 MB |
| `e7115dce1887` | 20.5 MB | 2 | macbook-documents×2 | 20.5 MB |
| `d92b5560eba0` | 3.6 MB | 6 | macbook-documents×6 | 18.0 MB |
| `53065794ab07` | 12.4 MB | 2 | macbook-documents×2 | 12.4 MB |
| `ee62a2e01f4a` | 10.0 MB | 2 | macbook-documents×2 | 10.0 MB |
| `5c0f948baf26` | 4.8 MB | 3 | macbook-documents×3 | 9.7 MB |
| `f516d64c8338` | 8.8 MB | 2 | macbook-documents×2 | 8.8 MB |
| `c9f810c28d1e` | 8.1 MB | 2 | macbook-documents×2 | 8.1 MB |
| `24d7c0b2ab20` | 3.4 MB | 3 | macbook-documents×3 | 6.8 MB |
| `9e940c27b990` | 5.6 MB | 2 | macbook-documents×2 | 5.6 MB |
| `bfdbe8daa0f0` | 5.5 MB | 2 | dell-public×1, macbook-shared×1 | 5.5 MB |
| `65dc43ada699` | 4.9 MB | 2 | macbook-documents×2 | 4.9 MB |
| `52e75fdab388` | 4.6 MB | 2 | macbook-documents×2 | 4.6 MB |
| `40ba70493e56` | 4.5 MB | 2 | dell-public×1, macbook-shared×1 | 4.5 MB |
| `7258fe677942` | 2.1 MB | 3 | macbook-documents×3 | 4.1 MB |
| `6d25ae87bdea` | 4.1 MB | 2 | macbook-documents×2 | 4.1 MB |
| `a036dff2093a` | 4.1 MB | 2 | macbook-documents×2 | 4.1 MB |
| `e4a7be80156d` | 3.8 MB | 2 | macbook-documents×2 | 3.8 MB |

## Interpretation and gates

- This is an upper bound: mirrored trees (Documents/Shared/Public sync) intentionally hold copies; consolidation must respect the sync topology, or sync will recreate removed copies.
- Real consolidation remains per-root Fred tap, archive snapshot backup first, iCloud placeholders never removed, cross-device removal executed on the owning device with receipt to Dell (see `DEDUPE-ARCHIVE.md`).
- Recommended first real pilot: largest groups only, minimum size threshold, one root, dry-run receipt reviewed before `--apply`.
