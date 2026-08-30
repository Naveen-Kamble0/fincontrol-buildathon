

from datetime import datetime, timezone

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.employee_security_audit import (
    record_employee_security_event,
)
from backend.passwords import (
    hash_password,
    verify_password,
)
from backend.models import (
    EmployeeAccountRecord,
    EmployeeSessionRecord,
)


class EmployeeAccountError(Exception):
    """Raised when an employee account operation fails."""


VALID_ROLES = {
    "operations",
    "reviewer",
    "senior_reviewer",
    "admin",
}


def create_employee_account(
    db: Session,
    employee_id: str,
    username: str,
    password: str,
    role: str,
) -> EmployeeAccountRecord:
    """
    Create and persist a new employee account.

    The plaintext password is immediately converted to a secure
    password hash and is never stored in the database.

    Account creation and its security audit event are committed
    together.
    """

    if not employee_id.strip():
        raise EmployeeAccountError(
            "Employee ID cannot be empty."
        )

    if not username.strip():
        raise EmployeeAccountError(
            "Username cannot be empty."
        )

    if not password:
        raise EmployeeAccountError(
            "Password cannot be empty."
        )

    if role not in VALID_ROLES:
        raise EmployeeAccountError(
            f"Invalid employee role '{role}'."
        )

    password_hash = hash_password(password)

    now = datetime.now(timezone.utc)

    record = EmployeeAccountRecord(
        employee_id=employee_id,
        username=username,
        password_hash=password_hash,
        role=role,
        is_active=True,
        created_at=now,
        updated_at=now,
    )

    try:
        db.add(record)
        db.flush()

        record_employee_security_event(
            db=db,
            employee_id=record.employee_id,
            action="account_created",
            success=True,
            details=(
                f"Employee account created with role "
                f"'{record.role}'."
            ),
            commit=False,
        )

        db.commit()
        db.refresh(record)

    except IntegrityError as exc:
        db.rollback()
        raise EmployeeAccountError(
            "Employee account could not be created because "
            "the employee ID or username already exists."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise EmployeeAccountError(
            "Employee account creation failed."
        ) from exc

    return record



def change_employee_password(
    db: Session,
    employee_id: str,
    current_password: str,
    new_password: str,
) -> EmployeeAccountRecord:
    """
    Change an employee's password.

    The current password must be verified before the new password
    is stored.

    The password hash change and security audit event are committed
    together.
    """

    if not employee_id.strip():
        raise EmployeeAccountError(
            "Employee ID cannot be empty."
        )

    if not current_password:
        raise EmployeeAccountError(
            "Current password cannot be empty."
        )

    if not new_password:
        raise EmployeeAccountError(
            "New password cannot be empty."
        )

    if current_password == new_password:
        raise EmployeeAccountError(
            "New password must be different from the current password."
        )

    record = get_employee_account(
        db=db,
        employee_id=employee_id,
    )

    if record is None:
        raise EmployeeAccountError(
            f"Employee '{employee_id}' was not found."
        )

    if not record.is_active:
        raise EmployeeAccountError(
            "Employee account is inactive."
        )

    if not verify_password(
        password=current_password,
        password_hash_value=record.password_hash,
    ):
        raise EmployeeAccountError(
            "Current password is incorrect."
        )

    record.password_hash = hash_password(new_password)
    record.updated_at = datetime.now(timezone.utc)

    try:
        db.flush()

        now = datetime.now(timezone.utc)

        db.execute(
            update(EmployeeSessionRecord)
            .where(
                EmployeeSessionRecord.employee_id
                == record.employee_id,
                EmployeeSessionRecord.is_active.is_(True),
                EmployeeSessionRecord.revoked_at.is_(None),
            )
            .values(
                is_active=False,
                revoked_at=now,
            )
        )
        record_employee_security_event(
            db=db,
            employee_id=record.employee_id,
            action="password_changed",
            success=True,
            details=(
                "Employee password changed successfully. "
                "All active employee sessions were revoked."
            ),
            commit=False,
        )
        

   

        db.commit()
        db.refresh(record)

    except Exception as exc:
        db.rollback()
        raise EmployeeAccountError(
            "Employee password change failed."
        ) from exc

    return record


def get_employee_account(
    db: Session,
    employee_id: str,
) -> EmployeeAccountRecord | None:
    """
    Retrieve an employee account by employee ID.
    """

    return (
        db.query(EmployeeAccountRecord)
        .filter(
            EmployeeAccountRecord.employee_id == employee_id
        )
        .first()
    )


def get_employee_account_by_username(
    db: Session,
    username: str,
) -> EmployeeAccountRecord | None:
    """
    Retrieve an employee account by username.
    """

    return (
        db.query(EmployeeAccountRecord)
        .filter(
            EmployeeAccountRecord.username == username
        )
        .first()
    )


def set_employee_active_status(
    db: Session,
    employee_id: str,
    is_active: bool,
) -> EmployeeAccountRecord:
    """
    Activate or deactivate an employee account.

    The account status change and its security audit event are
    committed together.
    """

    record = get_employee_account(
        db=db,
        employee_id=employee_id,
    )

    if record is None:
        raise EmployeeAccountError(
            f"Employee '{employee_id}' was not found."
        )

    action = (
        "account_activated"
        if is_active
        else "account_deactivated"
    )

    record.is_active = is_active
    record.updated_at = datetime.now(timezone.utc)

    try:
        db.flush()

        record_employee_security_event(
            db=db,
            employee_id=record.employee_id,
            action=action,
            success=True,
            details=(
                f"Employee account active status changed "
                f"to {is_active}."
            ),
            commit=False,
        )

        db.commit()
        db.refresh(record)

    except Exception as exc:
        db.rollback()
        raise EmployeeAccountError(
            "Employee account status update failed."
        ) from exc

    return record