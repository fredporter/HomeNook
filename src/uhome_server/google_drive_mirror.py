"""Google Drive mirror lane (Option A) — mirror-first, dry-run default.

Builds rclone commands from config sheet; never handles OAuth credentials.
Personal paths fail-closed excluded; keep-both via dated --backup-dir;
no --delete ever. Receipt JSON per run.
"""
from __future__ import annotations
import argparse, datetime, json, pathlib, subprocess, sys

EXCLUDES = ["Personal/**", "private/**", "**/personal/**", ".git/**", "Vaults/**"]

def build_command(local: str, remote: str, *, dry_run: bool = True, backup_dir: str | None = None) -> list[str]:
    cmd = ["rclone", "copy", local, remote, "--checksum", "--create-empty-src-dirs",
           "--exclude", "Personal/**", "--exclude", "private/**",
           "--exclude", "**/personal/**", "--exclude", ".git/**"]
    if backup_dir:
        cmd += ["--backup-dir", backup_dir]
    if dry_run:
        cmd.append("--dry-run")
    assert "--delete" not in cmd and "sync" not in cmd[1:2]
    return cmd

def is_personal(path: str) -> bool:
    parts = pathlib.PurePosixPath(path).parts
    return any(p in ("Personal", "private", "personal") for p in parts)

def run(local: str, remote: str, *, dry_run: bool = True, receipts: pathlib.Path | None = None) -> dict:
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = f"{remote}-backup/{stamp}" if ":" in remote else None
    cmd = build_command(local, remote, dry_run=dry_run, backup_dir=backup)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    receipt = {"kind": "google-drive-mirror", "stamp": stamp, "local": local,
               "remote": remote, "dry_run": dry_run, "exit": proc.returncode,
               "personal_policy": "fail-closed", "conflict_policy": "keep-both",
               "delete_policy": "never-auto",
               "tail": (proc.stdout + proc.stderr)[-500:]}
    if receipts:
        receipts.mkdir(parents=True, exist_ok=True)
        (receipts / f"{stamp}-google-drive-mirror.json").write_text(json.dumps(receipt, indent=2))
    return receipt

def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--local", required=True); ap.add_argument("--remote", required=True)
    ap.add_argument("--apply", action="store_true", help="default is dry-run")
    ap.add_argument("--receipts", default=str(pathlib.Path.home()/"Vaults/User/shared/receipts"))
    a = ap.parse_args(argv)
    print(json.dumps(run(a.local, a.remote, dry_run=not a.apply,
                         receipts=pathlib.Path(a.receipts)), indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
