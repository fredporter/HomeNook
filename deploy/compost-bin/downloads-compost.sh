#!/bin/bash
# Mac Downloads compost snack (Fred, 2026-12-29)
# Sunday 23:00, or Monday on wake: Downloads files older than 7 days
# archive to everland compost via local tunnel, then move to local Trash.
# Logs locally and on everland. Nothing permanent-deleted.
set -uo pipefail
HOST="$(scutil --get LocalHostName 2>/dev/null || hostname -s)"
STAMP="$(date +%Y%m%dT%H%M%S)"
LOG="$HOME/Library/Logs/downloads-compost.log"
REMOTE="wizard@everland.tailc7bdeb.ts.net"
DEST="Vaults/User/shared/compost/downloads/$HOST/$STAMP"
mkdir -p "$(dirname "$LOG")"
log() { echo "$(date -Is) $*" >> "$LOG"; }
# Monday-wake guard: only run Sun 22:00-23:59 or Mon (wake catch-up), unless --force
if [ "${1:-}" != "--force" ]; then
  DOW="$(date +%u)"; HOUR="$(date +%H)"
  if ! { [ "$DOW" = 7 ] && [ "$HOUR" -ge 22 ]; } && [ "$DOW" != 1 ]; then
    log "skip: not Sunday night / Monday wake window"; exit 0
  fi
fi
FILES=()
while IFS= read -r -d '' f; do FILES+=("$f"); done < <(find "$HOME/Downloads" -maxdepth 1 -type f -mtime +7 -print0 2>/dev/null)
if [ "${#FILES[@]}" -eq 0 ]; then log "nothing older than 7 days"; exit 0; fi
log "composting ${#FILES[@]} files older than 7 days -> everland:$DEST"
ssh -o BatchMode=yes -o ConnectTimeout=15 "$REMOTE" "mkdir -p ~/$DEST" || { log "everland unreachable, queued"; exit 1; }
if rsync -a --timeout=120 "${FILES[@]}" "$REMOTE:~/$DEST/"; then
  for f in "${FILES[@]}"; do mv "$f" "$HOME/.Trash/" 2>/dev/null && log "archived+trashed: $(basename "$f")"; done
  ssh -o BatchMode=yes "$REMOTE" "echo \"$(date -Is) downloads compost $HOST $STAMP ${#FILES[@]} files\" >> ~/Vaults/User/shared/compost/compost.log" 2>/dev/null || true
  log "done"
else
  log "rsync failed, files kept in Downloads"; exit 1
fi
