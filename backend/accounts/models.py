"""User model: email-based login, one table per university schema."""

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    """Create users with a normalised (lower-cased) email."""

    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        """Create a user. A ``None`` password makes it unusable (Google-only)."""
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=email.strip().lower(), **extra)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra):
        """Create a platform operator (used in the public schema only)."""
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """A person who can sign in to one university.

    Accounts are **invite-only**: an administrator or the admissions flow
    creates them; there is no public sign-up. The same email may exist in
    several universities because each schema has its own user table.
    """

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    must_change_password = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        """Return the email address."""
        return self.email

    @property
    def full_name(self):
        """Return first and last name joined, or the email if both are empty."""
        return f"{self.first_name} {self.last_name}".strip() or self.email
