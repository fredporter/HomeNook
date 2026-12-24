import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from uhome_server.sync_topology import load_sheet, mirror_manifest, sync_status

def test_sheet_substitution():
    cfg = load_sheet()
    assert cfg["hosts"][0]["public_url"].endswith(":10000/")
    assert "$" not in cfg["hosts"][0]["documents"]

def test_personal_fail_closed():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d); (p/"ok.md").write_text("hello")
        (p/"secret.md").write_text("---\npersonal: true\n---\nx")
        (p/"Personal").mkdir(); (p/"Personal"/"a.md").write_text("x")
        m = mirror_manifest(p)
        assert m["files"] == 1 and len(m["skipped_personal_or_private"]) == 2

def test_status_shape():
    s = sync_status()
    assert s["source_of_truth"]["public"] == "dell-mint"
    assert set(s["roots"]) == {"documents", "shared", "public"}
