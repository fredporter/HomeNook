# Estate Census — 2026-12-24 19:11 AEST

Exact counts, read-only census. Dell = always-on server.

## Headline numbers

| Thing | Count |
|---|---|
| Hosts | 3 (dell-mint, freddy-imac, macbook) + muse tailnet node |
| Docker containers (Dell) | 9 (6 up, 1 restarting, 2 exited) |
| Docker images | 21 |
| Docker volumes | 6 |
| Compose stacks found | 4 |
| Dell systemd user services (custom, running) | 12 |
| Dell systemd timers | 6 |
| iMac LaunchAgents (udos) | 4 |
| MacBook LaunchAgents (udos) | 10 |
| Dell ~/Code directories | 23 (20 git repos) |
| Scripts (.sh+.py, depth<=3, excl venv/node_modules) | 1,364 |
| Tailnet Serve endpoints | 10 (Dell 8, iMac 2) |
| Public Funnel endpoints | 1 (Dell :10000) |
| Known public domains | 6 |

## Containers (Dell)

| Name | Image | State | Port |
|---|---|---|---|
| wordpress-home-wordpress-1 | wordpress:6-php8.3-apache | up | 127.0.0.1:8486 |
| wordpress-home-db-1 | mariadb:11.4 | up healthy | 3306 internal |
| cogsocial-snack | cogsocial-snack:0.1.0 | up | 127.0.0.1:8497 |
| traefik | traefik:v3.0 | up unhealthy | 0.0.0.0:80,443,8080 |
| grafana | grafana/grafana:latest | up | 127.0.0.1:3000 |
| prometheus | prom/prometheus:latest | up | 127.0.0.1:9090 |
| loki | grafana/loki:latest | restarting | - |
| secret-server | ghcr.io/okagentdigital/secret-server | exited 6mo | - |
| strange_hodgkin | (unnamed) | exited 7mo | - |

Compose: Depot/wordpress-home (live), uServer/docker (old estate), Groovebox songscribe, wp-operations local (manual-only). Images include duplicates/orphans: secret-server x3 tags, snackbar-linux x3, rust 1.75+1.95, hello-world, alpine, debian — prune candidates, Fred call.

## Services

Dell running custom: marksmith-backend 8484, marksmith-frontend 5175, beacon-global-knowledge 8495, homenook-heart 8488, udo-verification 8496, snackbar-rest-api 8498, vault-beacon 8499, public-webhost 8090, oauth-server, secret-server, swarmy-manager, vault-unionfs (oneshot), wordpress-home (oneshot). Old-estate dead: popcorn-tray, sync-server, vault-mcp, vault-sync, udos-publisher, log-rotation. Timers: cronova-shadow 15m, email-feed, udos-publisher, vault-sync, log-rotation, launchpadlib. iMac: marksmith backend/frontend, snackbar-bridge 8490, ucore-menu. MacBook: 10 udos agents (apple-intelligence, colima, cronova x2, mcp-http, transport, ucore frontend/menu/server/watchdog) — retire/align candidates now Dell+iMac are hosts.

## Ports / exposure (Dell)

Tailnet-only Serve: 8443 MarkSmith, 8486 WordPress, 8488 heart, 8495 beacon, 8496 verification, 8498 rest_api, 8499 vault-beacon. Funnel public: 10000 public webhost. Loopback-only: 3000,5175,8080,8090,8484,8497,9090,11435. LAN/all-interfaces flagged: 22 ssh, 80/443 traefik, 139/445 samba, 2375 docker API, 30001-30005 old estate.

## Domains

Public: agentdigital.co, agentdigital.com.au (+/travel), udo.guide, udo.space, udo.place, echonation.org.au. Tailnet: dell-mint, freddy-imac (stale freds-imac Serve entry still present), macbook, muse — all *.tailc7bdeb.ts.net.

## Repos + scripts (Dell ~/Code)

Family 11 + CogSocial (local-only) + cronova + Depot. Old estate scripts: uServer 170, uCode1 121, uCode3 109, DevStudio 87, uConnect 69, SonicScrewdriver-old 8, uCode2/4 7 each, Vendor 0. Family: MarkSmith 378, HomeNook 140, uCode 72, Snackbar 41, Feedmachine 33, Sonic-current 31, PublishSmith 28, Groovebox 25, global-knowledge 10, SnackMachine 10, wp-operations 6, CogSocial 4. iMac ~/Code 26 entries, MacBook 21.

## Drift / orphans flagged

1. loki restart loop; traefik unhealthy holding 80/443.
2. Docker API *:2375, samba, 30001-5 all-interfaces — hardening queue.
3. secret-server container exited but service running — two generations; Snackbar store canonical.
4. Stale freds-imac Serve 8443 alongside freddy-imac.
5. MacBook 10 legacy LaunchAgents vs iMac 4 — align or retire.
6. Image duplicates ~1.5GB reclaimable; 2 exited containers.
7. Old-estate scripts 571 of 1,364 — retire decisions pending.
8. CogSocial no remote; cronova/Depot not repos by design.
