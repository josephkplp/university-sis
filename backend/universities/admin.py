"""Django admin for platform operators to manage universities and domains."""

from django.contrib import admin

from .models import Domain, Enquiry, University


@admin.register(University)
class UniversityAdmin(admin.ModelAdmin):
    """List universities with their schema and Google Workspace domain."""

    list_display = ("name", "schema_name", "plan", "paid_until", "is_active", "created_on")


@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    """List the hostnames that route to each university."""

    list_display = ("domain", "tenant", "is_primary")


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    """Requests for a demonstration or quote from the product's home page."""

    list_display = ("institution", "name", "email", "plan", "deployment", "status", "created_at")
    list_filter = ("status", "plan", "deployment")
