"""Accounts API views."""

from __future__ import annotations

from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.application.dto import (
    ChangePasswordDTO,
    LoginDTO,
    RegisterUserDTO,
    UpdateProfileDTO,
)
from apps.accounts.application.notifications import notify_admin_new_user
from apps.accounts.infrastructure.dependencies import get_auth_service
from apps.accounts.interfaces.serializers.serializers import (
    ChangePasswordSerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    PhoneOTPRequestSerializer,
    PhoneOTPVerifySerializer,
    RegisterSerializer,
    TokenPairSerializer,
    UpdateProfileSerializer,
    UserSerializer,
)
from apps.billing.infrastructure.dependencies import get_billing_service
from apps.billing.interfaces.serializers.serializers import PlanSerializer
from apps.core.domain.exceptions import ValidationError
from apps.core.permissions import OrgRolePermission
from apps.organizations.infrastructure.dependencies import get_organization_service
from apps.organizations.interfaces.serializers.serializers import OrganizationSerializer


def _absolute_avatar(request: Request, user_data: dict) -> dict:
    avatar = user_data.get("avatar")
    if avatar and isinstance(avatar, str) and avatar.startswith("/"):
        user_data = {**user_data, "avatar": request.build_absolute_uri(avatar)}
    return user_data


def _ensure_organization(user, *, workspace_name: str = "") -> dict:
    display = f"{getattr(user, 'first_name', '')} {getattr(user, 'last_name', '')}".strip()
    if not display:
        display = getattr(user, "email", "Personal").split("@")[0]
    org = get_organization_service().ensure_default(
        user.id, display_name=display, workspace_name=workspace_name
    )
    return OrganizationSerializer(org).data


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(
        request=RegisterSerializer,
        responses={201: UserSerializer},
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Resolve the plan server-side so the selected CTA cannot be tampered
        # with and the response always carries catalog pricing.
        selected_plan = None
        plan_code = (data.get("plan_code") or "").strip().lower()
        if plan_code:
            selected_plan = get_billing_service().get_public_plan(plan_code)
            if selected_plan is None:
                raise ValidationError(
                    "That plan is not available. Pick a current plan to continue."
                )

        service = get_auth_service()
        first_name = data.get("first_name", "")
        last_name = data.get("last_name", "")
        if not first_name and not last_name:
            full_name = (data.get("full_name") or "").strip()
            first_name, _, last_name = full_name.partition(" ")
        user, tokens = service.register(
            RegisterUserDTO(
                email=data["email"],
                password=data["password"],
                first_name=first_name,
                last_name=last_name,
            )
        )
        payload = {
            "user": _absolute_avatar(request, UserSerializer(user).data),
            "organization": _ensure_organization(
                user, workspace_name=data.get("organization_name", "")
            ),
            "tokens": TokenPairSerializer(tokens).data,
        }
        if selected_plan is not None:
            plan_payload = dict(PlanSerializer(selected_plan).data)
            plan_payload["tagline"] = (selected_plan.features or {}).get("tagline", "")
            payload["selected_plan"] = plan_payload
        signup_name = f"{first_name} {last_name}".strip() or user.email
        signup_org = (payload["organization"] or {}).get("name", "")
        signup_plan = selected_plan.name if selected_plan is not None else "Free"
        transaction.on_commit(
            lambda: notify_admin_new_user(
                name=signup_name,
                organization=signup_org,
                subscription=signup_plan,
            )
        )
        return Response(payload, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(
        request=LoginSerializer,
        responses={200: TokenPairSerializer},
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_auth_service()
        user, tokens = service.login(LoginDTO(email=data["email"], password=data["password"]))
        return Response(
            {
                "user": _absolute_avatar(request, UserSerializer(user).data),
                "organization": _ensure_organization(user),
                "tokens": TokenPairSerializer(tokens).data,
            }
        )


class PhoneOTPRequestView(APIView):
    """Send a one-time SMS code; verifying it signs in or creates the account."""

    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(request=PhoneOTPRequestSerializer, tags=["auth"])
    def post(self, request: Request) -> Response:
        serializer = PhoneOTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = get_auth_service().request_phone_otp(
            data["phone"],
            full_name=data.get("full_name", ""),
            request_ip=request.META.get("REMOTE_ADDR"),
        )
        return Response(result, status=status.HTTP_202_ACCEPTED)


class PhoneOTPVerifyView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(
        request=PhoneOTPVerifySerializer,
        responses={200: UserSerializer, 201: UserSerializer},
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        serializer = PhoneOTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user, tokens, created = get_auth_service().verify_phone_otp(data["phone"], data["code"])
        organization = _ensure_organization(user)
        payload = {
            "user": _absolute_avatar(request, UserSerializer(user).data),
            "organization": organization,
            "tokens": TokenPairSerializer(tokens).data,
            "is_new_user": created,
        }
        if created:
            signup_name = f"{user.first_name} {user.last_name}".strip() or user.email
            signup_org = (organization or {}).get("name", "")
            transaction.on_commit(
                lambda: notify_admin_new_user(
                    name=signup_name, organization=signup_org, subscription="Free"
                )
            )
        return Response(
            payload,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class GoogleSocialAuthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(
        request=GoogleAuthSerializer,
        responses={200: TokenPairSerializer, 201: TokenPairSerializer},
        tags=["auth"],
    )
    def post(self, request: Request) -> Response:
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        selected_plan = None
        plan_code = (data.get("plan_code") or "").strip().lower()
        if plan_code:
            selected_plan = get_billing_service().get_public_plan(plan_code)
            if selected_plan is None:
                raise ValidationError(
                    "That plan is not available. Pick a current plan to continue."
                )

        user, tokens, created = get_auth_service().login_with_google(
            id_token=data.get("id_token", ""),
            access_token=data.get("access_token", ""),
            code=data.get("code", ""),
            code_verifier=data.get("code_verifier", ""),
            redirect_uri=data.get("redirect_uri", ""),
            expected_nonce=data.get("nonce", ""),
        )
        payload = {
            "user": _absolute_avatar(request, UserSerializer(user).data),
            "organization": _ensure_organization(
                # _ensure_organization expects a Django user-like object with
                # id/email/names; UserDTO carries the same fields.
                user,
                workspace_name=data.get("organization_name", ""),
            ),
            "tokens": TokenPairSerializer(tokens).data,
            "provider": "google",
            "is_new_user": created,
        }
        if selected_plan is not None:
            plan_payload = dict(PlanSerializer(selected_plan).data)
            plan_payload["tagline"] = (selected_plan.features or {}).get("tagline", "")
            payload["selected_plan"] = plan_payload
        if created:
            signup_name = f"{user.first_name} {user.last_name}".strip() or user.email
            signup_org = (payload["organization"] or {}).get("name", "")
            signup_plan = selected_plan.name if selected_plan is not None else "Free"
            transaction.on_commit(
                lambda: notify_admin_new_user(
                    name=signup_name,
                    organization=signup_org,
                    subscription=signup_plan,
                )
            )
        return Response(
            payload,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class RefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[type] = []

    @extend_schema(tags=["auth"])
    def post(self, request: Request) -> Response:
        refresh = request.data.get("refresh")
        if not refresh:
            return Response(
                {"error": {"code": "validation_error", "message": "refresh is required"}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        service = get_auth_service()
        tokens = service.refresh(refresh)
        return Response(TokenPairSerializer(tokens).data)


class MeView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(responses={200: UserSerializer}, tags=["auth"])
    def get(self, request: Request) -> Response:
        service = get_auth_service()
        user = service.get_me(request.user.id)
        payload = _absolute_avatar(request, UserSerializer(user).data)
        payload["is_2fa_enabled"] = bool(getattr(request.user, "is_2fa_enabled", False))
        return Response(payload)

    @extend_schema(request=UpdateProfileSerializer, responses={200: UserSerializer}, tags=["auth"])
    def patch(self, request: Request) -> Response:
        serializer = UpdateProfileSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        service = get_auth_service()
        user = service.update_profile(
            request.user.id,
            UpdateProfileDTO(
                first_name=data.get("first_name"),
                last_name=data.get("last_name"),
            ),
        )
        payload = _absolute_avatar(request, UserSerializer(user).data)
        payload["is_2fa_enabled"] = bool(getattr(request.user, "is_2fa_enabled", False))
        return Response(payload)


class ChangePasswordView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(request=ChangePasswordSerializer, tags=["auth"])
    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        get_auth_service().change_password(
            request.user.id,
            ChangePasswordDTO(
                current_password=data["current_password"],
                new_password=data["new_password"],
            ),
        )
        return Response({"detail": "Password updated."})


class AvatarUploadView(APIView):
    permission_classes = [OrgRolePermission]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(responses={200: UserSerializer}, tags=["auth"])
    def post(self, request: Request) -> Response:
        file = request.FILES.get("avatar") or request.FILES.get("file")
        if file is None:
            return Response(
                {"error": {"code": "validation_error", "message": "avatar file is required"}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = get_auth_service().update_avatar(request.user.id, file)
        return Response(_absolute_avatar(request, UserSerializer(user).data))


class TwoFactorSetupView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["auth"])
    def post(self, request: Request) -> Response:
        from apps.accounts.infrastructure.crypto import (
            build_otpauth_url,
            encrypt_totp_secret,
            generate_totp_secret,
        )

        secret = generate_totp_secret()
        request.user.totp_secret = encrypt_totp_secret(secret)
        request.user.is_2fa_enabled = False
        request.user.save(update_fields=["totp_secret", "is_2fa_enabled", "updated_at"])
        return Response(
            {
                "secret": secret,
                "otpauth_url": build_otpauth_url(email=request.user.email, secret=secret),
            }
        )


class TwoFactorConfirmView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["auth"])
    def post(self, request: Request) -> Response:
        from apps.accounts.infrastructure.crypto import decrypt_totp_secret, verify_totp

        code = str(request.data.get("code") or "").strip()
        if not request.user.totp_secret:
            return Response(
                {"error": {"code": "validation_error", "message": "Run 2FA setup first."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            secret = decrypt_totp_secret(request.user.totp_secret)
        except ValueError:
            return Response(
                {"error": {"code": "validation_error", "message": "Invalid 2FA secret."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not verify_totp(secret, code):
            return Response(
                {"error": {"code": "validation_error", "message": "Invalid authenticator code."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.is_2fa_enabled = True
        request.user.save(update_fields=["is_2fa_enabled", "updated_at"])
        return Response({"detail": "Two-factor authentication enabled.", "is_2fa_enabled": True})


class TwoFactorDisableView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["auth"])
    def post(self, request: Request) -> Response:
        from apps.accounts.infrastructure.crypto import decrypt_totp_secret, verify_totp

        password = str(request.data.get("password") or "")
        code = str(request.data.get("code") or "").strip()
        if not request.user.check_password(password):
            return Response(
                {"error": {"code": "validation_error", "message": "Incorrect password."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if request.user.totp_secret:
            try:
                secret = decrypt_totp_secret(request.user.totp_secret)
            except ValueError:
                secret = ""
            if secret and not verify_totp(secret, code):
                return Response(
                    {
                        "error": {
                            "code": "validation_error",
                            "message": "Invalid authenticator code.",
                        }
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        request.user.is_2fa_enabled = False
        request.user.totp_secret = None
        request.user.save(update_fields=["is_2fa_enabled", "totp_secret", "updated_at"])
        return Response({"detail": "Two-factor authentication disabled.", "is_2fa_enabled": False})


class SessionListView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["auth"])
    def get(self, request: Request) -> Response:
        ua = request.META.get("HTTP_USER_AGENT", "Current browser")[:180]
        ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", ""))
        if isinstance(ip, str) and "," in ip:
            ip = ip.split(",")[0].strip()
        return Response(
            [
                {
                    "id": "current",
                    "jti": "current",
                    "device": ua,
                    "ip_address": ip,
                    "last_active_at": request.user.updated_at,
                    "current": True,
                }
            ]
        )


class SessionRevokeView(APIView):
    permission_classes = [OrgRolePermission]

    @extend_schema(tags=["auth"])
    def delete(self, request: Request, session_id: str) -> Response:
        # JWT sessions are client-held; acknowledge revoke for current device UX.
        return Response(status=status.HTTP_204_NO_CONTENT)
