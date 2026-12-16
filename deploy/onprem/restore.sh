#!/bin/sh
# Restore a backup made by backup.sh. Run from deploy/onprem on the server:
#   ./restore.sh backups/sis_2027-01-15_0200.dump
# It replaces the current data, so the system is stopped while it runs.
set -eu
dump="${1:?Usage: ./restore.sh backups/sis_YYYY-MM-DD_HHMM.dump}"
[ -f "$dump" ] || { echo "No such file: $dump" >&2; exit 1; }
printf 'This replaces ALL current data with %s. Type RESTORE to continue: ' "$dump"
read -r answer
[ "$answer" = "RESTORE" ] || { echo "Cancelled."; exit 1; }
docker compose stop api proxy
docker compose exec -T db sh -c 'dropdb -U sis --if-exists sis && createdb -U sis sis'
docker compose exec -T db pg_restore -U sis -d sis --no-owner < "$dump"
docker compose start api proxy
echo "Restored from $dump."
