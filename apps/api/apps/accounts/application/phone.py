"""Liberian phone number helpers for SMS OTP."""

from __future__ import annotations

import re

from apps.core.domain.exceptions import ValidationError


def normalize_liberian_phone(value: str) -> str:
    """Return ``231XXXXXXXXX`` for a Liberian mobile number.

    Accepts local (``0775551234``), international (``231775551234``) and
    ``+231`` formats with spaces, dashes, or parentheses.
    """
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if digits.startswith("231"):
        local = digits[3:]
    elif digits.startswith("0"):
        local = digits[1:]
    else:
        local = digits
    if len(local) != 9:
        raise ValidationError("Enter a valid Liberian phone number, e.g. 0775551234.")
    return f"231{local}"


def mask_phone(phone: str) -> str:
    if len(phone) < 7:
        return phone
    return f"+{phone[:3]} {phone[3:5]}***{phone[-3:]}"
