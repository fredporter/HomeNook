"""Stripped binder transport/backup (Fred, 2026-12-29).

Assessment: full Binder is ~1.5G (originals/media); stripped layer
(nuggets + operating markdown + papertrail) is ~1.4M — ~1000x smaller.
Best transport/backup is therefore nuggets+papertrail only: originals
stay in-binder on the home network, stripped archive travels anywhere
(Drive, email, USB) and restores the binder's knowledge layer; originals
reattach by UID+sha256 from any home copy.

Archive: per-binder tar.gz of nuggets/, *.md, _workflow/ (md/tsv),
binder.json + MANIFEST.json (sha256 per file) + papertrail receipts.
Stored everland ~/Vaults/User/shared/backups/stripped-binders/<stamp>/,
mirrored rclone copy to Drive Shared/stripped-binders (no delete),
keep newest 14 local sets. Restore proof: extract + verify hashes.
Dry-run default; --apply builds + mirrors.
"""
from __future__ import annotations
import argparse, datetime, hashlib, io, json, pathlib, subprocess, sys, tarfile

HOME = pathlib.Path.home()
BINDER_ROOT = HOME / "Documents/Binder"
BACKUPS = HOME / "Vaults/User/shared/backups/stripped-binders"
RECEIPTS = HOME / "Vaults/User/shared/receipts"
KEEP = 14


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stripped_files(binder: pathlib.Path) -> list[pathlib.Path]:
    out = []
    for p in sorted(binder.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(binder)
        if any(part in ("_originals", "_archive", "_imports", "_contacts")
               for part in rel.parts):
            continue
        if p.suffix == ".md" or p.name in ("binder.json",) or \
                (rel.parts[0] == "_workflow" and p.suffix in (".md", ".tsv", ".json")):
            out.append(p)
    return out


def build(binder: pathlib.Path, dest: pathlib.Path) -> dict:
    files = stripped_files(binder)
    manifest = []
    with tarfile.open(dest, "w:gz") as tar:
        for p in files:
            data = p.read_bytes()
            rel = str(p.relative_to(binder))
            manifest.append({"path": rel, "sha256": sha256_bytes(data),
                             "bytes": len(data)})
            info = tarfile.TarInfo(f"{binder.name}/{rel}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        m = json.dumps({"binder": binder.name, "files": manifest}, indent=2).encode()
        info = tarfile.TarInfo(f"{binder.name}/MANIFEST.json")
        info.size = len(m)
        tar.addfile(info, io.BytesIO(m))
    return {"binder": binder.name, "files": len(files),
            "archive": dest.name, "bytes": dest.stat().st_size,
            "sha256": sha256_bytes(dest.read_bytes())}


def verify(archive: pathlib.Path) -> bool:
    with tarfile.open(archive, "r:gz") as tar:
        names = tar.getnames()
        man = json.loads(tar.extractfile(
            [n for n in names if n.endswith("MANIFEST.json")][0]).read())
        for entry in man["files"]:
            data = tar.extractfile(f"{man['binder']}/{entry['path']}").read()
            if sha256_bytes(data) != entry["sha256"]:
                return False
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--drive", action="store_true", help="OFF by default: nuggets local-only, no cloud")
    a = ap.parse_args(argv)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    binders = sorted(p for p in BINDER_ROOT.iterdir() if p.is_dir())
    plan = [{"binder": b.name, "stripped_files": len(stripped_files(b)),
             "stripped_bytes": sum(p.stat().st_size for p in stripped_files(b))}
            for b in binders]
    receipt = {"kind": "stripped-binder-archive", "stamp": stamp,
               "dry_run": not a.apply, "plan": plan,
               "stripped_total_bytes": sum(p["stripped_bytes"] for p in plan)}
    if a.apply:
        dest_dir = BACKUPS / stamp
        dest_dir.mkdir(parents=True, exist_ok=True)
        built = [build(b, dest_dir / f"{b.name}-stripped.tar.gz") for b in binders]
        receipt["built"] = built
        receipt["restore_proof"] = all(verify(dest_dir / x["archive"]) for x in built)
        receipt["archive_total_bytes"] = sum(x["bytes"] for x in built)
        if a.drive:
            proc = subprocess.run(
                ["rclone", "copy", str(dest_dir),
                 f"gdrive-dell:Shared/stripped-binders/{stamp}", "--checksum"],
                capture_output=True, text=True, timeout=1800)
            receipt["drive_mirror_exit"] = proc.returncode
            receipt["drive_tail"] = (proc.stdout + proc.stderr)[-300:]
        sets = sorted(p for p in BACKUPS.iterdir() if p.is_dir())
        receipt["local_sets_kept"] = [p.name for p in sets[-KEEP:]]
        # older sets are left in place (never auto-delete); listed for Fred
        receipt["local_sets_over_keep"] = [p.name for p in sets[:-KEEP]] if len(sets) > KEEP else []
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    (RECEIPTS / f"{stamp}-stripped-binder.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
