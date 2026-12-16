# Backend

_Author: Kalibbala Joseph (NIU-2024-JAN-BSCS-004), Nexus International University. Supervisor: Immaculate Namukose._

Django 5 + Django REST Framework + `django-tenants`. See [`../docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md) for the design.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
python manage.py migrate_schemas --shared
python manage.py bootstrap_platform --domain localhost
python manage.py seed_demo                    # Demo University (key demo)
python manage.py seed_demo --example niu      # NIU example (key niu)
python manage.py create_operator --email ops@sis.test --password Platform@12345
```

Or with Docker: `docker build -t sis-api .` builds the image used by every bundle in [`../deploy`](../deploy);
`docker compose up` in the repository root runs it for development.

| Command | Purpose |
| --- | --- |
| `./scripts/check.sh` | Lint, system check, migration check and all tests (run before every push). |
| `python manage.py provision_university ...` | Create a university and its first administrator. |
| `python manage.py seed_demo` | Create the demo university (safe to repeat). |
| `python manage.py create_operator --email ... --password ...` | Create a Platform Console operator. |
| `python manage.py setup_code` | Print a new one-time code for the on-premise install screen. |
| `./scripts/start.sh` | Start-up used by the Docker image and Render (migrations, platform, examples, gunicorn). |

## Conventions

* Business rules are in `services.py`; views stay thin.
* Every module, class and function has a docstring (enforced by `ruff`, rules `D`).
* Rules that a university may change are *settings* (`core/settings_registry.py`), not constants.
* New permission codes go in `access/catalog.py`; new approval actions in `approvals/registry.py`;
  new automation actions in `automation/actions.py`; new setup-wizard steps in `onboarding/steps.py`.
