# Ollama archive audit — benchmarking, roundtable, hivemind, agents

Date: 2026-12-24 (late evening, Brisbane). Report-only; no code changed.
Hosts checked: Dell `~/Code/ARCHIVED-2026-12-24/` (DevStudio 488M,
uConnect 90M, uServer 1.3G, uCode1–4, Vendor, cleanup/units backups),
iMac `~/Code/Archived/` (84K) + `~/Code/ecosystem/` (17M, docs),
MacBook unreachable at audit time (SSH closed; its earlier lane-C
manifest is referenced from OllamaAddon README).

## Judging principle (Fred, 2026-12-24)

Lanes/drift: coding agents are only needed for advanced
development/backend; the user workflow needs general knowledge,
assistive skills and low-power agents. Anything whose centre of
gravity is code generation, multi-agent orchestration or cloud
routing is drift unless it clearly serves the assistive lane.

## Current state (the baseline)

- **OllamaAddon** (current repo): iMac-only Ollama, loopback
  127.0.0.1:11434, never exposed; Dell/MacBook call through the
  authenticated SnackMachine bridge (tailnet Serve :8490,
  `/ollama/{status,generate,embed}`), MCP tools
  `ollama_status/generate/embed`, fail-closed, no cloud fallback.
  Apple Intelligence first via the same bridge.
- Live iMac models at audit: `llama3.2:3b` (2.0GB) plus bake-off
  arrivals `qwen3.5:9b` (7.6GB) and `gemma4:e4b` (9.5GB). The
  one-general-model rule means two of these are temporary evidence,
  not a library.
- **MarkSmith already carries the useful descendants** (see below):
  durable roundtable jobs, local-assistant purposes/roles,
  `scripts/ollama_models.py` model-library manager with a model
  roundtable/ranking, `config/model-policy.json`, and a LiteLLM
  provider router (Ollama lane gated off by default).

## Roundtable (Fred's correction: roundtable, not routtable)

Two different things share the name; both already live in current
MarkSmith, neither exists in the archive (grep for `roundtable`
across `ARCHIVED-2026-12-24/` = 0 hits):

1. **Job roundtable** — `backend/app/services/roundtable_jobs.py`
   (431 lines) + `local_assistant.py` (1,155 lines). One adequate
   local model runs Research → Create → Review sequentially for
   purposes project/knowledge/creative/research/processing.
   Durable SQLite queue, single-flight, restart resumes at first
   missing pass, attempts capped, results stay `personal-proposal`
   with `saved: false` until the user saves. No tools, no Vault
   writes, no loop. Tests: `test_roundtable_jobs.py` (cancel,
   restart, caps, deadline, lineage).
   Verdict: **KEEP — this is exactly the user-workflow lane**:
   general knowledge + assistive, low-power, bounded. It is the
   strongest archived-era idea, already ported and hardened.
   Remaining work is wiring, not invention: point
   `resolve_roundtable_model` at the bridge-served iMac model so
   Dell jobs run against llama3.2:3b (or the bake-off winner)
   instead of assuming a local Ollama. Effort: small (half day
   incl. tests). Also surface it in the new Ollama Settings tab as
   "roundtable model" so the choice is visible, M4+ Mac only.
2. **Model roundtable** — `scripts/ollama_models.py roundtable()`
   + `ollama_models` skill action. Same canary task through each
   candidate model; records ok/seconds/chars/sample to
   `ranking.json` (`udos.ollama.ranking/1`); `pick` is advisory,
   policy wins on quality. Lockfile prevents concurrent roundtables
   thrashing one Ollama.
   Verdict: **KEEP, extend slightly** (see Benchmarking). This is
   the benchmarking harness Fred remembered; it survived into
   current code. Effort to run against the three live iMac models
   via bridge: small. Naming collision with (1) is real — rename
   in UI copy to "model bake-off" vs "roundtable job" (docs/copy
   only, small).

## Benchmarking

Archived:
- `uConnect/packages/udos/commands/bench.ts` (232 lines): `udo
  bench`, Python-vs-Rust grid parse/render/feed/serialisation.
  Not Ollama, not models. Verdict: **RETIRE** for this lane
  (GridCore perf belongs to uCode if ever needed; ucode1/ucode2
  commands it shells to are archived).
- `DevStudio/docs/specs/AGENT_EVALUATION.md` (BenchBench, draft,
  54 lines) + `docs/research/olmo-eval-benchbench-integration.md`:
  creativity/self-awareness/code-gen/planning/tool-use scoring for
  a DevStudio agent MCP tool. Never built. Verdict: **RETIRE** —
  coding-agent drift by the lanes principle; measuring agent
  creativity serves neither workflow.
- Model notes inside archived `config/models.yaml` (see below)
  are anecdote, superseded by measured ranking + policy receipts
  (e.g. qwen3:4b rejection receipt in current model-policy).

Current gap worth one small port: the model roundtable ranks by
**latency then chars**, and `model-policy.json` itself warns
"latency is not faithfulness" (llama3.2:3b invented an owner;
mistral:7b kept to source). Add assistive-lane canaries with
faithfulness checks — summarise / rewrite / format / extract-tasks
with planted names, dates, amounts that must survive verbatim —
scored pass/fail before speed. That judges models on user-workflow
work, not code-gen. Effort: small–medium (canary set + scorer in
`ollama_models.py`, reuse writing_assist modes). This also settles
llama3.2:3b vs qwen3.5:9b vs gemma4:e4b on evidence, then prune
to one general model per Fred's rule.

## Hivemind

- Runtime: `DevStudio/skills/hivemind/daemon.py` (152 lines) is
  only a wrapper around `uConnect/snackbar/provider_router.py`
  (480 lines) — routes chat to Ollama/OpenRouter/OkLocal from
  `models.yaml`, loads secrets from `.env` files, served on
  11435. Unit retired 2026-12-24 cleanup; process gone.
  Verdict: **RETIRE runtime.** Superseded three times over:
  MarkSmith `provider_router.py` (LiteLLM, secret-store keys,
  Ollama gated), `model-policy.json` (capability → tier policy,
  Apple Intelligence first), SnackMachine bridge (authenticated,
  tailnet-only, fail-closed). Reviving hivemind would reintroduce
  `.env` secrets and a second router — pure drift.
- Research: `DevStudio/docs/research/hivemind-duplicate-work-
  avoidance.md` (273 lines) + prevention twin +
  `specs/HIVEMIND_DURABLE_EXECUTION.md`: deterministic workflow
  IDs, checkpoint/resume, cached results, branch fork/merge.
  Verdict: **KEEP AS DOCS, port patterns not code.** The
  duplicate-work patterns are already the late-shift/Wizard
  discipline (rotation state, receipts, single-flight roundtable
  lock, Cronova spool). Worth one citation from the Wizard roster
  so the reasoning is findable. Effort: trivial (link), no daemon.

## Agent routing / orchestration

- `DevStudio/bin/agent-router.js` (503 lines) + `config/agent-
  router.json`: weighted routing (capability .35, cost .20,
  latency .15, success .20, load .10) across snackbar-mac,
  ollama-local qwen2.5-coder:7b, qqcode-tui, hivemind-linux, …
  Verdict: **RETIRE.** This is the coding-agent lane Fred just
  fenced off; capabilities are code-generation/review/debugging,
  endpoints are stale (localhost:8486/11434), success rates are
  invented constants. Cronova capability routing + model-policy
  already cover the honest subset (which host, which tier).
  The one reusable idea — declare capabilities in a config sheet,
  route by declaration — already lives in device-modules and
  model-policy. Effort to revive: large; value: negative.
- `DevStudio/config/AGENT_CONFIGS.md`, `.github/agents/*`
  (incl. test-benchmark.agent.md), rust devstudio-agent:
  **RETIRE**, same reasoning.
- Swarmy-manager (retired unit in cleanup archive): **RETIRE**,
  already stopped/disabled with backup.

## Model registry / Ollama ops (archived)

- `DevStudio/config/models.yaml` + `uServer/config/models.yaml`
  (~200 lines each): 16 models, `free_first` routing, LAN server
  `192.168.20.11:11434`, MacBook disk budget 8GB, defaults
  qwen2.5-coder:7b / qwen2.5:1.5b. Verdict: **RETIRE.** Current
  `model-policy.json` is the descendant with receipts, budgets
  (60GB library, 20GB free floor, 30-day expiry) and Apple-first
  tiers. Coder-model defaults are drift; raw LAN Ollama exposure
  contradicts the bridge design.
- `uServer/scripts/setup-ollama-mdns.sh`, `ollama-cleanup.sh`,
  oklocal-pod service/config: **RETIRE.** mDNS discovery and a
  branded-Ollama pod solve problems the tailnet bridge removed.
- uConnect UI surfaces mentioning Ollama (AssistUISurface,
  DevStudioSurface, UIHubManager): **RETIRE.** The new UIHub
  Ollama card + System Settings tab (M4+ Mac) is the clean
  descendant; do not port React-era surfaces.
- iMac `~/Code/Archived/ollama-2026-12-24/` holds only
  `modules.toml.before`; `ecosystem/` Ollama mentions are docs.
  Nothing to port. Depot `ollama/Ollama-darwin.zip` pin stays.

## Recommendations, in order

| # | Item | Verdict | Effort |
|---|------|---------|--------|
| 1 | Job roundtable → bridge model wiring + Settings visibility | Keep/port (wiring) | Small |
| 2 | Model roundtable faithfulness canaries (assistive tasks), settle bake-off, prune to one model | Keep/extend | Small–medium |
| 3 | Rename UI copy: model bake-off vs roundtable job | Keep (copy) | Trivial |
| 4 | Hivemind duplicate-work research cited from Wizard roster | Keep docs | Trivial |
| 5 | Hivemind daemon, provider_router (archived), agent-router, BenchBench, bench.ts, models.yaml, mDNS/oklocal, uConnect Ollama surfaces, swarmy | Retire (stay archived) | None |

Net: the archive's useful Ollama-era ideas — roundtable,
measured model ranking, policy-over-reputation, duplicate-work
discipline — already survived into MarkSmith/OllamaAddon in
assistive-lane form. What remains archived is the coding-agent
orchestration layer, which Fred's lanes principle retires.
No resurrection needed; finish the wiring and the canaries.
