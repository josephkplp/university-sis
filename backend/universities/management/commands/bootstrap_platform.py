"""Create the public tenant so the platform's own domain resolves."""

from django.core.management.base import BaseCommand

from universities.services import ensure_public_tenant


class Command(BaseCommand):
    """``manage.py bootstrap_platform --domain localhost``."""

    help = "Create the public (platform) tenant and map a domain to it."

    def add_arguments(self, parser):
        """Declare the ``--domain`` option."""
        parser.add_argument("--domain", default="localhost")

    def handle(self, *args, **options):
        """Create the public tenant and report the mapped domain."""
        ensure_public_tenant(options["domain"])
        self.stdout.write(self.style.SUCCESS(f"Public tenant ready on {options['domain']}"))
