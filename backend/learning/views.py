"""API for course resources, assignments, submissions and the student's own "My work" view."""

from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from access.permissions import IsStudent
from access.services import scope_for
from courses.models import Offering, Registration

from . import services
from .models import Assignment, Resource, Submission
from .serializers import (
    AssignmentSerializer,
    MarkInputSerializer,
    ResourceSerializer,
    SubmissionSerializer,
    SubmitInputSerializer,
)


class _OfferingMaterialViewSet(viewsets.ModelViewSet):
    """Shared behaviour: students see material of courses they are registered in; teachers manage it."""

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Limit to the viewer's courses (taught, in ``results.view`` scope, or registered) and filter by offering."""
        user = self.request.user
        qs = super().get_queryset()
        taught = Q(offering__lecturer__user=user)
        scoped = scope_for(user, "marks.override")
        if scoped.everywhere:
            visible = qs
        else:
            enrolled = Q()
            student = getattr(user, "student", None)
            if student is not None:
                ids = Registration.objects.filter(student=student, status="registered").values("offering_id")
                enrolled = Q(offering_id__in=ids)
            visible = scoped.filter(qs, "offering__course__unit__path") | qs.filter(taught | enrolled)
        offering = self.request.query_params.get("offering")
        return visible.filter(offering_id=offering).distinct() if offering else visible.distinct()

    def perform_create(self, serializer):
        """Only the course's teacher may add material."""
        services.require_teacher(self.request.user, serializer.validated_data["offering"])
        serializer.save(**{self.owner_field: self.request.user})

    def perform_update(self, serializer):
        """Only the course's teacher may change material (and not move it to another course)."""
        services.require_teacher(self.request.user, serializer.instance.offering)
        services.require_teacher(self.request.user, serializer.validated_data.get("offering", serializer.instance.offering))
        serializer.save()

    def perform_destroy(self, instance):
        """Only the course's teacher may remove material."""
        services.require_teacher(self.request.user, instance.offering)
        instance.delete()


class ResourceViewSet(_OfferingMaterialViewSet):
    """``/api/resources/`` - notes, slides, readings and videos for a course."""

    queryset = Resource.objects.select_related("offering__lecturer", "offering__course")
    serializer_class = ResourceSerializer
    owner_field = "posted_by"


class AssignmentViewSet(_OfferingMaterialViewSet):
    """``/api/assignments/`` - coursework with ``submit`` (students) and ``submissions`` (teachers)."""

    queryset = Assignment.objects.select_related("offering__lecturer", "offering__course")
    serializer_class = AssignmentSerializer
    owner_field = "created_by"

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """Hand in (or replace) the signed-in student's work."""
        assignment = self.get_object()
        student = getattr(request.user, "student", None)
        if student is None:
            return Response({"detail": "Only students can submit work.", "code": "forbidden"}, status=403)
        data = SubmitInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.submit_work(assignment, student, **data.validated_data)
        return Response(SubmissionSerializer(row).data, status=201)

    @action(detail=True, methods=["get"])
    def submissions(self, request, pk=None):
        """List everything handed in (course teacher only)."""
        assignment = self.get_object()
        services.require_teacher(request.user, assignment.offering)
        rows = assignment.submissions.select_related("student__user")
        return Response(SubmissionSerializer(rows, many=True).data)


class MarkSubmissionView(APIView):
    """``POST /api/submissions/<id>/mark/`` - the teacher scores and comments on a submission."""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        """Validate and save the score."""
        submission = get_object_or_404(Submission.objects.select_related("assignment__offering__course", "student__user"), pk=pk)
        data = MarkInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        row = services.mark_submission(submission, data.validated_data["score"], data.validated_data.get("feedback", ""), request.user)
        return Response(SubmissionSerializer(row).data)


class MyWorkView(APIView):
    """``GET /api/me/work/`` - for each course the student is registered in: resources, assignments, their scores."""

    permission_classes = [IsStudent]

    def get(self, request):
        """Return one block per registered offering, newest term first."""
        regs = Registration.objects.filter(student=request.user.student, status="registered").select_related(
            "offering__course", "offering__semester"
        )
        offerings = Offering.objects.filter(pk__in=regs.values("offering_id")).select_related("course", "semester")
        ctx = {"request": request}
        blocks = []
        for offering in offerings:
            blocks.append(
                {
                    "offering": offering.pk,
                    "course_code": offering.course.code,
                    "course_title": offering.course.title,
                    "semester": str(offering.semester),
                    "resources": ResourceSerializer(offering.resources.all(), many=True, context=ctx).data,
                    "assignments": AssignmentSerializer(offering.assignments.all(), many=True, context=ctx).data,
                }
            )
        return Response(blocks)
