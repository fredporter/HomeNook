import base64, json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
os.environ["VERIFY_HOME"] = tempfile.mkdtemp()
import portal

def make_identity(tmp):
    key = Path(tmp)/"id"
    subprocess.run(["ssh-keygen","-t","ed25519","-N","","-f",str(key)],check=True,capture_output=True)
    pub = Path(str(key)+".pub").read_text().strip()
    Path(portal.ROOT).mkdir(parents=True, exist_ok=True)
    (Path(portal.ROOT)/"identities.json").write_text(json.dumps({"fred": pub}))
    return key

def sign(key, nonce):
    r = subprocess.run(["ssh-keygen","-Y","sign","-f",str(key),"-n",portal.NAMESPACE],
                       input=nonce.encode(), capture_output=True, check=True)
    return base64.b64encode(r.stdout).decode()

def test_verify_ok_and_replay_fails():
    with tempfile.TemporaryDirectory() as tmp:
        key = make_identity(tmp); p = portal.Portal()
        c = p.challenge("fred")
        ok, res = p.verify("fred", c["nonce"], sign(key, c["nonce"]))
        assert ok and res["token"]
        ok2, _ = p.verify("fred", c["nonce"], sign(key, c["nonce"]))
        assert not ok2

def test_unknown_and_bad_sig_fail_closed():
    with tempfile.TemporaryDirectory() as tmp:
        make_identity(tmp); p = portal.Portal()
        assert p.challenge("mallory") is None
        c = p.challenge("fred")
        ok, why = p.verify("fred", c["nonce"], base64.b64encode(b"junk").decode())
        assert not ok and why == "signature-rejected"
