# Setup Steps — Narrow the Dell-Mint `gh` Token

Total: 8 steps. One step at a time, in order. Nothing here runs until
Fred taps through it — writing this story changed no token.

## Why

Audit 2026-12-24: `gh` on dell-mint is logged in as `fredporter` with a
classic token carrying 21 scopes, including `delete_repo`, all
`admin:*`, `audit_log`, `codespace`, `gist` and
`write:network_configurations`. That token could delete repositories,
administer orgs/enterprise and add SSH/GPG keys — far beyond what this
host needs.

Git push/pull is unaffected either way: every family remote is SSH
(`git@github.com:fredporter/…`), so the token only serves `gh` API work
(PRs, issues, repo lookups). The fix is a fine-grained personal access
token scoped to the family repositories only, stored in the SnackMachine
Secret Store (Linux age store on Dell), then revoking the old token.

Rules that hold for every step:

- Never paste the token into chat, a commit, a config sheet or shell
  history. Sheets name it only as a reference:
  `snackbar://github/dell-mint/fine-grained-pat`
- The old token stays working until Step 7. If any step fails, stop —
  nothing is broken yet, and the story can be resumed.

## Step 1 — Open the fine-grained token page

In a browser signed in to GitHub as `fredporter`, open:

```text
https://github.com/settings/personal-access-tokens/new
```

You should see "New fine-grained personal access token".

## Step 2 — Name it and set expiry

- Token name: `dell-mint gh family`
- Expiration: 90 days (renewal is this same story; a short life is the
  point)
- Description: `gh API for family repos on dell-mint only`

## Step 3 — Scope it to the family repositories

- Resource owner: `fredporter`
- Repository access: **Only select repositories**
- Select exactly these 13:

```text
CogSocial, FeedMaster, global-knowledge, Groovebox, HomeNook,
MarkSmith, OllamaAddon, PublishSmith, SnackMachine, SnackMachine,
SonicScrewdriver, uCode, wp-operations
```

Not "All repositories". If a new family repo joins later, edit this
token's repository list — do not widen it to all.

## Step 4 — Set repository permissions

Under "Repository permissions", set only:

| Permission | Access |
|---|---|
| Metadata | Read-only (required, auto-selected) |
| Contents | Read and write |
| Pull requests | Read and write |
| Issues | Read and write |
| Actions | Read and write |
| Workflows | Read and write |

Everything else stays **No access** — especially Administration,
Secrets, Environments and Dependabot secrets. Under "Account
permissions", set nothing: all No access. There is no delete-repo or
admin power in a fine-grained token scoped this way; that is the point.

## Step 5 — Generate and store it in the Secret Store

Tap **Generate token**. GitHub shows the token once.

Store it straight into the SnackMachine Secret Store as
`snackbar://github/dell-mint/fine-grained-pat` (Linux age store,
`~/.config/snackbar/`, decrypted in memory at call time — same pattern
as the bridge and WordPress entries). Use the Setup Story secret-entry
field so the value goes browser → store without touching chat or
Terminal. If the story field is unavailable, stop here and ask Agent
Digital for the entry route rather than pasting it anywhere.

Then close the GitHub tab. Do not save the token in a note "just in
case" — GitHub can regenerate it, the store is its only home.

## Step 6 — Point `gh` at the new token and verify

On dell-mint, `gh` reads `GH_TOKEN` from the environment ahead of the
keyring login. The secret-store wrapper injects it in memory for one
command at a time; nothing is written to disk or shell history.

Verify, in order:

```bash
gh auth status
# expect: the fine-grained token, no admin:*/delete_repo scope list

gh repo view fredporter/HomeNook --json name,viewerPermission
# expect: name HomeNook, viewerPermission WRITE (or ADMIN as owner)

gh pr list --repo fredporter/MarkSmith --limit 1
# expect: a list (possibly empty), no 403

gh repo view fredporter/vault --json name
# expect: failure / not found — vault is archived and NOT in scope.
# If this succeeds, the token is too wide: stop, fix Step 3.
```

Also confirm git still works over SSH (it never used the token):

```bash
git -C ~/Code/HomeNook ls-remote origin HEAD
```

## Step 7 — Revoke the old broad token

Only after Step 6 passes end to end:

1. Open `https://github.com/settings/tokens` (classic tokens).
2. Find the token `gh` was using (the one with the 21 scopes; check
   "Last used" is recent and from this host's activity).
3. Delete it. Confirm the deletion prompt.
4. On dell-mint, remove the stale keyring login so nothing falls back
   to it:

```bash
gh auth logout --hostname github.com
gh auth status
# expect: GH_TOKEN environment auth only, or "not logged in" outside
# the secret-store wrapper — either is correct; the broad classic
# token must be gone from both GitHub and the keyring.
```

## Step 8 — Record and schedule renewal

- Note the expiry date in the host record (`~/HOST.md` on dell-mint):
  token name, scope (13 family repos), expiry, reference
  `snackbar://github/dell-mint/fine-grained-pat`. Never the value.
- Set a reminder one week before expiry to rerun Steps 1–6 (generate a
  fresh token, replace the store entry, revoke the previous one).
- If `gh` API work ever needs a repo outside the 13, that is a Fred
  decision to edit the token's repository list — not a reason to
  reissue a broad classic token.

## Rollback

Before Step 7: abandon the story; the old token still works, delete the
unused fine-grained token on GitHub and clear the store entry.
After Step 7: there is no rollback to the broad token by design — if
something breaks, rerun Steps 1–6 with the missing repository or
permission added, and note what was missing in this doc.
