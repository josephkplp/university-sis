"""API for the org tree, programmes, people and admissions."""

import secrets

from django.db.models import ProtectedError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.mixins import UnitScopedWriteMixin
from access.permissions import IsStudent, PermAccess, perm_required
from access.services import require, require_everywhere, scope_for
from core.exceptions import DomainError

from . import services
from .models import Application, OrgLevel, OrgUnit, Programme, Semester, Staff, Student
from .serializers import (
    ApplicationSerializer,
    DecisionSerializer,
    MyStudentSerializer,
    OrgLevelSerializer,
    OrgUnitSerializer,
    ProgrammeSerializer,
    SemesterSerializer,
    StaffEnrolSerializer,
    StaffSerializer,
    StudentSerializer,
)


class GlobalConfigViewSet(viewsets.ModelViewSet):
    """Base for university-wide configuration: read by all, write needs ``structure.manage`` everywhere."""

    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def initial(self, request, *args, **kwargs):
        """Require university-wide permission for writes to configuration."""
        super().initial(request, *args, **kwargs)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            require_everywhere(request.user, self.write_perm)

    def perform_destroy(self, instance):
        """Delete, turning database protection into a clear error."""
        try:
            instance.delete()
        except ProtectedError as exc:
            raise DomainError("This record is in use and cannot be deleted.", "in_use") from exc


class OrgLevelViewSet(GlobalConfigViewSet):
    """The university's own level names (College, School, Department ...)."""

    queryset = OrgLevel.objects.all()
    serializer_class = OrgLevelSerializer


class SemesterViewSet(GlobalConfigViewSet):
    """Semesters, with an action to switch the current one."""

    queryset = Semester.objects.all()
    serializer_class = SemesterSerializer

    @action(detail=True, methods=["post"], url_path="set-current")
    def set_current(self, request, pk=None):
        """Make this semester the current one."""
        semester = services.set_current_semester(self.get_object())
        return Response(self.get_serializer(semester).data)


class OrgUnitViewSet(viewsets.ModelViewSet):
    """The university tree. Creating under a unit needs ``structure.manage`` over that unit."""

    queryset = OrgUnit.objects.select_related("level", "parent")
    serializer_class = OrgUnitSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def create(self, request, *args, **kwargs):
        """Create a unit through the service so its path is set and levels are checked."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        parent = data.get("parent")
        if parent is None:
            require_everywhere(request.user, self.write_perm)
        else:
            require(request.user, self.write_perm, parent)
        unit = services.create_unit(name=data["name"], code=data["code"], level=data["level"], parent=parent)
        return Response(self.get_serializer(unit).data, status=201)

    def perform_update(self, serializer):
        """Allow renaming only; moving a unit between levels or parents is not supported."""
        data = serializer.validated_data
        if data.get("level", serializer.instance.level) != serializer.instance.level or data.get(
            "parent", serializer.instance.parent
        ) != serializer.instance.parent:
            raise DomainError("A unit's level and parent cannot be changed.", "immutable_position")
        require(self.request.user, self.write_perm, serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        """Delete an unused unit."""
        require(self.request.user, self.write_perm, instance)
        try:
            instance.delete()
        except ProtectedError as exc:
            raise DomainError("This unit still has sub-units, programmes or courses.", "in_use") from exc

    @action(detail=False, methods=["get"])
    def tree(self, request):
        """Return the whole hierarchy as nested JSON (for the structure screen)."""
        nodes = {u.id: {**OrgUnitSerializer(u).data, "children": []} for u in self.get_queryset()}
        roots = []
        for unit in self.get_queryset():
            node = nodes[unit.id]
            (nodes[unit.parent_id]["children"] if unit.parent_id else roots).append(node)
        return Response(roots)


class ProgrammeViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Programmes: read by all, written within the user's unit scope."""

    queryset = Programme.objects.select_related("unit")
    serializer_class = ProgrammeSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = None
    write_perm = "structure.manage"

    def unit_of_data(self, data):
        """Return the unit named in the incoming data."""
        return data["unit"]

    def unit_of_instance(self, instance):
        """Return the programme's unit."""
        return instance.unit


class StaffViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Staff records, visible and editable within the user's unit scope."""

    queryset = Staff.objects.select_related("user", "unit").prefetch_related("user__assignments__role").order_by(
        "user__last_name", "user__first_name"
    )
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "staff.view"
    write_perm = "structure.manage"

    def get_queryset(self):
        """Limit to staff in units the user may view."""
        return scope_for(self.request.user, "staff.view").filter(super().get_queryset(), "unit__path")

    def unit_of_data(self, data):
        """Return the unit named in the incoming data (``KeyError`` if absent)."""
        return data["unit"]

    def unit_of_instance(self, instance):
        """Return the staff member's unit."""
        return instance.unit

    @action(detail=False, methods=["post"], permission_classes=[IsAuthenticated, perm_required("users.manage")])
    def enrol(self, request):
        """Enrol a member of staff: their login, staff record and role (``users.manage``)."""
        data = StaffEnrolSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        password = None
        if values["signin"] == "password":
            password = secrets.token_urlsafe(9)
        staff = services.enrol_staff(
            email=values["email"], first_name=values.get("first_name", ""), last_name=values.get("last_name", ""),
            unit=values.get("unit"), title=values.get("title", ""), role=values.get("role"),
            position=values.get("position", "member"), password=password,
        )
        staff = Staff.objects.select_related("user", "unit").prefetch_related("user__assignments__role").get(pk=staff.pk)
        return Response({"staff": StaffSerializer(staff).data, "one_time_password": password}, status=201)


class StudentViewSet(UnitScopedWriteMixin, viewsets.ModelViewSet):
    """Student records for staff, limited to the programmes' units they cover."""

    queryset = Student.objects.select_related("user", "programme__unit")
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "students.view"
    write_perm = "students.manage"
    http_method_names = ["get", "patch", "post", "head", "options"]  # POST only for actions

    def create(self, request, *args, **kwargs):
        """Students are created by admitting an application, never directly."""
        raise MethodNotAllowed("POST")

    def get_queryset(self):
        """Limit to students whose programme sits in the user's scope."""
        return scope_for(self.request.user, "students.view").filter(super().get_queryset(), "programme__unit__path")

    def unit_of_data(self, data):
        """Edits never move a student between units."""
        raise KeyError("unit")

    def unit_of_instance(self, instance):
        """Return the unit of the student's programme."""
        return instance.programme.unit


    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, perm_required("requests.create")])
    def deenrol(self, request, pk=None):
        """Ask for this student to be de-enrolled (goes through the configured approval flow)."""
        student = self.get_object()
        require(request.user, "requests.create", student.programme.unit)
        req = services.request_deenrolment(student, request.user, request.data.get("reason", ""))
        return Response({"approval_request": req.pk}, status=202)

    @action(
        detail=True, methods=["post"], url_path="programme-change",
        permission_classes=[IsAuthenticated, perm_required("requests.create")],
    )
    def programme_change(self, request, pk=None):
        """Ask for this student to move to another programme (approval flow)."""
        student = self.get_object()
        require(request.user, "requests.create", student.programme.unit)
        programme = get_object_or_404(Programme, pk=request.data.get("programme"))
        req = services.request_programme_change(student, programme, request.user, request.data.get("reason", ""))
        return Response({"approval_request": req.pk}, status=202)


class ApplicationViewSet(viewsets.ModelViewSet):
    """Admission applications, with admit and reject actions."""

    queryset = Application.objects.select_related("programme__unit", "entry_semester")
    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "admissions.manage"
    write_perm = "admissions.manage"

    def get_queryset(self):
        """Limit to applications for programmes in the user's scope."""
        return scope_for(self.request.user, "admissions.manage").filter(super().get_queryset(), "programme__unit__path")

    def perform_create(self, serializer):
        """Require scope over the programme's unit."""
        require(self.request.user, self.write_perm, serializer.validated_data["programme"].unit)
        serializer.save()

    @action(detail=True, methods=["post"])
    def admit(self, request, pk=None):
        """Admit the applicant, creating their login and student record."""
        data = DecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        student = services.admit_application(
            self.get_object(), request.user, data.validated_data["password"], data.validated_data["note"]
        )
        return Response(StudentSerializer(student).data, status=201)

    @action(detail=True, methods=["get"], url_path="offer-letter")
    def offer_letter(self, request, pk=None):
        """Return the offer letter for this applicant, written from the university's own text."""
        return Response({"text": services.offer_letter(self.get_object())})

    @action(detail=True, methods=["post"])
    def condition(self, request, pk=None):
        """Tick or untick one condition of a provisional admission: body ``condition`` and ``met``."""
        application = self.get_object()
        require(request.user, self.write_perm, application.programme.unit)
        done = services.set_condition(application, str(request.data.get("condition", "")), bool(request.data.get("met")), request.user)
        return Response(ApplicationSerializer(done).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        """Reject the application with an optional note."""
        data = DecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        application = services.reject_application(self.get_object(), request.user, data.validated_data["note"])
        return Response(ApplicationSerializer(application).data)


class MyStudentView(APIView):
    """``/api/me/student/`` - a student's own record; they may edit only their phone."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return the signed-in student's record."""
        return Response(MyStudentSerializer(request.user.student).data)

    def patch(self, request):
        """Update the student's contact phone (the only personal field they own)."""
        serializer = MyStudentSerializer(request.user.student, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MyOfferView(APIView):
    """``/api/me/offer/`` - a student's own offer letter and conditions; ``POST`` accepts the offer."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return the letter text and where each condition stands."""
        application = Application.objects.filter(student=request.user.student).select_related("programme", "entry_semester").first()
        if application is None:
            return Response({"letter": "", "status": None})
        return Response({"letter": services.offer_letter(application), "status": services.admission_status(application)})

    def post(self, request):
        """Accept the offer online."""
        application = services.accept_offer(request.user.student)
        return Response({"status": services.admission_status(application)})


class ConfirmBiodataView(APIView):
    """``POST /api/me/student/confirm-biodata/`` - the student confirms their own details."""

    permission_classes = [IsStudent]

    def post(self, request):
        """Record the confirmation time."""
        student = services.confirm_biodata(request.user.student)
        return Response(MyStudentSerializer(student).data)


class MyProgrammeChangeView(APIView):
    """``POST /api/me/student/programme-change/`` - a student asks to change programme.

    This touches academic integrity, so it only opens an approval request; the
    change happens when the university's configured chain approves it.
    """

    permission_classes = [IsStudent]

    def post(self, request):
        """Open the request."""
        programme = get_object_or_404(Programme, pk=request.data.get("programme"))
        req = services.request_programme_change(
            request.user.student, programme, request.user, request.data.get("reason", "")
        )
        return Response({"approval_request": req.pk}, status=202)


class ExternalApplicationView(APIView):
    """``POST /api/channel/applications/`` - the university's own admission portal reports an applicant.

    Authenticated with an admission-portal key (``Authorization: Channel <key>``),
    created under Payment channels. Repeating a call with the same
    ``external_reference`` updates rather than duplicates, and
    ``GET /api/channel/applications/<reference>/`` returns the application's status here.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def _channel(self, request):
        """Authenticate an admission-portal key."""
        from fees.services import authenticate_channel

        scheme, _, key = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "channel" or not key:
            raise DomainError("Send 'Authorization: Channel <key>'.", "forbidden")
        channel = authenticate_channel(key.strip())
        if channel.kind != "admissions":
            raise DomainError("This key is not an admission-portal key.", "forbidden")
        return channel

    def post(self, request):
        """Record or update the applicant; returns 201 when new, 200 when repeated."""
        channel = self._channel(request)
        application, created = services.receive_external_application(request.data, channel.name)
        return Response(_external_summary(application), status=201 if created else 200)

    def get(self, request, reference=None):
        """Return where the application stands in this system."""
        self._channel(request)
        application = get_object_or_404(Application, external_reference=reference)
        return Response(_external_summary(application))


def _external_summary(application):
    """Return the facts the portal needs back: status and, once admitted, the student number."""
    return {
        "external_reference": application.external_reference,
        "status": application.status,
        "student_number": application.student.student_number if application.student_id else None,
        "source": application.source,
    }
