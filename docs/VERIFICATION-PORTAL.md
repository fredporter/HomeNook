# Verification portal — local heart vs cloud

Fred direction 2026-12-24: disable the Dell password in favour of a
unique security/verification feature, locally hosted on the HomeNook
home-server "heart", comparing with the cloud verification portal at
agentdigital.co, used for publishing udo.guide and udo.space.

**No password or login change has been executed.** This document is
the design, the live seed, and the gated checklist.

## Seed (live on dell-mint)

- Service: `services/verification/portal.py`, stdlib only, loopback
  127.0.0.1:8496, systemd user unit `udo-verification`, linger on.
- Exposure: Tailscale Serve tailnet-only
  `https://dell-mint.tailc7bdeb.ts.net:8496/` — never Funnel/public.
- Flow: `POST /challenge {identity}` -> single-use nonce (120s) ->
  client signs with enrolled SSH private key
  (`ssh-keygen -Y sign -n udo-verification`) ->
  `POST /verify {identity, nonce, signature_b64}` -> short-lived
  HMAC session token (15 min). No password is stored or transmitted.
- Enrolled identities: `fred` (Dell ed25519 public key),
  `agent-digital` (hatch public key). Public keys only in
  `~/.config/udo-verification/identities.json` (0600).
- Fail-closed: unknown identity 403, bad/expired/replayed challenge
  401, signature rejected 401, 5 failures/5min rate-limit, audit log
  hashes only (no signatures, no secrets).

## Local vs cloud portal

| | Local (HomeNook heart) | Cloud (agentdigital.co) |
|---|---|---|
| Trust root | Enrolled device keys on the heart | Hosted account/session |
| Reach | Tailnet only, works offline at home | Public internet |
| Secret material | Private keys never leave devices | Server-side session store |
| Failure mode | Heart down = verify unavailable, fail-closed | Provider/DNS/hosting outage |
| Publishing | Sign locally, publish signed bundle | Verify identity, accept upload |
| Recovery | Console + enrolled second device | Email/account recovery |

Model: the heart is the authority at home; the cloud portal is the
public mirror/verifier for udo.guide and udo.space publishing. A
publish action is authorised by a local signed challenge, the signed
bundle + verification receipt travel to the cloud, and the cloud
portal checks the receipt against enrolled public keys before
publishing. Neither side ever holds a reusable password.

## Gated checklist — disabling Dell password auth

Execute only in this order, each step proven before the next, and
only on Fred's explicit confirmation naming the step:

1. [ ] Second enrolled device key verified end-to-end (not just Dell
       itself) + printed recovery codes stored offline.
2. [ ] Console recovery proven: physical Dell login path tested,
       recovery USB (CmMint) boot-tested.
3. [ ] SSH key login proven from iMac and Agent Digital in fresh
       sessions; `sshd -T` reviewed.
4. [ ] Fred confirms: disable SSH password auth only
       (`PasswordAuthentication no`, `KbdInteractiveAuthentication no`
       drop-in, `sshd -t`, restart, fresh key login proof, password
       login refused proof). Console/sudo password untouched.
5. [ ] Sudo review: passwordless sudo is NOT assumed; keep sudo
       password or replace with enrolled-key PAM only after a tested
       rollback. Lockout risk lives here.
6. [ ] Fred confirms separately before any console password removal
       (`passwd -l` is destructive to recovery; default answer: keep
       a strong console-only password, disable remote password paths).
7. [ ] Cloud portal parity: agentdigital.co verifies the same signed
       receipts for udo.guide/udo.space publishing; test publish to
       staging first.

Until every box is ticked with proof, the Dell password stays.
