"""Accounts ORM models."""

from __future__ import annotations

from django.conf import settings
from django.contrib.auth.base_user import BaseUserManager
from django.contrib.auth.models import AbstractUser
from django.db import models

from infrastructure.persistence.base import TimeStampedModel, UUIDModel


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields: object) -> User:
        if not email:
            raise ValueError("Email is required.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields: object) -> User:
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(
        self, email: str, password: str | None = None, **extra_fields: object
    ) -> User:
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(UUIDModel, TimeStampedModel, AbstractUser):
    """Custom user — email as username, UUID primary key."""

    username = None  # type: ignore[assignment]
    email = models.EmailField(unique=True, db_index=True)
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True, db_index=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    is_email_verified = models.BooleanField(default=False, db_index=True)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    totp_secret = models.CharField(max_length=255, blank=True, null=True)
    is_2fa_enabled = models.BooleanField(default=False, db_index=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        db_table = "accounts_user"
        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return self.email


class SocialAccount(UUIDModel, TimeStampedModel):
    """An external identity linked to a Novixa user (currently Google)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="social_accounts",
    )
    provider = models.CharField(max_length=32, db_index=True)
    provider_subject = models.CharField(max_length=255, db_index=True)
    email = models.EmailField(blank=True, default="")

    class Meta:
        db_table = "accounts_social_account"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_subject"],
                name="unique_social_provider_subject",
            )
        ]

    def __str__(self) -> str:
        return f"{self.provider}:{self.provider_subject}"


class EmailVerificationToken(UUIDModel, TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_verification_tokens",
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "accounts_email_verification_token"
        ordering = ("-created_at",)


class PasswordResetToken(UUIDModel, TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "accounts_password_reset_token"
        ordering = ("-created_at",)


class UserSession(UUIDModel, TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    jti = models.CharField(max_length=255, unique=True, db_index=True)
    user_agent = models.CharField(max_length=512, blank=True, default="")
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    last_seen_at = models.DateTimeField(blank=True, null=True)
    revoked_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = "accounts_user_session"
        ordering = ("-created_at",)


class PhoneOTP(UUIDModel, TimeStampedModel):
    """One-time SMS code for phone sign-in/sign-up. Codes are stored hashed."""

    phone = models.CharField(max_length=20, db_index=True)
    code_hash = models.CharField(max_length=255)
    purpose = models.CharField(max_length=32, default="login")
    full_name = models.CharField(max_length=255, blank=True, default="")
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    consumed_at = models.DateTimeField(blank=True, null=True)
    sms_reference = models.CharField(max_length=128, blank=True, default="")
    sms_status = models.CharField(max_length=32, blank=True, default="")
    request_ip = models.GenericIPAddressField(blank=True, null=True)

    class Meta:
        db_table = "accounts_phone_otp"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=["phone", "consumed_at"])]

    def __str__(self) -> str:
        return f"{self.phone}:{self.purpose}:{self.created_at:%Y-%m-%dT%H:%M}"
