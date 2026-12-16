#!/bin/sh
# Writes config.js from environment variables when the container starts.
# The web app reads it before it starts (see src/lib/config.ts).
set -eu
json() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
cat > /usr/share/nginx/html/config.js <<CONFIG
// Written at container start from environment variables. Do not edit inside the image.
window.__SIS_CONFIG__ = {
  "apiUrl": "$(json "${API_URL:-/api}")",
  "tenantMode": "$(json "${TENANT_MODE:-domain}")",
  "defaultUniversity": "$(json "${DEFAULT_UNIVERSITY:-}")",
  "googleClientId": "$(json "${GOOGLE_CLIENT_ID:-}")",
  "paymentsSandbox": "$(json "${PAYMENTS_SANDBOX:-0}")"
};
CONFIG
echo "sis-web: API_URL=${API_URL:-/api} TENANT_MODE=${TENANT_MODE:-domain}"
