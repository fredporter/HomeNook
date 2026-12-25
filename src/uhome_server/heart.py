"""HomeNook heart — decentralised home server status/capability service.

Stdlib only. Loopback bind; expose tailnet-only via Tailscale Serve.
Read-only: advertises capabilities and home service health, changes nothing.
"""
from __future__ import annotations
import json, os, shutil, socket, subprocess, tomllib, urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
try:
    from .network import network_inventory
    from .sync_topology import sync_status
except ImportError:
    from network import network_inventory
    from sync_topology import sync_status

SERVICES = [
    ("marksmith", "http://127.0.0.1:8484/api/health", "marksmith-backend.service"),
    ("beacon-global-knowledge", "http://127.0.0.1:8495/health", "beacon-global-knowledge.service"),
    ("public-webhost", "http://127.0.0.1:8090/", "public-webhost.service"),
    ("vault-beacon", "http://127.0.0.1:8499/health", "vault-beacon.service"),
]

def _probe(url, timeout=2):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return {"reachable": True, "status": r.status}
    except Exception as e:
        return {"reachable": False, "error": type(e).__name__}

def _unit(name):
    try:
        out = subprocess.run(["systemctl","--user","is-active",name],
                             capture_output=True, text=True, timeout=3)
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"

def music_rewind():
    """Enabled Music Rewind channels from the config sheet (read-only)."""
    sheet = Path(__file__).resolve().parents[2] / "config" / "music-rewind.toml"
    channels = []
    try:
        data = tomllib.loads(sheet.read_text(encoding="utf-8"))
        variables = {k: str(v) for k, v in data.get("variables", {}).items()}
        for e in data.get("channels", []):
            if e.get("enabled", True):
                cid = str(e.get("id", ""))
                channels.append({"id": variables.get(cid[1:], cid) if cid.startswith("$") else cid,
                                 "label": e.get("display_name", cid),
                                 "playback": e.get("playback", "embed-first")})
    except Exception:
        channels = []
    return {"state": "registry-ready" if channels else "sheet-unreadable",
            "channels": channels, "sheet": "config/music-rewind.toml",
            "note": "embed-first, link-only; upstream ads/branding remain; no extraction/download/relay"}

def capabilities():
    steam = shutil.which("steam") is not None
    docker = shutil.which("docker") is not None
    bridge = _probe("https://freddy-imac.tailc7bdeb.ts.net:8490/health")
    caps = ["linux", "home-server-heart", "beacon", "device-modules", "teletext-reader", "gridcore-media"]
    if music_rewind()["channels"]: caps.append("music-rewind")
    vault_root = Path.home() / "Vaults" / "User"  # physical branch; ~/Vault UnionFS view
    vault_pub = (vault_root / "published").is_dir()
    if vault_pub: caps.append("vault-publisher")
    if (Path.home() / "Public").is_dir(): caps += ["sync-topology", "mirror-publisher"]
    if docker: caps.append("docker")
    if steam: caps.append("steam")
    if bridge["reachable"]: caps.append("apple-intelligence-bridge")
    return {
        "host": socket.gethostname(),
        "capabilities": caps,
        "steam": {"installed": steam,
                  "state": "installed" if steam else "pending-install",
                  "install": "sudo apt install steam-installer (Ubuntu multiverse, official Valve client); first launch needs Fred Steam login + licence accept"},
        "docker": {"installed": docker, "wordpress": "planned: local Docker/Depot WordPress for home wp-user features"},
        "bridge": bridge,
        "vault": {"root": str(vault_root), "view": str(Path.home() / "Vault"), "publisher": vault_pub,
                  "beacon_url": "https://dell-mint.tailc7bdeb.ts.net:8499/",
                  "source_of_truth": "dell-mint"}, "device_modules": {"api": "http://127.0.0.1:8484/api/modules?device=dell-mint", "devices": ["dell-mint","imac","macbook"]},
    }

def media_sources():
    """GridCore media sources — honest placeholders until each lane wires up."""
    return {"schema": "homenook.media/1", "sources": [
        {"id": "homenook", "label": "HomeNook", "state": "placeholder"},
        {"id": "steam", "label": "Steam", "state": "installed" if shutil.which("steam") else "pending-install"},
        {"id": "dtv", "label": "DTV", "state": "placeholder", "note": "no tuner wired"},
        {"id": "music-rewind", "label": "Music Rewind", "state": music_rewind()["state"],
         "note": "lean-back embed-first channel; launcher/Steam tile starts a session"},
    ], "music_rewind": music_rewind(), "teletext": {"panel": "40x25", "spread": "book", "surface": "/media"},
        "device_library": "sonic library catalogue --json"}

def status():
    return {"service": "homenook-heart", "status": "ok",
            **capabilities(),
            "services": {n: {**_probe(u), "unit": _unit(unit)} for n, u, unit in SERVICES},
            "cronova_shadow": _unit("cronova-shadow.timer")}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, obj, code=200):
        body = json.dumps(obj, indent=2).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/health":
            self._json({"status": "ok", "service": "homenook-heart"})
        elif self.path == "/sync":
            self._json(sync_status())
        elif self.path == "/network":
            self._json(network_inventory())
        elif self.path == "/media":
            self._json(media_sources())
        elif self.path == "/capabilities":
            self._json(capabilities())
        elif self.path in ("/", "/status"):
            if self.path == "/status" or "application/json" in self.headers.get("Accept", ""):
                self._json(status())
            else:
                s = status()
                rows = "".join(f"<li>{n}: {'up' if v['reachable'] else 'down'} ({v['unit']})</li>"
                               for n, v in s["services"].items())
                html = (f"<!doctype html><title>HomeNook Heart</title>"
                        f"<h1>HomeNook Heart — {s['host']}</h1>"
                        f"<p>Capabilities: {', '.join(s['capabilities'])}</p>"
                        f"<p>Steam: {s['steam']['state']} · Docker: {s['docker']['installed']}</p>"
                        f"<ul>{rows}</ul><p><a href='/status'>JSON status</a> · <a href='/network'>Home network</a> · <a href='/sync'>Sync topology</a></p>").encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers(); self.wfile.write(html)
        else:
            self._json({"error": "not found"}, 404)
    def do_POST(self): self._json({"error": "read-only"}, 405)
    do_PUT = do_DELETE = do_POST

def main():
    port = int(os.environ.get("HOMENOOK_HEART_PORT", "8488"))
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

if __name__ == "__main__":
    main()
