"""Provision a new university (tenant) from the command line."""

from django.core.management.base import BaseCommand, CommandError

from core.exceptions import DomainError
from universities.services import provision_university


class Command(BaseCommand):
    """``manage.py provision_university --name ... --schema ... --domain ...``."""

    help = "Create a university tenant, seed its roles, and create its first admin."

    def add_arguments(self, parser):
        """Declare the command-line options."""
        parser.add_argument("--name", required=True)
        parser.add_argument("--schema", required=True, help="e.g. mak")
        parser.add_argument("--domain", required=True, help="e.g. mak.localhost")
        parser.add_argument("--admin-email", required=True)
        parser.add_argument("--google-domain", default="")
        parser.add_argument("--admin-password", default=None)

    def handle(self, *args, **options):
        """Provision the university and print the one-time admin password."""
        try:
            university, admin, generated = provision_university(
                name=options["name"],
                schema_name=options["schema"],
                domain=options["domain"],
                admin_email=options["admin_email"],
                google_workspace_domain=options["google_domain"],
                admin_password=options["admin_password"],
            )
        except DomainError as exc:
            raise CommandError(exc.message) from exc
        self.stdout.write(self.style.SUCCESS(f"Created {university.name} ({university.schema_name})"))
        if generated:
            self.stdout.write(f"Admin {admin.email} one-time password: {generated}")
