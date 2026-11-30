"""Serializers for automation rules and logs."""

from rest_framework import serializers

from .actions import ACTIONS, TRIGGERS
from .models import AutomationLog, AutomationRule


class RuleSerializer(serializers.ModelSerializer):
    """A rule; trigger and action are validated against the known lists."""

    class Meta:
        """All fields."""

        model = AutomationRule
        fields = "__all__"

    def validate_trigger(self, value):
        """Must be a known trigger."""
        if value not in TRIGGERS:
            raise serializers.ValidationError("Unknown trigger.")
        return value

    def validate_action(self, value):
        """Must be a known action."""
        if value not in ACTIONS:
            raise serializers.ValidationError("Unknown action.")
        return value


class LogSerializer(serializers.ModelSerializer):
    """A log row."""

    class Meta:
        """All fields."""

        model = AutomationLog
        fields = "__all__"
