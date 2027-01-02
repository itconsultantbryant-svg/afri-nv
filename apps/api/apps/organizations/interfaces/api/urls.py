"""Organization API URL routes."""

from __future__ import annotations

from django.urls import path

from apps.organizations.interfaces.api.views import (
    AcceptInvitationView,
    CompleteOnboardingView,
    InvitationDetailView,
    InvitationListCreateView,
    InvitationRevokeView,
    MembershipDetailView,
    MembershipListCreateView,
    OrganizationBootstrapView,
    OrganizationDetailView,
    OrganizationListCreateView,
    OrganizationLogoView,
    OrganizationRoleDetailView,
    OrganizationRoleListCreateView,
)

app_name = "organizations"

urlpatterns = [
    path("bootstrap/", OrganizationBootstrapView.as_view(), name="bootstrap"),
    path("invites/accept/", AcceptInvitationView.as_view(), name="invite-accept"),
    path("invites/<str:token>/", InvitationDetailView.as_view(), name="invite-detail"),
    path("", OrganizationListCreateView.as_view(), name="list-create"),
    path("<uuid:org_id>/", OrganizationDetailView.as_view(), name="detail"),
    path("<uuid:org_id>/logo/", OrganizationLogoView.as_view(), name="logo"),
    path(
        "<uuid:org_id>/complete-onboarding/",
        CompleteOnboardingView.as_view(),
        name="complete-onboarding",
    ),
    path(
        "<uuid:org_id>/memberships/",
        MembershipListCreateView.as_view(),
        name="memberships",
    ),
    path(
        "<uuid:org_id>/memberships/<uuid:membership_id>/",
        MembershipDetailView.as_view(),
        name="membership-detail",
    ),
    path(
        "<uuid:org_id>/invites/",
        InvitationListCreateView.as_view(),
        name="invites",
    ),
    path(
        "<uuid:org_id>/invites/<uuid:invitation_id>/",
        InvitationRevokeView.as_view(),
        name="invite-revoke",
    ),
    path("<uuid:org_id>/roles/", OrganizationRoleListCreateView.as_view(), name="roles"),
    path(
        "<uuid:org_id>/roles/<uuid:role_id>/",
        OrganizationRoleDetailView.as_view(),
        name="role-detail",
    ),
]
