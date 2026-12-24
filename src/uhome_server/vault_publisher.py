"""Vault publishing seed — Dell as vault publishing source of truth.

Stdlib only. Canonical root ~/Vault/{binders,shared,published}, separate from
the empty ~/Documents/Vault MarkSmith seed. Publish = markdown binder ->
clean-edition staging under published/<slug>/ + receipt; Beacon serves
published/ read-only, tailnet-only. No auto-publish, no raw source serving.
Fail-closed: documents marked `personal: true` are never published.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys, tomllib
from datetime import datetime, timezone
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / "config" / "vault-publishing.toml"
SCAFFOLD = re.compile(r"<!--\s*scaffold\b.*?-->", re.S | re.I)

def _sub(value, variables):
    if isinstance(value, str):
        def rep(m):
            name = m.group(1) or m.group(2)
            return os.environ.get(name, variables.get(name, m.group(0)))
        return re.sub(r"\$\{(\w+)\}|\$(\w+)", rep, value)
    if isinstance(value, dict):
        return {k: _sub(v, variables) for k, v in value.items()}
    if isinstance(value, list):
        return [_sub(v, variables) for v in value]
    return value

def load_config(path=CONFIG):
    raw = tomllib.loads(Path(path).read_text())
    variables = {"HOME": str(Path.home()), **raw.get("variables", {})}
    # variables may reference earlier variables / $HOME
    for _ in range(3):
        variables = {k: _sub(v, variables) for k, v in variables.items()}
    cfg = _sub(raw, variables)
    cfg["_variables"] = variables
    return cfg

def vault_paths(cfg):
    v = cfg["vault"]
    return {k: Path(os.path.expanduser(v[k])) for k in
            ("root", "binders", "shared", "published", "receipts", "seed_vault")}

def ensure_structure(cfg):
    paths = vault_paths(cfg)
    for key in ("root", "binders", "shared", "published", "receipts"):
        paths[key].mkdir(parents=True, exist_ok=True)
    readme = paths["root"] / "README.md"
    if not readme.exists():
        readme.write_text(
            "---\ntitle: Vault (Dell canonical)\npersonal: false\n---\n\n"
            "# Vault — Dell publishing source of truth\n\n"
            "- `binders/` source binders (never served raw)\n"
            "- `shared/` shared material + publish receipts\n"
            "- `published/` clean editions, Beacon read-only tailnet-only\n\n"
            "`~/Documents/Vault` is the separate empty MarkSmith seed, not canonical.\n"
            "Legacy `DevStudio` symlink here is untouched pending Fred retire call.\n")
    return paths

def clean_edition(text):
    """Strip scaffold blocks; return None if personal (fail-closed)."""
    head = text[:2000]
    if re.search(r"^personal:\s*true\s*$", head, re.M | re.I):
        return None
    return SCAFFOLD.sub("", text).strip() + "\n"

def publish_binder(cfg, slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        raise ValueError(f"bad binder slug: {slug!r}")
    paths = ensure_structure(cfg)
    src = paths["binders"] / slug
    if not src.is_dir():
        raise FileNotFoundError(f"binder not found: {src}")
    dest = paths["published"] / slug
    dest.mkdir(parents=True, exist_ok=True)
    published, skipped = [], []
    for md in sorted(src.rglob("*.md")):
        rel = md.relative_to(src)
        cleaned = clean_edition(md.read_text())
        if cleaned is None:
            skipped.append(str(rel)); continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(cleaned)
        published.append({"path": str(rel),
                          "sha256": hashlib.sha256(cleaned.encode()).hexdigest()})
    if not (dest / "index.md").exists():
        lines = ["---", f"title: {slug}", "personal: false", "---", "",
                 f"# {slug}", ""] + [f"- [{p['path']}]({p['path']})" for p in published]
        (dest / "index.md").write_text("\n".join(lines) + "\n")
    receipt = {"binder": slug, "source": str(src), "published_to": str(dest),
               "at": datetime.now(timezone.utc).isoformat(),
               "documents": published, "skipped_personal": skipped,
               "beacon_url": cfg["publishing"]["beacon_url"]}
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    (paths["receipts"] / f"{stamp}-{slug}.json").write_text(json.dumps(receipt, indent=2))
    (dest / "_receipt.json").write_text(json.dumps(receipt, indent=2))
    return receipt

def status(cfg):
    paths = vault_paths(cfg)
    return {"source_of_truth": cfg["vault"]["source_of_truth"],
            "root": str(paths["root"]), "seed_vault_separate": str(paths["seed_vault"]),
            "binders": sorted(p.name for p in paths["binders"].iterdir() if p.is_dir()) if paths["binders"].exists() else [],
            "published": sorted(p.name for p in paths["published"].iterdir() if p.is_dir()) if paths["published"].exists() else [],
            "beacon_url": cfg["publishing"]["beacon_url"],
            "exposure": cfg["publishing"]["exposure"]}

def main(argv=None):
    ap = argparse.ArgumentParser(prog="vault-publisher")
    ap.add_argument("cmd", choices=["init", "publish", "status"])
    ap.add_argument("slug", nargs="?")
    args = ap.parse_args(argv)
    cfg = load_config()
    if args.cmd == "init":
        print(json.dumps({k: str(v) for k, v in ensure_structure(cfg).items()}, indent=2))
    elif args.cmd == "publish":
        if not args.slug: ap.error("publish needs a binder slug")
        print(json.dumps(publish_binder(cfg, args.slug), indent=2))
    else:
        print(json.dumps(status(cfg), indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
