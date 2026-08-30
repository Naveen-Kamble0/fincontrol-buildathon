from datetime import datetime, timezone

from backend.metrics import summarize_reconciliation
from backend.reconciliation import reconcile_transactions
from backend.schemas import SettlementRecord, Transaction


def make_transaction(
    transaction_id: str,
    amount_minor: int,
) -> Transaction:
    return Transaction(
        transaction_id=transaction_id,
        merchant_id="MERCHANT-001",
        amount_minor=amount_minor,
        currency="INR",
        transaction_type="payment",
        status="successful",
        occurred_at=datetime.now(timezone.utc),
    )


def make_settlement(
    transaction_id: str,
    amount_minor: int,
) -> SettlementRecord:
    return SettlementRecord(
        settlement_id=f"SET-{transaction_id}",
        transaction_id=transaction_id,
        settled_amount_minor=amount_minor,
        currency="INR",
        settlement_status="settled",
        settled_at=datetime.now(timezone.utc),
    )


def test_summary_calculates_match_rate():
    transactions = [
        make_transaction("TXN-001", 10000),
        make_transaction("TXN-002", 20000),
        make_transaction("TXN-003", 30000),
        make_transaction("TXN-004", 40000),
    ]

    settlements = [
        make_settlement("TXN-001", 10000),
        make_settlement("TXN-002", 20000),
        make_settlement("TXN-003", 25000),
    ]

    results = reconcile_transactions(
        transactions,
        settlements,
    )

    summary = summarize_reconciliation(results)

    assert summary.total_records == 4
    assert summary.matched_records == 2
    assert summary.exception_records == 2
    assert summary.match_rate == 50.0
    assert summary.unresolved_records == 2


def test_summary_breaks_down_exceptions():
    transactions = [
        make_transaction("TXN-001", 10000),
        make_transaction("TXN-002", 20000),
    ]

    settlements = [
        make_settlement("TXN-001", 9000),
    ]

    results = reconcile_transactions(
        transactions,
        settlements,
    )

    summary = summarize_reconciliation(results)

    assert summary.exception_breakdown == {
        "amount_mismatch": 1,
        "missing_in_settlement": 1,
    }


def test_empty_reconciliation():
    summary = summarize_reconciliation([])

    assert summary.total_records == 0
    assert summary.matched_records == 0
    assert summary.exception_records == 0
    assert summary.match_rate == 0.0
    assert summary.unresolved_records == 0