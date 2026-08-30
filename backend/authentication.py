from sqlalchemy.orm import Session

from backend.employee_account import (
    get_employee_account_by_username,
)
from backend.employee_security_audit import (
    record_employee_security_event,
)
from backend.identity import EmployeeIdentity
from backend.passwords import (
    PasswordError,
    hash_password as _hash_password,
    verify_password,
)


class AuthenticationError(Exception):
    """Raised when authentication fails."""

def hash_password(password: str) -> str:
    """
    Create a secure password hash for authentication workflows.

    Password hashing is implemented by the password service.
    Authentication exposes AuthenticationError to its callers.
    """

    try:
        return _hash_password(password)
    except PasswordError as exc:
        raise AuthenticationError(str(exc)) from exc












def authenticate_employee(
    employee_id: str,
    password: str,
    password_hash_value: str,
    role: str,
) -> EmployeeIdentity:
    """
    Authenticate an employee and create their identity.

    The database supplies the stored hash, never a plaintext password.
    """

    if not employee_id.strip():
        raise AuthenticationError(
            "Employee ID cannot be empty."
        )

    if not verify_password(
        password=password,
        password_hash_value=password_hash_value,
    ):
        raise AuthenticationError(
            "Invalid employee credentials."
        )

    return EmployeeIdentity(
        employee_id=employee_id,
        role=role,
    )

def authenticate_employee_account(
    db: Session,
    username: str,
    password: str,
) -> EmployeeIdentity:
    """
    Authenticate an employee using a persisted employee account.

    The username is used to locate the account.
    The stored password hash and role come from the database.

    The caller never supplies the trusted role or password hash.
    """

    if not username.strip():
        raise AuthenticationError(
            "Username cannot be empty."
        )

    if not password:
        raise AuthenticationError(
            "Password cannot be empty."
        )

    account = get_employee_account_by_username(
        db=db,
        username=username,
    )

    if account is None:
        raise AuthenticationError(
            "Invalid employee credentials."
        )

    if not account.is_active:
        record_employee_security_event(
            db=db,
            employee_id=account.employee_id,
            action="login_failed",
            success=False,
            details="Employee account is inactive.",
        )

        raise AuthenticationError(
            "Employee account is inactive."
        )

    try:
        identity = authenticate_employee(
            employee_id=account.employee_id,
            password=password,
            password_hash_value=account.password_hash,
            role=account.role,
        )

    except AuthenticationError:
        record_employee_security_event(
            db=db,
            employee_id=account.employee_id,
            action="login_failed",
            success=False,
            details="Invalid employee credentials.",
        )

        raise

    record_employee_security_event(
        db=db,
        employee_id=account.employee_id,
        action="login_success",
        success=True,
        details="Employee authentication succeeded.",
    )

    return identity