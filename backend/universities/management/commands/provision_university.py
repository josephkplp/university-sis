"""Provision a new university (tenant) from the command line."""

from django.core.management.base import BaseCommand, CommandError

from core.exceptions import DomainError
from universities.services import provision_university, schema_from_name


class Command(BaseCommand):
    """``manage.py provision_university --name ... --domain ... --admin-email ...``."""

    help = "Create a university tenant, seed its roles, and create its first admin."

    def add_arguments(self, parser):
        """Declare the command-line options."""
        parser.add_argument("--name", required=True)
        parser.add_argument("--short-name", default="", help="e.g. NIU")
        parser.add_argument("--schema", default="", help="internal name, e.g. niu (default: from the short name)")
        parser.add_argument("--domain", required=True, help="e.g. sis.niu.ac.ug or niu.localhost")
        parser.add_argument("--admin-email", required=True)
        parser.add_argument("--google-domain", default="")
        parser.add_argument("--admin-password", default=None)

    def handle(self, *args, **options):
        """Provision the university and print the one-time admin password."""
        try:
            university, admin, generated = provision_university(
                name=options["name"],
                short_name=options["short_name"],
                schema_name=options["schema"] or schema_from_name(options["short_name"] or options["name"]),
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
