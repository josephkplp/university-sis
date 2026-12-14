"""Serializers for the org tree, programmes, people and admissions."""

from rest_framework import serializers

from .models import Application, OrgLevel, OrgUnit, Programme, Semester, Staff, Student


class OrgLevelSerializer(serializers.ModelSerializer):
    """A named level of the hierarchy."""

    class Meta:
        """All fields."""

        model = OrgLevel
        fields = "__all__"


class OrgUnitSerializer(serializers.ModelSerializer):
    """A unit of the tree; ``path`` is maintained by the service."""

    level_name = serializers.CharField(source="level.name", read_only=True)

    class Meta:
        """Unit fields plus the level's name."""

        model = OrgUnit
        fields = ("id", "name", "code", "level", "level_name", "parent", "path")
        read_only_fields = ("path",)


class ProgrammeSerializer(serializers.ModelSerializer):
    """Degree programme owned by a unit."""

    class Meta:
        """All fields."""

        model = Programme
        fields = "__all__"


class SemesterSerializer(serializers.ModelSerializer):
    """Teaching term. ``is_current`` is changed only via the set-current action."""

    class Meta:
        """All fields; ``is_current`` is read-only here."""

        model = Semester
        fields = "__all__"
        read_only_fields = ("is_current",)

    def validate(self, attrs):
        """Ensure the term ends after it starts and its number fits the university's term system."""
        from core.settings_registry import get_setting  # lazy: avoids an import cycle

        number = attrs.get("number", getattr(self.instance, "number", None))
        terms = 3 if get_setting("academics.term_system") == "trimester" else 2
        if number is not None and not 1 <= number <= terms:
            word = "trimesters" if terms == 3 else "semesters"
            raise serializers.ValidationError(f"This university uses {word}: the number must be 1 to {terms}.")
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start and end and end <= start:
            raise serializers.ValidationError("end_date must be after start_date.")
        return attrs


class StaffSerializer(serializers.ModelSerializer):
    """Staff member with their login name and email."""

    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        """Staff fields plus read-only identity."""

        model = Staff
        fields = ("id", "user", "staff_number", "unit", "title", "email", "full_name")


class StudentSerializer(serializers.ModelSerializer):
    """Student record as seen by staff."""

    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    programme_code = serializers.CharField(source="programme.code", read_only=True)

    class Meta:
        """Staff may change status, year of study and fee category only."""

        model = Student
        fields = (
            "id", "student_number", "email", "full_name", "programme", "programme_code",
            "entry_semester", "fee_category", "year_of_study", "status", "phone",
        )
        read_only_fields = ("student_number", "programme", "entry_semester", "phone")


class MyStudentSerializer(serializers.ModelSerializer):
    """What a student sees of themselves; only ``phone`` is editable by them."""

    email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)
    programme_name = serializers.CharField(source="programme.name", read_only=True)

    class Meta:
        """Everything is read-only except ``phone``."""

        model = Student
        fields = (
            "id", "student_number", "email", "full_name", "programme", "programme_name",
            "year_of_study", "status", "phone", "biodata_confirmed_at",
        )
        read_only_fields = tuple(f for f in fields if f != "phone")


class ApplicationSerializer(serializers.ModelSerializer):
    """Admission application; decision fields are set only by admit/reject."""

    class Meta:
        """Decision fields are read-only."""

        model = Application
        fields = "__all__"
        read_only_fields = ("status", "decision_note", "decided_by", "decided_at", "student")


class DecisionSerializer(serializers.Serializer):
    """Optional note and, for admissions, an optional initial password."""

    note = serializers.CharField(required=False, allow_blank=True, default="")
    password = serializers.CharField(required=False, allow_null=True, default=None, write_only=True)
