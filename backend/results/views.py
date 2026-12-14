"""API for grading scale, marks entry, result review and transcripts."""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Student
from academics.views import GlobalConfigViewSet
from access.permissions import IsStudent, perm_required
from access.services import require, scope_for
from courses.models import Registration
from courses.views import current_student

from . import services
from .models import DegreeClass, GradeBand, Result
from .serializers import DegreeClassSerializer, GradeBandSerializer, MarksSerializer, ResultSerializer


class GradeBandViewSet(GlobalConfigViewSet):
    """The grading scale: readable by all signed-in users, edited by the registrar (``grading.manage``).

    Prefer ``PUT /api/grade-bands/replace/``: it saves the whole scale at once
    and checks it is coherent (no gaps, points never rising as scores fall).
    """

    queryset = GradeBand.objects.all()
    serializer_class = GradeBandSerializer
    write_perm = "grading.manage"

    @action(detail=False, methods=["put"])
    def replace(self, request):
        """Replace the whole scale with ``{"bands": [...]}``."""
        bands = services.replace_grade_scale(request.data.get("bands", []))
        return Response(GradeBandSerializer(bands, many=True).data)


class DegreeClassViewSet(GlobalConfigViewSet):
    """Degree classes (First Class ...): readable by all, edited by the registrar."""

    queryset = DegreeClass.objects.all()
    serializer_class = DegreeClassSerializer
    write_perm = "grading.manage"

    @action(detail=False, methods=["put"])
    def replace(self, request):
        """Replace all classes with ``{"classes": [...]}``."""
        rows = services.replace_degree_classes(request.data.get("classes", []))
        return Response(DegreeClassSerializer(rows, many=True).data)


class ResultViewSet(viewsets.ReadOnlyModelViewSet):
    """Results for staff in scope (own courses for lecturers); ``submit`` sends a draft for approval.

    Approving or returning a result is done in the approvals inbox, following
    the chain each university configured.
    """

    queryset = Result.objects.select_related(
        "registration__offering__course", "registration__offering__lecturer", "registration__student"
    )
    serializer_class = ResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Own courses (lecturer) plus anything in the ``results.view`` scope; filters applied."""
        user = self.request.user
        qs = super().get_queryset()
        scoped = scope_for(user, "results.view").filter(qs, "registration__offering__course__unit__path")
        own = qs.filter(registration__offering__lecturer__user=user)
        qs = (scoped | own).distinct()
        offering = self.request.query_params.get("offering")
        status = self.request.query_params.get("status")
        if offering:
            qs = qs.filter(registration__offering_id=offering)
        if status:
            qs = qs.filter(status=status)
        return qs

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Send this draft result for approval."""
        return Response(ResultSerializer(services.submit_result(self.get_object(), request.user)).data)


class EnterMarksView(APIView):
    """``PUT /api/registrations/<id>/marks/`` - lecturer enters or edits draft marks."""

    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        """Validate marks and store them via ``services.record_marks``."""
        registration = get_object_or_404(
            Registration.objects.select_related("offering__lecturer", "offering__course__unit"), pk=pk
        )
        data = MarksSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        result = services.record_marks(
            registration, data.validated_data["coursework"], data.validated_data["exam"], request.user
        )
        return Response(ResultSerializer(result).data)


class MyResultsView(APIView):
    """``GET /api/me/results/`` - the signed-in student's approved results only."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own approved results."""
        qs = Result.objects.filter(
            registration__student=current_student(request.user), status=Result.Status.APPROVED
        ).select_related("registration__offering__course", "registration__student")
        return Response(ResultSerializer(qs, many=True).data)


class MyTranscriptView(APIView):
    """``GET /api/me/transcript/`` - the signed-in student's transcript."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return the transcript built from approved results."""
        return Response(services.build_transcript(current_student(request.user)))


class StudentTranscriptView(APIView):
    """``GET /api/students/<id>/transcript/`` - transcript for registrar and finance."""

    permission_classes = [IsAuthenticated, perm_required("results.view")]

    def get(self, request, pk):
        """Return the transcript of the given student."""
        student = get_object_or_404(Student.objects.select_related("user", "programme__unit"), pk=pk)
        require(request.user, "results.view", student.programme.unit)
        return Response(services.build_transcript(student))
