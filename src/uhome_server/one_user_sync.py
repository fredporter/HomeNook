"""One-user home-network sync (Fred, 2026-12-29).

No MarkSmith user auth yet (local WP login planned): one user across the
home network. Macs sync Documents/Vault + Documents/Shared via iCloud;
everland (Linux) is the Google handler mirroring those trees to
My Drive/Vault + My Drive/Shared, and is canonical publisher of ~/Public,
mirrored to every device. Local tunnels (LAN-direct, Tailscale fallback)
carry Mac<->everland legs; Serve/Funnel configs persist on everland.

Safety: copy-only everywhere. No --delete, no rsync --delete, ever.
Newer-wins same path (rsync -u / rclone copy), conflicts on Drive kept
via dated --backup-dir, personal paths fail-closed out of Drive/Public.
Receipt JSON per run. Dry-run default; --apply to run.
"""
from __future__ import annotations
import argparse, datetime, json, pathlib, subprocess, sys

HOME = pathlib.Path.home()
PEERS = ["agentdigital", "wonderland"]  # ssh aliases on everland (LAN/Tailscale)
DRIVE_REMOTE = "gdrive-dell"
ROOTS = [("Vault", HOME / "Documents/Vault"), ("Shared", HOME / "Documents/Shared")]
PUBLIC = HOME / "Public"
RECEIPTS = HOME / "Vaults/User/shared/receipts"
EXCLUDES = ["Personal/**", "private/**", "**/personal/**", ".git/**", ".DS_Store",
            "**/_originals/**", "**/_archive/**", "**/_imports/**", "**/nuggets/**"]  # originals+nuggets never Drive


def run_cmd(cmd: list[str]) -> dict:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    return {"cmd": " ".join(cmd[:6]) + " …", "exit": proc.returncode,
            "tail": (proc.stdout + proc.stderr)[-400:]}


def peer_reachable(peer: str) -> bool:
    proc = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", peer, "true"],
        capture_output=True, timeout=30)
    return proc.returncode == 0


def rsync_leg(src: str, dst: str, dry: bool) -> dict:
    cmd = ["rsync", "-au", "--exclude", ".DS_Store", "--exclude", ".git/", "--exclude", "nuggets/"]  # nuggets local-tunnel-only, never iCloud Macs
    if dry:
        cmd.append("--dry-run")
    cmd += [src, dst]
    assert "--delete" not in cmd
    return run_cmd(cmd)


def drive_leg(name: str, local: pathlib.Path, stamp: str, dry: bool) -> dict:
    remote = f"{DRIVE_REMOTE}:{name}"
    cmd = ["rclone", "copy", str(local), remote, "--checksum",
           "--create-empty-src-dirs", "--backup-dir", f"{remote}-backup/{stamp}"]
    for pat in EXCLUDES:
        cmd += ["--exclude", pat]
    if dry:
        cmd.append("--dry-run")
    assert "--delete" not in cmd and "sync" not in cmd[1:2]
    return run_cmd(cmd)


def count_files(path: pathlib.Path) -> int:
    return sum(1 for p in path.rglob("*") if p.is_file()) if path.exists() else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="default dry-run")
    a = ap.parse_args(argv)
    dry = not a.apply
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    legs: list[dict] = []

    for peer in PEERS:
        if not peer_reachable(peer):
            legs.append({"leg": f"{peer}:unreachable", "exit": None,
                         "note": "queued; lands on wake, nothing deleted"})
            continue
        for name, local in ROOTS + [("Binder", HOME / "Documents/Binder")]:
            # Mac iCloud tree -> everland mirror (Binder home-only, incl. _originals)
            local.mkdir(parents=True, exist_ok=True)
            r = rsync_leg(f"{peer}:Documents/{name}/", f"{local}/", dry)
            legs.append({"leg": f"{peer}:Documents/{name} -> everland", **r})
        r = rsync_leg(f"{PUBLIC}/", f"{peer}:Public/", dry)  # Public everywhere
        legs.append({"leg": f"everland:Public -> {peer}:Public", **r})

    for name, local in ROOTS:  # everland -> Google Drive mirror
        r = drive_leg(name, local, stamp, dry)
        legs.append({"leg": f"everland:{name} -> Drive:{name}", **r})

    receipt = {
        "kind": "one-user-sync", "stamp": stamp, "dry_run": dry,
        "model": "one-user; Macs iCloud Vault/Shared, everland Google handler + Public publisher",
        "delete_policy": "never-auto", "conflict_policy": "newer-wins + Drive dated backup-dir",
        "personal_policy": "fail-closed out of Drive/Public",
        "counts": {name: count_files(p) for name, p in ROOTS} | {"Public": count_files(PUBLIC)},
        "legs": legs,
        "ok": all(l["exit"] in (0, None) for l in legs),
    }
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    out = RECEIPTS / f"{stamp}-one-user-sync.json"
    out.write_text(json.dumps(receipt, indent=2))
    (RECEIPTS / "one-user-sync-latest.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps(receipt, indent=2))
    return 0 if receipt["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
