from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.schemas import SettlementRecord, Transaction


ReconciliationStatus = Literal[
    "matched",
    "amount_mismatch",
    "currency_mismatch",
    "missing_in_settlement",
    "missing_in_internal",
    "status_mismatch",
    "duplicate_internal",
    "duplicate_settlement",
]


class ReconciliationResult(BaseModel):
    """
    Deterministic result produced by the reconciliation engine.
    """

    model_config = ConfigDict(extra="forbid")

    transaction_id: str
    status: ReconciliationStatus

    expected_amount_minor: int | None = None
    settled_amount_minor: int | None = None

    expected_currency: str | None = None
    settled_currency: str | None = None

    explanation: str


def reconcile_transactions(
    transactions: list[Transaction],
    settlements: list[SettlementRecord],
) -> list[ReconciliationResult]:
    """
    Compare internal transactions against external settlement records.

    This function intentionally contains no LLM or AI logic.
    Every result is produced from explicit deterministic rules.
    """

    transaction_counts: dict[str, int] = {}

    for transaction in transactions:
        transaction_counts[transaction.transaction_id] = (
            transaction_counts.get(transaction.transaction_id, 0) + 1
        )

    settlement_counts: dict[str, int] = {}

    for settlement in settlements:
        settlement_counts[settlement.transaction_id] = (
            settlement_counts.get(settlement.transaction_id, 0) + 1
        )

    settlement_by_transaction_id = {
        settlement.transaction_id: settlement
        for settlement in settlements
    }

    results: list[ReconciliationResult] = []

    # Check every internal transaction against settlements.
    for transaction in transactions:
        transaction_id = transaction.transaction_id

        if transaction_counts[transaction_id] > 1:
            results.append(
                ReconciliationResult(
                    transaction_id=transaction_id,
                    status="duplicate_internal",
                    explanation=(
                        "The internal transaction ID appears more than once."
                    ),
                )
            )
            continue

        if settlement_counts.get(transaction_id, 0) > 1:
            results.append(
                ReconciliationResult(
                    transaction_id=transaction_id,
                    status="duplicate_settlement",
                    expected_amount_minor=transaction.amount_minor,
                    expected_currency=transaction.currency,
                    explanation=(
                        "Multiple settlement records reference the same "
                        "transaction ID."
                    ),
                )
            )
            continue

        settlement = settlement_by_transaction_id.get(transaction_id)

        if settlement is None:
            results.append(
                ReconciliationResult(
                    transaction_id=transaction_id,
                    status="missing_in_settlement",
                    expected_amount_minor=transaction.amount_minor,
                    expected_currency=transaction.currency,
                    explanation=(
                        "The internal transaction has no corresponding "
                        "settlement record."
                    ),
                )
            )
            continue

        if transaction.currency != settlement.currency:
            results.append(
                ReconciliationResult(
                    transaction_id=transaction_id,
                    status="currency_mismatch",
                    expected_amount_minor=transaction.amount_minor,
                    settled_amount_minor=settlement.settled_amount_minor,
                    expected_currency=transaction.currency,
                    settled_currency=settlement.currency,
                    explanation=(
                        "The transaction currency and settlement currency "
                        "do not match."
                    ),
                )
            )
            continue

        if transaction.amount_minor != settlement.settled_amount_minor:
            results.append(
                ReconciliationResult(
                    transaction_id=transaction_id,
                    status="amount_mismatch",
                    expected_amount_minor=transaction.amount_minor,
                    settled_amount_minor=settlement.settled_amount_minor,
                    expected_currency=transaction.currency,
                    settled_currency=settlement.currency,
                    explanation=(
                        "The settled amount differs from the internal "
                        "transaction amount."
                    ),
                )
            )
            continue

        if (
            transaction.status == "successful"
            and settlement.settlement_status != "settled"
        ):
            results.append(
                ReconciliationResult(
                    transaction_id=transaction_id,
                    status="status_mismatch",
                    expected_amount_minor=transaction.amount_minor,
                    settled_amount_minor=settlement.settled_amount_minor,
                    expected_currency=transaction.currency,
                    settled_currency=settlement.currency,
                    explanation=(
                        "The internal transaction is successful but the "
                        "settlement record is not marked as settled."
                    ),
                )
            )
            continue

        results.append(
            ReconciliationResult(
                transaction_id=transaction_id,
                status="matched",
                expected_amount_minor=transaction.amount_minor,
                settled_amount_minor=settlement.settled_amount_minor,
                expected_currency=transaction.currency,
                settled_currency=settlement.currency,
                explanation="Transaction and settlement records match.",
            )
        )

    # Check for settlements that have no corresponding internal transaction.
    for settlement in settlements:
        if settlement.transaction_id not in transaction_counts:
            results.append(
                ReconciliationResult(
                    transaction_id=settlement.transaction_id,
                    status="missing_in_internal",
                    settled_amount_minor=settlement.settled_amount_minor,
                    settled_currency=settlement.currency,
                    explanation=(
                        "The settlement record has no corresponding "
                        "internal transaction."
                    ),
                )
            )

    return results