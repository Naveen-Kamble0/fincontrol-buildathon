from typing import Literal


class AuthorizationError(Exception):
    """Raised when an operation is not authorized."""


Role = Literal[
    "operations",
    "reviewer",
    "senior_reviewer",
    "admin",
]


ACTION_ASSIGN = "assign"
ACTION_INVESTIGATE = "investigate"
ACTION_RESOLVE = "resolve"
ACTION_CLOSE = "close"
ACTION_ESCALATE = "escalate"
ACTION_VIEW = "view"
ACTION_VIEW_AUDIT = "view_audit"
ACTION_INGEST = "ingest"
ACTION_RECONCILE = "reconcile"
ACTION_CREATE_EMPLOYEE = "create_employee"
ACTION_MANAGE_EMPLOYEE = "manage_employee"


ROLE_PERMISSIONS: dict[str, set[str]] = {
    "operations": {
        ACTION_VIEW,
        ACTION_ASSIGN,
        ACTION_INGEST,
        ACTION_VIEW_AUDIT,
    },

    "reviewer": {
        ACTION_VIEW,
        ACTION_ASSIGN,
        ACTION_INVESTIGATE,
        ACTION_RESOLVE,
        ACTION_ESCALATE,
        ACTION_VIEW_AUDIT,
        ACTION_RECONCILE,
    },

    "senior_reviewer": {
        ACTION_VIEW,
        ACTION_ASSIGN,
        ACTION_INVESTIGATE,
        ACTION_RESOLVE,
        ACTION_CLOSE,
        ACTION_ESCALATE,
        ACTION_VIEW_AUDIT,
        ACTION_RECONCILE,
    },

    "admin": {
        ACTION_VIEW,
        ACTION_ASSIGN,
        ACTION_INVESTIGATE,
        ACTION_RESOLVE,
        ACTION_CLOSE,
        ACTION_ESCALATE,
        ACTION_VIEW_AUDIT,
        ACTION_INGEST,
        ACTION_RECONCILE,
        ACTION_CREATE_EMPLOYEE,
        ACTION_MANAGE_EMPLOYEE,
    },
}


def authorize(
    role: str,
    action: str,
) -> None:
    """
    Verify that a role is permitted to perform an action.

    This function does not modify financial data.
    """

    if role not in ROLE_PERMISSIONS:
        raise AuthorizationError(
            f"Unknown role '{role}'."
        )

    if action not in ROLE_PERMISSIONS[role]:
        raise AuthorizationError(
            f"Role '{role}' is not authorized to perform "
            f"action '{action}'."
        )