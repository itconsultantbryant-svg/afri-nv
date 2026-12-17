from __future__ import annotations

from functools import lru_cache

from apps.email.application.services import EmailService


@lru_cache(maxsize=1)
def get_email_service() -> EmailService:
    return EmailService()
