from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from backend.models import SettlementRecordDB, TransactionRecord
from backend.repository import (
    RepositoryError,
    get_exception_case,
    get_exception_cases,
    get_settlement,
    get_transaction,
    save_exception_case,
    save_settlements,
    save_transactions,
    update_exception_case,
)
from backend.schemas import SettlementRecord, Transaction


def test_save_and_get_transaction():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        transaction = Transaction(
            transaction_id="TXN-TEST-001",
            merchant_id="MERCHANT-001",
            amount_minor=50000,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
            reference_id="REF-001",
        )

        count = save_transactions(
            db=db,
            transactions=[transaction],
            source="test",
        )

        assert count == 1

        stored = get_transaction(
            db=db,
            transaction_id="TXN-TEST-001",
        )

        assert stored is not None
        assert stored.transaction_id == "TXN-TEST-001"
        assert stored.merchant_id == "MERCHANT-001"
        assert stored.amount_minor == 50000
        assert stored.currency == "INR"
        assert stored.source == "test"

    finally:
        db.close()


def test_save_and_get_settlement():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        settlement = SettlementRecord(
            settlement_id="SET-TEST-001",
            transaction_id="TXN-TEST-002",
            settled_amount_minor=75000,
            currency="INR",
            settlement_status="settled",
            settled_at=datetime.now(timezone.utc),
        )

        count = save_settlements(
            db=db,
            settlements=[settlement],
            source="test",
        )

        assert count == 1

        stored = get_settlement(
            db=db,
            settlement_id="SET-TEST-001",
        )

        assert stored is not None
        assert stored.settlement_id == "SET-TEST-001"
        assert stored.transaction_id == "TXN-TEST-002"
        assert stored.settled_amount_minor == 75000
        assert stored.currency == "INR"
        assert stored.source == "test"

    finally:
        db.close()


def test_duplicate_transaction_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        first = Transaction(
            transaction_id="TXN-DUPLICATE-001",
            merchant_id="MERCHANT-001",
            amount_minor=10000,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
        )

        save_transactions(
            db=db,
            transactions=[first],
            source="test",
        )

        duplicate = Transaction(
            transaction_id="TXN-DUPLICATE-001",
            merchant_id="MERCHANT-002",
            amount_minor=20000,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
        )

        with pytest.raises(RepositoryError):
            save_transactions(
                db=db,
                transactions=[duplicate],
                source="test",
            )

        stored = get_transaction(
            db=db,
            transaction_id="TXN-DUPLICATE-001",
        )

        assert stored is not None
        assert stored.merchant_id == "MERCHANT-001"
        assert stored.amount_minor == 10000

    finally:
        db.close()


def test_empty_source_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        transaction = Transaction(
            transaction_id="TXN-SOURCE-001",
            merchant_id="MERCHANT-001",
            amount_minor=10000,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
        )

        with pytest.raises(RepositoryError):
            save_transactions(
                db=db,
                transactions=[transaction],
                source="   ",
            )

    finally:
        db.close()



def test_save_exception_case():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        from datetime import datetime, timezone

        
        from backend.schemas import ExceptionCase

        now = datetime.now(timezone.utc)

        exception_case = ExceptionCase(
            case_id="CASE-TEST-001",
            transaction_id="TXN-EXCEPTION-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="The settled amount differs from the internal transaction.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        stored = save_exception_case(
            db=db,
            exception_case=exception_case,
        )

        assert stored is not None
        assert stored.case_id == "CASE-TEST-001"
        assert stored.transaction_id == "TXN-EXCEPTION-001"
        assert stored.reconciliation_status == "amount_mismatch"
        assert stored.priority == "high"
        assert stored.requires_human_review is True
        assert stored.status == "open"
        retrieved = get_exception_case(
            db=db,
            case_id="CASE-TEST-001",
        )

        assert retrieved is not None
        assert retrieved.case_id == "CASE-TEST-001"
        assert retrieved.transaction_id == "TXN-EXCEPTION-001"
        assert retrieved.status == "open"
        exception_cases = get_exception_cases(
            db=db,
        )

        assert len(exception_cases) >= 1
        assert any(
            case.case_id == "CASE-TEST-001"
            for case in exception_cases
        )

    finally:
        db.close()
def test_update_exception_case_assignment():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        from datetime import datetime, timezone

        from backend.schemas import ExceptionCase

        now = datetime.now(timezone.utc)

        exception_case = ExceptionCase(
            case_id="CASE-UPDATE-001",
            transaction_id="TXN-UPDATE-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="The settled amount differs from the internal transaction.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=exception_case,
        )

        updated = update_exception_case(
            db=db,
            case_id="CASE-UPDATE-001",
            status="assigned",
            assigned_to="reviewer-001",
        )

        assert updated is not None
        assert updated.case_id == "CASE-UPDATE-001"
        assert updated.status == "assigned"
        assert updated.assigned_to == "reviewer-001"
        assert updated.transaction_id == "TXN-UPDATE-001"
        assert updated.priority == "high"
        assert updated.requires_human_review is True
        assert updated.updated_at >= now

        retrieved = get_exception_case(
            db=db,
            case_id="CASE-UPDATE-001",
        )

        assert retrieved is not None
        assert retrieved.status == "assigned"
        assert retrieved.assigned_to == "reviewer-001"

    finally:
        db.close()

def test_update_exception_case_resolution():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        from datetime import datetime, timezone

        from backend.schemas import ExceptionCase

        now = datetime.now(timezone.utc)

        exception_case = ExceptionCase(
            case_id="CASE-RESOLVE-001",
            transaction_id="TXN-RESOLVE-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="The settled amount differs from the internal transaction.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=exception_case,
        )

        updated = update_exception_case(
            db=db,
            case_id="CASE-RESOLVE-001",
            status="resolved",
            assigned_to="reviewer-001",
            resolution_notes="Amount mismatch investigated and resolved.",
        )

        assert updated is not None
        assert updated.case_id == "CASE-RESOLVE-001"
        assert updated.status == "resolved"
        assert updated.assigned_to == "reviewer-001"
        assert updated.resolution_notes == (
            "Amount mismatch investigated and resolved."
        )
        assert updated.resolved_at is not None
        assert updated.updated_at is not None
        assert updated.resolved_at == updated.updated_at

        retrieved = get_exception_case(
            db=db,
            case_id="CASE-RESOLVE-001",
        )

        assert retrieved is not None
        assert retrieved.status == "resolved"
        assert retrieved.assigned_to == "reviewer-001"
        assert retrieved.resolution_notes == (
            "Amount mismatch investigated and resolved."
        )
        assert retrieved.resolved_at is not None

    finally:
        db.close()

def test_exception_case_lifecycle_allows_valid_transitions():
    from tests.conftest import TestSessionLocal
    from backend.schemas import ExceptionCase

    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        exception_case = ExceptionCase(
            case_id="CASE-LIFECYCLE-001",
            transaction_id="TXN-LIFECYCLE-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Test lifecycle.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
        )

        save_exception_case(
            db=db,
            exception_case=exception_case,
        )

        updated = update_exception_case(
            db=db,
            case_id="CASE-LIFECYCLE-001",
            status="assigned",
            assigned_to="reviewer-001",
        )

        assert updated.status == "assigned"

        updated = update_exception_case(
            db=db,
            case_id="CASE-LIFECYCLE-001",
            status="investigating",
        )

        assert updated.status == "investigating"

        updated = update_exception_case(
            db=db,
            case_id="CASE-LIFECYCLE-001",
            status="resolved",
            resolution_notes="Investigation completed.",
        )

        assert updated.status == "resolved"
        assert updated.resolved_at is not None

        updated = update_exception_case(
            db=db,
            case_id="CASE-LIFECYCLE-001",
            status="closed",
        )

        assert updated.status == "closed"

    finally:
        db.close()


def test_exception_case_lifecycle_rejects_invalid_transition():
    from tests.conftest import TestSessionLocal
    from backend.schemas import ExceptionCase

    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        exception_case = ExceptionCase(
            case_id="CASE-LIFECYCLE-002",
            transaction_id="TXN-LIFECYCLE-002",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Test invalid lifecycle.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
        )

        save_exception_case(
            db=db,
            exception_case=exception_case,
        )

        with pytest.raises(RepositoryError):
            update_exception_case(
                db=db,
                case_id="CASE-LIFECYCLE-002",
                status="closed",
            )

    finally:
        db.close()