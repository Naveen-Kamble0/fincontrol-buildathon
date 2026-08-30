from datetime import datetime, timezone

from backend.exception_workflow import persist_exception_cases
from backend.reconciliation import ReconciliationResult


def make_result(
    status: str,
) -> ReconciliationResult:
    return ReconciliationResult(
        transaction_id="TXN-WORKFLOW-001",
        status=status,
        expected_amount_minor=150000,
        settled_amount_minor=149000,
        expected_currency="INR",
        settled_currency="INR",
        explanation="Test reconciliation result.",
    )


def test_persist_exception_cases_skips_matched_results():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        results = [
            make_result("matched"),
        ]

        count = persist_exception_cases(
            db=db,
            results=results,
        )

        assert count == 0

    finally:
        db.close()


def test_persist_exception_cases_creates_exception_case():
    from tests.conftest import TestSessionLocal
    from backend.repository import get_exception_cases

    db = TestSessionLocal()

    try:
        results = [
            make_result("amount_mismatch"),
        ]

        count = persist_exception_cases(
            db=db,
            results=results,
        )

        assert count == 1

        cases = get_exception_cases(db=db)

        assert any(
            case.transaction_id == "TXN-WORKFLOW-001"
            and case.reconciliation_status == "amount_mismatch"
            and case.priority == "high"
            and case.requires_human_review is True
            for case in cases
        )

    finally:
        db.close()


def test_persist_exception_cases_creates_multiple_cases():
    from tests.conftest import TestSessionLocal
    from backend.repository import get_exception_cases

    db = TestSessionLocal()

    try:
        results = [
            ReconciliationResult(
                transaction_id="TXN-WORKFLOW-002",
                status="amount_mismatch",
                expected_amount_minor=150000,
                settled_amount_minor=149000,
                expected_currency="INR",
                settled_currency="INR",
                explanation="Amount mismatch.",
            ),
            ReconciliationResult(
                transaction_id="TXN-WORKFLOW-003",
                status="currency_mismatch",
                expected_amount_minor=150000,
                settled_amount_minor=150000,
                expected_currency="INR",
                settled_currency="USD",
                explanation="Currency mismatch.",
            ),
            ReconciliationResult(
                transaction_id="TXN-WORKFLOW-004",
                status="matched",
                expected_amount_minor=150000,
                settled_amount_minor=150000,
                expected_currency="INR",
                settled_currency="INR",
                explanation="Matched.",
            ),
        ]

        count = persist_exception_cases(
            db=db,
            results=results,
        )

        assert count == 2

        cases = get_exception_cases(db=db)

        transaction_ids = {
            case.transaction_id
            for case in cases
        }

        assert "TXN-WORKFLOW-002" in transaction_ids
        assert "TXN-WORKFLOW-003" in transaction_ids
        assert "TXN-WORKFLOW-004" not in transaction_ids

    finally:
        db.close()

def test_persist_exception_cases_does_not_duplicate_active_case():
    from tests.conftest import TestSessionLocal
    from backend.repository import get_exception_cases

    db = TestSessionLocal()

    try:
        results = [
    ReconciliationResult(
        transaction_id="TXN-WORKFLOW-DUPLICATE-001",
        status="amount_mismatch",
        expected_amount_minor=150000,
        settled_amount_minor=149000,
        expected_currency="INR",
        settled_currency="INR",
        explanation="Test reconciliation result.",
    ),
]

        first_count = persist_exception_cases(
            db=db,
            results=results,
        )

        second_count = persist_exception_cases(
            db=db,
            results=results,
        )

        assert first_count == 1
        assert second_count == 0

        cases = get_exception_cases(db)

        matching_cases = [
            case
            for case in cases
            if case.transaction_id == "TXN-WORKFLOW-DUPLICATE-001"
            and case.reconciliation_status == "amount_mismatch"
        ]

        assert len(matching_cases) == 1

    finally:
        db.close()

def test_resolved_exception_can_create_new_case():
    from tests.conftest import TestSessionLocal
    from backend.repository import (
        get_exception_cases,
        update_exception_case,
    )

    db = TestSessionLocal()

    try:
        results = [
            make_result("currency_mismatch"),
        ]

        first_count = persist_exception_cases(
            db=db,
            results=results,
        )

        assert first_count == 1

        cases = get_exception_cases(db)

        first_case = next(
            case
            for case in cases
            if case.transaction_id == "TXN-WORKFLOW-001"
            and case.reconciliation_status == "currency_mismatch"
        )

        update_exception_case(
            db=db,
            case_id=first_case.case_id,
            status="resolved",
        )

        second_count = persist_exception_cases(
            db=db,
            results=results,
        )

        assert second_count == 1

        cases = get_exception_cases(db)

        matching_cases = [
            case
            for case in cases
            if case.transaction_id == "TXN-WORKFLOW-001"
            and case.reconciliation_status == "currency_mismatch"
        ]

        assert len(matching_cases) == 2

    finally:
        db.close()