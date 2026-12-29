"""Compost monitor + per-binder destroy select (Fred, 2026-12-29).

Report: per-binder space (binder/originals/nuggets/compost/stripped),
compression, WIP kept (draft/active nuggets + originals), clean-only-
needed recommendations. Nuggets are local-tunnel-only: no Drive/iCloud.
Destroy select: --destroy <binder> moves that binder's compost +
stripped archives recoverably to Trash, keeps WIP (nuggets, originals,
operating files) untouched. Explicit per-binder only, never bulk.
Writes markdown + JSON report to shared/reports/.
"""
from __future__ import annotations
import argparse, datetime, json, pathlib, shutil, sys

HOME = pathlib.Path.home()
BINDER_ROOT = HOME / "Documents/Binder"
COMPOST = HOME / "Vaults/User/shared/compost"
STRIPPED = HOME / "Vaults/User/shared/backups/stripped-binders"
REPORTS = HOME / "Vaults/User/shared/reports"


def size(p: pathlib.Path) -> int:
    if not p.exists():
        return 0
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--destroy", metavar="BINDER",
                    help="move this binder's compost+stripped to Trash, keep WIP")
    a = ap.parse_args(argv)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rows = []
    for binder in sorted(p for p in BINDER_ROOT.iterdir() if p.is_dir()):
        nuggets = list((binder / "nuggets").glob("*.md")) if (binder / "nuggets").exists() else []
        wip = sum(1 for n in nuggets if "state: composted" not in n.read_text(errors="replace"))
        rows.append({
            "binder": binder.name, "binder_bytes": size(binder),
            "originals_bytes": size(binder / "_originals"),
            "archive_bytes": size(binder / "_archive"),
            "nuggets": len(nuggets), "wip_nuggets": wip,
            "compost_bytes": size(COMPOST / binder.name),
            "stripped_bytes": sum(f.stat().st_size for f in STRIPPED.rglob(f"{binder.name}-stripped.tar.gz")) if STRIPPED.exists() else 0,
        })
    for r in rows:
        r["compress_ratio"] = round(r["binder_bytes"] / max(r["stripped_bytes"], 1))
        r["clean_recommendation"] = (
            "archive review: _archive large" if r["archive_bytes"] > 50_000_000
            else "compost eligible check" if r["wip_nuggets"] == 0 and r["nuggets"]
            else "keep WIP, nothing to clean")
    destroyed = None
    if a.destroy:
        trash = HOME / f".Trash/compost-destroy-{a.destroy}-{stamp}"
        moved = []
        for src in [COMPOST / a.destroy]:
            if src.exists():
                dest = trash / src.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dest)); moved.append(str(src))
        if STRIPPED.exists():
            for f in STRIPPED.rglob(f"{a.destroy}-stripped.tar.gz"):
                dest = trash / "stripped" / f.parent.name / f.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), str(dest)); moved.append(str(f))
        destroyed = {"binder": a.destroy, "moved_to_trash": moved,
                     "wip_kept": "nuggets/originals/operating files untouched"}
    report = {"kind": "compost-monitor", "stamp": stamp, "rows": rows,
              "destroyed": destroyed,
              "nugget_policy": "local tunnel only, no Drive/iCloud"}
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "compost-monitor-latest.json").write_text(json.dumps(report, indent=2))
    lines = [f"# Compost monitor {stamp}", "",
             "| Binder | Binder | Originals | _archive | Nuggets (WIP) | Compost | Stripped | Ratio | Clean |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in rows:
        mb = lambda n: f"{n/1e6:.1f}M"
        lines.append(f"| {r['binder']} | {mb(r['binder_bytes'])} | {mb(r['originals_bytes'])} | "
                     f"{mb(r['archive_bytes'])} | {r['nuggets']} ({r['wip_nuggets']}) | "
                     f"{mb(r['compost_bytes'])} | {mb(r['stripped_bytes'])} | "
                     f"{r['compress_ratio']}x | {r['clean_recommendation']} |")
    lines += ["", "Nuggets: local tunnel only, no Drive/iCloud. "
              "Destroy select per binder: `compost_monitor --destroy <binder>` "
              "(compost+stripped to Trash, WIP kept)."]
    (REPORTS / "compost-monitor-latest.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if destroyed:
        print(json.dumps(destroyed, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
