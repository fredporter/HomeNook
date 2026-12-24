# Dell Security Hardening — 2026-12-24

Backups: `~/Code/ARCHIVED-2026-12-24/security-backup/` (docker override, smb.conf, ufw-before, docker-before).

## Applied (reversible)
- Old estate containers traefik (unhealthy, held 80/443), grafana, prometheus, loki (crash loop): restart policy set `no`, stopped. 80/443/3000/9090 closed. Reverse: `docker start <name>`.
- Docker API: `tcp://0.0.0.0:2375` -> `tcp://127.0.0.1:2375` in docker.service.d override, daemon restarted; WP/CogSocial containers recovered (unless-stopped).
- UFW: Samba 139/445 restricted to LAN 192.168.20.0/24 + tailnet 100.64.0.0/10; removed anywhere allows for 137/138, 8765, 18765, 30002, 30003, 7777, 7778, 623 (30001-5 family: none listening).
- SSH: removed anywhere 22; LAN + tailscale0 rules remain, sshd AllowUsers unchanged. New SSH connection verified.

## Verified
Family services up: MarkSmith, heart 8488, beacon 8495, verification 8496, rest_api 8498, vault beacon 8499, WordPress 8486, CogSocial 8497. No wide old ports listening.

## Remaining (Fred calls)
- UFW "Trust LAN subnet - all services" broad rule: narrow per-service.
- Samba shares audit (smb.conf backed up, not changed).
- apt upgrades pending + reboot window; gh token scopes; key rotation old estate.
- 443 now free for tailnet Serve if wanted.
