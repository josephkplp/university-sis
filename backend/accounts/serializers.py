"""Serializers for authentication and user administration."""

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class LoginSerializer(serializers.Serializer):
    """Email + password credentials."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class GoogleLoginSerializer(serializers.Serializer):
    """A Google ID token obtained from Google's sign-in button."""

    id_token = serializers.CharField()


class ChangePasswordSerializer(serializers.Serializer):
    """Current and new password for the signed-in user."""

    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        """Apply the project's password policy to the new password."""
        validate_password(value, self.context["request"].user)
        return value


class UserSerializer(serializers.ModelSerializer):
    """Read/write representation of a user (roles are managed via assignments).

    ``password`` is write-only and optional: omit it to create a Google-only
    account (the person signs in with their Workspace account).
    """

    password = serializers.CharField(write_only=True, required=False, allow_null=True)

    class Meta:
        """Expose identity and status."""

        model = User
        fields = ("id", "email", "first_name", "last_name", "is_active", "must_change_password", "password")
        read_only_fields = ("id", "must_change_password")

    def validate_password(self, value):
        """Apply the project's password policy when a password is supplied."""
        if value:
            validate_password(value)
        return value

    def create(self, validated_data):
        """Create the user; a supplied password must be changed at first login."""
        password = validated_data.pop("password", None)
        return User.objects.create_user(password=password, must_change_password=bool(password), **validated_data)

    def update(self, instance, validated_data):
        """Update profile fields; a new password forces a change at next login."""
        password = validated_data.pop("password", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        if password:
            instance.set_password(password)
            instance.must_change_password = True
        instance.save()
        return instance
