from uhome_server import one_user_sync as s, binder_originals as b
def test_originals_never_drive():
    assert "**/_originals/**" in s.EXCLUDES and "**/_archive/**" in s.EXCLUDES
def test_uid_pattern():
    m=b.UID_RE.match("fst-20261125-0142-f33413--the-hub.pdf")
    assert m and m.group(1)=="fst-20261125-0142-f33413"
def test_drive_roots():
    assert [n for n,_ in s.ROOTS]==["Vault","Shared"]
