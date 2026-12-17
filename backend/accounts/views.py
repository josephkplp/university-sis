"""Authentication endpoints and user administration."""

from django.db import connection
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from access.permissions import PermAccess
from access.services import current_assignments, scope_for
from core.exceptions import DomainError
from core.modules import enabled_modules
from onboarding.services import is_complete

from .authentication import issue_tokens
from .google import authenticate_google
from .models import User
from .serializers import (
    ChangePasswordSerializer,
    GoogleLoginSerializer,
    LoginSerializer,
    UserSerializer,
)


def _profile(user):
    """Return the identity payload sent after sign-in and by ``/me``.

    ``assignments`` lists the roles the user holds today (with unit and
    position); ``permissions`` maps each permission to ``"all"`` or the
    unit ids it applies to, which the frontend uses to show the right menus.
    """
    assignments = list(current_assignments(user))
    permission_codes = {code for a in assignments for code in a.role.permissions}
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_student": hasattr(user, "student"),
        "must_change_password": user.must_change_password,
        "setup_complete": is_complete(),
        "modules": enabled_modules(),
        "university": getattr(connection.tenant, "name", ""),
        "assignments": [
            {
                "id": a.id, "role": a.role.code, "role_name": a.role.name,
                "unit": a.unit_id, "unit_name": a.unit.name if a.unit else None,
                "position": a.position, "title": a.title, "ends_on": a.ends_on,
            }
            for a in assignments
        ],
        "permissions": sorted(permission_codes) if not user.is_superuser else ["*"],
        "scopes": {
            code: ("all" if scope_for(user, code).everywhere else list(scope_for(user, code).paths))
            for code in sorted(permission_codes)
        },
    }


class LoginView(APIView):
    """``POST /api/auth/login/`` - exchange email + password for tokens."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        """Validate credentials and return tokens, or a generic 401."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user is None or not user.check_password(serializer.validated_data["password"]):
            return Response({"detail": "Invalid email or password."}, status=401)
        return Response({**issue_tokens(user), "user": _profile(user)})


class GoogleLoginView(APIView):
    """``POST /api/auth/google/`` - sign in with a Google Workspace ID token."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        """Verify the Google token and return tokens for the invited user."""
        serializer = GoogleLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate_google(serializer.validated_data["id_token"])
        return Response({**issue_tokens(user), "user": _profile(user)})


class RefreshView(APIView):
    """``POST /api/auth/refresh/`` - new access token from a refresh token."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        """Validate the refresh token (including its university) and re-issue access."""
        try:
            token = RefreshToken(request.data.get("refresh", ""))
        except TokenError:
            return Response({"detail": "Invalid or expired refresh token."}, status=401)
        user = User.objects.filter(id=token.get("user_id"), is_active=True).first()
        if token.get("tenant") != connection.schema_name or user is None:
            return Response({"detail": "Invalid or expired refresh token."}, status=401)
        return Response({"access": str(token.access_token)})


class ChangePasswordView(APIView):
    """``POST /api/auth/change-password/`` - set a new password."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Check the old password, store the new one and clear the first-login flag."""
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            raise DomainError("Current password is incorrect.", "bad_password")
        user.set_password(serializer.validated_data["new_password"])
        user.must_change_password = False
        user.save(update_fields=["password", "must_change_password"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """``GET /api/me/`` - who am I, and what can I do."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Return the current user's profile, roles and permission scopes."""
        return Response(_profile(request.user))


class UserViewSet(viewsets.ModelViewSet):
    """Invite-only user administration (needs ``users.manage``)."""

    queryset = User.objects.all().order_by("email")
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, PermAccess]
    read_perm = "users.manage"
    write_perm = "users.manage"
    http_method_names = ["get", "post", "patch", "head", "options"]
