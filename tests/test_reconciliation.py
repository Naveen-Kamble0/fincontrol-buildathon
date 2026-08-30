from datetime import datetime, timezone

from backend.reconciliation import reconcile_transactions
from backend.schemas import SettlementRecord, Transaction


def make_transaction(
    transaction_id: str = "TXN-001",
    amount_minor: int = 150000,
    currency: str = "INR",
    status: str = "successful",
) -> Transaction:
    return Transaction(
        transaction_id=transaction_id,
        merchant_id="MERCHANT-001",
        amount_minor=amount_minor,
        currency=currency,
        transaction_type="payment",
        status=status,
        occurred_at=datetime.now(timezone.utc),
        reference_id=f"REF-{transaction_id}",
    )


def make_settlement(
    settlement_id: str = "SETTLE-001",
    transaction_id: str = "TXN-001",
    amount_minor: int = 150000,
    currency: str = "INR",
    settlement_status: str = "settled",
) -> SettlementRecord:
    return SettlementRecord(
        settlement_id=settlement_id,
        transaction_id=transaction_id,
        settled_amount_minor=amount_minor,
        currency=currency,
        settlement_status=settlement_status,
        settled_at=datetime.now(timezone.utc),
    )


def test_matched_transaction_and_settlement():
    transaction = make_transaction()
    settlement = make_settlement()

    results = reconcile_transactions(
        [transaction],
        [settlement],
    )

    assert len(results) == 1
    assert results[0].status == "matched"
    assert results[0].transaction_id == "TXN-001"
    assert results[0].expected_amount_minor == 150000
    assert results[0].settled_amount_minor == 150000


def test_amount_mismatch():
    transaction = make_transaction(amount_minor=150000)
    settlement = make_settlement(amount_minor=149000)

    results = reconcile_transactions(
        [transaction],
        [settlement],
    )

    assert results[0].status == "amount_mismatch"
    assert results[0].expected_amount_minor == 150000
    assert results[0].settled_amount_minor == 149000


def test_currency_mismatch():
    transaction = make_transaction(currency="INR")
    settlement = make_settlement(currency="USD")

    results = reconcile_transactions(
        [transaction],
        [settlement],
    )

    assert results[0].status == "currency_mismatch"
    assert results[0].expected_currency == "INR"
    assert results[0].settled_currency == "USD"


def test_missing_settlement():
    transaction = make_transaction()

    results = reconcile_transactions(
        [transaction],
        [],
    )

    assert results[0].status == "missing_in_settlement"
    assert results[0].transaction_id == "TXN-001"


def test_status_mismatch():
    transaction = make_transaction(status="successful")
    settlement = make_settlement(settlement_status="pending")

    results = reconcile_transactions(
        [transaction],
        [settlement],
    )

    assert results[0].status == "status_mismatch"


def test_duplicate_internal_transaction():
    transaction_one = make_transaction()
    transaction_two = make_transaction()

    results = reconcile_transactions(
        [transaction_one, transaction_two],
        [],
    )

    assert len(results) == 2
    assert all(
        result.status == "duplicate_internal"
        for result in results
    )


def test_duplicate_settlement():
    transaction = make_transaction()

    settlement_one = make_settlement(
        settlement_id="SETTLE-001"
    )

    settlement_two = make_settlement(
        settlement_id="SETTLE-002"
    )

    results = reconcile_transactions(
        [transaction],
        [settlement_one, settlement_two],
    )

    

    assert len(results) == 1
    assert results[0].status == "duplicate_settlement"


def test_settlement_missing_in_internal_transaction():
    settlement = make_settlement(
        settlement_id="SETTLE-ORPHAN-001",
        transaction_id="TXN-ORPHAN-001",
    )

    results = reconcile_transactions(
        [],
        [settlement],
    )

    assert len(results) == 1
    assert results[0].status == "missing_in_internal"
    assert results[0].transaction_id == "TXN-ORPHAN-001"
    assert results[0].settled_amount_minor == 150000
    assert results[0].settled_currency == "INR"