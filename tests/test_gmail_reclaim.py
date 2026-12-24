import sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from uhome_server.gmail_reclaim import (normalise, report, plan_tranche,
    tranche_large, tranche_self_sent_duplicates, tranche_category)

def api(mid, size, labels=(), frm="a@example.com", date="2024-01-01", parts=None):
    ts = int(datetime.datetime.fromisoformat(date).replace(
        tzinfo=datetime.timezone.utc).timestamp() * 1000)
    return {"id": mid, "threadId": "t" + mid, "sizeEstimate": size,
            "labelIds": list(labels), "internalDate": str(ts),
            "snippet": "SECRET SNIPPET", "payload": {
                "headers": [{"name": "From", "value": frm}],
                "parts": parts or []}}

def att(name, size, hash=None):
    p = {"filename": name, "mimeType": "application/pdf",
         "body": {"size": size, "data": "SECRET BODY"}}
    if hash:
        p["hash"] = hash
    return p

def test_normalise_drops_snippet_and_body():
    msgs = normalise([api("1", 9_000_000, parts=[att("a.pdf", 8_000_000)])])
    assert "SECRET" not in str(msgs)
    assert msgs[0]["attachments"][0]["filename"] == "a.pdf"

def test_large_excludes_show_labels_and_starred():
    msgs = normalise([api("1", 9_000_000), api("2", 9_000_000, ["FST"]),
                      api("3", 9_000_000, ["STARRED"]), api("4", 100)])
    assert [m["id"] for m in tranche_large(msgs)] == ["1"]

def test_label_id_resolution():
    msgs = normalise([api("1", 9_000_000, ["Label_9"])], {"Label_9": "BABYSHARK"})
    assert tranche_large(msgs) == []

def test_self_sent_duplicates():
    msgs = normalise([
        api("1", 9_000_000, ["SENT"], frm="hello@agentdigital.com.au",
            parts=[att("deck.pdf", 8_000_000)]),
        api("2", 9_000_000, ["INBOX"], date="2024-02-01",
            parts=[att("deck.pdf", 8_000_000)]),
        api("3", 9_000_000, ["INBOX"], parts=[att("other.pdf", 8_000_000)])])
    groups = tranche_self_sent_duplicates(msgs)
    assert len(groups) == 1 and groups[0]["canonical_id"] == "1"
    assert groups[0]["reclaimable_bytes"] == 8_000_000

def test_category_sweep_age_and_important():
    today = datetime.date(2026, 12, 24)
    msgs = normalise([
        api("1", 1000, ["CATEGORY_SOCIAL"], date="2024-01-01"),
        api("2", 1000, ["CATEGORY_SOCIAL"], date="2026-12-01"),
        api("3", 1000, ["CATEGORY_UPDATES", "IMPORTANT"], date="2024-01-01")])
    assert [m["id"] for m in tranche_category(msgs, today=today)] == ["1"]

def test_plan_single_audience_and_cap():
    msgs = normalise([api("1", 900_000_000), api("2", 900_000_000),
                      api("3", 500_000_000, ["FST"])])
    # FST excluded upstream; plan over large tranche only
    plan = plan_tranche(tranche_large(msgs), max_bytes=1_000_000_000)
    assert plan["messages"] == 1 and plan["dry_run"]
    assert plan["delete_policy"] == "never-permanent"

def test_report_shape_and_trash_spam():
    msgs = normalise([api("1", 9_000_000), api("2", 5000, ["TRASH"]),
                      api("3", 6000, ["SPAM"])])
    rep = report(msgs, today=datetime.date(2026, 12, 24))
    assert rep["metadata_only"] and rep["dry_run"]
    assert rep["tranches"]["trash_spam"]["messages"] == 2
    assert rep["tranches"]["large_attachments"]["messages"] == 1

def test_no_delete_code_path():
    src = (pathlib.Path(__file__).parent.parent / "src" / "uhome_server"
           / "gmail_reclaim.py").read_text()
    for banned in ("batchModify", "messages.trash", "messages.delete",
                   "subprocess", "requests.", "urllib"):
        assert banned not in src
