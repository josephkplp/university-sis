"""Add the university's administrative leadership roles to existing universities."""

from django.db import migrations

ROLES = {
    "chancellor": ("Chancellor", ["staff.view", "students.view", "results.view", "approvals.act"]),
    "vice_chancellor": (
        "Vice Chancellor",
        ["structure.manage", "staff.view", "students.view", "results.view", "fees.view", "approvals.act", "requests.create"],
    ),
    "dvc_academic": (
        "Deputy Vice Chancellor (Academic Affairs)",
        ["structure.manage", "staff.view", "students.view", "results.view", "approvals.act", "requests.create"],
    ),
    "dvc_finance_admin": (
        "Deputy Vice Chancellor (Finance and Administration)",
        ["staff.view", "students.view", "fees.view", "approvals.act", "requests.create"],
    ),
    "university_secretary": ("University Secretary", ["staff.view", "students.view", "approvals.act"]),
}


def add_roles(apps, schema_editor):
    """Create each role that does not exist yet."""
    Role = apps.get_model("access", "Role")
    for code, (name, permissions) in ROLES.items():
        Role.objects.get_or_create(code=code, defaults={"name": name, "permissions": permissions})


class Migration(migrations.Migration):
    """Data migration: administration roles."""

    dependencies = [("access", "0004_coordinator_role")]
    operations = [migrations.RunPython(add_roles, migrations.RunPython.noop)]
