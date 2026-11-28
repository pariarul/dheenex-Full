#!/usr/bin/env bash
# stop-idle.sh <BLUE|GREEN>
# Scheduled by deploy.sh / rollback.sh: stops a colour's containers KEEP_OLD_MINUTES after it stopped serving,
# unless it has become the live colour again in the meantime. Containers are stopped, not removed.

COLOR="${1:-}"
[[ "$COLOR" == "BLUE" || "$COLOR" == "GREEN" ]] || exit 2

# shellcheck source=lib.sh
source "$(dirname "$0")/lib.sh"

if [[ "$(active_color)" == "$COLOR" ]]; then
  log "$COLOR is live again: leaving it running"
  exit 0
fi
stack "$COLOR" stop
log "Stopped the idle $COLOR stack"
