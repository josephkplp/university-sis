#!/usr/bin/env bash
# Run the same checks CI would run, locally, before pushing (saves GitHub compute).
# Usage: ./scripts/check.sh      (from the backend/ folder, venv active)
set -euo pipefail

echo "== lint (ruff) ==";            ruff check .
echo "== django system check ==";    python manage.py check
echo "== missing migrations? ==";    python manage.py makemigrations --check --dry-run
echo "== tests ==";                  python manage.py test tests --noinput --parallel auto
echo "All checks passed."
