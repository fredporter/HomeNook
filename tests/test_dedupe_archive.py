import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from uhome_server.dedupe_archive import consolidate, restore, scan, sha256_file

def _setup(td):
    a, b, arch = Path(td)/"a", Path(td)/"b", Path(td)/"archive"
    a.mkdir(); b.mkdir()
    (a/"note.md").write_text("same content\n")
    (b/"note.md").write_text("same content\n")
    (b/"photo.bin").write_bytes(b"\x00\x01" * 100)
    (a/"photo.bin").write_bytes(b"\x00\x01" * 100)
    (a/"unique.md").write_text("only here\n")
    return a, b, arch

def test_scan_finds_duplicates():
    with tempfile.TemporaryDirectory() as td:
        a, b, arch = _setup(td)
        assert len(scan([a, b], arch)) == 2

def test_dry_run_changes_nothing():
    with tempfile.TemporaryDirectory() as td:
        a, b, arch = _setup(td)
        r = consolidate([a, b], arch, apply=False)
        assert r["bytes_saved"] > 0 and not arch.exists()
        assert (b/"note.md").read_text() == "same content\n"

def test_apply_archives_stubs_removes_and_restores():
    with tempfile.TemporaryDirectory() as td:
        a, b, arch = _setup(td)
        r = consolidate([a, b], arch, apply=True)
        assert all(x["removed"] for x in r["actions"])
        assert "dedupe_archive: true" in (b/"note.md").read_text()
        assert not (b/"photo.bin").exists() and (b/"photo.bin.ref.md").exists()
        assert (a/"note.md").read_text() == "same content\n"  # canonical kept
        digest = sha256_file(a/"photo.bin")
        out = restore(arch, digest, Path(td)/"restored.bin")
        assert out.read_bytes() == b"\x00\x01" * 100
        assert (arch/"receipts.jsonl").exists()
        assert scan([a, b], arch) == {}  # stubs not re-scanned

if __name__ == "__main__":
    test_scan_finds_duplicates(); test_dry_run_changes_nothing()
    test_apply_archives_stubs_removes_and_restores(); print("3 passed")
