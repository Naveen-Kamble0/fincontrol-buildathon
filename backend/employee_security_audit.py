from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import EmployeeSecurityAuditRecord


class EmployeeSecurityAuditError(Exception):
    """Raised when an employee security audit operation fails."""


def record_employee_security_event(
    db: Session,
    employee_id: str,
    action: str,
    success: bool,
    details: str | None = None,
    *,
    commit: bool = True,
) -> EmployeeSecurityAuditRecord:
    """
    Record an employee security event.

    Security audit records describe security-related events.
    They do not modify the employee account itself.

    When commit=True, the event is committed immediately.

    When commit=False, the event is added to the current
    database transaction and the caller controls the commit.
    """

    if not employee_id.strip():
        raise EmployeeSecurityAuditError(
            "A non-empty employee ID is required."
        )

    if not action.strip():
        raise EmployeeSecurityAuditError(
            "A non-empty security audit action is required."
        )

    if details is not None and len(details) > 500:
        raise EmployeeSecurityAuditError(
            "Security audit details cannot exceed 500 characters."
        )

    record = EmployeeSecurityAuditRecord(
        employee_id=employee_id,
        action=action,
        success=success,
        details=details,
        changed_at=datetime.now(timezone.utc),
    )

    try:
        db.add(record)
        db.flush()

        if commit:
            db.commit()
            db.refresh(record)

    except Exception as exc:
        if commit:
            db.rollback()

        raise EmployeeSecurityAuditError(
            "Employee security audit persistence failed."
        ) from exc

    return record


def get_employee_security_audit(
    db: Session,
    employee_id: str,
) -> list[EmployeeSecurityAuditRecord]:
    """
    Retrieve the security audit history for an employee.

    Events are returned in chronological database order.
    """

    if not employee_id.strip():
        raise EmployeeSecurityAuditError(
            "A non-empty employee ID is required."
        )

    statement = (
        select(EmployeeSecurityAuditRecord)
        .where(
            EmployeeSecurityAuditRecord.employee_id == employee_id
        )
        .order_by(
            EmployeeSecurityAuditRecord.id
        )
    )

    return db.execute(statement).scalars().all()