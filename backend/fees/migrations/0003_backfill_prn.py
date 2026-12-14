"""Give invoices issued before PRNs existed a Payment Reference Number."""

from django.db import migrations

from fees.prn import generate_prn


def backfill(apps, schema_editor):
    """Assign a unique PRN to every invoice that has none."""
    Invoice = apps.get_model("fees", "Invoice")
    used = set(Invoice.objects.exclude(prn__isnull=True).values_list("prn", flat=True))
    for invoice in Invoice.objects.filter(prn__isnull=True):
        prn = generate_prn()
        while prn in used:
            prn = generate_prn()
        used.add(prn)
        invoice.prn = prn
        invoice.save(update_fields=["prn"])


class Migration(migrations.Migration):
    """Data migration: PRNs for existing invoices."""

    dependencies = [("fees", "0002_prn_and_channels")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
