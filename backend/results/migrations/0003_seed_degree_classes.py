"""Seed the example degree classes in universities created before this release."""

from decimal import Decimal

from django.db import migrations

CLASSES = [("First Class", "4.40"), ("Second Class Upper", "3.60"), ("Second Class Lower", "2.80"), ("Pass", "2.00")]


def seed(apps, schema_editor):
    """Create the example classes when the university has none."""
    DegreeClass = apps.get_model("results", "DegreeClass")
    if not DegreeClass.objects.exists():
        for name, minimum in CLASSES:
            DegreeClass.objects.create(name=name, min_cgpa=Decimal(minimum))


class Migration(migrations.Migration):
    """Data migration: example degree classes."""

    dependencies = [("results", "0002_degreeclass")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
