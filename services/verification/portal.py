#!/usr/bin/env python3
"""Local verification portal seed — signed-challenge, fail-closed.

No passwords anywhere. A client proves possession of an enrolled SSH
private key by signing a single-use, short-lived challenge with
`ssh-keygen -Y sign -n udo-verification`. The portal verifies against
enrolled public keys with `ssh-keygen -Y verify`. Success mints a
short-lived HMAC session token (server key file, 0600).

Binds loopback only; expose tailnet-only via Tailscale Serve.
Audit log records identity/result/nonce-hash only, never signatures.
"""
import base64, hashlib, hmac, json, os, secrets, subprocess, tempfile, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(os.environ.get("VERIFY_HOME", Path.home()/".config/udo-verification"))
PORT = int(os.environ.get("VERIFY_PORT", "8496"))
NAMESPACE = "udo-verification"
CHALLENGE_TTL = 120
TOKEN_TTL = 900

def load_identities():
    cfg = ROOT/"identities.json"
    if not cfg.exists():
        return {}
    return json.loads(cfg.read_text())  # {identity: "ssh-ed25519 AAAA... comment"}

def server_key():
    p = ROOT/"server.key"
    if not p.exists():
        ROOT.mkdir(parents=True, exist_ok=True)
        p.write_bytes(secrets.token_bytes(32)); p.chmod(0o600)
    return p.read_bytes()

class Portal:
    def __init__(self):
        self.challenges = {}  # nonce -> (identity, expiry)
        self.failures = {}    # identity -> [timestamps]
    def challenge(self, identity):
        if identity not in load_identities():
            return None
        nonce = secrets.token_urlsafe(32)
        self.challenges[nonce] = (identity, time.time()+CHALLENGE_TTL)
        return {"identity": identity, "nonce": nonce, "expires_in": CHALLENGE_TTL,
                "sign": f"printf %s {nonce} | ssh-keygen -Y sign -f <private_key> -n {NAMESPACE}"}
    def verify(self, identity, nonce, signature_b64):
        now = time.time()
        recent = [t for t in self.failures.get(identity, []) if now-t < 300]
        if len(recent) >= 5:
            return False, "rate-limited"
        entry = self.challenges.pop(nonce, None)  # single-use, always consumed
        if not entry or entry[0] != identity or entry[1] < now:
            return self._fail(identity, "bad-or-expired-challenge")
        pub = load_identities().get(identity)
        if not pub:
            return self._fail(identity, "unknown-identity")
        try:
            sig = base64.b64decode(signature_b64, validate=True)
        except Exception:
            return self._fail(identity, "bad-signature-encoding")
        with tempfile.TemporaryDirectory() as td:
            allowed = Path(td)/"allowed_signers"
            allowed.write_text(f"{identity} {pub}\n")
            sigfile = Path(td)/"sig"; sigfile.write_bytes(sig)
            r = subprocess.run(["ssh-keygen","-Y","verify","-f",str(allowed),
                                "-I",identity,"-n",NAMESPACE,"-s",str(sigfile)],
                               input=nonce.encode(), capture_output=True, timeout=10)
        if r.returncode != 0:
            return self._fail(identity, "signature-rejected")
        self.failures.pop(identity, None)
        exp = int(now+TOKEN_TTL)
        msg = f"{identity}.{exp}".encode()
        token = base64.urlsafe_b64encode(msg).decode()+"."+hmac.new(server_key(), msg, hashlib.sha256).hexdigest()
        self._audit(identity, nonce, "verified")
        return True, {"identity": identity, "token": token, "expires_in": TOKEN_TTL}
    def _fail(self, identity, why):
        self.failures.setdefault(identity, []).append(time.time())
        self._audit(identity, "", f"rejected:{why}")
        return False, why
    def _audit(self, identity, nonce, result):
        ROOT.mkdir(parents=True, exist_ok=True)
        line = {"ts": int(time.time()), "identity": identity, "result": result,
                "nonce_sha256": hashlib.sha256(nonce.encode()).hexdigest()[:16] if nonce else ""}
        with open(ROOT/"audit.jsonl","a") as f: f.write(json.dumps(line)+"\n")

PORTAL = Portal()

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body))); self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"status":"ok","service":"udo-verification",
                             "identities": sorted(load_identities())})
        else:
            self._json(404, {"error":"not-found"})
    def do_POST(self):
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        except Exception:
            return self._json(400, {"error":"bad-json"})
        if self.path == "/challenge":
            c = PORTAL.challenge(str(data.get("identity","")))
            return self._json(200, c) if c else self._json(403, {"error":"unknown-identity","fail_closed":True})
        if self.path == "/verify":
            ok, res = PORTAL.verify(str(data.get("identity","")), str(data.get("nonce","")),
                                    str(data.get("signature_b64","")))
            return self._json(200, {"verified":True, **res}) if ok else \
                   self._json(401, {"verified":False,"error":res,"fail_closed":True})
        self._json(404, {"error":"not-found"})

if __name__ == "__main__":
    server_key()
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
