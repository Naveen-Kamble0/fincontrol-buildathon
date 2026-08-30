from sqlalchemy.orm import Session


from backend.authorization import (
    ACTION_ASSIGN,
    ACTION_CLOSE,
    ACTION_ESCALATE,
    ACTION_INVESTIGATE,
    ACTION_RESOLVE,
    AuthorizationError,
    authorize,
)
from backend.identity import EmployeeIdentity
from backend.repository import (
    RepositoryError,
    get_exception_case,
    update_exception_case,
)


def update_exception_case_authorized(
    db: Session,
    case_id: str,
    identity: EmployeeIdentity,
    status: str | None = None,
    assigned_to: str | None = None,
    resolution_notes: str | None = None,
):
    """
    Update an exception case using an authenticated employee identity.

    The caller supplies an EmployeeIdentity rather than a raw role.

    Authorization is checked before operational changes.

    Reconciliation facts remain immutable.
    Successful status changes create audit events.
    """

    case = get_exception_case(
        db=db,
        case_id=case_id,
    )

    if case is None:
        raise RepositoryError(
            f"Exception case '{case_id}' was not found."
        )

    current_status = case.status

    if status is not None and status != current_status:
        action_by_status = {
    "assigned": ACTION_ASSIGN,
    "investigating": ACTION_INVESTIGATE,
    "escalated": ACTION_ESCALATE,
    "resolved": ACTION_RESOLVE,
    "closed": ACTION_CLOSE,
}

        action = action_by_status.get(status)

        if action is None:
            raise RepositoryError(
                f"Unsupported exception case status '{status}'."
            )

        authorize(
            role=identity.role,
            action=action,
        )

    updated = update_exception_case(
    db=db,
    case_id=case_id,
    status=status,
    assigned_to=(
    assigned_to
    if assigned_to is not None
    else (
        identity.employee_id
        if status == "assigned"
        else None
    )
),
    resolution_notes=resolution_notes,
    allow_direct_close=(
        status == "closed"
        and current_status == "open"
        and identity.role in {
            "senior_reviewer",
            "admin",
        }
    ),
    actor_employee_id=identity.employee_id,

)

    
   

    return updated