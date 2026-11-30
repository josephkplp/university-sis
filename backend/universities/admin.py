"""Django admin for platform operators to manage universities and domains."""

from django.contrib import admin

from .models import Domain, University


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    """List universities with their schema and Google Workspace domain."""

    list_display = ("name", "schema_name", "google_workspace_domain", "created_on")


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    """List the hostnames that route to each university."""

    list_display = ("domain", "tenant", "is_primary")
