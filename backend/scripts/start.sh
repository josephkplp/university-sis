#!/usr/bin/env bash
# Start-up for the API container and for Render (see render.yaml).
#
# Every start: wait for the database, apply database changes, make sure the
# platform's own addresses exist, optionally create example universities,
# print the on-premise setup code if needed, then start the web server.
# All steps are safe to repeat.
#
# Environment (all optional):
#   DEPLOYMENT_MODE   hosted | onprem                       (default hosted)
#   PLATFORM_DOMAINS  console.example.com,localhost         (default: Render's host or localhost)
#   SEED_EXAMPLES     "niu:niu.localhost,niu demo:demo"     example universities and their addresses
#   SEED_DEMO=1       same as SEED_EXAMPLES="demo:demo"     (kept for the existing Render set-up)
#   PLATFORM_ADMIN_EMAIL / PLATFORM_ADMIN_PASSWORD           first Platform Console operator
#   WEB_CONCURRENCY   gunicorn workers                      (default 2)
set -euo pipefail

echo "Waiting for the database..."
for attempt in $(seq 1 30); do
  if python -c "import django,os;os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings');django.setup();from django.db import connection;connection.ensure_connection()" 2>/dev/null; then
    break
  fi
  if [ "$attempt" = 30 ]; then echo "The database did not answer; check DB_HOST / DATABASE_URL." >&2; exit 1; fi
  sleep 2
done

python manage.py migrate_schemas --shared --noinput
if [ -n "${PLATFORM_DOMAINS:-}" ]; then
  python manage.py bootstrap_platform                 # reads PLATFORM_DOMAINS
else
  python manage.py bootstrap_platform --domain "${RENDER_EXTERNAL_HOSTNAME:-localhost}"
fi

if [ -n "${PLATFORM_ADMIN_EMAIL:-}" ] && [ -n "${PLATFORM_ADMIN_PASSWORD:-}" ]; then
  python manage.py create_operator --email "$PLATFORM_ADMIN_EMAIL" --password "$PLATFORM_ADMIN_PASSWORD"
fi

examples="${SEED_EXAMPLES:-}"
if [ "${SEED_DEMO:-0}" = "1" ]; then examples="${examples} demo:${DEMO_DOMAIN_KEY:-demo}"; fi
for spec in $examples; do
  name="${spec%%:*}"
  domain_args=""
  if [ "$spec" != "$name" ]; then
    IFS=',' read -ra domains <<< "${spec#*:}"
    for d in "${domains[@]}"; do domain_args="$domain_args --domain $d"; done
  fi
  # shellcheck disable=SC2086
  python manage.py seed_demo --example "$name" $domain_args
done

python manage.py migrate_schemas --tenant --noinput   # bring every university up to date
python manage.py setup_code --if-needed               # on-premise first run: prints the setup code
# The Docker image collects static files when it is built; other hosts do it here.
[ -d staticfiles ] || python manage.py collectstatic --noinput

exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-2}" --timeout 120 --access-logfile -
