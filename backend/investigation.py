from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.reconciliation import ReconciliationResult


InvestigationPriority = Literal[
    "low",
    "medium",
    "high",
    "critical",
]


class InvestigationResult(BaseModel):
    """
    Investigation metadata generated from a deterministic
    reconciliation exception.

    This layer does not change the reconciliation result.
    """

    model_config = ConfigDict(extra="forbid")

    transaction_id: str
    reconciliation_status: str
    priority: InvestigationPriority
    requires_human_review: bool
    reason: str


def investigate_exception(
    result: ReconciliationResult,
) -> InvestigationResult:
    """
    Deterministically classify a reconciliation exception.

    This function does not modify or override the original
    reconciliation status.
    """

    if result.status == "matched":
        return InvestigationResult(
            transaction_id=result.transaction_id,
            reconciliation_status=result.status,
            priority="low",
            requires_human_review=False,
            reason="No reconciliation exception was detected.",
        )

    if result.status in {
        "amount_mismatch",
        "currency_mismatch",
    }:
        return InvestigationResult(
            transaction_id=result.transaction_id,
            reconciliation_status=result.status,
            priority="high",
            requires_human_review=True,
            reason=(
                "A financial value differs between the internal "
                "transaction and settlement record."
            ),
        )

    if result.status in {
        "duplicate_internal",
        "duplicate_settlement",
    }:
        return InvestigationResult(
            transaction_id=result.transaction_id,
            reconciliation_status=result.status,
            priority="critical",
            requires_human_review=True,
            reason=(
                "Duplicate financial records were detected and "
                "require investigation."
            ),
        )

    if result.status in {
        "missing_in_settlement",
        "missing_in_internal",
    }:
        return InvestigationResult(
            transaction_id=result.transaction_id,
            reconciliation_status=result.status,
            priority="high",
            requires_human_review=True,
            reason=(
                "A transaction or settlement record could not be "
                "found on the corresponding side."
            ),
        )

    if result.status == "status_mismatch":
        return InvestigationResult(
            transaction_id=result.transaction_id,
            reconciliation_status=result.status,
            priority="high",
            requires_human_review=True,
            reason=(
                "The transaction and settlement records have "
                "inconsistent processing statuses."
            ),
        )

    raise ValueError(
        f"Unsupported reconciliation status: {result.status}"
    )