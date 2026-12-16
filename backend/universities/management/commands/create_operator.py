"""Create (or update the password of) a Platform Console operator."""

from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import schema_context

from accounts.models import User


class Command(BaseCommand):
    """``manage.py create_operator --email ops@example.com --password ...``.

    Operators are staff accounts of the platform itself (the public schema),
    separate from every university's own accounts. Safe to repeat.
    """

    help = "Create a Platform Console operator account (idempotent)."

    def add_arguments(self, parser):
        """Declare the options."""
        parser.add_argument("--email", required=True)
        parser.add_argument("--password", required=True)

    def handle(self, *args, **options):
        """Create the operator, or reset their password if they exist."""
        if len(options["password"]) < 8:
            raise CommandError("Use a password of at least 8 characters.")
        with schema_context("public"):
            user = User.objects.filter(email__iexact=options["email"]).first()
            if user is None:
                user = User.objects.create_user(email=options["email"], password=options["password"], is_staff=True)
                self.stdout.write(self.style.SUCCESS(f"Operator {user.email} created."))
            else:
                user.set_password(options["password"])
                user.is_staff = user.is_active = True
                user.save(update_fields=["password", "is_staff", "is_active"])
                self.stdout.write(f"Operator {user.email} already existed; password updated.")
