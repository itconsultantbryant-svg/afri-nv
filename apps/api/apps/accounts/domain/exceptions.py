"""Accounts domain exceptions."""

from __future__ import annotations

from apps.core.domain.exceptions import (
    AuthenticationError,
    ConflictError,
    DomainError,
    NotFoundError,
    ServiceUnavailableError,
)


class UserNotFoundError(NotFoundError):
    default_message = "User not found."
    code = "user_not_found"


class EmailAlreadyExistsError(ConflictError):
    default_message = "A user with this email already exists."
    code = "email_already_exists"


class InvalidCredentialsError(DomainError):
    default_message = "Invalid email or password."
    code = "invalid_credentials"


class InvalidPasswordError(DomainError):
    default_message = "Current password is incorrect."
    code = "invalid_password"


class OAuthNotConfiguredError(ServiceUnavailableError):
    default_message = "Google sign-in is not configured."
    code = "oauth_not_configured"


class InvalidOAuthTokenError(AuthenticationError):
    default_message = "Google sign-in could not be verified. Please try again."
    code = "invalid_oauth_token"


class InvalidOTPError(AuthenticationError):
    default_message = "That code is invalid or has expired."
    code = "invalid_otp"


class SMSNotConfiguredError(ServiceUnavailableError):
    default_message = "SMS sign-in is not configured."
    code = "sms_not_configured"


class SMSDeliveryError(ServiceUnavailableError):
    default_message = "We could not send the code. Please try again."
    code = "sms_delivery_failed"
