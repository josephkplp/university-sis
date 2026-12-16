"""API for the course catalogue, timetable and registration."""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Student
from access.mixins import UnitScopedWriteMixin
from access.permissions import IsStudent, PermAccess
from access.services import can, scope_for
from core.exceptions import DomainError
from core.settings_registry import get_setting

from . import services
from .models import Course, Curriculum, Offering, Registration, TimetableSlot
from .serializers import (
    CourseSerializer,
    CurriculumSerializer,
    OfferingSerializer,
    RegisterInputSerializer,
    RegistrationSerializer,
    TimetableSlotSerializer,
)


def current_student(user):
    """Return the ``Student`` for a signed-in user or raise 403."""
    try:
        return user.student
    except Student.DoesNotExist as exc:
        raise PermissionDenied("Only students can do this.") from exc


class CourseViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Catalogue: anyone signed in may read; ``structure.manage`` over the owning unit edits."""

    queryset = Course.objects.select_related("unit").prefetch_related("prerequisites")
    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def unit_of_data(self, data):
        """Return the unit the course belongs to."""
        return data["unit"]

    def unit_of_instance(self, instance):
        """Return the course's unit."""
        return instance.unit


class CurriculumViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Programme study plans, editable within the programme's unit."""

    queryset = Curriculum.objects.select_related("programme__unit", "course")
    serializer_class = CurriculumSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def get_queryset(self):
        """Allow ``?programme=<id>`` filtering."""
        qs = super().get_queryset()
        programme = self.request.query_params.get("programme")
        return qs.filter(programme_id=programme) if programme else qs

    def unit_of_data(self, data):
        """Return the programme's unit."""
        return data["programme"].unit

    def unit_of_instance(self, instance):
        """Return the programme's unit."""
        return instance.programme.unit


class OfferingViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Offerings per semester; students register through the ``register`` action."""

    queryset = Offering.objects.select_related("course__unit", "semester").prefetch_related("slots")
    serializer_class = OfferingSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def unit_of_data(self, data):
        """Return the course's unit."""
        return data["course"].unit

    def unit_of_instance(self, instance):
        """Return the course's unit."""
        return instance.course.unit

    def get_queryset(self):
        """Allow ``?semester=<id>`` filtering."""
        qs = super().get_queryset()
        semester = self.request.query_params.get("semester")
        return qs.filter(semester_id=semester) if semester else qs

    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def register(self, request, pk=None):
        """Register the signed-in student (optionally choosing a ``kind``)."""
        data = RegisterInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        registration = services.register_student(
            current_student(request.user), self.get_object(), kind=data.validated_data["kind"]
        )
        return Response(RegistrationSerializer(registration).data, status=201)


class TimetableSlotViewSet(viewsets.ModelViewSet):
    """Timetable slots; creation goes through the clash-checking service."""

    queryset = TimetableSlot.objects.select_related("offering__course")
    serializer_class = TimetableSlotSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def create(self, request, *args, **kwargs):
        """Validate input, check scope over the course's unit, then add via the service."""
        from access.services import require

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        require(request.user, "structure.manage", serializer.validated_data["offering"].course.unit)
        slot = services.add_slot(**serializer.validated_data)
        return Response(self.get_serializer(slot).data, status=201)


class RegistrationViewSet(viewsets.ReadOnlyModelViewSet):
    """Registrations for staff in scope, plus ``drop`` for the owner or ``students.manage`` holders."""

    queryset = Registration.objects.select_related("offering__course", "student__programme__unit")
    serializer_class = RegistrationSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "students.view"
    write_perm = None

    def get_permissions(self):
        """Students may only call ``drop``; everything else needs ``students.view``."""
        if getattr(self, "action", None) == "drop":
            return [IsAuthenticated()]
        return super().get_permissions()

    def get_queryset(self):
        """Limit to the user's scope (own rows for ``drop``) and apply filters."""
        qs = super().get_queryset()
        if getattr(self, "action", None) == "drop":
            student = getattr(self.request.user, "student", None)
            own = qs.filter(student=student) if student else qs.none()
            scoped = scope_for(self.request.user, "students.manage").filter(qs, "student__programme__unit__path")
            return own | scoped
        qs = scope_for(self.request.user, "students.view").filter(qs, "student__programme__unit__path")
        for param, field in (("offering", "offering_id"), ("student", "student_id")):
            value = self.request.query_params.get(param)
            if value:
                qs = qs.filter(**{field: value})
        return qs

    @action(detail=True, methods=["post"])
    def drop(self, request, pk=None):
        """Drop this registration (own, or any in scope for ``students.manage``)."""
        registration = self.get_object()
        is_owner = registration.student.user_id == request.user.id
        if not is_owner and not can(request.user, "students.manage", registration.student.programme.unit):
            raise DomainError("You can only drop your own registrations.", "not_yours")
        if is_owner and not get_setting("registration.allow_drop"):
            raise DomainError("Your university does not let students drop courses themselves; see the registry.", "drop_disabled")
        return Response(RegistrationSerializer(services.drop_registration(registration)).data)


class MyRegistrationsView(APIView):
    """``GET /api/me/registrations/`` - the signed-in student's registrations."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own registrations, newest first."""
        student = current_student(request.user)
        qs = Registration.objects.filter(student=student).select_related("offering__course")
        return Response(RegistrationSerializer(qs, many=True).data)
