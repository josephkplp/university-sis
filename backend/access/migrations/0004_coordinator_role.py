"""Add the Programme Coordinator role and give the administrator the new permission."""

from django.db import migrations

PERMISSION = "registration.coordinate"


def add_role(apps, schema_editor):
    """Create the coordinator role if absent and add the permission to the admin role."""
    Role = apps.get_model("access", "Role")
    Role.objects.get_or_create(
        code="coordinator",
        defaults={"name": "Programme Coordinator", "permissions": ["marks.enter", "students.view", PERMISSION]},
    )
    admin = Role.objects.filter(code="admin").first()
    if admin:
        admin.permissions = sorted(set(admin.permissions) | {PERMISSION})
        admin.save(update_fields=["permissions"])


class Migration(migrations.Migration):
    """Data migration: coordinator role."""

    dependencies = [("access", "0003_new_default_permissions")]
    operations = [migrations.RunPython(add_role, migrations.RunPython.noop)]
