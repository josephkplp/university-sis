"""Create the approval flow for document requests (registrar approves) in existing universities."""

from django.db import migrations


def add_flow(apps, schema_editor):
    """Add a one-step ``documents.issue`` flow when the university has none."""
    Flow = apps.get_model("approvals", "ApprovalFlow")
    Step = apps.get_model("approvals", "ApprovalStep")
    Role = apps.get_model("access", "Role")
    registrar = Role.objects.filter(code="registrar").first()
    if registrar is None:  # a brand-new university: provisioning seeds the flow right after migrating
        return
    flow, created = Flow.objects.get_or_create(
        action="documents.issue", defaults={"name": "Issue a transcript, certificate or letter"}
    )
    if created:
        Step.objects.create(flow=flow, order=1, role=registrar, label="Registrar")


class Migration(migrations.Migration):
    """Data migration: documents.issue flow."""

    dependencies = [("approvals", "0001_initial"), ("access", "0003_new_default_permissions")]
    operations = [migrations.RunPython(add_flow, migrations.RunPython.noop)]
