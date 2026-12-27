import sys; sys.path.insert(0, "src")
from homenook_server import heart

def test_capabilities_shape():
    c = heart.capabilities()
    assert "linux" in c["capabilities"] and "home-server-heart" in c["capabilities"]
    assert c["steam"]["state"] in ("installed", "pending-install")
    assert "docker" in c

def test_status_services():
    s = heart.status()
    assert s["service"] == "homenook-heart"
    assert set(s["services"]) == {"marksmith", "beacon-global-knowledge", "public-webhost", "vault-beacon"}
