"""Google Photos Takeout scan — plan only, never deletes.

Scans Takeout .zip parts or an extracted directory: large videos,
exact duplicates (sha256), screenshots. Output is a tranche plan;
deletion happens only by Fred in the Photos UI after the Dell
archive copy is hash-verified (60-day Photos trash).
"""
from __future__ import annotations
import argparse, hashlib, json, re, zipfile
from pathlib import Path

VIDEO_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".3gp", ".wmv"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".heic", ".gif", ".webp"}
SCREENSHOT = re.compile(r"(screenshot|screen.?shot|^img_\d+.*\.png$)", re.I)
LARGE_VIDEO_BYTES = 100 * 1024 * 1024

def _entries(path: Path):
    """Yield (name, size, sha256) for a zip part or directory tree."""
    if path.is_file() and path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                h = hashlib.sha256()
                with z.open(info) as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
                yield info.filename, info.file_size, h.hexdigest()
    elif path.is_dir():
        for f in sorted(path.rglob("*")):
            if f.is_file():
                h = hashlib.sha256(f.read_bytes()).hexdigest()
                yield str(f.relative_to(path)), f.stat().st_size, h

def scan(paths, large_video_bytes=LARGE_VIDEO_BYTES) -> dict:
    files = []
    for p in paths:
        for name, size, sha in _entries(Path(p)):
            files.append({"name": name, "size": size, "sha256": sha})
    by_sha: dict[str, list] = {}
    for f in files:
        by_sha.setdefault(f["sha256"], []).append(f)
    dupes = [{"sha256": sha, "copies": len(g), "size": g[0]["size"],
              "names": [x["name"] for x in g],
              "reclaimable": g[0]["size"] * (len(g) - 1)}
             for sha, g in by_sha.items() if len(g) > 1]
    large = sorted([f for f in files
                    if Path(f["name"]).suffix.lower() in VIDEO_EXT
                    and f["size"] >= large_video_bytes],
                   key=lambda f: -f["size"])
    shots = [f for f in files if SCREENSHOT.search(Path(f["name"]).name)
             and Path(f["name"]).suffix.lower() in IMAGE_EXT]
    return {
        "plan_only": True,
        "files": len(files),
        "total_bytes": sum(f["size"] for f in files),
        "large_videos": large,
        "large_videos_bytes": sum(f["size"] for f in large),
        "duplicate_groups": sorted(dupes, key=lambda d: -d["reclaimable"]),
        "duplicates_reclaimable_bytes": sum(d["reclaimable"] for d in dupes),
        "screenshots": shots,
        "screenshots_bytes": sum(f["size"] for f in shots),
        "delete_gate": "Fred deletes in Photos UI per tranche only after "
                       "Dell archive hash-verified; 60-day trash.",
    }

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+", help="Takeout .zip parts or dirs")
    ap.add_argument("--large-video-mb", type=int, default=100)
    args = ap.parse_args(argv)
    print(json.dumps(scan(args.paths, args.large_video_mb * 1024 * 1024),
                     indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
