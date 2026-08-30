from backend.exception_cases import create_exception_case
from backend.reconciliation import ReconciliationResult


def make_result(
    status: str,
) -> ReconciliationResult:
    return ReconciliationResult(
        transaction_id="TXN-CASE-001",
        status=status,
        expected_amount_minor=150000,
        settled_amount_minor=149000,
        expected_currency="INR",
        settled_currency="INR",
        explanation="Test reconciliation result.",
    )


def test_amount_mismatch_creates_exception_case():
    result = make_result("amount_mismatch")

    case = create_exception_case(result)

    assert case is not None
    assert case.case_id.startswith("CASE-")
    assert case.transaction_id == "TXN-CASE-001"
    assert case.reconciliation_status == "amount_mismatch"
    assert case.priority == "high"
    assert case.requires_human_review is True
    assert case.status == "open"
    assert case.assigned_to is None
    assert case.resolved_at is None
    assert case.resolution_notes is None


def test_duplicate_creates_critical_exception_case():
    result = make_result("duplicate_internal")

    case = create_exception_case(result)

    assert case is not None
    assert case.priority == "critical"
    assert case.requires_human_review is True
    assert case.reconciliation_status == "duplicate_internal"


def test_missing_settlement_creates_exception_case():
    result = make_result("missing_in_settlement")

    case = create_exception_case(result)

    assert case is not None
    assert case.priority == "high"
    assert case.requires_human_review is True
    assert case.status == "open"


def test_matched_result_does_not_create_exception_case():
    result = make_result("matched")

    case = create_exception_case(result)

    assert case is None


def test_exception_case_preserves_reconciliation_status():
    result = make_result("currency_mismatch")

    case = create_exception_case(result)

    assert case is not None
    assert case.reconciliation_status == result.status