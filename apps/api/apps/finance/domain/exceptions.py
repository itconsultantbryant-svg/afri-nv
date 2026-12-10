"""Finance domain exceptions."""

from __future__ import annotations

from apps.core.domain.exceptions import (
    DomainError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)


class FinanceNotFoundError(NotFoundError):
    code = "finance_not_found"
    default_message = "Financial record not found."


class InsufficientPermissionError(PermissionDeniedError):
    code = "finance_permission_denied"
    default_message = "You do not have permission to perform this financial action."


class PeriodClosedError(ValidationError):
    code = "financial_period_closed"
    default_message = "The financial period is closed. Post a reversing entry in an open period."


class UnbalancedEntryError(ValidationError):
    code = "unbalanced_journal_entry"
    default_message = "Journal entry debits and credits must balance."


class ImmutableEntryError(ValidationError):
    code = "immutable_posted_entry"
    default_message = "Posted journal entries are immutable. Use a reversing entry instead."


class MakerCheckerError(DomainError):
    code = "maker_checker_violation"
    default_message = "The creator of a request cannot approve it."
