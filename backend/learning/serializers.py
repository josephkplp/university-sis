"""Serializers for learning resources, assignments and submissions."""

from rest_framework import serializers

from .models import Assignment, Resource, Submission


class ResourceSerializer(serializers.ModelSerializer):
    """A shared learning resource."""

    class Meta:
        """Everything except who posted it is writable."""

        model = Resource
        fields = ("id", "offering", "title", "description", "kind", "url", "created_at")
        read_only_fields = ("id", "created_at")


class SubmissionSerializer(serializers.ModelSerializer):
    """A submission as the lecturer sees it."""

    student_number = serializers.CharField(source="student.student_number", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)

    class Meta:
        """Read-only; created by ``submit`` and marked by ``mark``."""

        model = Submission
        fields = (
            "id", "assignment", "student_number", "student_name", "text", "url",
            "submitted_at", "is_late", "score", "feedback", "graded_at",
        )
        read_only_fields = fields


class AssignmentSerializer(serializers.ModelSerializer):
    """An assignment, with the signed-in student's own submission when there is one."""

    my_submission = serializers.SerializerMethodField()
    submission_count = serializers.SerializerMethodField()

    class Meta:
        """Teacher-writable fields plus derived ones."""

        model = Assignment
        fields = (
            "id", "offering", "title", "instructions", "due_at", "max_score", "created_at",
            "my_submission", "submission_count",
        )
        read_only_fields = ("id", "created_at", "my_submission", "submission_count")

    def get_my_submission(self, obj):
        """Return the viewing student's submission (or None)."""
        user = self.context["request"].user
        student = getattr(user, "student", None)
        if student is None:
            return None
        row = obj.submissions.filter(student=student).first()
        return SubmissionSerializer(row).data if row else None

    def get_submission_count(self, obj):
        """Return how many students have submitted."""
        return obj.submissions.count()


class SubmitInputSerializer(serializers.Serializer):
    """What a student sends when handing in work."""

    text = serializers.CharField(allow_blank=True, required=False, max_length=10000)
    url = serializers.URLField(allow_blank=True, required=False, max_length=500)


class MarkInputSerializer(serializers.Serializer):
    """What a lecturer sends when marking a submission."""

    score = serializers.DecimalField(max_digits=5, decimal_places=2)
    feedback = serializers.CharField(allow_blank=True, required=False, max_length=1000)
