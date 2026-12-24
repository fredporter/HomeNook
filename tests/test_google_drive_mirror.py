import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]/"src"))
from uhome_server.google_drive_mirror import build_command, is_personal
def test_dry_run_default_no_delete():
    c = build_command("/tmp/a", "gdrive-dell:uDOS/Documents")
    assert "--dry-run" in c and "--checksum" in c and "--delete" not in c
    assert c[1] == "copy"
def test_personal_fail_closed():
    assert is_personal("Personal/notes.md") and is_personal("a/private/x")
    assert not is_personal("Binder/fst/doc.md")
    c = build_command("/tmp/a", "r:x")
    assert "Personal/**" in c
if __name__ == "__main__":
    test_dry_run_default_no_delete(); test_personal_fail_closed(); print("2 passed")
