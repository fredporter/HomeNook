"""Compost rules (Fred, 2026-12-29).

- Datetime + version + hash: every compost/stripped archive named
  <binder>--<YYYYMMDDTHHMMSSZ>--v<N>--<sha256:8>.tar.gz, manifest inside.
- No dupes: identical hash = duplicate feed; keep one reference copy,
  duplicates move recoverably to Trash, reference recorded in receipt.
- Session latest, minimal previous: per binder+kind keep latest and
  one previous version only; older versions move to Trash.
- Diffs text: unified text diff between previous and latest manifest
  file lists/hashes stored beside archive as .diff.txt.
Dry-run default; --apply enforces. Nothing permanent-deleted.
"""
from __future__ import annotations
import argparse, collections, datetime, difflib, hashlib, json, pathlib, re, shutil, sys, tarfile

HOME = pathlib.Path.home()
ROOTS = [HOME / "Vaults/User/shared/compost",
         HOME / "Vaults/User/shared/backups/stripped-binders"]
RECEIPTS = HOME / "Vaults/User/shared/receipts"
NAME_RE = re.compile(r"^(.+?)--(\d{8}T\d{6}Z)--v(\d+)--([0-9a-f]{8})\.tar\.gz$")


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def binder_of(p: pathlib.Path) -> str:
    m = NAME_RE.match(p.name)
    if m:
        return m.group(1)
    if p.name.endswith("-stripped.tar.gz"):
        return p.name.replace("-stripped.tar.gz", "")
    return p.parent.name


def manifest_lines(p: pathlib.Path) -> list[str]:
    try:
        with tarfile.open(p, "r:gz") as tar:
            for n in tar.getnames():
                if n.endswith("MANIFEST.json"):
                    man = json.loads(tar.extractfile(n).read())
                    files = man.get("files") or man.get("manifest") or []
                    return sorted(f"{e.get('path') or e.get('uid')} {e.get('sha256','')[:8]}"
                                  for e in files)
    except Exception:
        pass
    return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    dry = not a.apply
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trash = HOME / f".Trash/compost-rules-{stamp}"
    archives = [p for root in ROOTS if root.exists() for p in root.rglob("*.tar.gz")]
    renamed, dupes, pruned, diffs = [], [], [], []

    # hash dedupe: keep first reference, duplicates to Trash
    by_hash = collections.defaultdict(list)
    for p in archives:
        by_hash[sha256(p)].append(p)
    keep = []
    for digest, paths in by_hash.items():
        paths.sort(key=lambda p: str(p))
        keep.append(paths[0])
        for extra in paths[1:]:
            dupes.append({"reference": str(paths[0]), "duplicate_to_trash": str(extra),
                          "sha256": digest})
            if not dry:
                dest = trash / extra.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(extra), str(dest))

    # datetime+version+hash naming, session latest + minimal previous
    groups = collections.defaultdict(list)
    for p in keep:
        kind = "stripped" if "stripped-binders" in str(p) else "compost"
        groups[(binder_of(p), kind)].append(p)
    for (binder, kind), paths in groups.items():
        paths.sort(key=lambda p: p.stat().st_mtime)
        for i, p in enumerate(paths, 1):
            if NAME_RE.match(p.name):
                continue
            dt = datetime.datetime.fromtimestamp(
                p.stat().st_mtime, datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            new = p.with_name(f"{binder}--{dt}--v{i}--{sha256(p)[:8]}.tar.gz")
            renamed.append({"from": str(p), "to": str(new)})
            if not dry and not new.exists():
                p.rename(new)
                paths[i - 1] = new
        # keep latest + one previous
        for old in paths[:-2]:
            pruned.append({"binder": binder, "kind": kind, "to_trash": str(old)})
            if not dry and old.exists():
                dest = trash / old.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(old), str(dest))
        if len(paths) >= 2:
            prev, latest = paths[-2], paths[-1]
            diff = "\n".join(difflib.unified_diff(
                manifest_lines(prev), manifest_lines(latest),
                fromfile=prev.name, tofile=latest.name, lineterm=""))
            diffs.append({"binder": binder, "kind": kind,
                          "diff_file": str(latest) + ".diff.txt",
                          "changed_lines": diff.count("\n")})
            if not dry and latest.exists():
                pathlib.Path(str(latest) + ".diff.txt").write_text(diff + "\n")

    receipt = {"kind": "compost-rules", "stamp": stamp, "dry_run": dry,
               "renamed": renamed, "duplicates_to_trash": dupes,
               "pruned_over_latest_plus_previous": pruned, "diffs": diffs,
               "trash": str(trash) if (dupes or pruned) and not dry else None}
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    (RECEIPTS / f"{stamp}-compost-rules.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps({k: len(v) if isinstance(v, list) else v
                      for k, v in receipt.items()}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
