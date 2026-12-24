import sys; sys.path.insert(0, "src")
from homenook_server import heart
def test_media_sources_honest():
    m=heart.media_sources()
    assert m["schema"]=="homenook.media/1"
    states={s["id"]:s["state"] for s in m["sources"]}
    assert states["dtv"]=="placeholder" and states["homenook"]=="placeholder"
    assert "gridcore-media" in heart.capabilities()["capabilities"]
