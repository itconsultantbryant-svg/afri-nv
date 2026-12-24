"""Organization domain exceptions."""

from __future__ import annotations

from apps.core.domain.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)


class OrganizationNotFoundError(NotFoundError):
    default_message = "Organization not found."
    code = "organization_not_found"


class MembershipNotFoundError(NotFoundError):
    default_message = "Membership not found."
    code = "membership_not_found"


class OrganizationSlugExistsError(ConflictError):
    default_message = "Organization slug already exists."
    code = "organization_slug_exists"


class NotOrganizationMemberError(PermissionDeniedError):
    default_message = "You are not a member of this organization."
    code = "not_organization_member"


class InsufficientRoleError(PermissionDeniedError):
    default_message = "Insufficient organization role."
    code = "insufficient_role"


class InvitationNotFoundError(NotFoundError):
    default_message = "Invitation not found."
    code = "invitation_not_found"


class InvitationExpiredError(ValidationError):
    default_message = "This invitation has expired."
    code = "invitation_expired"


class InvitationAlreadyAcceptedError(ConflictError):
    default_message = "This invitation has already been accepted."
    code = "invitation_already_accepted"


class InvitationEmailMismatchError(PermissionDeniedError):
    default_message = "This invitation was sent to a different email address."
    code = "invitation_email_mismatch"


class AlreadyOrganizationMemberError(ConflictError):
    default_message = "This person is already a member of the workspace."
    code = "already_member"
