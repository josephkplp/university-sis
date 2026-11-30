#!/usr/bin/env bash
# Production start-up used by the hosting platform (see render.yaml).
#
# Every deploy: apply database changes, make sure the platform tenant exists,
# optionally create the demo university, collect static files, start the server.
# All steps are safe to repeat.
set -euo pipefail

python manage.py migrate_schemas --shared --noinput
python manage.py bootstrap_platform --domain "${RENDER_EXTERNAL_HOSTNAME:-localhost}"
if [ "${SEED_DEMO:-0}" = "1" ]; then
  python manage.py seed_demo --domain "${DEMO_DOMAIN_KEY:-demo}"
fi
python manage.py migrate_schemas --tenant --noinput   # bring every university up to date
python manage.py collectstatic --noinput

exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 2 --timeout 120
