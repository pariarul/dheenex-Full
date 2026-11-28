#!/usr/bin/env bash
# deploy.sh <version> <BLUE|GREEN> [BLUE_GREEN|ROLLING|RECREATE]
# Run by the DheeneX agent for a DEPLOY job; can also be run by hand as root.
#
# BLUE_GREEN: pull <version>, start the target colour next to the live one, wait until it is healthy, switch the edge
#             (nginx or Caddy) to it, then retire the old colour (its API at once, admin + site after KEEP_OLD_MINUTES).
# ROLLING:    update server, admin, site of the target colour one at a time, each waiting for its health check.
# RECREATE:   recreate the whole target colour stack at once (a short outage).
# Nothing is switched unless the new stack is healthy; on any error the live colour keeps serving.

VERSION="${1:-}"
TARGET="${2:-}"
STRATEGY="${3:-BLUE_GREEN}"

[[ "$VERSION" =~ ^[A-Za-z0-9._-]{1,64}$ ]] || { echo "Version is not valid" >&2; exit 2; }
[[ "$TARGET" == "BLUE" || "$TARGET" == "GREEN" ]] || { echo "Colour must be BLUE or GREEN" >&2; exit 2; }
[[ "$STRATEGY" =~ ^(BLUE_GREEN|ROLLING|RECREATE)$ ]] || { echo "Strategy is not valid" >&2; exit 2; }

# shellcheck source=lib.sh
source "$(dirname "$0")/lib.sh"
export IMAGE_TAG="$VERSION"

ACTIVE="$(active_color)"
log "Deploy $VERSION to $TARGET ($STRATEGY); live colour: ${ACTIVE:-none}"
exec 9>"$STATE_DIR/.deploy.lock"
flock -n 9 || die "Another deployment is running on this server"

if [[ "$MIGRATE_CHECK" == "1" ]]; then
  log "Checking the database schema against $VERSION"
  main_stack run --rm migrate check || die "The database schema does not match $VERSION: apply the migration first (deploy/README.md)"
fi

log "Pulling images"
stack "$TARGET" pull

case "$STRATEGY" in
  ROLLING)
    for svc in "${SERVICES[@]}"; do
      log "Updating $svc ($TARGET)"
      stack "$TARGET" up -d --no-deps --force-recreate "$svc"
      wait_healthy "$TARGET" "$svc"
    done
    ;;
  *)
    stack "$TARGET" up -d --force-recreate --remove-orphans
    for svc in "${SERVICES[@]}"; do wait_healthy "$TARGET" "$svc"; done
    ;;
esac
check_api "$TARGET"

if [[ "$ACTIVE" != "$TARGET" ]]; then
  switch_proxy "$TARGET" || die "Could not switch the edge to $TARGET; ${ACTIVE:-the old stack} is still live"
  set_active_color "$TARGET"
  if [[ -n "$ACTIVE" ]]; then retire_old "$ACTIVE"; else retire_legacy; fi
fi
log "Done: $VERSION is live on $TARGET"
