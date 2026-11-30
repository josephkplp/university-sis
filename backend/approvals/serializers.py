"""Serializers for approval flows and requests."""

from rest_framework import serializers

from . import registry
from .models import ApprovalDecision, ApprovalFlow, ApprovalRequest, ApprovalStep


class StepSerializer(serializers.ModelSerializer):
    """One step of a flow; ``role`` is the role's id."""

    class Meta:
        """Fields."""

        model = ApprovalStep
        fields = ("id", "order", "role", "label")


class FlowSerializer(serializers.ModelSerializer):
    """A flow with its steps; steps are replaced as a whole on write."""

    steps = StepSerializer(many=True)

    class Meta:
        """Fields."""

        model = ApprovalFlow
        fields = ("id", "action", "name", "is_active", "steps")

    def validate_action(self, value):
        """Only registered actions can have a flow."""
        if value not in registry.ACTIONS:
            raise serializers.ValidationError("Unknown action.")
        return value

    def validate_steps(self, steps):
        """Orders must be unique."""
        orders = [s["order"] for s in steps]
        if len(orders) != len(set(orders)):
            raise serializers.ValidationError("Step orders must be unique.")
        return steps

    def _save_steps(self, flow, steps):
        """Replace the flow's steps."""
        flow.steps.all().delete()
        for step in steps:
            ApprovalStep.objects.create(flow=flow, **step)

    def create(self, validated_data):
        """Create the flow and its steps."""
        steps = validated_data.pop("steps", [])
        flow = ApprovalFlow.objects.create(**validated_data)
        self._save_steps(flow, steps)
        return flow

    def update(self, instance, validated_data):
        """Update the flow; replace steps when given."""
        steps = validated_data.pop("steps", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        if steps is not None:
            self._save_steps(instance, steps)
        return instance


class DecisionSerializer(serializers.ModelSerializer):
    """A recorded decision."""

    decided_by_name = serializers.CharField(source="decided_by.full_name", read_only=True)

    class Meta:
        """Fields."""

        model = ApprovalDecision
        fields = ("step_index", "decided_by", "decided_by_name", "approved", "note", "decided_at")


class RequestSerializer(serializers.ModelSerializer):
    """A request with its steps, decisions and whether the viewer can act."""

    decisions = DecisionSerializer(many=True, read_only=True)
    requested_by_name = serializers.CharField(source="requested_by.full_name", read_only=True)
    can_act = serializers.SerializerMethodField()

    class Meta:
        """Fields."""

        model = ApprovalRequest
        fields = (
            "id", "action", "summary", "payload", "subject_unit", "requested_by", "requested_by_name",
            "steps", "current_step", "status", "created_at", "completed_at", "decisions", "can_act",
        )
        read_only_fields = fields

    def get_can_act(self, obj):
        """Return True if the viewing user can decide this request now."""
        from .services import can_act

        return can_act(self.context["request"].user, obj)


class DecideSerializer(serializers.Serializer):
    """Note given with a decision."""

    note = serializers.CharField(required=False, allow_blank=True, default="")


