"""Google Drive dedupe + space reclaimer — Linux lane, read-only scan.

Mirrors local dedupe (dedupe_archive.py): scan / consolidate / restore,
dry-run default, canonical copy kept, redundant copies go to Drive trash
(30-day recoverable) with a shortcut/stub record + receipt, per-tranche
Fred tap, never permanent delete, never files owned by others, binder
audiences never merged.

This module implements SCAN + PLAN only. Consolidate/restore actions are
specified in docs/GOOGLE-DRIVE-DEDUPE.md and gated on Fred's per-tranche
tap plus rclone gdrive-dell auth (Setup Story in GOOGLE-DRIVE-MIRROR.md).
No trash/delete code path exists here by design.

Scan sources:
- rclone:  `rclone lsjson --recursive --hash gdrive-dell:` (once authed)
- json:    Drive API files.list export (connector), fields incl.
           id,name,size,md5Checksum,modifiedTime,owners,shared,trashed
"""
from __future__ import annotations
import argparse, collections, datetime, json, pathlib, subprocess, sys

MIN_BYTES_DEFAULT = 10_000_000  # 10MB tranche floor


def normalise_rclone(entries: list[dict]) -> list[dict]:
    """rclone lsjson -> common file records. Hashes dict may carry MD5."""
    out = []
    for e in entries:
        if e.get("IsDir"):
            continue
        hashes = e.get("Hashes") or {}
        out.append({
            "id": e.get("ID"), "name": e.get("Name"), "path": e.get("Path"),
            "size": int(e.get("Size") or 0),
            "md5Checksum": hashes.get("md5") or hashes.get("MD5"),
            "modifiedTime": e.get("ModTime"), "owned_by_me": True,
            "shared": False, "trashed": False,
        })
    return out


def normalise_api(files: list[dict], me: str = "hello@agentdigital.com.au") -> list[dict]:
    out = []
    for f in files:
        owners = [o.get("emailAddress") for o in f.get("owners") or []]
        out.append({
            "id": f.get("id"), "name": f.get("name"), "path": f.get("name"),
            "size": int(f.get("size") or 0),
            "quotaBytesUsed": int(f.get("quotaBytesUsed") or f.get("size") or 0),
            "md5Checksum": f.get("md5Checksum"),
            "modifiedTime": f.get("modifiedTime"),
            "owned_by_me": me in owners if owners else False,
            "shared": bool(f.get("shared")), "trashed": bool(f.get("trashed")),
            "mimeType": f.get("mimeType"),
        })
    return out


def group_duplicates(files: list[dict], min_bytes: int = MIN_BYTES_DEFAULT) -> list[dict]:
    """Owned, untrashed, md5+size identical groups >= min_bytes.

    Canonical = earliest modified, then shortest name (stable, explainable).
    Shared-by-me files are flagged: trashing a shared redundant copy is a
    per-file Fred decision, never automatic.
    """
    groups: dict[tuple, list[dict]] = collections.defaultdict(list)
    for f in files:
        if not f.get("owned_by_me") or f.get("trashed"):
            continue
        if f.get("md5Checksum") and f["size"] >= min_bytes:
            groups[(f["md5Checksum"], f["size"])].append(f)
    result = []
    for (md5, size), copies in groups.items():
        if len(copies) < 2:
            continue
        copies.sort(key=lambda c: (c.get("modifiedTime") or "", len(c.get("name") or "")))
        result.append({
            "md5": md5, "size": size, "copies": copies,
            "canonical": copies[0], "redundant": copies[1:],
            "reclaimable_bytes": size * (len(copies) - 1),
            "any_shared": any(c.get("shared") for c in copies[1:]),
        })
    result.sort(key=lambda g: -g["reclaimable_bytes"])
    return result


def plan_tranche(groups: list[dict], max_bytes: int = 2_000_000_000,
                 include_shared: bool = False) -> dict:
    """Largest-first tranche under a byte cap; shared redundant excluded
    unless Fred explicitly includes them. Plan only — executes nothing."""
    picked, total = [], 0
    for g in groups:
        if g["any_shared"] and not include_shared:
            continue
        if total + g["reclaimable_bytes"] > max_bytes and picked:
            continue
        picked.append(g)
        total += g["reclaimable_bytes"]
    return {"groups": len(picked), "redundant_copies": sum(len(g["redundant"]) for g in picked),
            "reclaimable_bytes": total, "dry_run": True,
            "action": "trash redundant copies (30-day recoverable) + stub record + receipt",
            "delete_policy": "never-permanent", "picked": picked}


def scan_rclone(remote: str = "gdrive-dell:") -> list[dict]:
    proc = subprocess.run(["rclone", "lsjson", "--recursive", "--hash", remote],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"rclone scan failed (auth?): {proc.stderr.strip()[-300:]}")
    return normalise_rclone(json.loads(proc.stdout or "[]"))


def report(files: list[dict], min_bytes: int = MIN_BYTES_DEFAULT) -> dict:
    groups = group_duplicates(files, min_bytes)
    return {
        "kind": "google-drive-dedupe-scan",
        "stamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
        "files_scanned": len(files),
        "owned_bytes": sum(f.get("quotaBytesUsed", f["size"]) for f in files if f.get("owned_by_me")),
        "min_bytes": min_bytes,
        "duplicate_groups": len(groups),
        "redundant_copies": sum(len(g["redundant"]) for g in groups),
        "reclaimable_bytes": sum(g["reclaimable_bytes"] for g in groups),
        "dry_run": True, "delete_policy": "never-permanent",
        "top_groups": [{
            "size": g["size"], "copies": len(g["copies"]),
            "reclaimable_bytes": g["reclaimable_bytes"], "any_shared": g["any_shared"],
            "names": [c["name"] for c in g["copies"]],
            "modified": [c.get("modifiedTime") for c in g["copies"]],
        } for g in groups[:20]],
        "tranche1_plan": {k: v for k, v in plan_tranche(groups).items() if k != "picked"},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--remote", default="gdrive-dell:")
    ap.add_argument("--from-json", help="Drive API files.list export JSON instead of rclone")
    ap.add_argument("--min-mb", type=float, default=10)
    ap.add_argument("--receipts", default=str(pathlib.Path.home() / "Vaults/User/shared/receipts"))
    a = ap.parse_args(argv)
    if a.from_json:
        data = json.loads(pathlib.Path(a.from_json).read_text())
        files = normalise_api(data.get("owned", data if isinstance(data, list) else []))
    else:
        files = scan_rclone(a.remote)
    rep = report(files, int(a.min_mb * 1_000_000))
    receipts = pathlib.Path(a.receipts)
    receipts.mkdir(parents=True, exist_ok=True)
    (receipts / f"{rep['stamp']}-google-drive-dedupe-scan.json").write_text(json.dumps(rep, indent=2))
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
