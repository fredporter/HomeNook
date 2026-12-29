"""Binder originals + nuggets + dedupe (Fred, 2026-12-29).

Rule: originals live inside their own binder, one copy only, in
`_originals/<uid>--<slug>.<ext>`; never synced to Google Drive or Public.
The filed/publishable layer is nuggets: `nuggets/<uid>.md` markdown with
frontmatter pointing at the original (uid, sha256, path) — publish/finalise
strips from nuggets only, originals stay home. Avoid multiple copies:
hash dedupe keeps one canonical copy, other copies move recoverably to
Trash with a receipt (never permanent delete).

Dry-run default; --apply migrates binder-root UID originals, creates
missing nuggets, and dedupes exact-hash copies inside Documents/Binder.
"""
from __future__ import annotations
import argparse, collections, datetime, hashlib, json, pathlib, re, shutil, sys

HOME = pathlib.Path.home()
BINDER_ROOT = HOME / "Documents/Binder"
RECEIPTS = HOME / "Vaults/User/shared/receipts"
UID_RE = re.compile(r"^([a-z]+-\d{8}-\d{4}-[0-9a-f]{6})--(.+)$")
ORIGINAL_EXTS = {".pdf", ".docx", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg",
                 ".gif", ".mp4", ".zip", ".csv", ".tsv", ".gdoc", ".gsheet",
                 ".html", ".txt", ".svg", ".mp3", ".mov"}


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    dry = not a.apply
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trash = HOME / f".Trash/binder-dedupe-{stamp}"
    moves, nuggets, dupes = [], [], []

    binders = sorted(p for p in BINDER_ROOT.iterdir() if p.is_dir())
    # 1) binder-root UID originals -> _originals/ (move, never copy)
    for binder in binders:
        for f in sorted(binder.iterdir()):
            if f.is_file() and UID_RE.match(f.name) and f.suffix.lower() in ORIGINAL_EXTS:
                dest = binder / "_originals" / f.name
                moves.append({"from": str(f), "to": str(dest)})
                if not dry:
                    dest.parent.mkdir(exist_ok=True)
                    if dest.exists():
                        raise SystemExit(f"refusing overwrite: {dest}")
                    shutil.move(str(f), str(dest))

    # 2) nugget per original in _originals (UID filename, stripped layer)
    for binder in binders:
        originals = binder / "_originals"
        if not originals.exists():
            continue
        for f in sorted(originals.iterdir()):
            m = UID_RE.match(f.name)
            if not m or not f.is_file():
                continue
            uid = m.group(1)
            nugget = binder / "nuggets" / f"{uid}.md"
            if nugget.exists():
                continue
            nuggets.append({"nugget": str(nugget), "original": f.name})
            if not dry:
                nugget.parent.mkdir(exist_ok=True)
                nugget.write_text(
                    f"---\nuid: {uid}\nbinder: {binder.name}\nkind: nugget\n"
                    f"original: _originals/{f.name}\nsha256: {sha256(f)}\n"
                    f"access: private-work\npublish:\n  state: draft\n---\n\n"
                    f"# {m.group(2).rsplit('.', 1)[0].replace('-', ' ')}\n\n"
                    f"Original filed in-binder at `_originals/{f.name}` "
                    f"(home network only, never Drive/Public). "
                    f"Strip/extract content here for publish/finalise.\n")

    # 3) exact-hash dedupe across Binder: keep canonical, trash other copies
    by_hash: dict[str, list[pathlib.Path]] = collections.defaultdict(list)
    for f in BINDER_ROOT.rglob("*"):
        if f.is_file() and f.suffix.lower() in ORIGINAL_EXTS and f.stat().st_size > 0:
            by_hash[sha256(f)].append(f)
    for digest, paths in by_hash.items():
        if len(paths) < 2:
            continue
        def rank(p: pathlib.Path):
            parts = p.parts
            return (0 if "_originals" in parts else 1 if "_archive" not in parts else 2,
                    len(str(p)))
        paths.sort(key=rank)
        keep, rest = paths[0], paths[1:]
        for extra in rest:
            dupes.append({"keep": str(keep), "trash": str(extra),
                          "sha256": digest, "bytes": extra.stat().st_size})
            if not dry:
                dest = trash / extra.relative_to(BINDER_ROOT)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(extra), str(dest))

    receipt = {"kind": "binder-originals-migration", "stamp": stamp, "dry_run": dry,
               "rule": "originals in-binder _originals/, one copy, never Drive/Public; nuggets/<uid>.md publish layer",
               "moves": moves, "nuggets_created": nuggets, "duplicates_trashed": dupes,
               "duplicate_bytes": sum(d["bytes"] for d in dupes),
               "trash": str(trash) if dupes and not dry else None}
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    (RECEIPTS / f"{stamp}-binder-originals.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps({k: (len(v) if isinstance(v, list) else v)
                      for k, v in receipt.items()}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
