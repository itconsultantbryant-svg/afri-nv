"""Gmail sign-in, inbox, AI drafting, and sending."""

from __future__ import annotations

import logging
from datetime import timedelta
from urllib.parse import urlencode
from uuid import UUID

import httpx
from django.conf import settings
from django.utils import timezone

from apps.core.domain.exceptions import (
    PermissionDeniedError,
    ServiceUnavailableError,
    ValidationError,
)
from apps.email.infrastructure.models import GmailConnection
from infrastructure.external import gmail as gmail_api
from infrastructure.external.gmail import GmailError
from infrastructure.security.crypto import decrypt_value, encrypt_value

logger = logging.getLogger("apps.email")

GMAIL_SCOPES = (
    "openid email "
    "https://www.googleapis.com/auth/gmail.readonly "
    "https://www.googleapis.com/auth/gmail.send "
    "https://www.googleapis.com/auth/gmail.modify"
)


def _callback_uri() -> str:
    frontend = (getattr(settings, "FRONTEND_URL", "") or "http://localhost:3000").rstrip("/")
    return f"{frontend}/calendar/callback"


def _client() -> tuple[str, str]:
    return (
        getattr(settings, "GOOGLE_CALENDAR_CLIENT_ID", "") or "",
        getattr(settings, "GOOGLE_CALENDAR_CLIENT_SECRET", "") or "",
    )


class EmailService:
    def _require_member(self, user_id: UUID, organization_id: UUID) -> None:
        from apps.organizations.infrastructure.models import Membership

        if not Membership.objects.filter(user_id=user_id, organization_id=organization_id).exists():
            raise PermissionDeniedError("You are not a member of this workspace.")

    def connect_gmail(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        client_id, _secret = _client()
        if not client_id:
            return {
                "oauth_url": "",
                "stub": True,
                "message": "Gmail sign-in is not configured. Add the Google OAuth client on the API.",
            }
        params = {
            "client_id": client_id,
            "redirect_uri": _callback_uri(),
            "response_type": "code",
            "scope": GMAIL_SCOPES,
            "access_type": "offline",
            "prompt": "consent",
            "include_granted_scopes": "true",
            "state": f"{organization_id}:{actor_id}:google:gmail",
        }
        return {
            "oauth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}",
            "stub": False,
        }

    def gmail_callback(self, actor_id: UUID, organization_id: UUID, code: str) -> dict:
        self._require_member(actor_id, organization_id)
        client_id, client_secret = _client()
        if not (code and client_id and client_secret):
            raise ValidationError("Gmail authorization was incomplete. Try connecting again.")
        try:
            response = httpx.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": _callback_uri(),
                    "grant_type": "authorization_code",
                },
                timeout=20,
            )
            response.raise_for_status()
            tokens = response.json()
        except Exception as exc:
            raise ServiceUnavailableError(
                "Gmail authorization could not be completed. Try again."
            ) from exc
        access_token = str(tokens.get("access_token") or "")
        if not access_token:
            raise ServiceUnavailableError("Google returned no access token.")
        email = ""
        try:
            profile = httpx.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15,
            )
            profile.raise_for_status()
            email = str(profile.json().get("email") or "")
        except Exception:
            email = ""
        GmailConnection.objects.update_or_create(
            organization_id=organization_id,
            user_id=actor_id,
            defaults={
                "email": email,
                "access_token": encrypt_value(access_token),
                "refresh_token": encrypt_value(str(tokens.get("refresh_token") or "")),
                "expires_at": timezone.now()
                + timedelta(seconds=int(tokens.get("expires_in") or 3600)),
                "scopes": str(tokens.get("scope") or ""),
            },
        )
        return {"connected": True, "email": email}

    def status(self, actor_id: UUID, organization_id: UUID) -> dict:
        self._require_member(actor_id, organization_id)
        conn = GmailConnection.objects.filter(
            organization_id=organization_id, user_id=actor_id
        ).first()
        return {
            "connected": conn is not None,
            "email": conn.email if conn else "",
            "configured": bool(_client()[0]),
        }

    def _connection(self, actor_id: UUID, organization_id: UUID) -> GmailConnection:
        conn = GmailConnection.objects.filter(
            organization_id=organization_id, user_id=actor_id
        ).first()
        if conn is None:
            raise ValidationError("Connect your Gmail account first.")
        return conn

    def _access_token(self, conn: GmailConnection) -> str:
        token = decrypt_value(conn.access_token)
        expires_at = conn.expires_at
        if token and (expires_at is None or expires_at > timezone.now() + timedelta(minutes=2)):
            return token
        client_id, client_secret = _client()
        refresh = decrypt_value(conn.refresh_token)
        if not (refresh and client_id and client_secret):
            return token
        try:
            response = httpx.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": refresh,
                    "grant_type": "refresh_token",
                },
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception:
            return token
        new_token = str(payload.get("access_token") or "")
        if not new_token:
            return token
        conn.access_token = encrypt_value(new_token)
        conn.expires_at = timezone.now() + timedelta(seconds=int(payload.get("expires_in") or 3600))
        conn.save(update_fields=["access_token", "expires_at", "updated_at"])
        return new_token

    def list_messages(self, actor_id: UUID, organization_id: UUID, query: str = "") -> list[dict]:
        conn = self._connection(actor_id, organization_id)
        token = self._access_token(conn)
        try:
            ids = gmail_api.list_message_ids(token, query=query, max_results=12)
            messages = []
            for message_id in ids:
                try:
                    messages.append(gmail_api.get_metadata(token, message_id))
                except GmailError:
                    continue
            return messages
        except GmailError as exc:
            raise ServiceUnavailableError(str(exc)) from exc

    def get_message(self, actor_id: UUID, organization_id: UUID, message_id: str) -> dict:
        conn = self._connection(actor_id, organization_id)
        token = self._access_token(conn)
        try:
            return gmail_api.get_message(token, message_id)
        except GmailError as exc:
            raise ServiceUnavailableError(str(exc)) from exc

    def send(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        conn = self._connection(actor_id, organization_id)
        token = self._access_token(conn)
        to = (data.get("to") or "").strip()
        subject = (data.get("subject") or "").strip()
        body = data.get("body") or ""
        if not to or not subject or not body.strip():
            raise ValidationError("Recipient, subject, and message are required.")
        thread_id = data.get("thread_id") or ""
        in_reply_to = data.get("in_reply_to") or ""
        references = data.get("references") or ""
        if data.get("reply_to_message_id"):
            original = self.get_message(actor_id, organization_id, data["reply_to_message_id"])
            thread_id = thread_id or original.get("thread_id", "")
            in_reply_to = in_reply_to or original.get("message_id", "")
            references = references or original.get("references", "") or in_reply_to
            if not subject.lower().startswith("re:"):
                subject = f"Re: {original.get('subject', '')}".strip()
        try:
            result = gmail_api.send_message(
                token,
                to=to,
                subject=subject,
                body=body,
                thread_id=thread_id,
                in_reply_to=in_reply_to,
                references=references,
                cc=data.get("cc") or "",
            )
        except GmailError as exc:
            raise ServiceUnavailableError(str(exc)) from exc
        return {
            "sent": True,
            "id": str(result.get("id") or ""),
            "thread_id": str(result.get("threadId") or ""),
        }

    def ai_draft(self, actor_id: UUID, organization_id: UUID, data: dict) -> dict:
        """Draft a reply (or new email) with the configured LLM. Never sends."""
        from infrastructure.ai.llm import complete

        context = ""
        subject = (data.get("subject") or "").strip()
        message_id = data.get("message_id") or ""
        if message_id:
            original = self.get_message(actor_id, organization_id, message_id)
            subject = f"Re: {original.get('subject')}" if original.get("subject") else subject
            context = (
                f"From: {original.get('from')}\n"
                f"Subject: {original.get('subject')}\n\n"
                f"{original.get('body', '')[:4000]}"
            )
        instructions = (data.get("instructions") or "").strip()
        from infrastructure.ai.guardrails import (
            with_untrusted_data_instruction,
            wrap_untrusted,
        )

        context_block = (
            wrap_untrusted(context, source="email_message", max_chars=4000)
            if context
            else "(no message selected)"
        )
        prompt = (
            "Draft an email response. Return only the email body (no subject line, "
            "no markdown fences).\n\n"
            f"Context:\n{context_block}\n\n"
            f"Instructions: {instructions or 'Be professional, concise, and helpful.'}"
        )
        body = complete(
            prompt,
            system=with_untrusted_data_instruction(
                "You write clear, professional business email. Plain text only."
            ),
            organization_id=str(organization_id),
            max_tokens=700,
        )
        return {"subject": subject, "body": body.strip()}
