#!/usr/bin/env bash
# restart.sh <server|admin|site>
# Restarts one app service of the live colour (or of the single-colour stack before the first blue-green deploy)
# and waits for its health check.

SERVICE="${1:-}"
case "$SERVICE" in
  server|admin|site) ;;
  *) echo "Service must be server, admin or site" >&2; exit 2 ;;
esac

# shellcheck source=lib.sh
source "$(dirname "$0")/lib.sh"

ACTIVE="$(active_color)"
if [[ -n "$ACTIVE" ]]; then
  log "Restarting $SERVICE ($ACTIVE)"
  stack "$ACTIVE" restart "$SERVICE"
  wait_healthy "$ACTIVE" "$SERVICE"
else
  log "Restarting $SERVICE (single-colour stack)"
  main_stack restart "$SERVICE"
fi
log "Done"
