"""Give the starting Registrar and Finance roles the permissions added in this release.

Only roles that still carry their starting code are touched, and only permissions
are added (never removed), so a university's own choices are respected.
"""

from django.db import migrations

ADDITIONS = {
    "registrar": ["grading.manage", "clearance.manage", "documents.manage", "tickets.handle"],
    "finance": ["clearance.manage", "channels.manage"],
}


def add_permissions(apps, schema_editor):
    """Append the new permission codes to the starting roles when they exist."""
    Role = apps.get_model("access", "Role")
    for code, extra in ADDITIONS.items():
        role = Role.objects.filter(code=code).first()
        if role:
            role.permissions = sorted(set(role.permissions) | set(extra))
            role.save(update_fields=["permissions"])
    admin = Role.objects.filter(code="admin").first()
    if admin:
        every = {p for extra in ADDITIONS.values() for p in extra}
        admin.permissions = sorted(set(admin.permissions) | every | {"grading.manage", "documents.manage",
                                                                   "tickets.handle", "clearance.manage", "channels.manage"})
        admin.save(update_fields=["permissions"])


class Migration(migrations.Migration):
    """Data migration: new default permissions."""

    dependencies = [("access", "0002_initial")]
    operations = [migrations.RunPython(add_permissions, migrations.RunPython.noop)]
