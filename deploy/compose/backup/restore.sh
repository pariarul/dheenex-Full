#!/bin/sh
# Restore a pg_dump custom-format backup into RESTORE_DATABASE_URL (defaults to DATABASE_URL).
#
#   restore.sh <file.dump|latest> --yes
#
# Safety:
#  - needs --yes;
#  - verifies the .sha256 next to the dump when present;
#  - refuses Supabase hosts unless ALLOW_SUPABASE_RESTORE=true (the managed database is restored from its own
#    dashboard backups; see deploy/README.md);
#  - drops and recreates the objects contained in the dump (--clean --if-exists), in one transaction.
# Stop the server (and workers) first so nothing writes during the restore.
set -eu

src="${1:-}"
confirm="${2:-}"
TARGET="${RESTORE_DATABASE_URL:-${DATABASE_URL:-}}"
DIR="${BACKUP_DIR:-/backups}"

if [ -z "$src" ] || [ "$confirm" != "--yes" ]; then
  echo "usage: restore.sh <file.dump|latest> --yes" >&2
  exit 64
fi
[ -n "$TARGET" ] || { echo "RESTORE_DATABASE_URL or DATABASE_URL is required" >&2; exit 1; }
case "$TARGET" in
  *supabase.co*|*supabase.com*|*pooler.supabase*)
    if [ "${ALLOW_SUPABASE_RESTORE:-false}" != "true" ]; then
      echo "Refusing to restore into a Supabase database (set ALLOW_SUPABASE_RESTORE=true if you really mean it)" >&2
      exit 1
    fi ;;
esac

if [ "$src" = "latest" ]; then
  src=$(ls -1t "$DIR"/daily/dheenex-*.dump 2>/dev/null | head -n 1)
  [ -n "$src" ] || { echo "No backups in $DIR/daily" >&2; exit 1; }
fi
[ -f "$src" ] || { echo "No such file: $src" >&2; exit 1; }

if [ -f "$src.sha256" ]; then
  expected=$(cut -d' ' -f1 < "$src.sha256")
  actual=$(sha256sum "$src" | cut -d' ' -f1)
  [ "$expected" = "$actual" ] || { echo "Checksum mismatch for $src" >&2; exit 1; }
fi

echo "restore: $src -> $(echo "$TARGET" | sed -E 's#://[^@]*@#://***@#')"
pg_restore --dbname="$TARGET" --clean --if-exists --no-owner --no-privileges --single-transaction --exit-on-error "$src"
echo "restore: done. Run the server's schema check next: docker compose run --rm migrate check"
