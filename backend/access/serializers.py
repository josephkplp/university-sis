"""Serializers for roles and role assignments."""

from rest_framework import serializers

from .models import Role, RoleAssignment
from .services import validate_permissions


class RoleSerializer(serializers.ModelSerializer):
    """A university-defined role and the permission codes it holds."""

    class Meta:
        """All fields; ``is_protected`` cannot be set through the API."""

        model = Role
        fields = ("id", "code", "name", "permissions", "is_protected")
        read_only_fields = ("is_protected",)

    def validate_permissions(self, value):
        """Only accept codes from the permission catalogue."""
        return validate_permissions(value)


class RoleAssignmentSerializer(serializers.ModelSerializer):
    """Who holds which role, where, and in what position."""

    user_email = serializers.EmailField(source="user.email", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True, default=None)

    class Meta:
        """Assignment fields plus readable names; delegation link is read-only."""

        model = RoleAssignment
        fields = (
            "id", "user", "user_email", "role", "role_name", "unit", "unit_name",
            "position", "title", "starts_on", "ends_on", "is_active", "delegated_from",
        )
        read_only_fields = ("delegated_from",)


class DelegateSerializer(serializers.Serializer):
    """Input for delegating an assignment to a colleague for a period."""

    to_user = serializers.IntegerField()
    ends_on = serializers.DateField()
    starts_on = serializers.DateField(required=False)
