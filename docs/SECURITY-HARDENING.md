# Dell Security Hardening — 2026-12-24

Backups: `~/Code/ARCHIVED-2026-12-24/security-backup/` (docker override, smb.conf, ufw-before, docker-before).

## Applied (reversible)
- Old estate containers traefik (unhealthy, held 80/443), grafana, prometheus, loki (crash loop): restart policy set `no`, stopped. 80/443/3000/9090 closed. Reverse: `docker start <name>`.
- Docker API: `tcp://0.0.0.0:2375` -> `tcp://127.0.0.1:2375` in docker.service.d override, daemon restarted; WP/CogSocial containers recovered (unless-stopped).
- UFW: Samba 139/445 restricted to LAN 192.168.20.0/24 + tailnet 100.64.0.0/10; removed anywhere allows for 137/138, 8765, 18765, 30002, 30003, 7777, 7778, 623 (30001-5 family: none listening).
- SSH: removed anywhere 22; LAN + tailscale0 rules remain, sshd AllowUsers unchanged. New SSH connection verified.

- Samba fixes 1+2+4 (2026-12-24, Fred-approved): Dropbox usershare retired (guest-full, broken path under Funnel-served ~/Public; backed up to security-backup/usershare-dropbox.20261224-212921); `usershare allow guests = no` + `restrict anonymous = 2` in smb.conf (backup smb.conf.20261224-212921, testparm OK); [printers]/[print$] sections commented out + load printers=no/disable spoolss=yes; nmbd disabled+stopped (Mac discovery via avahi/Bonjour, SMB2 direct 445 unaffected), smbd kept. Verified: `smbclient -N -L localhost` -> NT_STATUS_ACCESS_DENIED (was listing print$/IPC$/Share); KODAK Share usershare intact guest_ok=n; no NetBIOS UDP listeners; family health ok. Reverse: restore backups, `systemctl enable --now nmbd`.

## Verified
Family services up: MarkSmith, heart 8488, beacon 8495, verification 8496, rest_api 8498, vault beacon 8499, WordPress 8486, CogSocial 8497. No wide old ports listening.

## Remaining (Fred calls)
- KODAK Share kept as authenticated drop (2026-12-24, Fred-directed): usershare ACL wizard-only Full (S-1-22-1-1000:F, Everyone-Read removed, guest_ok=n; backup security-backup/usershare-share.20261224-before-acl); exFAT stores no POSIX perms, so /etc/udisks2/mount_options.conf pins dmask=0077,fmask=0177 for UUID 2E17-DCD8 — Share is 700 wizard:wizard, other local users and guest SMB both verified denied. Samba password for wizard is Fred-set via MarkSmith Setup Story homenook-samba-kodak (DONE markers only in snackbar/homenook/samba/*, password only in Samba passdb). Trust-LAN narrowed below.
- apt upgrades pending + reboot window; gh token scopes; key rotation old estate.
- 443 now free for tailnet Serve if wanted.

## Trust-LAN narrowed (2026-12-24, Fred-approved)
- Backups: `security-backup/ufw-before-trustlan-20261224-213113.txt`, `user.rules.before-trustlan-20261224-213113`, `user6.rules.before-trustlan-20261224-213113`.
- Audit: only sshd 22, smbd 139/445, avahi 5353/udp and tailscaled 41641/udp listen on LAN; MarkSmith 8484/5175, HomeNook 8488, beacons 8495/8499, Docker API 2375, CUPS 631 are loopback-bound, tailnet Serve/Funnel unaffected.
- Deleted broad `Anywhere ALLOW IN 192.168.20.0/24 # Trust LAN subnet - all services`, plus stale LAN allows 8485 (MCP, tailnet-only), 11434 (Ollama, removed from Dell), 11435 (old DevStudio hivemind daemon, loopback).
- Named LAN allows now: 22/tcp SSH, 139,445/tcp Samba, 8484/tcp MarkSmith backend, 5175/tcp MarkSmith frontend, 8488/tcp HomeNook heart, 5353/udp mDNS avahi, 41641/udp Tailscale direct. Tailnet rules untouched (22 on tailscale0, Samba 100.64.0.0/10). Note 8484/5175/8488 services bind loopback, so LAN connections still refuse; the allows only take effect if a service is ever LAN-bound, tailnet Serve remains the access path.
- Verified: fresh SSH connection ok; backend/frontend/heart/beacon/vault-beacon 200; `smbclient -N -L localhost` NT_STATUS_ACCESS_DENIED; from iMac (192.168.20.5) LAN 192.168.20.12 ports 22/139/445 open, 8484/5175/8488/631/2375/11434/8495 closed/filtered; tailnet Serve :8443 200.
- Rollback: `sudo ufw allow from 192.168.20.0/24 comment "Trust LAN subnet - all services"` restores broad access; or restore `user.rules.before-trustlan-20261224-213113` to `/etc/ufw/user.rules` and `sudo ufw reload`. Re-add stale allows individually if ever needed: `sudo ufw allow from 192.168.20.0/24 to any port <8485|11434|11435> proto tcp`.
