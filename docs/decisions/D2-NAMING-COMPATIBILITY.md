# D2 — Naming and compatibility

- **Status:** Round 2 landed, 12 December 2026. The alias, reader and
  rollback contract below is implemented additively; no runtime contract
  was broken. D2-Q1 (upstream `home-nest`), D2-Q2 (distribution name) and
  the module-body move remain deferred with reasons recorded in
  "Round 2 outcome".
- **Decision owner:** Wizard/owner
- **Supersedes:** nothing. Records the rename already completed by `05e0210`
  (the 0.1.0 rename commit) and `3b3ca3b`.

This record names the retired product spelling descriptively rather than
literally, so the audit check in "Inventory after Round 1" stays a clean
mechanical grep. The old spellings remain discoverable through those commit
subjects and the archived documents.

## Decision

The product name is HomeNook everywhere it is visible: UI labels, active
documentation, workspace files, artifact names, CI and installer references and
discovery metadata. The internal `uhome` namespace — distribution name, import
module, environment variables, state filenames and the bundle manifest — keeps
its current spelling until each contract has a named alias, a migration and a
rollback step.

Round 1 closed the wording. It renamed no runtime contract.

## What Round 1 changed

| Surface | Change |
| --- | --- |
| `apps/console/src/styles/now-playing-scale.css` | The override comment used the retired product spelling; it now reads `HomeNook`. |
| `pyproject.toml` | The description and keywords name `homenook`; `uhome` is no longer a keyword. |
| `.github/workflows/release.yml` | The wheel gate asserts `homenook --version`, then keeps asserting the deprecated `uhome` alias. |

Entry points, distribution name and package data are untouched, and both
`twine check --strict` and the console build pass — no metadata key or asset key
moved.

## Inventory after Round 1

| Surface | Former camel case | Former lower case | Former upper case |
| --- | --- | --- | --- |
| Tracked file paths (`git ls-files`) | 0 | 0 | 0 |
| Tracked file contents (`git grep`) | 0 | 0 | 0 |
| Ignored caches (`.mypy_cache/`, `.gitignore`) | stale only | — | — |
| Git history (rename commits) | `05e0210`, `3b3ca3b` | `05e0210` | — |

The audit check is a case-insensitive `git grep` for the former product name in
camel, lower and upper case, run from the repository root: it must return no
hits in tracked files. Historical records keep the names used at the time, as
the revival plan requires.

## Boundary: `home-nest` is not a rename target

`home-nest` (kebab case) is a live export path of the external package
`@udos/usx-tokens`, consumed through the alias in `apps/console/vite.config.ts`
and documented in `docs/USX-NPM-STRUCTURE.md`. The console imports
`@udos/usx-tokens/home-nest/{console-grid,controller-focus,media-player,display-profiles}.css`
from `apps/console/src/main.ts`.

USX tokens have one home in uCore, and this repository must not vendor or fork
them (`docs/architecture.md`). Renaming `home-nest` here would break the console
build and create a fork. Only the prose word was wrong; the paths were already
correct.

## The real compatibility surface: `uhome` ⇄ `homenook`

| Locator | State |
| --- | --- |
| `pyproject.toml` `name = "uhome-server"` | still `uhome` (distribution rename deferred, D2-Q2) |
| `pyproject.toml` `[project.scripts]` | canonical `homenook*` plus deprecated `uhome*` aliases in the same table |
| `src/uhome_server/` | module path; body stays, with `src/homenook_server/` aliasing it under the canonical name |
| `src/uhome_server/config.py` | `homenook.json` → `uhome.json` → `legacy-uhome.json` → `wizard.json` via `_config_candidates()` |
| `UDOS_HOME` | retained shared contract; `HOMENOOK_HOME` read ahead of it |
| `homenook-bundle.json` | installer manifest (canonical); `uhome-bundle.json` read as fallback |
| `scripts/install.sh` | `HOMENOOK_HOME`, install root `/opt/homenook` |
| `/opt/homenook`, `homenook-server.service`, `sites-available/homenook` | already renamed |
| `scripts/run-homenook-server-checks.sh` | canonical; `run-uhome-server-checks.sh` forwards to it |
| `scripts/validate-install.sh` | probes `homenook` / `homenook-server` first, deprecated names as fallback |

The product rename is done. What remains is this alias and migration contract.

## Round 2 outcome

| Contract | Round 2 outcome | Rollback |
| --- | --- | --- |
| Import module `uhome_server` | `src/homenook_server/__init__.py` aliases the implementation via a meta-path finder; both names resolve to the same module objects when `homenook_server` is imported first (ordering contract documented in the shim) | Delete `src/homenook_server/`; `uhome_server` imports unaffected |
| Distribution `uhome-server` | **Deferred (D2-Q2 open)** — first PyPI upload binds the name permanently; entry points (`homenook*` canonical, `uhome*` deprecated aliases) and the release gate stay as Round 1 left them | n/a — nothing moved |
| State file `uhome.json` | `homenook.json` heads `_config_candidates()` ahead of `legacy-uhome.json` and `wizard.json`; first write copies the loaded payload into `homenook.json`, the legacy file is never rewritten | Rename `homenook.json` back to `uhome.json`; the legacy chain still reads it |
| `UDOS_HOME` | **Retained** as the shared cross-product contract (D2-Q3); `HOMENOOK_HOME` is read ahead of it in the environment and as a settings key | Unset `HOMENOOK_HOME`; `UDOS_HOME` still resolves exactly as before |
| `uhome-bundle.json` | `homenook-bundle.json` is canonical on write; `find_bundle_manifest_path` reads the legacy name as fallback and the canonical name wins when both exist (D2-Q4 answered: reader, not freeze). Example bundles regenerated under the new name | Rename the manifest back; the reader accepts either name |
| `scripts/run-uhome-server-checks.sh` | Canonical `scripts/run-homenook-server-checks.sh` added; the old path is a forwarding wrapper. CI, installer, first-run launcher, docs and tests call the canonical name | The wrapper keeps the old path working unchanged |
| CLI aliases `uhome*` | **Kept** — release gate still asserts the alias; `scripts/validate-install.sh` now prefers `homenook` / `homenook-server` and falls back to the deprecated names | Re-adding entry points was never needed; they still ship |
| Duplicate workspace `uHome.code-workspace` | Removed; `HomeNook.code-workspace` is canonical and nothing referenced the other file | n/a |

Round 2 also landed the validation the revival plan requires
(`tests/test_upgrade_path.py`): a synthetic pre-rename fixture (D2-Q5 —
no prior installation is available to test against) boots, serves the
thin media surface with the gateway disabled, and migrates `uhome.json`
into `homenook.json` on first write; a clean install boots the same way.

## Round 2 carry-forward (original plan)

Each row needs its alias, reader and rollback before it moves. None of it lands
in this round.

| Contract | Round 2 shape | Rollback |
| --- | --- | --- |
| Import module `uhome_server` | Ship `homenook_server` re-exporting the current module, or keep the module and rename only the distribution | Keep the old module importable for one minor release |
| Distribution `uhome-server` | Rename in a minor release with a deprecation note | The old wheel stays on the previous tag |
| State file `uhome.json` | Add `homenook.json` ahead of `legacy-uhome.json` in `_config_candidates()`, then copy on first write | Rename the new file back; the legacy chain still reads it |
| `UDOS_HOME` | Read `HOMENOOK_HOME` first, fall back to `UDOS_HOME` (or freeze it per D2-Q3) | Unset the new variable; `UDOS_HOME` still resolves |
| `uhome-bundle.json` | Add `homenook-bundle.json` with a compatibility reader, or freeze the installer contract per D2-Q4 | The manifest filename is unchanged until the reader ships |
| `scripts/run-uhome-server-checks.sh` | Rename with a forwarding wrapper, then update `validate.yml` and the docs that cite it | The wrapper keeps the old path working |
| CLI aliases `uhome*` | Drop only when `scripts/validate-install.sh` and the remaining docs call `homenook` | Re-add the entry points; they map to the same `main()` |

Round 2 also owes the validation the revival plan requires: a clean install and
an upgrade from an existing installation.

## Deferred, with reasons

| Deferred | Why |
| --- | --- |
| Module body `src/uhome_server/` stays put | The alias lands the canonical import name without rewriting 336 files; moving the body needs its own card |
| Distribution rename `uhome-server` → `homenook-server` | The first PyPI upload binds the name permanently (`docs/RELEASE-POLICY.md`); D2-Q2 open |
| `home-nest` in uCore | Upstream-owned, see D2-Q1 |
| `server/` stale mirror, `tests_archived_stale/`, root React `src/` | Flagged stale in `pyproject.toml`; out of scope |
| Historical docs (`docs/archive/`, `HISTORICAL-README-*`, `docs/STATUS.md`) | Kept searchable under the names used at the time |

## Open questions

1. **D2-Q1 — `home-nest` upstream.** Accept it permanently as uCore's path, or
   request a `homenook` rename upstream with a re-export shim? Blocks Round 2 CSS
   naming only. **Still open** — untouched, per the boundary above.
2. **D2-Q2 — package identity.** Rename the distribution and module in 0.2.0, or
   hold `uhome-server` until 1.0.0? What deprecation window and alias-drop
   version? **Still open** — the module alias landed; the distribution did
   not move.
3. **D2-Q3 — `UDOS_HOME`.** Rename it, or freeze it as a shared cross-product
   contract? `docs/IMPLEMENTATION-CONTRACTS.md` proposes `$UDOS_HOME/homenook`,
   which is a subdirectory, not a rename. **Answered in Round 2: retained**
   as the shared contract, with `HOMENOOK_HOME` read ahead of it.
4. **D2-Q4 — `uhome-bundle.json`.** Add `homenook-bundle.json` with a
   compatibility reader, or freeze the installer contract? **Answered in
   Round 2: compatibility reader shipped**, canonical name on write.
5. **D2-Q5 — Round 2 entry.** Is a prior `uhome` installation available to test
   the upgrade path, or must Round 2 build a synthetic legacy fixture?
   **Answered in Round 2: synthetic fixture built** (`tests/test_upgrade_path.py`);
   no prior installation was available.

## Consequences

- The visible name is HomeNook and the checks that prove it are cheap to re-run.
- `uhome` stays in `pyproject.toml` (the distribution name) until D2-Q2 is
  answered; everywhere else it survives only as a documented fallback —
  a reader, a wrapper or a probe order — never as the canonical name.
- Every Round 2 alias ships with its rollback in the "Round 2 outcome"
  table, and each rollback was exercised by a test in the same commit:
  unset `HOMENOOK_HOME` and `UDOS_HOME` resolves as before; rename
  `homenook.json` or `homenook-bundle.json` back and the legacy chain
  reads them; delete the shim and `uhome_server` imports are unaffected.

## Alternatives rejected

| Option | Why not |
| --- | --- |
| Rename `home-nest` in this repository | Forks a package uCore owns and breaks the console build |
| Rename distribution and module in Round 1 | Binds a PyPI name and rewrites 336 files before any alias exists |
| Rename state files without a reader | Existing installations would boot with empty configuration |
