from backend.investigation import investigate_exception
from backend.reconciliation import ReconciliationResult


def make_result(
    status: str,
) -> ReconciliationResult:
    return ReconciliationResult(
        transaction_id="TXN-INV-001",
        status=status,
        expected_amount_minor=150000,
        settled_amount_minor=149000,
        expected_currency="INR",
        settled_currency="INR",
        explanation="Test reconciliation result.",
    )


def test_matched_result_has_low_priority():
    result = investigate_exception(
        make_result("matched")
    )

    assert result.transaction_id == "TXN-INV-001"
    assert result.reconciliation_status == "matched"
    assert result.priority == "low"
    assert result.requires_human_review is False
    assert (
        result.reason
        == "No reconciliation exception was detected."
    )


def test_amount_mismatch_requires_review():
    result = investigate_exception(
        make_result("amount_mismatch")
    )

    assert result.reconciliation_status == "amount_mismatch"
    assert result.priority == "high"
    assert result.requires_human_review is True
    assert (
        result.reason
        == (
            "A financial value differs between the internal "
            "transaction and settlement record."
        )
    )


def test_currency_mismatch_requires_review():
    result = investigate_exception(
        make_result("currency_mismatch")
    )

    assert result.reconciliation_status == "currency_mismatch"
    assert result.priority == "high"
    assert result.requires_human_review is True


def test_duplicate_internal_is_critical():
    result = investigate_exception(
        make_result("duplicate_internal")
    )

    assert result.reconciliation_status == "duplicate_internal"
    assert result.priority == "critical"
    assert result.requires_human_review is True


def test_duplicate_settlement_is_critical():
    result = investigate_exception(
        make_result("duplicate_settlement")
    )

    assert result.reconciliation_status == "duplicate_settlement"
    assert result.priority == "critical"
    assert result.requires_human_review is True


def test_missing_settlement_requires_review():
    result = investigate_exception(
        make_result("missing_in_settlement")
    )

    assert result.reconciliation_status == "missing_in_settlement"
    assert result.priority == "high"
    assert result.requires_human_review is True


def test_missing_internal_requires_review():
    result = investigate_exception(
        make_result("missing_in_internal")
    )

    assert result.reconciliation_status == "missing_in_internal"
    assert result.priority == "high"
    assert result.requires_human_review is True


def test_status_mismatch_requires_review():
    result = investigate_exception(
        make_result("status_mismatch")
    )

    assert result.reconciliation_status == "status_mismatch"
    assert result.priority == "high"
    assert result.requires_human_review is True


def test_investigation_preserves_transaction_id():
    result = investigate_exception(
        make_result("amount_mismatch")
    )

    assert result.transaction_id == "TXN-INV-001"


def test_investigation_does_not_change_reconciliation_status():
    statuses = [
        "amount_mismatch",
        "currency_mismatch",
        "duplicate_internal",
        "duplicate_settlement",
        "missing_in_settlement",
        "missing_in_internal",
        "status_mismatch",
    ]

    for status in statuses:
        result = investigate_exception(
            make_result(status)
        )

        assert result.reconciliation_status == status