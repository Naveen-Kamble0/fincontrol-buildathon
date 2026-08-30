from collections import Counter

from pydantic import BaseModel, ConfigDict, Field

from backend.reconciliation import ReconciliationResult


class ReconciliationSummary(BaseModel):
    """
    Aggregated metrics for one reconciliation run.
    """

    model_config = ConfigDict(extra="forbid")

    total_records: int = Field(ge=0)
    matched_records: int = Field(ge=0)
    exception_records: int = Field(ge=0)

    match_rate: float = Field(ge=0, le=100)

    exception_breakdown: dict[str, int]

    unresolved_records: int = Field(ge=0)


def summarize_reconciliation(
    results: list[ReconciliationResult],
) -> ReconciliationSummary:
    """
    Calculate reconciliation metrics from deterministic results.

    No AI is involved here.
    """

    total_records = len(results)

    matched_records = sum(
        1 for result in results
        if result.status == "matched"
    )

    exception_records = total_records - matched_records

    match_rate = (
        (matched_records / total_records) * 100
        if total_records > 0
        else 0.0
    )

    exception_breakdown = Counter(
        result.status
        for result in results
        if result.status != "matched"
    )

    return ReconciliationSummary(
        total_records=total_records,
        matched_records=matched_records,
        exception_records=exception_records,
        match_rate=round(match_rate, 2),
        exception_breakdown=dict(exception_breakdown),
        unresolved_records=exception_records,
    )