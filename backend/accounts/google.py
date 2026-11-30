"""Google Workspace sign-in.

The browser (or mobile app) obtains a Google **ID token** with Google's own
sign-in button and posts it to ``/api/auth/google/``. The server verifies it
and only lets the user in when *all* of these hold:

1. the token's signature, audience (our OAuth client ID) and expiry are valid;
2. Google says the email is verified;
3. the account belongs to the university's Workspace domain (``hd`` claim and
   email suffix both match);
4. an active user with that email **already exists** at this university
   (invite-only: Google sign-in never creates accounts).
"""

from django.conf import settings
from django.db import connection
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from core.exceptions import DomainError

from .models import User


def verify_google_token(token, client_id):
    """Verify a Google ID token and return its claims.

    Raises ``ValueError`` if the token is invalid, expired or not meant for
    ``client_id``. Isolated in its own function so tests can replace it.
    """
    return id_token.verify_oauth2_token(token, google_requests.Request(), client_id)


def authenticate_google(token):
    """Return the invited ``User`` that owns a valid Workspace ID token.

    Raises:
        DomainError: for every rejection, with a deliberately generic message
            for unknown users so the endpoint does not reveal who is invited.

    """
    tenant = connection.tenant
    workspace = (getattr(tenant, "google_workspace_domain", "") or "").lower()
    if not workspace:
        raise DomainError("Google sign-in is not enabled for this university.", "google_disabled")

    client_id = getattr(tenant, "google_client_id", "") or settings.GOOGLE_OAUTH_CLIENT_ID
    if not client_id:
        raise DomainError("Google sign-in is not configured.", "google_unconfigured")

    try:
        claims = verify_google_token(token, client_id)
    except ValueError as exc:
        raise DomainError("Invalid Google token.", "google_invalid") from exc

    email = (claims.get("email") or "").lower()
    if not claims.get("email_verified"):
        raise DomainError("Google email is not verified.", "google_unverified")
    if (claims.get("hd") or "").lower() != workspace or not email.endswith("@" + workspace):
        raise DomainError("This Google account is not part of the university.", "google_wrong_domain")

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is None:
        raise DomainError("This account has not been invited. Contact the registrar.", "not_invited")
    return user
