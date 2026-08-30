from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.audit import AuditError, record_exception_case_audit
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from backend.models import (
    EmployeeInvitationRecord,
    ExceptionCaseAuditRecord,
    ExceptionCaseRecord,
    SettlementRecordDB,
    TransactionRecord,
    RazorpayEmployeeProfileRecord,
)
from backend.schemas import (
    ExceptionCase,
    SettlementRecord,
    Transaction,
)


class RepositoryError(Exception):
    """Raised when a database persistence operation fails."""


def save_transactions(
    db: Session,
    transactions: list[Transaction],
    source: str,
) -> int:
    """
    Persist validated transaction records.

    Returns the number of records successfully stored.
    """

    if not source.strip():
        raise RepositoryError("A non-empty source is required.")

    records = [
        TransactionRecord(
            transaction_id=transaction.transaction_id,
            merchant_id=transaction.merchant_id,
            amount_minor=transaction.amount_minor,
            currency=transaction.currency,
            transaction_type=transaction.transaction_type,
            status=transaction.status,
            occurred_at=transaction.occurred_at,
            reference_id=transaction.reference_id,
            source=source,
        )
        for transaction in transactions
    ]

    try:
        db.add_all(records)
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise RepositoryError(
            "Transaction persistence failed because one or more "
            "records violate a database constraint."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Transaction persistence failed."
        ) from exc

    return len(records)


def save_settlements(
    db: Session,
    settlements: list[SettlementRecord],
    source: str,
) -> int:
    """
    Persist validated settlement records.

    Returns the number of records successfully stored.
    """

    if not source.strip():
        raise RepositoryError("A non-empty source is required.")

    records = [
        SettlementRecordDB(
            settlement_id=settlement.settlement_id,
            transaction_id=settlement.transaction_id,
            settled_amount_minor=settlement.settled_amount_minor,
            currency=settlement.currency,
            settlement_status=settlement.settlement_status,
            settled_at=settlement.settled_at,
            source=source,
        )
        for settlement in settlements
    ]

    try:
        db.add_all(records)
        db.commit()

    except IntegrityError as exc:
        db.rollback()
        raise RepositoryError(
            "Settlement persistence failed because one or more "
            "records violate a database constraint."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Settlement persistence failed."
        ) from exc

    return len(records)

def save_exception_case(
    db: Session,
    exception_case: ExceptionCase,
) -> ExceptionCaseRecord:
    """
    Persist a validated exception case and create its audit record.

    Case creation and audit creation occur in the same transaction.
    """

    record = ExceptionCaseRecord(
        case_id=exception_case.case_id,
        transaction_id=exception_case.transaction_id,
        reconciliation_status=exception_case.reconciliation_status,
        priority=exception_case.priority,
        requires_human_review=exception_case.requires_human_review,
        reason=exception_case.reason,
        status=exception_case.status,
        assigned_to=exception_case.assigned_to,
        created_at=exception_case.created_at,
        updated_at=exception_case.updated_at,
        resolved_at=exception_case.resolved_at,
        resolution_notes=exception_case.resolution_notes,
    )

    try:
        db.add(record)
        db.flush()

        record_exception_case_audit(
            db=db,
            case_id=record.case_id,
            action="case_created",
            previous_status=None,
            new_status=record.status,
            assigned_to=record.assigned_to,
            resolution_notes=record.resolution_notes,
            commit=False,
        )

        db.commit()
        db.refresh(record)

    except (IntegrityError, AuditError) as exc:
        db.rollback()
        raise RepositoryError(
            "Exception case persistence failed because the "
            "case and its audit record could not be persisted."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Exception case persistence failed."
        ) from exc

    return record


def get_transaction(
    db: Session,
    transaction_id: str,
) -> TransactionRecord | None:
    """Retrieve one transaction by its external transaction ID."""

    statement = select(TransactionRecord).where(
        TransactionRecord.transaction_id == transaction_id
    )

    return db.execute(statement).scalar_one_or_none()


def get_settlement(
    db: Session,
    settlement_id: str,
) -> SettlementRecordDB | None:
    """Retrieve one settlement by its external settlement ID."""

    statement = select(SettlementRecordDB).where(
        SettlementRecordDB.settlement_id == settlement_id
    )

    return db.execute(statement).scalar_one_or_none()
def get_exception_case(
    db: Session,
    case_id: str,
) -> ExceptionCaseRecord | None:
    """Retrieve one exception case by its case ID."""

    statement = select(ExceptionCaseRecord).where(
        ExceptionCaseRecord.case_id == case_id
    )

    return db.execute(statement).scalar_one_or_none()


def get_exception_cases(
    db: Session,
) -> list[ExceptionCaseRecord]:
    """Retrieve all exception cases ordered by database ID."""

    statement = select(ExceptionCaseRecord).order_by(
        ExceptionCaseRecord.id
    )

    return db.execute(statement).scalars().all()

def update_exception_case(
    db: Session,
    case_id: str,
    status: str | None = None,
    assigned_to: str | None = None,
    resolution_notes: str | None = None,
    allow_direct_close: bool = False,
    actor_employee_id: str | None = None,
) -> ExceptionCaseRecord:
    """
    Update operational fields of an exception case.

    Core reconciliation facts remain immutable.

    Valid lifecycle:

        open -> assigned
        assigned -> investigating
        investigating -> resolved
        resolved -> closed
    """

    statement = select(ExceptionCaseRecord).where(
        ExceptionCaseRecord.case_id == case_id
    )

    record = db.execute(statement).scalar_one_or_none()

    if record is None:
        raise RepositoryError(
            f"Exception case '{case_id}' was not found."
        )

    current_status = record.status

    allowed_transitions = {
    "open": {"assigned", "investigating", "resolved"},
    "assigned": {"investigating", "resolved"},
    "investigating": {"resolved", "escalated"},
    "escalated": {"investigating", "resolved"},
    "resolved": {"closed"},
    "closed": set(),
}

    if status is not None and status != current_status:
        allowed_next_statuses = allowed_transitions.get(
        current_status,
        set(),
    )

    if (
        status == "closed"
        and current_status == "open"
        and allow_direct_close
    ):
        pass
    elif status not in allowed_next_statuses:
        raise RepositoryError(
            f"Invalid exception case transition: "
            f"{current_status} -> {status}."
        )

    new_status = (
        status
        if status is not None
        else current_status
    )

    if status is not None:
        record.status = status

    if assigned_to is not None:
        record.assigned_to = assigned_to

    if resolution_notes is not None:
        record.resolution_notes = resolution_notes

    now = datetime.now(timezone.utc)
    record.updated_at = now

    if new_status == "resolved" and current_status != "resolved":
        record.resolved_at = now

    if new_status != "resolved" and new_status != "closed":
        if current_status == "resolved":
            record.resolved_at = None

    try:
        db.flush()

        if (
            new_status != current_status
            or assigned_to is not None
            or resolution_notes is not None
        ):
            action = (
                "status_change"
                if new_status != current_status
                else "case_update"
            )

            record_exception_case_audit(
    db=db,
    case_id=record.case_id,
    action=action,
    previous_status=current_status,
    new_status=new_status,
    assigned_to=record.assigned_to,
    actor_employee_id=actor_employee_id,
    resolution_notes=record.resolution_notes,
    commit=False,
)

        db.commit()
        db.refresh(record)

    except AuditError as exc:
        db.rollback()
        raise RepositoryError(
            "Exception case update failed because the "
            "audit record could not be persisted."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Exception case update failed."
        ) from exc

    return record

def get_active_exception_case(
    db: Session,
    transaction_id: str,
    reconciliation_status: str,
) -> ExceptionCaseRecord | None:
    """
    Retrieve an existing active exception case for a transaction
    and reconciliation status.

    Resolved and closed cases are not considered active.
    """

    statement = (
        select(ExceptionCaseRecord)
        .where(
            ExceptionCaseRecord.transaction_id == transaction_id,
            ExceptionCaseRecord.reconciliation_status
            == reconciliation_status,
            ExceptionCaseRecord.status.in_(
                ["open", "assigned", "investigating"]
            ),
        )
        .order_by(ExceptionCaseRecord.id)
    )

    return db.execute(statement).scalars().first()




def get_transactions(db: Session) -> list[Transaction]:
    """Retrieve all stored transactions."""

    statement = select(TransactionRecord).order_by(
        TransactionRecord.id
    )

    records = db.execute(statement).scalars().all()

    return [
        Transaction(
            transaction_id=record.transaction_id,
            merchant_id=record.merchant_id,
            amount_minor=record.amount_minor,
            currency=record.currency,
            transaction_type=record.transaction_type,
            status=record.status,
            occurred_at=record.occurred_at,
            reference_id=record.reference_id,
        )
        for record in records
    ]


def get_settlements(db: Session) -> list[SettlementRecord]:
    """Retrieve all stored settlement records."""

    statement = select(SettlementRecordDB).order_by(
        SettlementRecordDB.id
    )

    records = db.execute(statement).scalars().all()

    return [
        SettlementRecord(
            settlement_id=record.settlement_id,
            transaction_id=record.transaction_id,
            settled_amount_minor=record.settled_amount_minor,
            currency=record.currency,
            settlement_status=record.settlement_status,
            settled_at=record.settled_at,
        )
        for record in records
    ]

def create_razorpay_employee_profile(
    db: Session,
    employee_id: str,
    razorpay_employee_id: str,
    full_name: str,
    corporate_email: str,
    role: str,
    department: str | None = None,
    designation: str | None = None,
) -> RazorpayEmployeeProfileRecord:
    """
    Create and persist a Razorpay employee profile.
    """

    if not employee_id.strip():
        raise RepositoryError("Employee ID is required.")

    if not razorpay_employee_id.strip():
        raise RepositoryError(
            "Razorpay employee ID is required."
        )

    if not full_name.strip():
        raise RepositoryError("Full name is required.")

    if not corporate_email.strip():
        raise RepositoryError(
            "Corporate email is required."
        )

    record = RazorpayEmployeeProfileRecord(
        employee_id=employee_id,
        razorpay_employee_id=razorpay_employee_id,
        full_name=full_name,
        corporate_email=corporate_email,
        department=department,
        designation=designation,
        role=role,
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

    except IntegrityError as exc:
        db.rollback()
        raise RepositoryError(
            "Razorpay employee profile could not be created "
            "because the employee ID, Razorpay employee ID, "
            "or corporate email already exists."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Razorpay employee profile creation failed."
        ) from exc

    return record


def get_razorpay_employee_profile(
    db: Session,
    employee_id: str,
) -> RazorpayEmployeeProfileRecord | None:
    """
    Retrieve a Razorpay employee profile by FinControl employee ID.
    """

    statement = select(
        RazorpayEmployeeProfileRecord
    ).where(
        RazorpayEmployeeProfileRecord.employee_id
        == employee_id
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


def get_razorpay_employee_profiles(
    db: Session,
) -> list[RazorpayEmployeeProfileRecord]:
    """
    Retrieve all Razorpay employee profiles.
    """

    statement = select(
        RazorpayEmployeeProfileRecord
    ).order_by(
        RazorpayEmployeeProfileRecord.id
    )

    return db.execute(
        statement
    ).scalars().all()

INVITATION_EXPIRY_HOURS = 24


def create_employee_invitation(
    db: Session,
    employee_id: str,
) -> tuple[EmployeeInvitationRecord, str]:
    """
    Create a secure, single-use employee invitation.

    The raw invitation token is returned to the caller but is
    never stored in the database. Only its SHA-256 hash is stored.
    """

    if not employee_id.strip():
        raise RepositoryError(
            "Employee ID is required."
        )
    
    

    raw_token = secrets.token_urlsafe(48)

    token_hash = hashlib.sha256(
        raw_token.encode("utf-8")
    ).hexdigest()

    now = datetime.now(timezone.utc)

    record = EmployeeInvitationRecord(
        employee_id=employee_id,
        token_hash=token_hash,
        expires_at=now + timedelta(
            hours=INVITATION_EXPIRY_HOURS
        ),
        used_at=None,
        created_at=now,
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

    except IntegrityError as exc:
        db.rollback()
        raise RepositoryError(
            "An invitation already exists for this employee."
        ) from exc

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Employee invitation creation failed."
        ) from exc

    return record, raw_token


def get_employee_invitation(
    db: Session,
    token: str,
) -> EmployeeInvitationRecord | None:
    """
    Retrieve an unused, non-expired invitation using its
    raw invitation token.
    """

    if not token:
        return None

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    statement = select(
        EmployeeInvitationRecord
    ).where(
        EmployeeInvitationRecord.token_hash
        == token_hash
    )

    record = db.execute(
        statement
    ).scalar_one_or_none()

    if record is None:
        return None

    now = datetime.now(timezone.utc)

    if record.used_at is not None:
        return None

    if record.expires_at <= now:
        return None

    return record


def mark_employee_invitation_used(
    db: Session,
    invitation: EmployeeInvitationRecord,
) -> None:
    """
    Mark an employee invitation as permanently used.
    """

    if invitation.used_at is not None:
        raise RepositoryError(
            "Employee invitation has already been used."
        )

    invitation.used_at = datetime.now(timezone.utc)

    try:
        db.commit()

    except Exception as exc:
        db.rollback()
        raise RepositoryError(
            "Employee invitation could not be marked as used."
        ) from exc

