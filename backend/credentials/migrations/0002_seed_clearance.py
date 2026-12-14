"""Seed the example clearance checklist in universities created before this release."""

from django.db import migrations

ITEMS = [
    ("fees", "Tuition and other fees", "No unpaid invoice.", "fees"),
    ("department", "Department", "Coursework and project completed.", "manual"),
    ("library", "Library", "All books returned.", "manual"),
]


def seed(apps, schema_editor):
    """Create the example items when the university has none."""
    Item = apps.get_model("credentials", "ClearanceItem")
    if not Item.objects.exists():
        for order, (code, name, description, rule) in enumerate(ITEMS, start=1):
            Item.objects.create(code=code, name=name, description=description, rule=rule, order=order)


class Migration(migrations.Migration):
    """Data migration: example clearance items."""

    dependencies = [("credentials", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
