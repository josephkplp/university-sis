"""Give coordinators, heads of department and deans the right to choose lecturers and design the timetable."""

from django.db import migrations

ROLES = ("coordinator", "head_of_department", "dean")


def add_permission(apps, schema_editor):
    """Add ``teaching.plan`` to each existing role that should hold it."""
    Role = apps.get_model("access", "Role")
    for role in Role.objects.filter(code__in=ROLES):
        if "teaching.plan" not in role.permissions:
            role.permissions = [*role.permissions, "teaching.plan"]
            role.save(update_fields=["permissions"])


class Migration(migrations.Migration):
    """Data migration: teaching.plan."""

    dependencies = [("access", "0005_administration_roles")]
    operations = [migrations.RunPython(add_permission, migrations.RunPython.noop)]
