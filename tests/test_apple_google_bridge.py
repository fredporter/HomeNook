import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parents[1]/"src"))
from uhome_server.apple_google_bridge import *
def test_contact():
    c=parse_vcard("BEGIN:VCARD\nUID:u1\nFN:Fred Porter\nEMAIL:fred@example.com\nTEL:+61000000000\nORG:Agent Digital\nEND:VCARD")
    g=vcard_to_google_people(c); assert g["names"][0]["displayName"]=="Fred Porter" and g["emailAddresses"]
def test_personal_contact_skipped():
    c=parse_vcard("UID:u2\nFN:Private\nCATEGORIES:personal")
    assert vcard_to_google_people(c) is None
def test_reminder():
    r=parse_vtodo("UID:t1\nSUMMARY:Call venue\nDUE:20261225T090000\nSTATUS:NEEDS-ACTION")
    g=reminder_to_google_task(r); assert g["title"]=="Call venue" and g["due"].startswith("2026-12-25")
def test_doc_personal():
    assert doc_to_drive("---\npersonal: true\n---\n# Secret","secret") is None
    assert doc_to_drive("# Guide\nhello","guide")["title"]=="Guide"
def test_plan_keep_both():
    item={"id":"t1","title":"X","_hash":"new"}
    p=plan_sync("reminders",[item,None],{"t1":"old"})
    assert len(p.conflicts)==1 and p.skipped_personal==1 and p.receipt()["dry_run"]
if __name__=="__main__":
    for n,f in list(globals().items()):
        if n.startswith("test_"): f(); print(n,"ok")
