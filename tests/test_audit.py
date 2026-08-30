from backend.audit import (
    AuditError,
    get_exception_case_audit,
    record_exception_case_audit,
)


def test_record_exception_case_audit():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        record = record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-001",
            action="status_change",
            previous_status="open",
            new_status="assigned",
            assigned_to="reviewer-001",
        )

        assert record is not None
        assert record.case_id == "CASE-AUDIT-001"
        assert record.action == "status_change"
        assert record.previous_status == "open"
        assert record.new_status == "assigned"
        assert record.assigned_to == "reviewer-001"
        assert record.changed_at is not None

    finally:
        db.close()


def test_get_exception_case_audit_returns_history():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-002",
            action="status_change",
            previous_status="open",
            new_status="assigned",
        )

        record_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-002",
            action="status_change",
            previous_status="assigned",
            new_status="investigating",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-002",
        )

        assert len(history) == 2

        assert history[0].previous_status == "open"
        assert history[0].new_status == "assigned"

        assert history[1].previous_status == "assigned"
        assert history[1].new_status == "investigating"

    finally:
        db.close()


def test_audit_requires_case_id():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        try:
            record_exception_case_audit(
                db=db,
                case_id="   ",
                action="status_change",
            )
        except AuditError:
            pass
        else:
            raise AssertionError(
                "Expected AuditError for empty case ID."
            )

    finally:
        db.close()


def test_audit_requires_action():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        try:
            record_exception_case_audit(
                db=db,
                case_id="CASE-AUDIT-003",
                action="   ",
            )
        except AuditError:
            pass
        else:
            raise AssertionError(
                "Expected AuditError for empty audit action."
            )

    finally:
        db.close()

def test_case_creation_creates_audit_record():
    from datetime import datetime, timezone

    from backend.repository import save_exception_case
    from backend.schemas import ExceptionCase
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        case = ExceptionCase(
            case_id="CASE-AUDIT-CREATE-001",
            transaction_id="TXN-AUDIT-CREATE-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Test case creation audit.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=case,
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-CREATE-001",
        )

        assert len(history) == 1
        assert history[0].action == "case_created"
        assert history[0].previous_status is None
        assert history[0].new_status == "open"

    finally:
        db.close()

def test_status_change_creates_audit_record():
    from datetime import datetime, timezone

    from backend.repository import save_exception_case, update_exception_case
    from backend.schemas import ExceptionCase
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        case = ExceptionCase(
            case_id="CASE-AUDIT-STATUS-001",
            transaction_id="TXN-AUDIT-STATUS-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Test status audit.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=case,
        )

        update_exception_case(
            db=db,
            case_id="CASE-AUDIT-STATUS-001",
            status="assigned",
            assigned_to="reviewer-001",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-STATUS-001",
        )

        assert len(history) == 2

        assert history[0].action == "case_created"

        assert history[1].action == "status_change"
        assert history[1].previous_status == "open"
        assert history[1].new_status == "assigned"
        assert history[1].assigned_to == "reviewer-001"

    finally:
        db.close()


def test_invalid_status_transition_creates_no_audit_record():
    from datetime import datetime, timezone

    from backend.repository import (
        RepositoryError,
        save_exception_case,
        update_exception_case,
    )
    from backend.schemas import ExceptionCase
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        case = ExceptionCase(
            case_id="CASE-AUDIT-INVALID-001",
            transaction_id="TXN-AUDIT-INVALID-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Test invalid transition audit.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=case,
        )

        try:
            update_exception_case(
                db=db,
                case_id="CASE-AUDIT-INVALID-001",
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
            case_id="CASE-AUDIT-INVALID-001",
        )

        assert len(history) == 1
        assert history[0].action == "case_created"

    finally:
        db.close()


def test_complete_exception_case_lifecycle_is_audited():
    from datetime import datetime, timezone

    from backend.repository import save_exception_case, update_exception_case
    from backend.schemas import ExceptionCase
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        case = ExceptionCase(
            case_id="CASE-AUDIT-LIFECYCLE-001",
            transaction_id="TXN-AUDIT-LIFECYCLE-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Test complete lifecycle.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=case,
        )

        update_exception_case(
            db=db,
            case_id="CASE-AUDIT-LIFECYCLE-001",
            status="assigned",
            assigned_to="reviewer-001",
        )

        update_exception_case(
            db=db,
            case_id="CASE-AUDIT-LIFECYCLE-001",
            status="investigating",
        )

        update_exception_case(
            db=db,
            case_id="CASE-AUDIT-LIFECYCLE-001",
            status="resolved",
            resolution_notes="Investigation completed.",
        )

        update_exception_case(
            db=db,
            case_id="CASE-AUDIT-LIFECYCLE-001",
            status="closed",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-AUDIT-LIFECYCLE-001",
        )

        assert len(history) == 5

        assert history[0].action == "case_created"

        assert history[1].previous_status == "open"
        assert history[1].new_status == "assigned"

        assert history[2].previous_status == "assigned"
        assert history[2].new_status == "investigating"

        assert history[3].previous_status == "investigating"
        assert history[3].new_status == "resolved"
        assert history[3].resolution_notes == (
            "Investigation completed."
        )

        assert history[4].previous_status == "resolved"
        assert history[4].new_status == "closed"

    finally:
        db.close()