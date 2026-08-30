from datetime import datetime, timezone

from backend.audit import get_exception_case_audit
from backend.repository import (
    save_exception_case,
    update_exception_case,
)
from backend.schemas import ExceptionCase


def create_case(db, case_id: str):
    now = datetime.now(timezone.utc)

    case = ExceptionCase(
        case_id=case_id,
        transaction_id=f"TXN-{case_id}",
        reconciliation_status="amount_mismatch",
        priority="high",
        requires_human_review=True,
        reason="Lifecycle audit test.",
        status="open",
        assigned_to=None,
        created_at=now,
        updated_at=now,
        resolved_at=None,
        resolution_notes=None,
    )

    return save_exception_case(
        db=db,
        exception_case=case,
    )


def test_case_creation_creates_audit_record():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_case(
            db=db,
            case_id="CASE-LIFECYCLE-AUDIT-001",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-LIFECYCLE-AUDIT-001",
        )

        assert len(history) == 1

        assert history[0].action == "case_created"
        assert history[0].previous_status is None
        assert history[0].new_status == "open"

    finally:
        db.close()


def test_status_change_creates_audit_record():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_case(
            db=db,
            case_id="CASE-LIFECYCLE-AUDIT-002",
        )

        update_exception_case(
            db=db,
            case_id="CASE-LIFECYCLE-AUDIT-002",
            status="assigned",
            assigned_to="reviewer-001",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-LIFECYCLE-AUDIT-002",
        )

        assert len(history) == 2

        assert history[1].action == "status_change"
        assert history[1].previous_status == "open"
        assert history[1].new_status == "assigned"
        assert history[1].assigned_to == "reviewer-001"

    finally:
        db.close()


def test_complete_case_lifecycle_creates_audit_history():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        case_id = "CASE-LIFECYCLE-AUDIT-003"

        create_case(
            db=db,
            case_id=case_id,
        )

        update_exception_case(
            db=db,
            case_id=case_id,
            status="assigned",
            assigned_to="reviewer-001",
        )

        update_exception_case(
            db=db,
            case_id=case_id,
            status="investigating",
        )

        update_exception_case(
            db=db,
            case_id=case_id,
            status="resolved",
            resolution_notes="Exception investigated and resolved.",
        )

        update_exception_case(
            db=db,
            case_id=case_id,
            status="closed",
        )

        history = get_exception_case_audit(
            db=db,
            case_id=case_id,
        )

        assert len(history) == 5

        statuses = [
            (record.previous_status, record.new_status)
            for record in history
        ]

        assert statuses == [
            (None, "open"),
            ("open", "assigned"),
            ("assigned", "investigating"),
            ("investigating", "resolved"),
            ("resolved", "closed"),
        ]

    finally:
        db.close()


def test_invalid_transition_creates_no_audit_record():
    from tests.conftest import TestSessionLocal
    from backend.repository import RepositoryError

    db = TestSessionLocal()

    try:
        case_id = "CASE-LIFECYCLE-AUDIT-004"

        create_case(
            db=db,
            case_id=case_id,
        )

        try:
            update_exception_case(
                db=db,
                case_id=case_id,
                status="closed",
            )
        except RepositoryError:
            pass
        else:
            raise AssertionError(
                "Expected RepositoryError for invalid transition."
            )

        history = get_exception_case_audit(
            db=db,
            case_id=case_id,
        )

        assert len(history) == 1
        assert history[0].action == "case_created"

    finally:
        db.close()