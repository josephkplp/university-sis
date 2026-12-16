# API image: Django + gunicorn. Runs on its own (give it a database) or inside
# one of the compose bundles in ../deploy. Build: docker build -t sis-api .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
# INSTALL_DEV=1 adds ruff for the test image used by CI and scripts/check.sh.
ARG INSTALL_DEV=0
RUN pip install -r requirements.txt \
 && if [ "$INSTALL_DEV" = "1" ]; then pip install -r requirements-dev.txt; fi

COPY . .
# Static files (admin, DRF) are collected once at build time and served by whitenoise.
RUN DJANGO_SECRET_KEY=build-only python manage.py collectstatic --noinput >/dev/null \
 && useradd --create-home --uid 10001 sis \
 && chown -R sis /app
USER sis

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=5 \
  CMD python -c "import urllib.request,sys; urllib.request.urlopen('http://127.0.0.1:8000/health/', timeout=4)" || exit 1

CMD ["./scripts/start.sh"]
