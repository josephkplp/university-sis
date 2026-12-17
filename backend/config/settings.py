"""
Django settings for the multi-tenant university student information system.

Tenancy model
-------------
Every university is one *tenant* with its own PostgreSQL schema (provided by
``django-tenants``). The public schema only holds platform-level data (the
list of universities and their domains). All academic data (students, courses,
results, fees) and all user accounts for a university live inside that
university's own schema, so one university can never read another's rows.

Configuration is read from environment variables (see ``.env.example``).
"""

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

_DEV_SECRET = "dev-only-insecure-secret-key-change-me-0123456789"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", _DEV_SECRET)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
if not DEBUG and SECRET_KEY == _DEV_SECRET:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY when DJANGO_DEBUG is not 1.")
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", ".localhost,127.0.0.1").split(",")

# --- Transport hardening (production only) ---------------------------------------------------------
# Sign-in uses bearer tokens, not cookies, so these protect the little cookie traffic there is and
# tell browsers to use HTTPS only. Redirecting plain HTTP is switched on with DJANGO_SSL_REDIRECT=1
# where TLS ends at this server or at a proxy that sets X-Forwarded-Proto.
if not DEBUG:
    SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = os.environ.get("DJANGO_SSL_REDIRECT", "0") == "1"
SECURE_REFERRER_POLICY = "same-origin"

# --- Applications -----------------------------------------------------------
# SHARED_APPS tables live in the public schema; TENANT_APPS tables are created
# in every university schema. `accounts` is in both: the public copy holds
# platform operators, each tenant copy holds that university's own users.
SHARED_APPS = [
    "django_tenants",
    "universities",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.admin",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "accounts",
]

TENANT_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "accounts",
    "core",
    "access",
    "academics",
    "courses",
    "results",
    "fees",
    "approvals",
    "automation",
    "learning",
    "credentials",
    "support",
    "onboarding",
]

INSTALLED_APPS = list(SHARED_APPS) + [a for a in TENANT_APPS if a not in SHARED_APPS]

TENANT_MODEL = "universities.University"
TENANT_DOMAIN_MODEL = "universities.Domain"
PUBLIC_SCHEMA_NAME = "public"
SHOW_PUBLIC_IF_NO_TENANT_FOUND = False

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # first: answers browser pre-flight requests
    "config.middleware.TenantHeaderMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.ModuleGateMiddleware",
]

ROOT_URLCONF = "config.urls"
PUBLIC_SCHEMA_URLCONF = "config.public_urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# --- Database ---------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django_tenants.postgresql_backend",
        "NAME": os.environ.get("DB_NAME", "sis"),
        "USER": os.environ.get("DB_USER", "sis"),
        "PASSWORD": os.environ.get("DB_PASSWORD", "sis"),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }
}
# Hosted databases (Neon, Render, ...) usually give one connection string.
if os.environ.get("DATABASE_URL"):
    from urllib.parse import parse_qs, unquote, urlparse

    _url = urlparse(os.environ["DATABASE_URL"])
    DATABASES["default"].update(
        NAME=_url.path.lstrip("/"),
        USER=unquote(_url.username or ""),
        PASSWORD=unquote(_url.password or ""),
        HOST=_url.hostname,
        PORT=str(_url.port or 5432),
        # Managed databases need TLS; a database on the same server (compose) may not offer it.
        OPTIONS={"sslmode": parse_qs(_url.query).get("sslmode", ["require"])[0]},
    )

DATABASE_ROUTERS = ("django_tenants.routers.TenantSyncRouter",)

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Kampala"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- Hosting: one public hostname, browser app on another origin ------------
# When true, the ``X-University`` header selects the university (see
# ``config.middleware``). Leave off when every university has its own domain.
ALLOW_TENANT_HEADER = os.environ.get("ALLOW_TENANT_HEADER", "0") == "1"

# --- Deployment mode --------------------------------------------------------
# hosted : the University SIS team runs one installation for many universities;
#          each university reaches it at its own domain (e.g. sis.niu.ac.ug).
# onprem : a university runs its own installation for itself only. Any address
#          that reaches the server opens that university (or the first-run
#          install screen while no university exists yet).
DEPLOYMENT_MODE = os.environ.get("DEPLOYMENT_MODE", "hosted").strip().lower()
if DEPLOYMENT_MODE not in {"hosted", "onprem"}:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("DEPLOYMENT_MODE must be 'hosted' or 'onprem'.")
# Hostnames of the platform itself (Platform Console, Django admin, health checks).
PLATFORM_DOMAINS = [d.strip().lower() for d in os.environ.get("PLATFORM_DOMAINS", "").split(",") if d.strip()]
# Hosted mode: the name universities point their domain at with a CNAME record,
# and (optionally) the server's public IP addresses for an A record.
PLATFORM_CNAME_TARGET = os.environ.get("PLATFORM_CNAME_TARGET", "").strip().lower()
PLATFORM_PUBLIC_IPS = [ip.strip() for ip in os.environ.get("PLATFORM_PUBLIC_IPS", "").split(",") if ip.strip()]
# Shown in the Platform Console and /health/ so operators know what is running.
APP_VERSION = os.environ.get("APP_VERSION", "dev")
CORS_ALLOWED_ORIGINS = [o for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if o]
CORS_ALLOW_HEADERS = [
    "accept", "authorization", "content-type", "origin", "x-requested-with", "x-university",
]
CSRF_TRUSTED_ORIGINS = [o for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if o]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- REST framework & JWT ---------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.TenantJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "EXCEPTION_HANDLER": "core.exceptions.handler",
    "DEFAULT_THROTTLE_RATES": {"login": "10/min", "verify": "30/min", "enquiry": "5/hour"},
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "UPDATE_LAST_LOGIN": False,
}

# Demo/testing only: lets a student press "simulate bank payment" for their PRN. Keep it off in production.
PAYMENTS_SANDBOX = os.environ.get("PAYMENTS_SANDBOX", "") == "1"

# Default Google OAuth client ID used to verify Google ID tokens. A university
# may override it with its own ``University.google_client_id``.
GOOGLE_OAUTH_CLIENT_ID = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "")
