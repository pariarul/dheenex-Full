#!/bin/sh
# Runs backup.sh every day at BACKUP_TIME (HH:MM, container TZ, default 02:30). Used by the compose `backup`
# service; Kubernetes uses a CronJob calling backup.sh directly.
set -eu
BACKUP_TIME="${BACKUP_TIME:-02:30}"
echo "backup: daily at ${BACKUP_TIME} ${TZ:-UTC}"
[ "${BACKUP_ON_START:-false}" = "true" ] && backup.sh || true
while :; do
  now=$(date +%s)
  target=$(date -d "$(date +%Y-%m-%d) ${BACKUP_TIME}" +%s 2>/dev/null || date -D "%Y-%m-%d %H:%M" -d "$(date +%Y-%m-%d) ${BACKUP_TIME}" +%s)
  [ "$target" -le "$now" ] && target=$((target + 86400))
  sleep $((target - now))
  backup.sh || echo "backup: FAILED at $(date -Iseconds)" >&2
done
