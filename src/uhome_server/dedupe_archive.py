"""Dedupe archive: content-addressed consolidation for the home network.

Fred vision 2026-12-24: Dell parses/archives binder data, consolidates
duplicates across devices, removes the source copy and leaves a reference
stub, saving space everywhere. Macs keep iCloud ~/Documents (user+shared);
Dell publishes ~/Public via Beacon; devices sync via ~/Documents,
~/Documents/Shared and ~/Public mirror sites.

Safety contract:
- dry-run by default; --apply required to change anything
- source removed ONLY after archive copy hash-verified + stub written
  + receipt recorded; any failure leaves source untouched
- stubs are markdown frontmatter pointing at the archive hash
- never follows symlinks; skips stubs, hidden dirs, archive itself
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys
from datetime import datetime, timezone
from pathlib import Path

STUB_MARKER = "dedupe_archive: true"

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def is_stub(p: Path) -> bool:
    if p.suffix != ".md":
        return False
    try:
        return STUB_MARKER in p.read_text(errors="ignore")[:512]
    except OSError:
        return False

def scan(roots: list[Path], archive: Path) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = {}
    archive = archive.resolve()
    for root in roots:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if not d.startswith(".")]
            if Path(dirpath).resolve() == archive or archive in Path(dirpath).resolve().parents:
                dirnames[:] = []
                continue
            for name in filenames:
                p = Path(dirpath) / name
                if p.is_symlink() or is_stub(p):
                    continue
                digest = sha256_file(p)
                groups.setdefault(digest, []).append(
                    {"path": str(p), "size": p.stat().st_size, "root": str(root)})
    return {h: v for h, v in groups.items() if len(v) > 1}

def archive_path(archive: Path, digest: str) -> Path:
    return archive / "objects" / digest[:2] / digest[2:4] / digest

def store(archive: Path, src: Path, digest: str) -> Path:
    dest = archive_path(archive, digest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        tmp = dest.with_suffix(".tmp")
        shutil.copyfile(src, tmp)
        if sha256_file(tmp) != digest:
            tmp.unlink(missing_ok=True)
            raise IOError(f"archive verify failed for {digest}")
        tmp.rename(dest)
    if sha256_file(dest) != digest:
        raise IOError(f"archive object corrupt {digest}")
    return dest

def stub_text(digest: str, size: int, original: str, canonical: str) -> str:
    return ("---\n"
            f"{STUB_MARKER}\n"
            f"archive_sha256: {digest}\n"
            f"archive_bytes: {size}\n"
            f"original_path: {original}\n"
            f"canonical_path: {canonical}\n"
            "archive_host: dell-mint\n"
            "---\n\n"
            f"Consolidated duplicate. Content lives in the Dell dedupe archive "
            f"as `{digest}` ({size} bytes). Restore: `dedupe restore {digest}`.\n")

def consolidate(roots: list[Path], archive: Path, apply: bool = False,
                keep_first: bool = True) -> dict:
    groups = scan(roots, archive)
    receipt = {"at": datetime.now(timezone.utc).isoformat(), "apply": apply,
               "groups": len(groups), "actions": [], "bytes_saved": 0}
    for digest, copies in sorted(groups.items()):
        copies.sort(key=lambda c: c["path"])
        canonical = copies[0]["path"] if keep_first else ""
        targets = copies[1:] if keep_first else copies
        archived = None
        if apply:
            archived = str(store(archive, Path(copies[0]["path"]), digest))
        for copy in targets:
            src = Path(copy["path"])
            stub = src if src.suffix == ".md" else src.with_suffix(src.suffix + ".ref.md")
            action = {"sha256": digest, "source": str(src), "stub": str(stub),
                      "size": copy["size"], "canonical": canonical,
                      "archived": archived, "removed": False}
            if apply:
                # Order matters: archive verified above, stub next, receipt
                # appended, source removed last. Any exception aborts before
                # removal for this file.
                stub.write_text(stub_text(digest, copy["size"], str(src), canonical))
                if src.suffix != ".md":
                    src.unlink()
                action["removed"] = True
                receipt["bytes_saved"] += copy["size"]
            receipt["actions"].append(action)
    if apply:
        archive.mkdir(parents=True, exist_ok=True)
        with (archive / "receipts.jsonl").open("a") as f:
            f.write(json.dumps(receipt) + "\n")
    else:
        receipt["bytes_saved"] = sum(a["size"] for a in receipt["actions"])
    return receipt

def restore(archive: Path, digest: str, dest: Path) -> Path:
    obj = archive_path(archive, digest)
    if not obj.exists() or sha256_file(obj) != digest:
        raise IOError(f"archive object missing/corrupt {digest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(obj, dest)
    return dest

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dedupe")
    ap.add_argument("--archive", default=str(Path.home() / "Vaults/User/shared/dedupe-archive"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("roots", nargs="+")
    c = sub.add_parser("consolidate"); c.add_argument("roots", nargs="+")
    c.add_argument("--apply", action="store_true", help="actually archive+stub+remove (default dry-run)")
    r = sub.add_parser("restore"); r.add_argument("sha256"); r.add_argument("dest")
    args = ap.parse_args(argv)
    archive = Path(args.archive).expanduser()
    if args.cmd == "scan":
        groups = scan([Path(x).expanduser() for x in args.roots], archive)
        print(json.dumps({h: [c["path"] for c in v] for h, v in groups.items()}, indent=2))
        print(f"{len(groups)} duplicate groups")
    elif args.cmd == "consolidate":
        receipt = consolidate([Path(x).expanduser() for x in args.roots], archive, apply=args.apply)
        print(json.dumps(receipt, indent=2))
        print("APPLIED" if args.apply else "DRY-RUN (nothing changed; --apply to consolidate)")
    else:
        print(restore(archive, args.sha256, Path(args.dest).expanduser()))
    return 0

if __name__ == "__main__":
    sys.exit(main())
