"""Vault nightly snapshot + register Dell-only guard + mirror verify.

Dell is canonical vault host. Snapshot binders+published+register
(not the 19G dedupe archive in shared/). Register writes are
Dell-only: guard refuses on any other hostname.
"""
from __future__ import annotations
import hashlib, json, socket, sys, tarfile
from datetime import datetime, timezone
from pathlib import Path

VAULT = Path.home() / "Vaults/User"
SNAPS = Path.home() / "Vaults/Snapshots"
DELL_HOSTS = {"linux", "dell-mint"}

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def register_guard() -> dict:
    host = socket.gethostname()
    ok = host in DELL_HOSTS
    reg = VAULT / "shared/register"
    files = {p.name: {"sha256": sha256(p), "rows": len(p.read_text(errors="ignore").splitlines())}
             for p in sorted(reg.glob("*.tsv"))}
    return {"host": host, "dell_only_ok": ok, "register_files": files,
            "total_rows": sum(v["rows"] for v in files.values())}

def snapshot() -> dict:
    guard = register_guard()
    if not guard["dell_only_ok"]:
        raise SystemExit(f"register guard: refusing snapshot on non-Dell host {guard['host']}")
    SNAPS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = SNAPS / f"vault-{stamp}.tar.gz"
    roots = ["binders", "published", "shared/register", "shared/receipts"]
    with tarfile.open(out, "w:gz") as tar:
        for r in roots:
            tar.add(VAULT / r, arcname=r)
    receipt = {"at": stamp, "archive": str(out), "sha256": sha256(out),
               "bytes": out.stat().st_size, "roots": roots, "guard": guard}
    (SNAPS / f"vault-{stamp}.receipt.json").write_text(json.dumps(receipt, indent=2))
    snaps = sorted(SNAPS.glob("vault-*.tar.gz"))
    for old in snaps[:-14]:
        old.unlink(); old.with_suffix("").with_suffix(".receipt.json").unlink(missing_ok=True)
    return receipt

def verify_mirrors() -> dict:
    result = {}
    for receipt_path in sorted((VAULT / "published").glob("*/_receipt.json")):
        data = json.loads(receipt_path.read_text())
        base = receipt_path.parent
        bad = [d["path"] for d in data.get("documents", [])
               if not (base / d["path"]).exists() or sha256(base / d["path"]) != d["sha256"]]
        result[data.get("binder", base.name)] = {
            "documents": len(data.get("documents", [])), "mismatches": bad}
    return result

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "snapshot"
    print(json.dumps({"snapshot": snapshot, "guard": register_guard,
                      "verify": verify_mirrors}[cmd](), indent=2))
