"""Create a ready-to-explore example university with sample people and data."""

import datetime

from django.core.management.base import BaseCommand, CommandError
from django_tenants.utils import tenant_context

from universities.examples import EXAMPLES, FILLERS
from universities.models import Domain, University
from universities.services import provision_university


class Command(BaseCommand):
    """``manage.py seed_demo [--example niu] [--domain niu.localhost --domain niu]``.

    Safe to run on every deploy: an example that already exists is left alone,
    apart from adding any new ``--domain``.
    """

    help = "Provision an example university (demo or niu) with structure, staff, a student and courses."

    def add_arguments(self, parser):
        """Declare the options."""
        parser.add_argument("--example", default="demo", choices=sorted(EXAMPLES))
        parser.add_argument(
            "--domain", action="append", default=[],
            help="Address or X-University key (repeatable; the first is primary). Default: the example's key.",
        )

    def handle(self, *args, **options):
        """Provision the example once, then fill it with sample data."""
        key = options["example"]
        example = EXAMPLES[key]
        domains = [d.strip().lower() for d in options["domain"] if d.strip()] or [example["domain"]]
        university = University.objects.filter(schema_name=key).first()
        if university is None:
            university, _, _ = provision_university(
                name=example["name"], short_name=example["short_name"], schema_name=key, domain=domains[0],
                admin_email=example["admin"], admin_password=example["password"],
                admin_first_name="Example", admin_last_name="Admin", is_example=True,
            )
            university.plan, university.paid_until = "standard", datetime.date(2027, 9, 27)
            university.save(update_fields=["plan", "paid_until"])
            with tenant_context(university):
                FILLERS[key]()
            self.stdout.write(self.style.SUCCESS(
                f"{example['name']} ready at {domains[0]}. Sign in as {example['admin']} / {example['password']}"
            ))
        else:
            self.stdout.write(f"{example['name']} already exists - nothing to fill.")
        for domain in domains:
            owner = Domain.objects.filter(domain=domain).first()
            if owner is None:
                Domain.objects.create(domain=domain, tenant=university, is_primary=False)
            elif owner.tenant_id != university.id:
                raise CommandError(f"'{domain}' already belongs to {owner.tenant.name}.")
