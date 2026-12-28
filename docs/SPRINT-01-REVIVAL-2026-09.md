# HomeNook revival sprint 1 — follows Sonic

Status: ready for planning review; no runtime implementation claimed.
Objective: a repeatable standalone Linux media-and-Steam journey, with HA
owned separately. Scope is ordered by dependencies, not a promised calendar.

| ID | Deliverable / owner | Acceptance |
|---|---|---|
| HN-01 | HomeNook: characterize existing stacks | Isolated baseline report for Python tests and Vue build; compare duplicate server/React/Rust paths, route/asset inventory and one selected implementation; list failures explicitly |
| HN-02 | HomeNook + HA adapter: enforce boundary | HomeNook installs/starts with HA and all uDOS repos absent; HA adapter starts with HomeNook absent; no default HA routes/imports; extracted code retains provenance/tests; no duplicate scheduler |
| HN-03 | HomeNook: honest media/Steam lifecycle | Film plays with audio; Steam game launches; exit restores focus; process death, wrong provider credentials and unreachable provider report failure; queued request never reports playback success |
| HN-04 | HomeNook: standalone console and LAN client | Controller-only browse/play/back/settings and Steam return; second LAN client playback; authenticated commands; no secret material in UI/logs; optional providers degrade independently |
| HN-05 | HomeNook: state and packaged install | Installed wheel/console works outside checkout; UDOS_HOME override; backup/migrate legacy state; reboot; upgrade and rollback; uninstall retains media and HA |
| HN-06 | HomeNook + Sonic: distribution handoff | Versioned manifest/checksums and application health contract; same artifact works manually and through qualified Sonic operations; no duplicate disk writer; unsupported operations remain explicit |
| HA-01 | Separate HA repo: connection/API contract | Real HA REST + WebSocket auth, reconnect and unavailable states; own command allowlist; device state observed from upstream; no HomeNook dependency |
| INT-01 | uCore/uCode/uFlow: optional cards/contracts | Separate HomeNook and HA uihub cards; each disabled independently; existing host registration mechanism reused; cross-product workflow calls public contracts and records outcomes |

HN-01 → HN-02 → HN-03 → HN-04 → HN-05 → HN-06 is the critical path.
HA-01 and INT-01 are independent integration work; they must not prevent the
standalone HomeNook acceptance demo. Do not expand the sprint into a full HA
or Matter commissioning UI rebuild. Upstream HA provides commissioning.

Required test assets: one qualified Linux x86-64 host with display/GPU/audio,
a controller, a user-owned Steam game/account, lawful sample media, a Jellyfin
instance and a second LAN client. HA integration acceptance additionally needs
an HA instance and, for a Matter claim, an actual supported device/network.
Record distro/kernel/GPU/driver, package versions, test procedure and results.
Mock tests support development; they do not substitute for these acceptance runs.

Release exit: clean-machine installation and reboot reproduce the journey;
failures are visible; standalone survives uDOS/HA absence; rollback and uninstall
are documented and tested. Otherwise label the build experimental and list
unmet gates. Start DVR, advanced streaming and appliance recipes afterward.

## Implementation handover — 12 September 2026

Pre-work is consolidated in [Gemini handover](developer-notes/GEMINI-HANDOVER.md).
Planning is complete; runtime implementation and real-provider qualification
remain open. Follow the handover for current entry points and acceptance gates.

## HN-03 honest lifecycle — implementation record

Implemented in the code (mock/stub-level evidence, see below):

- Presentation launch goes through `DesktopSessionRunner` when process
  launch is enabled (`HOMENOOK_LAUNCH_PROCESS=1`, a `--launch-process` CLI
  flag, an injected runner/spawner in tests, or `launch_process` on the
  REST/HA command surface). The runner requires a display, spawns without a
  shell (`steam -tenfoot` for `steam-console`), and its handle is polled:
  clean exit, crash exit, and zombie children are observed, focus returns to
  the console, and a failed spawn (missing binary, no display) is persisted
  as `lifecycle_state: failed` with an `issue` — never reported as started.
  Without process launch enabled, `start()` records intent only
  (`launching`), and the launcher routes return `"launching"`, not
  `"started"`. Focus in `get_status()` is `"console"` whenever nothing is
  verified running.
- Permission-denied liveness/signalling is treated as *alive but not
  controllable*: `os.kill(pid, 0)` raising `PermissionError` means the
  process exists. A failed SIGTERM/SIGKILL now reports `failed` with an
  issue instead of silently claiming termination.
- Playback: `handoff()` only ever queues (`status: queued`,
  `acknowledged: False`). `reconcile()` is the only path to `playing`, and
  only from an observed Jellyfin `/Sessions` entry for that item. Provider
  failures are classified — `issue_kind: auth_failed` (Jellyfin rejected the
  API key, HTTP 401/403), `unreachable`, `not_configured`, `bad_payload` —
  so wrong credentials and an unreachable provider both report failure
  without conflating them, and credentials are never echoed in issues.
- The thin media/play page no longer claims `status: playing` (45%
  progress) for a hardcoded placeholder item; it reports `queued`.

Not yet proven (hardware/provider qualification per the sprint's required
test assets): a real film playing *with audio* on a qualified Linux
x86-64 host, a real user-owned Steam game launching and exiting back to the
console with focus restored in a live desktop session, and the same journey
against a real Jellyfin instance. The tests stub the spawner with real
short-lived child processes and stub Jellyfin's HTTP layer; they prove the
lifecycle state machine and its failure reporting, not appliance playback.
Do not claim HN-03 acceptance from these tests alone.
