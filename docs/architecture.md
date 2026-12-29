# HomeNook Architecture — uCore Relationship

**Last updated:** 2026-07-08

---

## Overview

HomeNook is a **standalone** Linux Mint Cinnamon home media console. It can operate independently without uCore. However, when uCore is present, HomeNook integrates for identity, diagnostics, container management, and controller events.

```
┌──────────────────────────────────────────────────────────────┐
│  Linux Mint Cinnamon                                         │
│                                                               │
│  ┌─────────────────────────┐  ┌──────────────────────────┐  │
│  │  HomeNook               │  │  uCore (optional)         │  │
│  │  ┌───────────────────┐  │  │  ┌────────────────────┐  │  │
│  │  │ Console (Vue 3)   │  │  │  │ SnackMachine (:8484)   │  │  │
│  │  │ :8080 (nginx)     │  │  │  │ - identity         │  │  │
│  │  │                   │◄─┼──┼──│ - health           │◄─┤  │
│  │  │ useController.ts  │  │  │  │ - controller WS    │  │  │
│  │  │ ← keyboard        │  │  │  │ - Docker mgmt      │  │  │
│  │  │ ← Web Gamepad API │  │  │  └────────────────────┘  │  │
│  │  │ ← SnackMachine WS ↻   │  │  │                            │  │
│  │  └────────┬──────────┘  │  └──────────────────────────┘  │
│  │           │ fetch()      │                                 │
│  │  ┌────────▼──────────┐  │                                 │
│  │  │ HomeNook API     │  │                                 │
│  │  │ (:7890)           │──┼──► Jellyfin (:8096)            │
│  │  │ /api/identity ────┼──┼──► SnackMachine identity          │
│  │  │ /api/ha/* ────────┼──┼──► Home Assistant (:8123)     │
│  │  │ /api/library/* ───┼──┼──► Jellyfin library            │
│  │  └───────────────────┘  │                                 │
│  └─────────────────────────┘                                 │
│                                                               │
│  Shared:                                                      │
│  ┌─────────────────────────┐                                  │
│  │ USX Design Tokens (CSS) │ ← uCore/packages/usx-tokens/   │
│  │ colors, spacing, touch  │   canonical home               │
│  └─────────────────────────┘                                  │
└──────────────────────────────────────────────────────────────┘
```

## Integration Points

### 1. Identity (Soft Dependency)

| HomeNook Endpoint | uCore Endpoint | Behavior |
|---|---|---|
| `GET /api/identity` | `SnackMachine :8484/v1/identity` | Proxies to SnackMachine. If SnackMachine is down, returns `{ initialized: false, user_id: null }` — HomeNook operates normally. |

### 2. Controller Bridge (Soft Dependency)

| Component | Connection | Behavior |
|---|---|---|
| `useController.ts` | `ws://localhost:8484/controller` | WebSocket to SnackMachine for OS-level gamepad events. Falls back to keyboard navigation and Web Gamepad API. |

### 3. Docker Testing (Soft Dependency)

| Script | uCore Facility | Behavior |
|---|---|---|
| `scripts/test-install-docker.sh` | uCore Docker manager (or direct Docker) | Spins up Mint 22 container, runs full install/verify/uninstall cycle. |

### 4. USX Design Tokens (Hard Dependency — via uCore)

| Package | Location | Role |
|---|---|---|
| `@udos/usx-tokens` | `uCore/packages/usx-tokens/` | Canonical source for CSS custom properties. HomeNook console imports from this location. |

## Standalone Mode

HomeNook runs without uCore:

| Feature | Without uCore | With uCore |
|---|---|---|
| Identity | `uninitialized` | `user_id`, `codeword`, `session_id` |
| Controller | Keyboard + Web Gamepad API | + SnackMachine OS-level gamepad |
| Docker tests | `docker` CLI directly | uCore container manager |
| USX tokens | Symlinked/copied from uCore repo | Shared package workspace |

## Startup Order

```
1. Jellyfin (:8096)      — media server
2. uCore SnackMachine (:8484) — identity + controller (optional)
3. HomeNook API (:7890)  — media/HA/settings orchestrator
4. nginx (:8080)          — serves Vue 3 console SPA
```

## Key Design Decisions

1. **HomeNook is the primary UX** — uCore augments, doesn't gate
2. **Identity is optional** — HomeNook works without login
3. **Tokens live in uCore** — single source of truth for USX CSS across the uDos ecosystem
4. **SnackMachine bridges the OS** — gamepad, diagnostics, container management
5. **Docker, not bare-metal** — install testing happens in containers, not VMs