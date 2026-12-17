"""API for clearance, document requests, issued documents and public verification."""

from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from academics.models import Student
from academics.views import GlobalConfigViewSet
from access.permissions import IsStudent, PermAccess, perm_required
from access.services import can, require, scope_for
from core.exceptions import DomainError

from . import services
from .models import ClearanceItem, DocumentRequest, IssuedDocument
from .serializers import (
    AdvanceInputSerializer,
    ClearanceItemSerializer,
    DocumentRequestSerializer,
    IssuedDocumentSerializer,
    RequestInputSerializer,
)


class ClearanceItemViewSet(GlobalConfigViewSet):
    """The university's clearance checklist: read by all, edited with ``settings.manage``."""

    queryset = ClearanceItem.objects.all()
    serializer_class = ClearanceItemSerializer
    write_perm = "settings.manage"


class MyClearanceView(APIView):
    """``GET /api/me/clearance/`` - what is cleared, what is holding the student, and graduation eligibility."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return the checklist and the eligibility figures."""
        student = request.user.student
        return Response({"clearance": services.clearance_overview(student), "eligibility": services.eligibility(student)})


class StudentClearanceView(APIView):
    """``GET /api/clearance/?student=<id>`` - staff view of one student's clearance."""

    permission_classes = [IsAuthenticated, perm_required("clearance.manage")]

    def get(self, request):
        """Return the same overview a student sees."""
        student = get_object_or_404(Student.objects.select_related("programme__unit", "user"), pk=request.query_params.get("student"))
        require(request.user, "clearance.manage", student.programme.unit)
        return Response(
            {"student_number": student.student_number, "name": student.user.full_name,
             "clearance": services.clearance_overview(student), "eligibility": services.eligibility(student)}
        )


class SetClearanceView(APIView):
    """``POST /api/clearance/set/`` - an office clears or un-clears one item for one student."""

    permission_classes = [IsAuthenticated, perm_required("clearance.manage")]

    def post(self, request):
        """Body: ``student`` (id), ``item`` (code), ``cleared`` (bool), ``note``."""
        student = get_object_or_404(Student.objects.select_related("programme__unit", "user"), pk=request.data.get("student"))
        item = get_object_or_404(ClearanceItem, code=request.data.get("item"), is_active=True)
        services.set_clearance(student, item, bool(request.data.get("cleared")), request.data.get("note", ""), request.user)
        return Response(services.clearance_overview(student))


class MyDocumentRequestsView(APIView):
    """``GET/POST /api/me/document-requests/`` - a student's requests and a new request."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own requests with their timelines."""
        rows = request.user.student.document_requests.select_related("document", "student__user").prefetch_related("events")
        return Response(DocumentRequestSerializer(rows, many=True).data)

    def post(self, request):
        """Ask for a document; the message explains anything that blocks it."""
        data = RequestInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.request_document(request.user.student, **data.validated_data)
        return Response(DocumentRequestSerializer(row).data, status=201)


class MyResultsStatementView(APIView):
    """``POST /api/me/results-statement/`` - a continuing student gets a verifiable statement of results at once."""

    permission_classes = [IsStudent]

    def post(self, request):
        """Issue (or return today's) statement of the student's approved results."""
        document = services.issue_results_statement(request.user.student)
        return Response(IssuedDocumentSerializer(document).data, status=201)


class MyDocumentsView(APIView):
    """``GET /api/me/documents/`` - the student's issued, verifiable documents."""

    permission_classes = [IsStudent]

    def get(self, request):
        """List own documents (with the frozen snapshot for printing)."""
        return Response(IssuedDocumentSerializer(request.user.student.documents.all(), many=True).data)


class DocumentRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """``/api/document-requests/`` - the registry's work list, with ``advance``."""

    queryset = DocumentRequest.objects.select_related("student__user", "student__programme__unit", "document").prefetch_related("events")
    serializer_class = DocumentRequestSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "documents.manage"
    write_perm = "documents.manage"

    def get_queryset(self):
        """Only students in the user's ``documents.manage`` scope; optional ``status`` filter."""
        qs = scope_for(self.request.user, "documents.manage").filter(super().get_queryset(), "student__programme__unit__path")
        status = self.request.query_params.get("status")
        return qs.filter(status=status) if status else qs

    @action(detail=True, methods=["post"])
    def advance(self, request, pk=None):
        """Move the request to ``ready``, ``dispatched`` (with a tracking reference) or ``completed``."""
        data = AdvanceInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.advance_request(self.get_object(), user=request.user, **{
            "status": data.validated_data["status"],
            "tracking_ref": data.validated_data.get("tracking_ref", ""),
            "note": data.validated_data.get("note", ""),
        })
        return Response(DocumentRequestSerializer(row).data)


class RevokeDocumentView(APIView):
    """``POST /api/documents/<id>/revoke/`` - withdraw a document that was issued in error."""

    permission_classes = [IsAuthenticated, perm_required("documents.manage")]

    def post(self, request, pk):
        """Body: ``reason``."""
        document = get_object_or_404(IssuedDocument.objects.select_related("student__programme__unit"), pk=pk)
        services.revoke_document(document, request.data.get("reason", ""), request.user)
        return Response(IssuedDocumentSerializer(document).data)


class VerifyThrottle(AnonRateThrottle):
    """Slow down code guessing on the public verification endpoint."""

    scope = "verify"


class VerifyView(APIView):
    """``GET /api/verify/<code>/`` - public: is this document genuine? (no sign-in needed)."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [VerifyThrottle]

    def get(self, request, code):
        """Return the minimum facts a verifier needs, or ``unknown_code``."""
        return Response(services.verify(code))


class DocumentPreviewView(APIView):
    """``GET /api/documents/preview/?kind=certificate`` - the registrar's template filled with sample facts."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return the sample rendering for ``kind`` (needs ``grading.manage`` or ``documents.manage``)."""
        if not (can(request.user, "grading.manage") or can(request.user, "documents.manage")):
            raise PermissionDenied("You cannot design document templates.")
        kind = request.query_params.get("kind", "certificate")
        if kind not in ("certificate", "transcript", "letter", "results"):
            raise DomainError("Unknown document type.", "bad_kind")
        return Response(services.preview_document(kind))
