#!/usr/bin/env bash
# rollback.sh <BLUE|GREEN>
# Switches traffic back to the given colour: starts its (stopped) containers again, waits until healthy, swaps the edge
# upstreams and retires the colour that was live. Works while the old colour's containers still exist (they are only
# stopped after a deploy, never removed); otherwise deploy the older version instead.

COLOR="${1:-}"
[[ "$COLOR" == "BLUE" || "$COLOR" == "GREEN" ]] || { echo "Colour must be BLUE or GREEN" >&2; exit 2; }

# shellcheck source=lib.sh
source "$(dirname "$0")/lib.sh"

ACTIVE="$(active_color)"
exec 9>"$STATE_DIR/.deploy.lock"
flock -n 9 || die "Another deployment is running on this server"

if [[ "$ACTIVE" == "$COLOR" ]]; then
  log "$COLOR is already live: nothing to do"
  exit 0
fi
[[ -n "$(stack "$COLOR" ps -a -q server)" ]] || die "The $COLOR stack no longer exists: deploy the older version instead"

log "Rolling back: starting $COLOR"
stack "$COLOR" start
for svc in "${SERVICES[@]}"; do wait_healthy "$COLOR" "$svc"; done
check_api "$COLOR"

switch_proxy "$COLOR" || die "Could not switch the edge to $COLOR; ${ACTIVE:-the old stack} is still live"
set_active_color "$COLOR"
if [[ -n "$ACTIVE" ]]; then retire_old "$ACTIVE"; fi
log "Done: $COLOR is live again"
