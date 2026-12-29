# Home Networking — Dell/Linux Server

Scaffold for mapping what is connected, how, and which device does what.
Privacy: **tailnet/LAN only**, read-only inventory, no port scanning.

## Pieces
- Config sheet: `config/home-network.toml` — `$Variables` substituted at load
  (like uCode Builder); device registry with name/role/owner/connection/services.
- Endpoint: heart `GET /network` (loopback 8488, Tailscale Serve tailnet-only
  https://dell-mint.tailc7bdeb.ts.net:8488/network)
- Module: `src/uhome_server/network.py` — tailscale status + `ip neigh` +
  interfaces, merged against the registry.

## Known map (2026-12-24)
| Device | Role | How | Services |
|---|---|---|---|
| dell-mint | Linux host / home-server heart | WiFi 192.168.20.12 + tailnet 100.85.215.116 (ethernet present, down) | MarkSmith, Beacon, heart, WordPress-home, verification, Cronova, Docker, Steam |
| freddy-imac | Apple host | LAN 192.168.20.5 + tailnet 100.122.213.45 | MarkSmith, SnackMachine bridge :8490, Apple Intelligence |
| macbook | Workstation, offline | tailnet 100.125.118.72 | sync on wake |
| muse | Agent Digital | tailnet 100.70.51.76 | SSH to hosts, late shift |
| gateway | Router/DHCP/WiFi | LAN 192.168.20.1 | DHCP, DNS, WiFi AP |

## Claiming unknown devices
Unclaimed LAN neighbours appear in `/network` `unclaimed[]`. Claim one by
adding a `[[devices]]` block (name, role, owner, connection, lan_ip) to the
config sheet. Never port-scan unknowns; identify by MAC/vendor/label first.

## Next
- Settings UI surface in HomeNook/MarkSmith reading `/network`
- mDNS/Avahi names for LAN devices, DHCP reservation list from router
- Per-device health probes for known services only
