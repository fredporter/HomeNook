"""Home network inventory — read-only, tailnet/LAN only, no port scans."""
from __future__ import annotations
import json, os, re, subprocess, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(os.environ.get("HOMENOOK_NETWORK_CONFIG", ROOT / "config/home-network.toml"))

def _subst(obj, variables):
    if isinstance(obj, str):
        return re.sub(r"\$(\w+)", lambda m: str(variables.get(m.group(1), m.group(0))), obj)
    if isinstance(obj, list): return [_subst(x, variables) for x in obj]
    if isinstance(obj, dict): return {k: _subst(v, variables) for k, v in obj.items()}
    return obj

def load_config(path=CONFIG):
    data = tomllib.loads(Path(path).read_text())
    variables = {**data.get("variables", {}), **{k: v for k, v in os.environ.items() if k.startswith("HN_")}}
    return _subst(data, variables)

def _run(cmd, timeout=4):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""

def tailnet_peers():
    try:
        d = json.loads(_run(["tailscale", "status", "--json"]) or "{}")
    except Exception:
        return []
    peers = []
    for v in [d.get("Self", {}), *d.get("Peer", {}).values()]:
        name = (v.get("DNSName") or "").rstrip(".")
        if not name:  # skip funnel-ingress nodes
            continue
        peers.append({"dns": name, "hostname": v.get("HostName"), "ips": v.get("TailscaleIPs", []),
                      "online": bool(v.get("Online", True)), "os": v.get("OS") or None,
                      "last_seen": v.get("LastSeen")})
    return sorted(peers, key=lambda p: p["dns"])

def lan_neighbours():
    out = []
    for line in _run(["ip", "neigh", "show"]).splitlines():
        parts = line.split()
        if len(parts) < 5 or not parts[0].startswith("192.168."):
            continue
        mac = parts[parts.index("lladdr") + 1] if "lladdr" in parts else None
        out.append({"ip": parts[0], "mac": mac, "dev": parts[2], "state": parts[-1]})
    return out

def interfaces():
    out = []
    for line in _run(["ip", "-brief", "addr"]).splitlines():
        p = line.split()
        if p and p[0] in ("lo", "wlp2s0", "enp0s31f6", "tailscale0"):
            kind = {"wlp2s0": "wifi", "enp0s31f6": "ethernet", "tailscale0": "tailnet", "lo": "loopback"}[p[0]]
            out.append({"name": p[0], "kind": kind, "state": p[1], "addrs": p[2:]})
    return out

def network_inventory(config=None, peers=None, neighbours=None):
    cfg = config or load_config()
    peers = tailnet_peers() if peers is None else peers
    neighbours = lan_neighbours() if neighbours is None else neighbours
    peer_by_dns = {p["dns"]: p for p in peers}
    devices, claimed_ips = [], set()
    for d in cfg.get("devices", []):
        peer = peer_by_dns.get(d.get("dns", ""))
        if d.get("lan_ip"): claimed_ips.add(d["lan_ip"])
        devices.append({**d, "online": peer["online"] if peer else None,
                        "last_seen": peer.get("last_seen") if peer else None})
    unclaimed = [n for n in neighbours if n["ip"] not in claimed_ips]
    return {"network": cfg.get("network", {}), "interfaces": interfaces(),
            "devices": devices, "tailnet_peers": peers,
            "lan_neighbours": neighbours, "unclaimed": unclaimed,
            "registry": cfg.get("registry", {}),
            "privacy": "tailnet/LAN only; read-only; no port scan"}
