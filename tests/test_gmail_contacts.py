import sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
from uhome_server.gmail_contacts import (
    normalise_meta, map_threads, contact_records, google_contacts_diff,
    render_views, summary_nugget, reclaim_eligible, pilot_report,
    bridge_summarise)

def api(mid, tid, labels=(), frm="Alice <alice@venue.example>",
        to="hello@agentdigital.com.au", subject="Grindr season",
        date="2023-01-01", size=1000):
    ts = int(datetime.datetime.fromisoformat(date).replace(
        tzinfo=datetime.timezone.utc).timestamp() * 1000)
    return {"id": mid, "threadId": tid, "sizeEstimate": size,
            "labelIds": list(labels), "internalDate": str(ts),
            "snippet": "SECRET SNIPPET", "payload": {"headers": [
                {"name": "From", "value": frm},
                {"name": "To", "value": to},
                {"name": "Subject", "value": subject}]}}

def sample():
    return normalise_meta([
        api("1", "t1", ["FST"]),
        api("2", "t1", ["FST"], date="2023-02-01",
            frm="hello@agentdigital.com.au",
            to="Alice <alice@venue.example>"),
        api("3", "t2", [], frm="Bob <bob@school.example>",
            subject="Baby Shark tour dates"),
        api("4", "t3", [], frm="Carol <carol@bank.example>",
            subject="Statement ready")])

def test_mapping_participants_binder_dates():
    threads = map_threads(sample())
    assert "SECRET" not in str(threads)
    by_id = {t["threadId"]: t for t in threads}
    assert by_id["t1"]["binder"] == "fst"  # label wins
    assert by_id["t1"]["messages"] == 2
    assert by_id["t1"]["first"] == "2023-01-01"
    assert by_id["t1"]["participants"][0]["domain"] == "venue.example"
    assert by_id["t2"]["binder"] == "baby-shark-live"  # subject hint
    assert by_id["t3"]["binder"] == "general"
    assert by_id["t1"]["excluded"]  # FST show label

def test_one_record_views_never_merge_audiences():
    records = contact_records(map_threads(sample()))
    assert len(records) == 3
    views = render_views(records)
    fst = views["binders/fst/CONTACTS-centralised.md"]
    assert "alice@venue.example" in fst
    assert "bob@school.example" not in fst  # audiences separate
    allv = views["shared/contacts/ALL-CONTACTS.md"]
    assert "personal: true" in allv
    assert "bob@school.example" in allv

def test_google_diff_create_update_noop_never_delete():
    records = contact_records(map_threads(sample()))
    existing = [
        {"resourceName": "people/c1",
         "names": [{"displayName": "Alice"}],
         "emailAddresses": [{"value": "alice@venue.example"}],
         "organizations": [{"name": "venue.example"}]},
        {"resourceName": "people/c2",
         "names": [{"displayName": "Robert"}],
         "emailAddresses": [{"value": "bob@school.example"}],
         "organizations": []}]
    diff = {d["email"]: d for d in google_contacts_diff(records, existing)}
    assert diff["alice@venue.example"]["action"] == "noop"
    assert diff["bob@school.example"]["action"] == "update"
    assert diff["carol@bank.example"]["action"] == "create"
    assert all(d["action"] != "delete" for d in diff.values())

def test_summary_nugget_references_threads_only():
    threads = map_threads(sample())
    rec = contact_records(threads)[0]
    nugget = summary_nugget(rec, threads, "Venue season confirmed.")
    assert "personal: true" in nugget and "thread `t" in nugget
    pending = summary_nugget(rec, threads, None)
    assert "fail-closed" in pending

def test_reclaim_gate_requires_all_proofs():
    threads = map_threads(sample())
    t3 = [t for t in threads if t["threadId"] == "t3"][0]
    gate = reclaim_eligible(t3, set(), set(), set())
    assert not gate["eligible"] and len(gate["missing"]) == 3
    gate = reclaim_eligible(t3, {"t3"}, {"carol@bank.example"}, {"t3"})
    assert gate["eligible"]
    t1 = [t for t in threads if t["threadId"] == "t1"][0]
    gate = reclaim_eligible(t1, {"t1"}, {"alice@venue.example"}, {"t1"})
    assert not gate["eligible"]  # show-label exclusion holds

def test_bridge_fail_closed_without_token(monkeypatch):
    monkeypatch.delenv("SNACKBAR_BRIDGE_TOKEN", raising=False)
    try:
        bridge_summarise("hello", token="")
        assert False
    except RuntimeError as e:
        assert "fail-closed" in str(e)

def test_pilot_dry_run_no_writes():
    rep = pilot_report(sample(), [], summarise=None)
    assert rep["dry_run"] and rep["google_contacts_writes"] == 0
    assert rep["trash_actions"] == 0 and rep["contacts"] == 3

def test_no_write_code_path():
    src = (pathlib.Path(__file__).parent.parent / "src" / "uhome_server"
           / "gmail_contacts.py").read_text()
    for banned in ("batchModify", "messages.trash", "messages.delete",
                   "createContact", "updateContact", "deleteContact",
                   "subprocess"):
        assert banned not in src
