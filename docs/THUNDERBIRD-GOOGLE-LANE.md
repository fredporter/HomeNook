# Thunderbird Google lane (dell-mint)

Option A approved by Fred 2026-12-24: Google is Dell's iCloud-equivalent.

- Installed `thunderbird 1:153.9.0esr+linuxmint1` from Linux Mint repo (zena/upstream), never Ubuntu snap.
- Profile scaffold `~/.thunderbird/fred-google.default` (`profiles.ini` default), `user.js` templates: Gmail IMAP `imap.gmail.com:993` SSL OAuth2, SMTP `smtp.gmail.com:465` SSL OAuth2, NNTP `:563` SSL placeholder host. No credentials/login performed; identity is `REPLACE-ME@example.invalid`.
- Config sheet: `config/thunderbird/config-sheet.toml` + `user.js.template` ($GMAIL_ADDRESS/$NNTP_HOST).
- First launch (Fred GUI): `thunderbird -P fred-google`, set real address, OAuth2 sign-in, set NNTP host/groups.
- Boundaries: Muse Gmail connector remains tagging/reporting lane; no drafts/sends from Thunderbird automation; social drafts-only unchanged. One cloud per host role: Google on Dell, iCloud on Macs, never both syncing same tree.
