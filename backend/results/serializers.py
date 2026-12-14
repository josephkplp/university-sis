"""Serializers for grading and results."""

from rest_framework import serializers

from .models import DegreeClass, GradeBand, Result


class GradeBandSerializer(serializers.ModelSerializer):
    """One band of the grading scale."""

    class Meta:
        """All fields."""

        model = GradeBand
        fields = "__all__"


class DegreeClassSerializer(serializers.ModelSerializer):
    """A classification threshold."""

    class Meta:
        """All fields."""

        model = DegreeClass
        fields = "__all__"


class MarksSerializer(serializers.Serializer):
    """Coursework and exam marks entered by a lecturer."""

    coursework = serializers.DecimalField(max_digits=5, decimal_places=2)
    exam = serializers.DecimalField(max_digits=5, decimal_places=2)


class ResultSerializer(serializers.ModelSerializer):
    """A result with the course it belongs to."""

    course_code = serializers.CharField(source="registration.offering.course.code", read_only=True)
    student_number = serializers.CharField(source="registration.student.student_number", read_only=True)

    class Meta:
        """Result fields plus display values; everything is read-only."""

        model = Result
        fields = (
            "id", "registration", "course_code", "student_number", "coursework", "exam",
            "total", "letter", "points", "passed", "status", "return_note",
        )
        read_only_fields = fields
