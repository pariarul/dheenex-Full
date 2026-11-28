#!/bin/sh
# One database backup: pg_dump custom format (compressed, restorable table by table), checksum, retention,
# optional off-site copy with rclone, optional tarball of the server's local uploads.
#
# Env:
#   DATABASE_URL           required (owner role, so every table and RLS policy is dumped)
#   BACKUP_DIR             default /backups
#   BACKUP_KEEP_DAILY      default 14   daily dumps kept
#   BACKUP_KEEP_WEEKLY     default 8    Sunday dumps kept (copied to weekly/)
#   BACKUP_KEEP_MONTHLY    default 6    first-of-month dumps kept (copied to monthly/)
#   BACKUP_RCLONE_REMOTE   optional, e.g. r2:dheenex-backups/prod  (configure rclone via RCLONE_CONFIG_* env)
#   BACKUP_UPLOADS_DIR     optional, e.g. /uploads: also archive the server's local upload folder
#   BACKUP_PUSHGATEWAY     optional Prometheus Pushgateway URL for last-success metrics
set -eu

: "${DATABASE_URL:?DATABASE_URL is required}"
DIR="${BACKUP_DIR:-/backups}"
KEEP_DAILY="${BACKUP_KEEP_DAILY:-14}"
KEEP_WEEKLY="${BACKUP_KEEP_WEEKLY:-8}"
KEEP_MONTHLY="${BACKUP_KEEP_MONTHLY:-6}"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$DIR/daily" "$DIR/weekly" "$DIR/monthly"

file="$DIR/daily/dheenex-$STAMP.dump"
tmp="$file.partial"
started=$(date +%s)
echo "backup: dumping to $file"
pg_dump --dbname="$DATABASE_URL" --format=custom --compress=6 --no-owner --no-privileges --file="$tmp"
# A dump that pg_restore cannot list is not a backup
pg_restore --list "$tmp" > /dev/null
mv "$tmp" "$file"
sha256sum "$file" | sed "s#  .*/#  #" > "$file.sha256"
size=$(wc -c < "$file")
echo "backup: ok, $size bytes in $(( $(date +%s) - started ))s"

# Weekly (Sunday) and monthly (1st) copies, hard-linked when possible
[ "$(date -u +%u)" = "7" ] && { ln "$file" "$DIR/weekly/" 2>/dev/null || cp "$file" "$DIR/weekly/"; cp "$file.sha256" "$DIR/weekly/"; }
[ "$(date -u +%d)" = "01" ] && { ln "$file" "$DIR/monthly/" 2>/dev/null || cp "$file" "$DIR/monthly/"; cp "$file.sha256" "$DIR/monthly/"; }

if [ -n "${BACKUP_UPLOADS_DIR:-}" ] && [ -d "$BACKUP_UPLOADS_DIR" ]; then
  tar -czf "$DIR/daily/uploads-$STAMP.tar.gz" -C "$BACKUP_UPLOADS_DIR" .
fi

prune() { # dir keep pattern
  ls -1t "$1"/$3 2>/dev/null | tail -n +"$(( $2 + 1 ))" | while read -r old; do rm -f "$old" "$old.sha256"; done
}
prune "$DIR/daily" "$KEEP_DAILY" 'dheenex-*.dump'
prune "$DIR/daily" "$KEEP_DAILY" 'uploads-*.tar.gz'
prune "$DIR/weekly" "$KEEP_WEEKLY" 'dheenex-*.dump'
prune "$DIR/monthly" "$KEEP_MONTHLY" 'dheenex-*.dump'

if [ -n "${BACKUP_RCLONE_REMOTE:-}" ]; then
  echo "backup: copying to $BACKUP_RCLONE_REMOTE"
  # sync mirrors local retention to the remote (deleted locally => deleted remotely)
  rclone sync "$DIR" "$BACKUP_RCLONE_REMOTE" --include "*.dump" --include "*.sha256" --include "*.tar.gz"
fi

if [ -n "${BACKUP_PUSHGATEWAY:-}" ]; then
  printf 'dheenex_backup_last_success_timestamp_seconds %s\ndheenex_backup_last_size_bytes %s\n' "$(date +%s)" "$size" |
    wget -q -O - --post-file=/dev/stdin "$BACKUP_PUSHGATEWAY/metrics/job/dheenex_backup" > /dev/null || true
fi
date +%s > "$DIR/.last-success"
