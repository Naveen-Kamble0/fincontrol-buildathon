from datetime import datetime, timedelta, timezone
import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.identity import EmployeeIdentity
from backend.models import EmployeeSessionRecord
from backend.employee_security_audit import (
    record_employee_security_event,
)

class SessionError(Exception):
    """Raised when an employee session operation fails."""


DEFAULT_SESSION_MINUTES = 30


def _hash_token(token: str) -> str:
    """
    Hash a session token before database storage.

    The raw token is never stored in the database.
    """

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_employee_session(
    db: Session,
    identity: EmployeeIdentity,
    duration_minutes: int = DEFAULT_SESSION_MINUTES,
) -> str:
    """
    Create a new authenticated employee session.

    Returns the raw session token to the caller.

    Only the SHA-256 token hash is persisted.
    """

    if duration_minutes <= 0:
        raise SessionError(
            "Session duration must be greater than zero."
        )

    if not identity.employee_id.strip():
        raise SessionError(
            "Employee identity must contain an employee ID."
        )

    raw_token = secrets.token_urlsafe(48)

    session_id = (
        f"SES-{secrets.token_urlsafe(16)}"
    )

    now = datetime.now(timezone.utc)

    record = EmployeeSessionRecord(
        session_id=session_id,
        employee_id=identity.employee_id,
        token_hash=_hash_token(raw_token),
        created_at=now,
        expires_at=now + timedelta(
            minutes=duration_minutes
        ),
        revoked_at=None,
        is_active=True,
    )

    try:
        db.add(record)
        db.flush()

        record_employee_security_event(
            db=db,
            employee_id=identity.employee_id,
            action="session_created",
            success=True,
            details="Employee session created successfully.",
            commit=False,
        )

        db.commit()

    except Exception as exc:
        db.rollback()
        raise SessionError(
            "Employee session creation failed."
        ) from exc

    return raw_token


def get_active_session(
    db: Session,
    token: str,
) -> EmployeeSessionRecord | None:
    """
    Retrieve an active, non-expired session using a raw token.
    """

    if not token:
        return None

    token_hash = _hash_token(token)

    statement = (
        select(EmployeeSessionRecord)
        .where(
            EmployeeSessionRecord.token_hash
            == token_hash,
            EmployeeSessionRecord.is_active.is_(True),
            EmployeeSessionRecord.revoked_at.is_(None),
        )
    )

    record = db.execute(
        statement
    ).scalar_one_or_none()

    if record is None:
        return None

    now = datetime.now(timezone.utc)

    if record.expires_at <= now:
        record.is_active = False
        record.revoked_at = now

        try:
            db.flush()

            record_employee_security_event(
                db=db,
                employee_id=record.employee_id,
                action="session_expired",
                success=True,
                details="Employee session expired.",
                commit=False,
            )

            db.commit()

        except Exception as exc:
            db.rollback()
            raise SessionError(
                "Employee session expiration handling failed."
            ) from exc

        return None

    return record


def authenticate_session(
    db: Session,
    token: str,
) -> EmployeeIdentity:
    """
    Authenticate a session token and reconstruct EmployeeIdentity.
    """

    record = get_active_session(
        db=db,
        token=token,
    )

    if record is None:
        raise SessionError(
            "Invalid or expired employee session."
        )

    return EmployeeIdentity(
        employee_id=record.employee_id,
        role=_get_employee_role(
            db=db,
            employee_id=record.employee_id,
        ),
    )


def _get_employee_role(
    db: Session,
    employee_id: str,
) -> str:
    """
    Retrieve the current role for an employee.

    The role is read from the employee account rather than
    being stored as trusted client-provided data in the session.
    """

    from backend.employee_account import (
        get_employee_account,
    )

    account = get_employee_account(
        db=db,
        employee_id=employee_id,
    )

    if account is None:
        raise SessionError(
            "Employee account was not found."
        )

    if not account.is_active:
        raise SessionError(
            "Employee account is inactive."
        )

    return account.role


def revoke_employee_session(
    db: Session,
    token: str,
) -> None:
    """
    Revoke an active employee session.

    Revocation makes the token unusable immediately.
    """

    record = get_active_session(
        db=db,
        token=token,
    )

    if record is None:
        raise SessionError(
            "Invalid or expired employee session."
        )

    record.is_active = False
    record.revoked_at = datetime.now(timezone.utc)

    try:
        db.flush()

        record_employee_security_event(
            db=db,
            employee_id=record.employee_id,
            action="session_revoked",
            success=True,
            details="Employee session revoked successfully.",
            commit=False,
        )

        db.commit()

    except Exception as exc:
        db.rollback()
        raise SessionError(
            "Employee session revocation failed."
        ) from exc