"""API for the course catalogue, timetable and registration."""

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Student
from access.mixins import UnitScopedWriteMixin
from access.permissions import IsStudent, PermAccess
from access.services import can, require, scope_for
from core.exceptions import DomainError
from core.settings_registry import get_setting

from . import services
from .models import Course, Curriculum, Offering, Registration, TimetableSlot
from .progress import build_progress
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
        """Allow ``?semester=<id>`` filtering, and ``?mine=1`` for the courses the caller teaches."""
        qs = super().get_queryset()
        semester = self.request.query_params.get("semester")
        if semester:
            qs = qs.filter(semester_id=semester)
        if self.request.query_params.get("mine"):
            qs = qs.filter(lecturer__user=self.request.user)
        return qs

    @action(detail=True, methods=["post"], permission_classes=[IsStudent])
    def register(self, request, pk=None):
        """Register the signed-in student (optionally choosing a ``kind``)."""
        data = RegisterInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        registration = services.submit_registration(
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


ACTIONS_BY_PEOPLE = {"drop", "accept", "decline", "approve", "reject", "approve_drop", "reject_drop"}


class RegistrationViewSet(viewsets.ReadOnlyModelViewSet):
    """Registrations for staff in scope, plus ``drop`` for the owner or ``students.manage`` holders."""

    queryset = Registration.objects.select_related("offering__course", "student__programme__unit")
    serializer_class = RegistrationSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "students.view"
    write_perm = None

    def get_permissions(self):
        """Students may only call ``drop``; everything else needs ``students.view``."""
        if getattr(self, "action", None) in ACTIONS_BY_PEOPLE | {"pending"}:
            return [IsAuthenticated()]
        return super().get_permissions()

    def get_queryset(self):
        """Limit to the user's scope (own rows for ``drop``) and apply filters."""
        qs = super().get_queryset()
        if getattr(self, "action", None) in ACTIONS_BY_PEOPLE:
            student = getattr(self.request.user, "student", None)
            own = qs.filter(student=student) if student else qs.none()
            scoped = scope_for(self.request.user, "students.manage").filter(qs, "student__programme__unit__path")
            coordinated = scope_for(self.request.user, "registration.coordinate").filter(qs, "student__programme__unit__path")
            return own | scoped | coordinated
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
        if is_owner:
            if get_setting("registration.mode") != "self":
                reason = str(request.data.get("reason", ""))
                return Response(RegistrationSerializer(services.request_drop(registration, reason)).data)
            if not get_setting("registration.allow_drop"):
                raise DomainError("Your university does not let students drop courses themselves; see the registry.", "drop_disabled")
        return Response(RegistrationSerializer(services.drop_registration(registration)).data)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        """Join a course the coordinator assigned."""
        registration = self.get_object()
        self._own_only(request, registration)
        return Response(RegistrationSerializer(services.answer_assignment(registration, True)).data)

    @action(detail=True, methods=["post"])
    def decline(self, request, pk=None):
        """Decline a course the coordinator assigned."""
        registration = self.get_object()
        self._own_only(request, registration)
        return Response(RegistrationSerializer(services.answer_assignment(registration, False)).data)

    @staticmethod
    def _own_only(request, registration):
        """Refuse anyone but the student the registration belongs to."""
        if registration.student.user_id != request.user.id:
            raise DomainError("This is not your registration.", "not_yours")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """Accept a registration request (coordinator)."""
        registration = self.get_object()
        require(request.user, "registration.coordinate", registration.student.programme.unit)
        return Response(RegistrationSerializer(services.decide_request(registration, True, request.user)).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        """Reject a registration request with a reason (coordinator)."""
        registration = self.get_object()
        require(request.user, "registration.coordinate", registration.student.programme.unit)
        note = str(request.data.get("note", ""))
        return Response(RegistrationSerializer(services.decide_request(registration, False, request.user, note)).data)

    @action(detail=True, methods=["post"], url_path="approve-drop")
    def approve_drop(self, request, pk=None):
        """Accept a drop request (coordinator)."""
        registration = self.get_object()
        require(request.user, "registration.coordinate", registration.student.programme.unit)
        return Response(RegistrationSerializer(services.decide_drop(registration, True, request.user)).data)

    @action(detail=True, methods=["post"], url_path="reject-drop")
    def reject_drop(self, request, pk=None):
        """Reject a drop request with a reason (coordinator)."""
        registration = self.get_object()
        require(request.user, "registration.coordinate", registration.student.programme.unit)
        note = str(request.data.get("note", ""))
        return Response(RegistrationSerializer(services.decide_drop(registration, False, request.user, note)).data)

    @action(detail=False, methods=["get"])
    def pending(self, request):
        """List the coordinator's queue: requests, drop requests and courses offered but not yet accepted."""
        scope = scope_for(request.user, "registration.coordinate")
        if not scope:
            raise DomainError("You do not coordinate registration.", "forbidden")
        qs = Registration.objects.select_related("offering__course", "student__programme__unit", "student__user")
        qs = scope.filter(qs, "student__programme__unit__path")
        qs = qs.filter(Q(status__in=["requested", "assigned"]) | Q(drop_requested=True))
        return Response(RegistrationSerializer(qs, many=True).data)


class AssignCoursesView(APIView):
    """``POST /api/coordination/assign/`` - assign courses to a programme's students (or chosen students)."""

    def post(self, request):
        """Body: ``offerings`` (ids), and ``programme`` (all its active students) or ``students`` (ids), optional ``kind``."""
        from academics.models import Programme

        offerings = list(Offering.objects.filter(pk__in=request.data.get("offerings") or []).select_related("course", "semester"))
        if not offerings:
            raise DomainError("Choose at least one course.", "no_offerings")
        if request.data.get("programme"):
            programme = Programme.objects.filter(pk=request.data["programme"]).select_related("unit").first()
            if not programme:
                raise DomainError("Unknown programme.", "bad_programme")
            require(request.user, "registration.coordinate", programme.unit)
            students = list(Student.objects.filter(programme=programme, status=Student.Status.ACTIVE))
        else:
            students = list(Student.objects.filter(pk__in=request.data.get("students") or []).select_related("programme__unit"))
            if not students:
                raise DomainError("Choose a programme or some students.", "no_students")
            for student in students:
                require(request.user, "registration.coordinate", student.programme.unit)
        return Response(services.assign_courses(offerings, students, request.user, request.data.get("kind", "normal")))


class MyProgressView(APIView):
    """``GET /api/me/progress/`` - the student's own module map and next courses."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return progress through the programme's modules."""
        return Response(build_progress(current_student(request.user)))


class CoordinationProgressView(APIView):
    """``GET /api/coordination/progress/?programme=<id>`` - each student's position on the module map."""

    def get(self, request):
        """List students of a coordinated programme with their summary and what is proposed."""
        from academics.models import Programme

        programme = Programme.objects.filter(pk=request.query_params.get("programme")).select_related("unit").first()
        if not programme:
            raise DomainError("Choose a programme.", "bad_programme")
        require(request.user, "registration.coordinate", programme.unit)
        rows = []
        for student in Student.objects.filter(programme=programme, status="active").select_related("user"):
            p = build_progress(student)
            rows.append({"id": student.id, "name": student.user.full_name, "student_number": student.student_number,
                         **p["summary"], "proposed": [m["code"] for m in p["proposal"]]})
        return Response({"programme": programme.name, "modules": Curriculum.objects.filter(programme=programme).count(), "students": rows})


class UploadModulesView(APIView):
    """``POST /api/coordination/curriculum/`` - submit all of a programme's modules at once."""

    def post(self, request):
        """Body: ``programme`` and ``modules`` (``code``, ``stage``, ``is_core``, ``offered_terms``)."""
        from academics.models import Programme

        programme = Programme.objects.filter(pk=request.data.get("programme")).select_related("unit").first()
        if not programme:
            raise DomainError("Choose a programme.", "bad_programme")
        require(request.user, "registration.coordinate", programme.unit)
        modules = request.data.get("modules") or []
        if not modules:
            raise DomainError("Add at least one module.", "no_modules")
        return Response({"saved": services.upload_modules(programme, modules)})


class ProposeCoursesView(APIView):
    """``POST /api/coordination/propose/`` - offer every student their own next courses."""

    def post(self, request):
        """Body: ``programme`` (all active students) or ``students`` (ids)."""
        from academics.models import Programme

        if request.data.get("programme"):
            programme = Programme.objects.filter(pk=request.data["programme"]).select_related("unit").first()
            if not programme:
                raise DomainError("Unknown programme.", "bad_programme")
            require(request.user, "registration.coordinate", programme.unit)
            students = list(Student.objects.filter(programme=programme, status=Student.Status.ACTIVE).select_related("programme"))
        else:
            students = list(Student.objects.filter(pk__in=request.data.get("students") or []).select_related("programme__unit"))
            for student in students:
                require(request.user, "registration.coordinate", student.programme.unit)
        if not students:
            raise DomainError("Choose a programme or some students.", "no_students")
        return Response(services.propose_courses(students, request.user))


class CoordinationOptionsView(APIView):
    """``GET /api/coordination/options/`` - programmes the user coordinates and the current term's offerings."""

    def get(self, request):
        """List what the coordinator can assign."""
        from academics.models import Programme

        scope = scope_for(request.user, "registration.coordinate")
        if not scope:
            raise DomainError("You do not coordinate registration.", "forbidden")
        programmes = scope.filter(Programme.objects.select_related("unit"), "unit__path")
        offerings = Offering.objects.filter(semester__is_current=True).select_related("course")
        return Response({
            "programmes": [{"id": p.id, "name": p.name, "students": Student.objects.filter(programme=p, status="active").count()} for p in programmes],
            "offerings": [{"id": o.id, "course_code": o.course.code, "course_title": o.course.title, "credits": o.course.credits} for o in offerings],
        })


class MyRegistrationsView(APIView):
    """``GET /api/me/registrations/`` - the signed-in student's registrations."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own registrations, newest first."""
        student = current_student(request.user)
        qs = Registration.objects.filter(student=student).select_related("offering__course")
        return Response(RegistrationSerializer(qs, many=True).data)


def _plan_offering(request, pk):
    """Return the offering ``pk`` if the user may plan teaching for its course's unit, else raise."""
    from access.services import require

    offering = get_object_or_404(Offering.objects.select_related("course__unit", "semester", "lecturer__user"), pk=pk)
    require(request.user, "teaching.plan", offering.course.unit)
    return offering


class PlanningView(APIView):
    """``GET /api/planning/`` - offerings in the user's area with lecturer and timetable, plus who can be chosen.

    Needs ``teaching.plan``. ``?semester=<id>`` picks a term; the current term is the default.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List offerings (with their slots) and the staff who can be chosen as lecturers."""
        from academics.models import Semester, Staff

        scope = scope_for(request.user, "teaching.plan")
        if not scope:
            raise PermissionDenied("You cannot plan teaching.")
        term = request.query_params.get("semester") or Semester.objects.filter(is_current=True).values_list("pk", flat=True).first()
        offerings = scope.filter(
            Offering.objects.filter(semester_id=term).select_related("course__unit", "lecturer__user").prefetch_related("slots"),
            "course__unit__path",
        )
        staff = scope.filter(Staff.objects.select_related("user"), "unit__path")
        return Response({
            "semester": term,
            "offerings": OfferingSerializer(offerings, many=True).data,
            "staff": [{"id": m.id, "name": m.user.full_name, "staff_number": m.staff_number} for m in staff],
        })


class PlanLecturerView(APIView):
    """``PUT /api/planning/offerings/<id>/lecturer/`` - choose the lecturer of a course (``staff`` id, or null to clear)."""

    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        """Set the lecturer; the chosen person is notified and students see the name."""
        from academics.models import Staff

        offering = _plan_offering(request, pk)
        staff_id = request.data.get("staff")
        staff = get_object_or_404(Staff.objects.select_related("user"), pk=staff_id) if staff_id else None
        return Response(OfferingSerializer(services.set_lecturer(offering, staff, request.user)).data)


class PlanSlotView(APIView):
    """``POST /api/planning/offerings/<id>/slots/`` adds a timetable slot; ``DELETE /api/planning/slots/<id>/`` removes one."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        """Add a weekly slot (``weekday`` 0-6, ``start_time``, ``end_time``, ``venue``), refusing clashes."""
        import datetime

        offering = _plan_offering(request, pk)
        try:
            weekday = int(request.data.get("weekday"))
            start = datetime.time.fromisoformat(str(request.data.get("start_time")))
            end = datetime.time.fromisoformat(str(request.data.get("end_time")))
        except (TypeError, ValueError):
            raise DomainError("Give weekday (0-6), start_time and end_time like 09:00.", "bad_slot") from None
        venue = str(request.data.get("venue", "")).strip()
        if not venue:
            raise DomainError("Give the venue.", "bad_slot")
        slot = services.add_slot(offering, weekday, start, end, venue)
        return Response(TimetableSlotSerializer(slot).data, status=201)

    def delete(self, request, pk):
        """Remove the slot ``pk`` (here ``pk`` is the slot's id)."""
        slot = get_object_or_404(TimetableSlot.objects.select_related("offering__course__unit"), pk=pk)
        _plan_offering(request, slot.offering_id)
        slot.delete()
        return Response(status=204)


class MyTimetableView(APIView):
    """``GET /api/me/timetable/`` - the signed-in student's weekly timetable."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return the slots of the courses the student is registered for."""
        return Response(services.student_timetable(request.user.student))
