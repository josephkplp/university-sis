"""JWT authentication that is bound to a single university.

User IDs are only unique *inside* a schema, so a plain JWT issued by
university A (user id 5) would otherwise authenticate as a different person
(user id 5) at university B. Every token therefore carries a ``tenant`` claim
and is rejected anywhere else.
"""

from django.db import connection
from django.utils import timezone
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.tokens import RefreshToken


def issue_tokens(user):
    """Return ``{"refresh", "access"}`` tokens tied to the current university; record the sign-in time."""
    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])
    refresh = RefreshToken.for_user(user)
    refresh["tenant"] = connection.schema_name
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


class TenantJWTAuthentication(JWTAuthentication):
    """Accept a token only on the university it was issued for."""

    def get_user(self, validated_token):
        """Reject tokens whose ``tenant`` claim differs from the current schema."""
        if validated_token.get("tenant") != connection.schema_name:
            raise InvalidToken("This token was not issued for this university.")
        return super().get_user(validated_token)
