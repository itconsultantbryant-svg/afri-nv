"""Accounts application services / use cases."""

from __future__ import annotations

from uuid import UUID

import httpx
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import UploadedFile
from django.db import IntegrityError, transaction
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.application.dto import (
    ChangePasswordDTO,
    LoginDTO,
    RegisterUserDTO,
    TokenPairDTO,
    UpdateProfileDTO,
    UserDTO,
)
from apps.accounts.domain.entities import UserEntity
from apps.accounts.domain.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidOAuthTokenError,
    InvalidPasswordError,
    OAuthNotConfiguredError,
    UserNotFoundError,
)
from apps.accounts.domain.repositories import AbstractUserRepository
from apps.accounts.infrastructure.models import SocialAccount


class AuthService:
    """Registration, login, and profile use cases."""

    def __init__(self, user_repository: AbstractUserRepository) -> None:
        self._users = user_repository

    def register(self, data: RegisterUserDTO) -> tuple[UserDTO, TokenPairDTO]:
        if self._users.get_by_email(data.email.lower()):
            raise EmailAlreadyExistsError()

        user = self._users.create(
            email=data.email.lower(),
            password=data.password,
            first_name=data.first_name,
            last_name=data.last_name,
        )
        tokens = self._issue_tokens(user.id)
        return self._to_dto(user), tokens

    def login(self, data: LoginDTO) -> tuple[UserDTO, TokenPairDTO]:
        user = self._users.get_by_email(data.email.lower())
        if user is None or not self._users.check_password(user.id, data.password):
            raise InvalidCredentialsError()
        if not user.is_active:
            raise InvalidCredentialsError("User account is inactive.")
        return self._to_dto(user), self._issue_tokens(user.id)

    def login_with_google(
        self,
        *,
        id_token: str = "",
        access_token: str = "",
        code: str = "",
        code_verifier: str = "",
        redirect_uri: str = "",
        expected_nonce: str = "",
    ) -> tuple[UserDTO, TokenPairDTO, bool]:
        claims = self._google_claims(
            id_token=id_token,
            access_token=access_token,
            code=code,
            code_verifier=code_verifier,
            redirect_uri=redirect_uri,
            expected_nonce=expected_nonce,
        )
        email = str(claims.get("email") or "").strip().lower()
        subject = str(claims.get("sub") or "").strip()
        if not email or not subject:
            raise InvalidOAuthTokenError()

        created = False
        with transaction.atomic():
            social = (
                SocialAccount.objects.select_related("user")
                .filter(provider="google", provider_subject=subject)
                .first()
            )
            if social is not None:
                user = self._users.get_by_id(social.user_id)
                if user is None:
                    raise InvalidOAuthTokenError()
            else:
                user = self._users.get_by_email(email)
                if user is None:
                    first_name, last_name = self._google_names(claims, email)
                    user = self._users.create(
                        email=email,
                        password=None,
                        first_name=first_name,
                        last_name=last_name,
                        is_email_verified=True,
                    )
                    created = True
                try:
                    with transaction.atomic():
                        SocialAccount.objects.create(
                            user_id=user.id,
                            provider="google",
                            provider_subject=subject,
                            email=email,
                        )
                except IntegrityError:
                    social = SocialAccount.objects.filter(
                        provider="google", provider_subject=subject
                    ).first()
                    if social is not None:
                        linked_user = self._users.get_by_id(social.user_id)
                        if linked_user is not None:
                            user = linked_user
                            created = False

        if not user.is_active:
            raise InvalidCredentialsError("User account is inactive.")
        return self._to_dto(user), self._issue_tokens(user.id), created

    def _google_claims(
        self,
        *,
        id_token: str,
        access_token: str,
        code: str,
        code_verifier: str,
        redirect_uri: str,
        expected_nonce: str,
    ) -> dict:
        audiences = self._google_audiences()
        if code:
            tokens = self._exchange_google_code(
                code=code,
                code_verifier=code_verifier,
                redirect_uri=redirect_uri,
                client_id=audiences[0],
            )
            id_token = str(tokens.get("id_token") or "")
            access_token = str(tokens.get("access_token") or "")
            if not id_token and not access_token:
                raise InvalidOAuthTokenError()

        if id_token:
            claims = self._verify_google_id_token(id_token, audiences)
        elif access_token:
            claims = self._google_userinfo(access_token)
        else:
            raise InvalidOAuthTokenError("Google authorization was incomplete.")

        self._validate_google_claims(claims, expected_nonce=expected_nonce)
        return claims

    @staticmethod
    def _google_audiences() -> list[str]:
        audiences = [
            str(item).strip()
            for item in getattr(settings, "GOOGLE_OAUTH_CLIENT_IDS", [])
            if str(item).strip()
        ]
        client_id = str(getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "") or "").strip()
        if client_id and client_id not in audiences:
            audiences.append(client_id)
        if not audiences:
            raise OAuthNotConfiguredError()
        return audiences

    @staticmethod
    def _verify_google_id_token(token: str, audiences: list[str]) -> dict:
        request_adapter = google_requests.Request()
        for audience in audiences:
            try:
                return dict(
                    google_id_token.verify_oauth2_token(token, request_adapter, audience)
                )
            except Exception:
                continue
        raise InvalidOAuthTokenError()

    @staticmethod
    def _exchange_google_code(
        *, code: str, code_verifier: str, redirect_uri: str, client_id: str
    ) -> dict:
        if not code or not code_verifier or not redirect_uri:
            raise InvalidOAuthTokenError("Google authorization code was incomplete.")
        data = {
            "code": code,
            "client_id": client_id,
            "code_verifier": code_verifier,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
        client_secret = str(getattr(settings, "GOOGLE_OAUTH_CLIENT_SECRET", "") or "")
        if client_secret:
            data["client_secret"] = client_secret
        try:
            response = httpx.post(
                "https://oauth2.googleapis.com/token",
                data=data,
                timeout=15,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as exc:
            raise InvalidOAuthTokenError("Google authorization code is invalid or expired.") from exc
        if not isinstance(payload, dict):
            raise InvalidOAuthTokenError()
        return payload

    @staticmethod
    def _google_userinfo(access_token: str) -> dict:
        try:
            response = httpx.get(
                "https://openidconnect.googleapis.com/v1/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as exc:
            raise InvalidOAuthTokenError() from exc
        if not isinstance(payload, dict):
            raise InvalidOAuthTokenError()
        return payload

    @staticmethod
    def _validate_google_claims(claims: dict, *, expected_nonce: str) -> None:
        issuer = str(claims.get("iss") or "")
        if issuer not in {"accounts.google.com", "https://accounts.google.com"}:
            raise InvalidOAuthTokenError()
        email_verified = claims.get("email_verified")
        if email_verified is not True and str(email_verified).lower() != "true":
            raise InvalidOAuthTokenError("Google email is not verified.")
        if expected_nonce and str(claims.get("nonce") or "") != expected_nonce:
            raise InvalidOAuthTokenError()

    @staticmethod
    def _google_names(claims: dict, email: str) -> tuple[str, str]:
        first_name = str(claims.get("given_name") or "").strip()
        last_name = str(claims.get("family_name") or "").strip()
        if first_name or last_name:
            return first_name[:150], last_name[:150]
        full_name = str(claims.get("name") or "").strip()
        if full_name:
            first, _, last = full_name.partition(" ")
            return first[:150], last[:150]
        return email.split("@")[0][:150], ""

    def get_me(self, user_id: UUID) -> UserDTO:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        return self._to_dto(user)

    def update_profile(self, user_id: UUID, data: UpdateProfileDTO) -> UserDTO:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if data.first_name is not None:
            user.first_name = data.first_name
        if data.last_name is not None:
            user.last_name = data.last_name
        return self._to_dto(self._users.update(user))

    def change_password(self, user_id: UUID, data: ChangePasswordDTO) -> None:
        if not self._users.check_password(user_id, data.current_password):
            raise InvalidPasswordError()
        self._users.set_password(user_id, data.new_password)

    def update_avatar(self, user_id: UUID, file: UploadedFile) -> UserDTO:
        if self._users.get_by_id(user_id) is None:
            raise UserNotFoundError()
        return self._to_dto(self._users.set_avatar(user_id, file))

    def refresh(self, refresh_token: str) -> TokenPairDTO:
        from rest_framework_simplejwt.exceptions import TokenError

        User = get_user_model()
        try:
            token = RefreshToken(refresh_token)
            user_id = token.get("user_id")
            try:
                token.blacklist()
            except AttributeError:
                pass
            django_user = User.objects.get(pk=user_id)
            new_refresh = RefreshToken.for_user(django_user)
            return TokenPairDTO(
                access=str(new_refresh.access_token),
                refresh=str(new_refresh),
            )
        except (TokenError, User.DoesNotExist) as exc:
            raise InvalidCredentialsError("Invalid or expired refresh token.") from exc

    def _issue_tokens(self, user_id: UUID) -> TokenPairDTO:
        User = get_user_model()
        django_user = User.objects.get(pk=user_id)
        refresh = RefreshToken.for_user(django_user)
        return TokenPairDTO(access=str(refresh.access_token), refresh=str(refresh))

    @staticmethod
    def _to_dto(user: UserEntity) -> UserDTO:
        return UserDTO(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            avatar=user.avatar,
            is_active=user.is_active,
            is_staff=user.is_staff,
            is_superuser=user.is_superuser,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )
