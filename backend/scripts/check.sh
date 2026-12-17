#!/usr/bin/env bash
# Run the same checks CI would run, locally, before pushing (saves GitHub compute).
# Usage: ./scripts/check.sh      (from the backend/ folder, venv active)
set -euo pipefail

echo "== lint (ruff) ==";            ruff check .
echo "== django system check ==";    python manage.py check
echo "== missing migrations? ==";    python manage.py makemigrations --check --dry-run
echo "== tests ==";                  pytest tests -n auto --create-db --cov=. --cov-report=term:skip-covered --cov-fail-under=70
echo "All checks passed."
