#!/bin/sh
# One compressed copy of the whole database (every schema), then remove old copies.
# Runs inside the backup container; run it by hand with:
#   docker compose exec backup sh /backup.sh
set -eu
stamp=$(date +%Y-%m-%d_%H%M)
file="/backups/sis_${stamp}.dump"
pg_dump --format=custom --file="${file}.part"
mv "${file}.part" "$file"
echo "backup: wrote $file ($(du -h "$file" | cut -f1))"
find /backups -name 'sis_*.dump' -mtime +"${BACKUP_KEEP_DAYS:-14}" -print -delete
