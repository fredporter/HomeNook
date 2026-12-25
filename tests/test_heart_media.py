import sys; sys.path.insert(0, "src")
from homenook_server import heart
def test_media_sources_honest():
    m=heart.media_sources()
    assert m["schema"]=="homenook.media/1"
    states={s["id"]:s["state"] for s in m["sources"]}
    assert states["dtv"]=="placeholder" and states["homenook"]=="placeholder"
    assert "gridcore-media" in heart.capabilities()["capabilities"]

def test_music_rewind_source_and_capability():
    m=heart.media_sources()
    states={s["id"]:s["state"] for s in m["sources"]}
    assert states["music-rewind"]=="registry-ready"
    assert m["music_rewind"]["channels"][0]["label"]=="Music Rewind"
    assert "music-rewind" in heart.capabilities()["capabilities"]
