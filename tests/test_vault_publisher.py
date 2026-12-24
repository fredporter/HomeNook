import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from uhome_server.vault_publisher import clean_edition, load_config, publish_binder, status

def _cfg(tmp):
    cfg = load_config()
    for k in ("root", "binders", "shared", "published", "receipts"):
        cfg["vault"][k] = str(Path(tmp) / k) if k != "root" else tmp
    cfg["vault"]["binders"] = str(Path(tmp) / "binders")
    cfg["vault"]["shared"] = str(Path(tmp) / "shared")
    cfg["vault"]["published"] = str(Path(tmp) / "published")
    cfg["vault"]["receipts"] = str(Path(tmp) / "shared" / "receipts")
    return cfg

def test_config_variables_substituted():
    cfg = load_config()
    assert cfg["vault"]["root"].endswith("/Vaults/User")
    assert cfg["publishing"]["beacon_url"] == "https://dell-mint.tailc7bdeb.ts.net:8499/"
    assert cfg["vault"]["seed_vault"].endswith("/Documents/Vault")

def test_publish_clean_edition_fail_closed():
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _cfg(tmp)
        binder = Path(tmp) / "binders" / "sample"
        binder.mkdir(parents=True)
        (binder / "index.md").write_text("---\ntitle: Sample\npersonal: false\n---\n# Sample\n<!-- scaffold: hide -->\nHello.\n")
        (binder / "private.md").write_text("---\ntitle: Secret\npersonal: true\n---\nNo.\n")
        receipt = publish_binder(cfg, "sample")
        out = Path(tmp) / "published" / "sample"
        assert "scaffold" not in (out / "index.md").read_text()
        assert not (out / "private.md").exists()
        assert receipt["skipped_personal"] == ["private.md"]
        assert (out / "_receipt.json").exists()
        assert status(cfg)["published"] == ["sample"]

def test_clean_edition_personal_none():
    assert clean_edition("---\npersonal: true\n---\nx") is None
