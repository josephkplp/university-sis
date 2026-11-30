"""Domain-level errors and the DRF exception handler that renders them."""

from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


class DomainError(Exception):
    """A business rule was broken (e.g. a course is full, marks out of range).

    Service functions raise this instead of HTTP-specific errors so the
    business rules stay independent of the web layer. The API turns it into a
    ``400`` response (``403`` for the ``forbidden`` code) with a
    human-readable ``detail`` and a machine ``code``.
    """

    def __init__(self, message, code="invalid"):
        """Store the user-facing ``message`` and a short machine ``code``."""
        super().__init__(message)
        self.message = message
        self.code = code


def handler(exc, context):
    """Render ``DomainError`` as HTTP 400 (403 when forbidden); delegate everything else to DRF."""
    if isinstance(exc, DomainError):
        status = 403 if exc.code == "forbidden" else 400
        return Response({"detail": exc.message, "code": exc.code}, status=status)
    return drf_exception_handler(exc, context)
