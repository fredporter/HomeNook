import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from uhome_server.network import load_config, network_inventory

def test_config_variables_substituted():
    cfg = load_config()
    dell = cfg["devices"][0]
    assert dell["dns"] == "dell-mint.tailc7bdeb.ts.net"
    assert "heart:8488" in dell["services"]
    assert cfg["network"]["gateway"] == "192.168.20.1"

def test_inventory_claims_and_unclaimed():
    inv = network_inventory(peers=[{"dns": "dell-mint.tailc7bdeb.ts.net", "online": True, "last_seen": None}],
                            neighbours=[{"ip": "192.168.20.1", "mac": "aa", "dev": "wlp2s0", "state": "REACHABLE"},
                                        {"ip": "192.168.20.99", "mac": "bb", "dev": "wlp2s0", "state": "STALE"}])
    assert inv["devices"][0]["online"] is True
    assert [u["ip"] for u in inv["unclaimed"]] == ["192.168.20.99"]
