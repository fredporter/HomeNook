"""Nugget compost sweep (Fred, 2026-12-29).

Nuggets are temporary in binders: the working stripped layer. Retention
sweep moves only finalised/published nuggets, or nuggets aged past
RETENTION_DAYS, to the Linux compost archive
(~/Vaults/User/shared/compost/<binder>/<stamp>.tar.gz) with a UID
manifest, leaving a stub nugget in place (uid, state: composted,
archive path, sha256) so links/registers never break. Originals are
never composted by this sweep — they stay in-binder _originals/.

Drift guard: manifest hashes verified before sweep and by restore
proof (extract to temp, re-hash) after; any mismatch aborts that
binder's sweep, nothing moved. Draft/active/recent nuggets untouched.
Dry-run default; --apply sweeps.
"""
from __future__ import annotations
import argparse, datetime, hashlib, io, json, pathlib, re, sys, tarfile, tempfile, time

HOME = pathlib.Path.home()
BINDER_ROOT = HOME / "Documents/Binder"
COMPOST = HOME / "Vaults/User/shared/compost"
RECEIPTS = HOME / "Vaults/User/shared/receipts"
RETENTION_DAYS = 90
ELIGIBLE_STATES = {"finalised", "finalized", "published", "complete", "done"}


def sha256_bytes(d: bytes) -> str:
    return hashlib.sha256(d).hexdigest()


def frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
            elif "state:" in line:
                out["publish_state"] = line.split("state:", 1)[1].strip()
    return out


def eligible(p: pathlib.Path, fm: dict, now: float) -> str | None:
    state = (fm.get("publish_state") or fm.get("state") or fm.get("status") or "").lower()
    if state in ELIGIBLE_STATES:
        return f"state:{state}"
    age_days = (now - p.stat().st_mtime) / 86400
    if age_days > RETENTION_DAYS and state not in ("draft", "active"):
        return f"age:{age_days:.0f}d"
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    dry = not a.apply
    now = time.time()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    swept, kept, proofs = [], 0, {}

    for binder in sorted(p for p in BINDER_ROOT.iterdir() if p.is_dir()):
        nuggets = binder / "nuggets"
        if not nuggets.exists():
            continue
        batch = []
        for p in sorted(nuggets.glob("*.md")):
            text = p.read_text(errors="replace")
            fm = frontmatter(text)
            if fm.get("state") == "composted":
                kept += 1
                continue
            why = eligible(p, fm, now)
            if why:
                batch.append((p, fm, why, text))
            else:
                kept += 1
        if not batch:
            continue
        manifest = [{"uid": fm.get("uid", p.stem), "path": p.name, "why": why,
                     "sha256": sha256_bytes(text.encode()), "bytes": len(text.encode())}
                    for p, fm, why, text in batch]
        archive_rel = f"shared/compost/{binder.name}/{stamp}.tar.gz"
        if not dry:
            dest = COMPOST / binder.name / f"{stamp}.tar.gz"
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tarfile.open(dest, "w:gz") as tar:
                for p, fm, why, text in batch:
                    data = text.encode()
                    info = tarfile.TarInfo(p.name); info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
                m = json.dumps({"binder": binder.name, "stamp": stamp,
                                "manifest": manifest}, indent=2).encode()
                info = tarfile.TarInfo("MANIFEST.json"); info.size = len(m)
                tar.addfile(info, io.BytesIO(m))
            # drift guard: restore proof before stubbing anything
            with tempfile.TemporaryDirectory() as td:
                with tarfile.open(dest, "r:gz") as tar:
                    tar.extractall(td, filter="data")
                ok = all(sha256_bytes((pathlib.Path(td) / e["path"]).read_bytes())
                         == e["sha256"] for e in manifest)
            proofs[binder.name] = ok
            if not ok:
                raise SystemExit(f"drift guard failed for {binder.name}; stubs not written")
            for (p, fm, why, text), entry in zip(batch, manifest):
                p.write_text(
                    f"---\nuid: {entry['uid']}\nbinder: {binder.name}\nkind: nugget\n"
                    f"state: composted\ncompost_archive: {archive_rel}\n"
                    f"sha256: {entry['sha256']}\noriginal: {fm.get('original','')}\n---\n\n"
                    f"Composted {stamp} ({why}). Full nugget in Linux compost "
                    f"archive `{archive_rel}`, UID manifest inside. "
                    f"Restore: extract {p.name} from archive, verify sha256.\n")
        swept.extend({"binder": binder.name, **e} for e in manifest)

    receipt = {"kind": "nugget-compost-sweep", "stamp": stamp, "dry_run": dry,
               "retention_days": RETENTION_DAYS, "eligible_states": sorted(ELIGIBLE_STATES),
               "swept": swept, "kept_in_binder": kept, "restore_proof": proofs}
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    (RECEIPTS / f"{stamp}-nugget-compost.json").write_text(json.dumps(receipt, indent=2))
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
