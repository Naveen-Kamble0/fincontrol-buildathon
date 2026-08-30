from datetime import datetime, timezone

from backend.audit import (
    get_exception_case_audit,
    record_exception_case_audit,
)
from backend.models import ExceptionCaseAuditRecord


def test_audit_history_is_append_only():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-INTEGRITY-001",
            action="case_created",
            previous_status=None,
            new_status="open",
        )

        record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-INTEGRITY-001",
            action="status_change",
            previous_status="open",
            new_status="assigned",
            assigned_to="reviewer-001",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-INTEGRITY-001",
        )

        assert len(history) == 2

        assert history[0].new_status == "open"
        assert history[1].previous_status == "open"
        assert history[1].new_status == "assigned"

    finally:
        db.close()


def test_audit_record_contains_original_timestamp():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        before = datetime.now(timezone.utc)

        record = record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-INTEGRITY-002",
            action="status_change",
            previous_status="open",
            new_status="assigned",
        )

        after = datetime.now(timezone.utc)

        assert record.changed_at is not None
        assert before <= record.changed_at <= after

    finally:
        db.close()


def test_audit_record_is_persisted_independently():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        record = record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-INTEGRITY-003",
            action="status_change",
            previous_status="assigned",
            new_status="investigating",
        )

        record_id = record.id

        db.expire_all()

        retrieved = db.get(
            ExceptionCaseAuditRecord,
            record_id,
        )

        assert retrieved is not None
        assert retrieved.id == record_id
        assert retrieved.case_id == "CASE-AUDIT-INTEGRITY-003"
        assert retrieved.action == "status_change"
        assert retrieved.previous_status == "assigned"
        assert retrieved.new_status == "investigating"

    finally:
        db.close()