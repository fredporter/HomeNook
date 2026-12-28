# HomeNook

Standalone Linux Steam gaming and media server with a controller-friendly
living-room console. HomeNook is an independently released uDOS product.

**Status: Independent Product Track.**
Steam gaming, local media, and a controller-friendly living-room console are
the focus for Release 1. HomeNook owns the uDOS-facing Home Assistant and
Matter integration for the automation pilot. The gateway, bridge contracts,
deployment guidance, and tests live in this repository. See the
[HomeNook rename and integration plan](docs/REVIVAL-PLAN-2026-09.md#homenook-rename-and-integration-ownership).

- [Canonical revival plan](docs/REVIVAL-PLAN-2026-09.md)
- [Evidence, retained work and backlog disposition](docs/REVIVAL-ASSESSMENT-2026-09.md)
- [First revival sprint, following Sonic](docs/SPRINT-01-REVIVAL-2026-09.md)
- [Historical README](docs/developer-notes/HISTORICAL-README-PRE-REVIVAL-2026-09.md)

Older setup guides and release claims describe previous attempts. Use the
revival plan for current scope; a tested installation guide is a sprint exit
requirement. This planning pass preserves runtime source for characterization.
There is no supported end-user quickstart yet — `QUICKSTART.md` and
`FIRST-TIME-INSTALL.md` are superseded stubs, and the pre-revival
guides under `server/` and `docs/SETUP.md` are historical evidence,
not install instructions (their per-repo venv steps conflict with
the one-canonical-venv rule and must not be followed on family hosts).

**Easy install (family hosts):** Sonic 0.1.0 one platform-detected
install link (GitHub Releases) — Linux `sonic_0.1.0_amd64.deb`
bootstrap, macOS interim `Sonic-0.1.0.command` launcher — then the
Setup Story and health proof. The 0.1.0 tag is pending gate 1, the
CmMint reference-USB boot test. Host roles: Dell = Linux host,
iMac = Apple host, MacBook = workstation. One canonical venv per
device (`~/Code/MarkSmith/backend/.venv`); family code runs from it
via `PYTHONPATH` — no per-repo venvs or alias symlinks.

Developer check that does work today, from the canonical venv:

```bash
cd ~/Code/HomeNook
PYTHONPATH=src ~/Code/MarkSmith/backend/.venv/bin/python -m uhome_server.cli --help
```

Known gap (2026-12-24): `scripts/install.sh --dry-run` currently
refuses to run without a product-owned `~/Code/HomeNook/.venv`, and
the canonical venv now carries `fastapi`/`uvicorn`/`markdown`
(added 2026-12-24, verified Dell/iMac/MacBook). Migrating
the installer/check scripts to the canonical venv is outstanding —
do not create a per-repo venv to work around it. The bundle target
`/opt/homenook/venv` in [docs/INSTALLER.md](docs/INSTALLER.md) is the
standalone appliance install root, not a family-host dev venv.

Dell host note: the media vault is `~/Vaults/User` (UnionFS retired);
the dedupe archive is `~/Vaults/User/shared/dedupe-archive`
(3.84GB reclaimed, 2026-12-24).

Implementation entry point: [Gemini handover](docs/developer-notes/GEMINI-HANDOVER.md).

## Vision (2026-12-28)

HomeNook is a product: the living-room home server and console, kept and developed as its own thing.

Part of the Swiss-army library: Skills, Snacks and markdown (memory) that
users arrange their way; break-off modules that just work standalone,
including cut-down installs on older machines; offline-first with the
user and home network at the centre; Sonic Screwdriver for Terminal
ops, CmMint for Desktop, Macs first-class; Depot-pinned third-party
software so outsourced pieces are no maintenance; rid proprietary where
a lean open replacement does the job. Canonical statement:
`~/Code/MarkSmith/docs/VISION.md` (github.com/fredporter/MarkSmith,
`docs/VISION.md`). Developer notes live in `docs/developer-notes/`,
separated from general docs and specs — see the docs index.
