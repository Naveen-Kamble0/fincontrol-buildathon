from sqlalchemy.orm import Session
from backend.employee_account import (
    EmployeeAccountError,
    create_employee_account,
)
from backend.authorization import (
    ACTION_CREATE_EMPLOYEE,
    ACTION_MANAGE_EMPLOYEE,
    AuthorizationError,
    authorize,
)
from backend.identity import EmployeeIdentity
from backend.repository import (
    RepositoryError,
    create_employee_invitation,
    create_razorpay_employee_profile,
    get_razorpay_employee_profile,
    get_razorpay_employee_profiles,
    get_employee_invitation,
    mark_employee_invitation_used,
)


class EmployeeManagementError(Exception):
    """Raised when employee management fails."""


def require_employee_management_permission(
    employee: EmployeeIdentity,
    action: str,
) -> None:
    """
    Verify that the authenticated employee has permission
    to perform an employee-management action.
    """

    try:
        authorize(
            role=employee.role,
            action=action,
        )
    except AuthorizationError as exc:
        raise EmployeeManagementError(
            "You are not authorized to manage employees."
        ) from exc


def create_razorpay_employee(
    db: Session,
    current_employee: EmployeeIdentity,
    employee_id: str,
    razorpay_employee_id: str,
    full_name: str,
    corporate_email: str,
    department: str | None = None,
    designation: str | None = None,
):
    """
    Create a Razorpay employee profile.

    Only an authorized FinControl administrator can perform
    this operation.
    """

    require_employee_management_permission(
        employee=current_employee,
        action=ACTION_CREATE_EMPLOYEE,
    )

    try:
        return create_razorpay_employee_profile(
            db=db,
            employee_id=employee_id,
            razorpay_employee_id=razorpay_employee_id,
            full_name=full_name,
            corporate_email=corporate_email,
            department=department,
            designation=designation,
        )

    except RepositoryError as exc:
        raise EmployeeManagementError(
            str(exc)
        ) from exc

def provision_razorpay_employee(
    db: Session,
    current_employee: EmployeeIdentity,
    employee_id: str,
    razorpay_employee_id: str,
    full_name: str,
    corporate_email: str,
    role: str,
    department: str | None = None,
    designation: str | None = None,
):
    """
    Provision a Razorpay employee for FinControl AI.

    This creates the employee profile and generates a secure
    account-setup invitation.

    The employee does not receive an application session yet.
    The invitation is only used to complete initial account setup.
    """

    require_employee_management_permission(
        employee=current_employee,
        action=ACTION_CREATE_EMPLOYEE,
    )

    try:
        profile = create_razorpay_employee_profile(
            db=db,
            employee_id=employee_id,
            razorpay_employee_id=razorpay_employee_id,
            full_name=full_name,
            corporate_email=corporate_email,
            role=role,
            department=department,
            designation=designation,
        )

        invitation, raw_token = create_employee_invitation(
            db=db,
            employee_id=employee_id,
        )   

        return {
            "profile": profile,
            "invitation": invitation,
            "invitation_token": raw_token,
        }

    except RepositoryError as exc:
        raise EmployeeManagementError(
            str(exc)
        ) from exc


def get_employee_profile(
    db: Session,
    current_employee: EmployeeIdentity,
    employee_id: str,
):
    """
    Retrieve a Razorpay employee profile.

    Only authorized employee-management users may access
    employee profiles.
    """

    require_employee_management_permission(
        employee=current_employee,
        action=ACTION_MANAGE_EMPLOYEE,
    )

    return get_razorpay_employee_profile(
        db=db,
        employee_id=employee_id,
    )


def get_all_employee_profiles(
    db: Session,
    current_employee: EmployeeIdentity,
):
    """
    Retrieve all Razorpay employee profiles.

    Only authorized employee-management users may access
    the employee directory.
    """

    require_employee_management_permission(
        employee=current_employee,
        action=ACTION_MANAGE_EMPLOYEE,
    )

    return get_razorpay_employee_profiles(
        db=db,
    )

def accept_employee_invitation(
    db: Session,
    token: str,
    username: str,
    password: str,
):
    """
    Accept a valid employee invitation and create
    the employee's FinControl account.

    The employee role comes from the persisted
    Razorpay employee profile.
    """

    if not token.strip():
        raise EmployeeManagementError(
            "Invitation token cannot be empty."
        )

    if not username.strip():
        raise EmployeeManagementError(
            "Username cannot be empty."
        )

    if not password:
        raise EmployeeManagementError(
            "Password cannot be empty."
        )

    invitation = get_employee_invitation(
        db=db,
        token=token,
    )

    if invitation is None:
        raise EmployeeManagementError(
            "Invitation is invalid, expired, or already used."
        )

    profile = get_razorpay_employee_profile(
        db=db,
        employee_id=invitation.employee_id,
    )

    if profile is None:
        raise EmployeeManagementError(
            "Employee profile associated with this invitation was not found."
        )

    try:
        account = create_employee_account(
            db=db,
            employee_id=profile.employee_id,
            username=username,
            password=password,
            role=profile.role,
        )

        mark_employee_invitation_used(
            db=db,
            invitation=invitation,
        )

        return account

    except EmployeeAccountError as exc:
        raise EmployeeManagementError(
            str(exc)
        ) from exc

    except RepositoryError as exc:
        raise EmployeeManagementError(
            str(exc)
        ) from exc