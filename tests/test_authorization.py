import pytest

from backend.authorization import (
    ACTION_ASSIGN,
    ACTION_CLOSE,
    ACTION_INVESTIGATE,
    ACTION_RESOLVE,
    ACTION_VIEW,
    ACTION_VIEW_AUDIT,
    AuthorizationError,
    authorize,
)


def test_operations_can_view():
    authorize(
        role="operations",
        action=ACTION_VIEW,
    )


def test_operations_can_assign():
    authorize(
        role="operations",
        action=ACTION_ASSIGN,
    )


def test_operations_cannot_investigate():
    with pytest.raises(AuthorizationError):
        authorize(
            role="operations",
            action=ACTION_INVESTIGATE,
        )


def test_operations_cannot_resolve():
    with pytest.raises(AuthorizationError):
        authorize(
            role="operations",
            action=ACTION_RESOLVE,
        )


def test_operations_cannot_close():
    with pytest.raises(AuthorizationError):
        authorize(
            role="operations",
            action=ACTION_CLOSE,
        )


def test_reviewer_can_investigate():
    authorize(
        role="reviewer",
        action=ACTION_INVESTIGATE,
    )


def test_reviewer_can_resolve():
    authorize(
        role="reviewer",
        action=ACTION_RESOLVE,
    )


def test_reviewer_cannot_close():
    with pytest.raises(AuthorizationError):
        authorize(
            role="reviewer",
            action=ACTION_CLOSE,
        )


def test_senior_reviewer_can_close():
    authorize(
        role="senior_reviewer",
        action=ACTION_CLOSE,
    )


def test_admin_can_close():
    authorize(
        role="admin",
        action=ACTION_CLOSE,
    )


def test_all_authorized_roles_can_view_audit():
    for role in (
        "operations",
        "reviewer",
        "senior_reviewer",
        "admin",
    ):
        authorize(
            role=role,
            action=ACTION_VIEW_AUDIT,
        )


def test_unknown_role_is_rejected():
    with pytest.raises(AuthorizationError):
        authorize(
            role="unknown_role",
            action=ACTION_VIEW,
        )


def test_unknown_action_is_rejected():
    with pytest.raises(AuthorizationError):
        authorize(
            role="reviewer",
            action="delete_everything",
        )

def test_operations_cannot_investigate():
    with pytest.raises(AuthorizationError):
        authorize(
            role="operations",
            action=ACTION_INVESTIGATE,
        )


def test_reviewer_cannot_close():
    with pytest.raises(AuthorizationError):
        authorize(
            role="reviewer",
            action=ACTION_CLOSE,
        )


def test_senior_reviewer_can_close():
    authorize(
        role="senior_reviewer",
        action=ACTION_CLOSE,
    )