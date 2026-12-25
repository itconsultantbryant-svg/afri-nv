"""Public assisted-setup requests."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.core.mail import send_mail

from apps.billing.infrastructure.dependencies import get_billing_service
from apps.core.domain.exceptions import ValidationError
from apps.marketing.infrastructure.models import SetupRequest


class SetupRequestService:
    """Persist an assisted-setup enquiry and notify the team if configured."""

    def create(self, data: dict[str, Any]) -> SetupRequest:
        plan_code = (data.get("plan_code") or "").strip().lower()
        if plan_code:
            plan = get_billing_service().get_public_plan(plan_code)
            if plan is None:
                raise ValidationError("Choose a current plan or leave the plan blank.")

        request = SetupRequest.objects.create(
            name=data["name"].strip(),
            email=data["email"].strip().lower(),
            phone=(data.get("phone") or "").strip(),
            organization_name=(data.get("organization_name") or "").strip(),
            plan_code=plan_code,
            team_size=data.get("team_size") or SetupRequest.TeamSize.SOLO,
            message=(data.get("message") or "").strip(),
            source=(data.get("source") or "website")[:64],
            metadata=self._metadata(data),
        )
        self._notify(request)
        return request

    @staticmethod
    def _metadata(data: dict[str, Any]) -> dict[str, Any]:
        metadata = dict(data.get("metadata") or {})
        pilot_interest = bool(data.get("pilot_interest"))
        metadata["pilot_interest"] = pilot_interest
        if pilot_interest:
            metadata["pilot_program"] = "3-month pilot / onboarding"
        metadata.setdefault("sla", "Replies on WhatsApp or email within 1 business day.")
        return metadata

    @staticmethod
    def _notify(request: SetupRequest) -> None:
        recipient = (getattr(settings, "SETUP_NOTIFICATION_EMAIL", "") or "").strip()
        if not recipient:
            return
        try:
            send_mail(
                subject=f"Assisted setup request: {request.organization_name or request.name}",
                message=(
                    f"Name: {request.name}\n"
                    f"Email: {request.email}\n"
                    f"Phone: {request.phone or '-'}\n"
                    f"Organization: {request.organization_name or '-'}\n"
                    f"Plan: {request.plan_code or '-'}\n"
                    f"Team size: {request.team_size}\n"
                    f"3-month pilot: {'yes' if (request.metadata or {}).get('pilot_interest') else 'no'}\n\n"
                    f"{request.message or '(no message)'}"
                ),
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                recipient_list=[recipient],
                fail_silently=True,
            )
        except Exception:
            # A notification failure must never lose the saved request.
            return
