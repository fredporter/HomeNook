"""Sync topology + mirror-site publisher seed.

Fred vision 2026-12-24: ~/Documents + ~/Documents/Shared + ~/Public mirror
sites on all devices; Dell canonical publisher of /Public via Beacon/Funnel;
Macs iCloud Documents canonical for vault user+shared, Dell mirrors.
Seed only: status + scan/manifest/receipt. No data moves, no deletes,
personal: true fail-closed.
"""
from __future__ import annotations
import hashlib, json, os, re, tomllib
from datetime import datetime, timezone
from pathlib import Path

SHEET = Path(__file__).resolve().parents[2] / "config" / "sync-topology.toml"
PERSONAL_RE = re.compile(r"^personal:\s*true", re.M)
SKIP_DIRS = {"Personal", "private", ".git", "__pycache__"}

def load_sheet(path=SHEET):
    raw = tomllib.loads(Path(path).read_text())
    variables = {"HOME": str(Path.home()), **raw.get("variables", {})}
    def sub(v):
        if isinstance(v, str):
            for k, val in variables.items():
                v = v.replace("${"+k+"}", str(val)).replace("$"+k, str(val))
            return os.path.expandvars(v)
        if isinstance(v, list): return [sub(x) for x in v]
        if isinstance(v, dict): return {k: sub(x) for k, x in v.items()}
        return v
    return sub(raw)

def _root_stats(p: Path, cap=20000):
    if not p.exists(): return {"exists": False, "files": 0, "bytes": 0}
    files = size = 0
    for f in p.rglob("*"):
        if files >= cap: break
        if f.is_file() and not f.is_symlink():
            files += 1
            try: size += f.stat().st_size
            except OSError: pass
    return {"exists": True, "files": files, "bytes": size, "capped": files >= cap}

def sync_status():
    cfg = load_sheet(); home = Path.home()
    roots = {name: {"path": str(home / rel), **_root_stats(home / rel)}
             for name, rel in [("documents","Documents"),("shared","Documents/Shared"),("public","Public")]}
    return {"model": cfg["topology"]["model"],
            "source_of_truth": {"public": cfg["topology"]["source_of_truth_public"],
                                "documents": cfg["topology"]["source_of_truth_documents"]},
            "conflict_policy": cfg["topology"]["conflict_policy"],
            "delete_policy": cfg["topology"]["delete_policy"],
            "hosts": cfg["hosts"], "roots": roots,
            "public_url": cfg["hosts"][0]["public_url"]}

def mirror_manifest(public=None):
    """Scan ~/Public for publishable mirror-site files; personal fail-closed."""
    public = Path(public or Path.home() / "Public")
    entries, skipped = [], []
    for f in sorted(public.rglob("*")):
        if not f.is_file() or f.is_symlink(): continue
        rel = f.relative_to(public)
        if any(part in SKIP_DIRS for part in rel.parts):
            skipped.append(str(rel)); continue
        if f.suffix in (".md", ".markdown", ".txt", ".html"):
            try:
                head = f.read_text(errors="ignore")[:2000]
            except OSError:
                skipped.append(str(rel)); continue
            if PERSONAL_RE.search(head):
                skipped.append(str(rel)); continue
        entries.append({"path": str(rel), "bytes": f.stat().st_size})
    digest = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
    return {"root": str(public), "files": len(entries),
            "bytes": sum(e["bytes"] for e in entries),
            "skipped_personal_or_private": skipped, "manifest_sha256": digest,
            "entries_sample": entries[:20]}

def publish_mirror_receipt(receipts_dir=None):
    """Seed publish: manifest + receipt only. Funnel already serves ~/Public;
    no copying, no deletes. Receipt lands in vault shared/receipts."""
    cfg = load_sheet()
    receipts = Path(receipts_dir or cfg["roots"]["public"]["receipts"])
    receipts.mkdir(parents=True, exist_ok=True)
    manifest = mirror_manifest()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    receipt = {"kind": "public-mirror-publish", "stamp": stamp,
               "publisher": "dell-mint", "public_url": cfg["hosts"][0]["public_url"],
               **{k: manifest[k] for k in ("files","bytes","manifest_sha256")},
               "skipped": len(manifest["skipped_personal_or_private"])}
    path = receipts / f"{stamp}-public-mirror.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n")
    return {**receipt, "receipt": str(path)}

if __name__ == "__main__":
    import sys
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    print(json.dumps(publish_mirror_receipt() if cmd == "publish" else sync_status(), indent=2))
