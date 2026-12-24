# HomeNook Heart — decentralised home server

Stdlib read-only service `src/uhome_server/heart.py`, systemd user unit
`homenook-heart`, loopback 127.0.0.1:8488, Tailscale Serve tailnet-only
https://dell-mint.tailc7bdeb.ts.net:8488/

- `/health`, `/capabilities`, `/status` (JSON), `/` status page
- Advertises linux, home-server-heart, beacon, docker, steam,
  apple-intelligence-bridge (live probe)
- Lists MarkSmith, Beacon, public webhost, Cronova shadow health
- Steam: steam-installer 1:1.0.0.79~ds-2 from Ubuntu multiverse
  installed on dell-mint 2026-12-24; first launch is Fred's step
  (licence accept + Steam login, no credentials stored by agents)
- WordPress: planned local Docker/Depot WordPress for home wp-user
  features (separate lane)
- Note: run as `uhome_server.heart`; the `homenook_server` alias
  loader cannot run submodules as __main__ (get_code missing)
