import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from uhome_server.drive_dedupe import group_duplicates, plan_tranche, normalise_api, report

def f(name, size, md5, owned=True, shared=False, trashed=False, mod="2026-01-01"):
    return {"id": name, "name": name, "size": size, "md5Checksum": md5,
            "owned_by_me": owned, "shared": shared, "trashed": trashed,
            "modifiedTime": mod, "quotaBytesUsed": size}

def test_groups_owned_only():
    files = [f("a.zip", 20_000_000, "x"), f("b.zip", 20_000_000, "x", mod="2026-02-01"),
             f("c.zip", 20_000_000, "x", owned=False), f("small", 5, "y"), f("small2", 5, "y")]
    g = group_duplicates(files)
    assert len(g) == 1 and g[0]["canonical"]["name"] == "a.zip"
    assert g[0]["reclaimable_bytes"] == 20_000_000

def test_trashed_and_no_md5_excluded():
    files = [f("a", 20_000_000, "x", trashed=True), f("b", 20_000_000, "x"),
             f("doc", 20_000_000, None), f("doc2", 20_000_000, None)]
    assert group_duplicates(files) == []

def test_plan_excludes_shared_and_caps():
    files = [f("a", 900_000_000, "x"), f("b", 900_000_000, "x", shared=True),
             f("c", 500_000_000, "y"), f("d", 500_000_000, "y")]
    plan = plan_tranche(group_duplicates(files), max_bytes=2_000_000_000)
    assert plan["groups"] == 1 and plan["reclaimable_bytes"] == 500_000_000
    assert plan["dry_run"] and plan["delete_policy"] == "never-permanent"

def test_normalise_api_ownership():
    files = normalise_api([{"id": "1", "name": "n", "size": "123", "md5Checksum": "m",
                            "owners": [{"emailAddress": "hello@agentdigital.com.au"}]}])
    assert files[0]["owned_by_me"] and files[0]["size"] == 123

def test_report_shape():
    rep = report([f("a", 20_000_000, "x"), f("b", 20_000_000, "x")])
    assert rep["duplicate_groups"] == 1 and rep["dry_run"]
