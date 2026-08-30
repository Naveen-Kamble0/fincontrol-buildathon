from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import ExceptionCaseAuditRecord


class AuditError(Exception):
    """Raised when an audit operation fails."""


def record_exception_case_audit(
    db: Session,
    case_id: str,
    action: str,
    previous_status: str | None = None,
    new_status: str | None = None,
    assigned_to: str | None = None,
    actor_employee_id: str | None = None,
    resolution_notes: str | None = None,
    *,
    commit: bool = True,
) -> ExceptionCaseAuditRecord:
    """
    Create an immutable audit event for an exception case.

    When commit=True, this function commits the audit event.

    When commit=False, the audit event is added to the current
    database transaction and the caller controls the commit.
    """

    if not case_id.strip():
        raise AuditError("A non-empty case ID is required.")

    if not action.strip():
        raise AuditError("A non-empty audit action is required.")

    audit_record = ExceptionCaseAuditRecord(
        case_id=case_id,
        action=action,
        previous_status=previous_status,
        new_status=new_status,
        assigned_to=assigned_to,
        actor_employee_id=actor_employee_id,
        resolution_notes=resolution_notes,
        changed_at=datetime.now(timezone.utc),
    )

    try:
        db.add(audit_record)
        db.flush()

        if commit:
            db.commit()
            db.refresh(audit_record)

    except Exception as exc:
        if commit:
            db.rollback()

        raise AuditError(
            "Exception case audit persistence failed."
        ) from exc

    return audit_record


def get_exception_case_audit(
    db: Session,
    case_id: str,
) -> list[ExceptionCaseAuditRecord]:
    """
    Retrieve the complete audit history for an exception case.

    Events are returned in chronological database order.
    """

    statement = (
        select(ExceptionCaseAuditRecord)
        .where(
            ExceptionCaseAuditRecord.case_id == case_id
        )
        .order_by(
            ExceptionCaseAuditRecord.id
        )
    )

    return db.execute(statement).scalars().all()