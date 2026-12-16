"""Create the public tenant so the platform's own domains resolve."""

from django.conf import settings
from django.core.management.base import BaseCommand

from universities.services import ensure_public_tenant


class Command(BaseCommand):
    """``manage.py bootstrap_platform --domain console.example.com [--domain localhost]``.

    Without ``--domain`` it uses ``PLATFORM_DOMAINS`` (comma separated), else ``localhost``.
    """

    help = "Create the public (platform) tenant and map one or more domains to it."

    def add_arguments(self, parser):
        """Declare the repeatable ``--domain`` option."""
        parser.add_argument("--domain", action="append", default=[])

    def handle(self, *args, **options):
        """Create the public tenant and report the mapped domains."""
        domains = [d.strip().lower() for d in options["domain"] if d.strip()] or settings.PLATFORM_DOMAINS or ["localhost"]
        ensure_public_tenant(*domains)
        self.stdout.write(self.style.SUCCESS(f"Platform ready on {', '.join(domains)}"))
