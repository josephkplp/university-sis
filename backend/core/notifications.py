"""Helpers for creating in-app notifications."""

from .models import Notification


def notify(user, title, body=""):
    """Create an in-app notification for ``user``."""
    return Notification.objects.create(user=user, title=title, body=body)
