"""Serializers for the course catalogue, timetable and registrations."""

from rest_framework import serializers

from .models import Course, Curriculum, Offering, Registration, TimetableSlot


class CourseSerializer(serializers.ModelSerializer):
    """A catalogue course with its prerequisite course IDs."""

    class Meta:
        """All fields."""

        model = Course
        fields = "__all__"


class CurriculumSerializer(serializers.ModelSerializer):
    """A course in a programme's study plan."""

    course_code = serializers.CharField(source="course.code", read_only=True)

    class Meta:
        """All fields plus the course code."""

        model = Curriculum
        fields = "__all__"


class RegisterInputSerializer(serializers.Serializer):
    """Optional input when registering: which kind of registration."""

    kind = serializers.CharField(required=False, default="normal")


class TimetableSlotSerializer(serializers.ModelSerializer):
    """A weekly slot of an offering."""

    class Meta:
        """All fields."""

        model = TimetableSlot
        fields = "__all__"


class OfferingSerializer(serializers.ModelSerializer):
    """A course offered in a semester, with its slots and seat usage."""

    course_code = serializers.CharField(source="course.code", read_only=True)
    course_title = serializers.CharField(source="course.title", read_only=True)
    slots = TimetableSlotSerializer(many=True, read_only=True)
    registered = serializers.SerializerMethodField()
    lecturer_name = serializers.SerializerMethodField()

    class Meta:
        """Offering fields plus derived display values."""

        model = Offering
        fields = (
            "id", "course", "course_code", "course_title", "semester",
            "lecturer", "lecturer_name", "capacity", "registered", "slots",
        )

    def get_lecturer_name(self, obj):
        """Return the lecturer's name, so students can see who teaches the course."""
        return obj.lecturer.user.full_name if obj.lecturer_id else ""

    def get_registered(self, obj):
        """Return how many students are currently registered."""
        return obj.registrations.filter(status=Registration.Status.REGISTERED).count()


class RegistrationSerializer(serializers.ModelSerializer):
    """A student's registration with course details for display."""

    course_code = serializers.CharField(source="offering.course.code", read_only=True)
    course_title = serializers.CharField(source="offering.course.title", read_only=True)
    credits = serializers.IntegerField(source="offering.course.credits", read_only=True)
    semester = serializers.IntegerField(source="offering.semester_id", read_only=True)
    student_name = serializers.CharField(source="student.user.full_name", read_only=True)
    student_number = serializers.CharField(source="student.student_number", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        """Registration fields plus course display values."""

        model = Registration
        fields = (
            "id", "student", "offering", "status", "kind", "course_code",
            "course_title", "credits", "semester", "registered_at", "drop_requested", "note",
            "student_name", "student_number", "status_label",
        )
