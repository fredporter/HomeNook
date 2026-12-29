from uhome_server import one_user_sync as s, binder_originals as b
def test_originals_never_drive():
    assert "**/_originals/**" in s.EXCLUDES and "**/_archive/**" in s.EXCLUDES
def test_uid_pattern():
    m=b.UID_RE.match("fst-20261125-0142-f33413--the-hub.pdf")
    assert m and m.group(1)=="fst-20261125-0142-f33413"
def test_drive_roots():
    assert [n for n,_ in s.ROOTS]==["Vault","Shared"]

def test_compost_eligibility():
    from uhome_server import nugget_compost as c
    import pathlib, time
    p = pathlib.Path(__file__)
    assert c.eligible(p, {"publish_state": "published"}, time.time())
    assert c.eligible(p, {"publish_state": "draft"}, time.time()) is None
    old = p.stat().st_mtime + 200 * 86400
    assert c.eligible(p, {"publish_state": "review"}, old)
    assert c.eligible(p, {"publish_state": "draft"}, old) is None
