from datetime import datetime, timezone
from uuid import uuid4

from backend.investigation import investigate_exception
from backend.reconciliation import ReconciliationResult
from backend.schemas import ExceptionCase


def create_exception_case(
    result: ReconciliationResult,
) -> ExceptionCase | None:
    """
    Create a persistent exception-case representation from a
    reconciliation result.

    Matched results do not create exception cases.

    Reconciliation facts remain unchanged.
    """

    investigation = investigate_exception(result)

    if result.status == "matched":
        return None

    now = datetime.now(timezone.utc)

    return ExceptionCase(
        case_id=f"CASE-{uuid4().hex[:12].upper()}",
        transaction_id=result.transaction_id,
        reconciliation_status=result.status,
        priority=investigation.priority,
        requires_human_review=investigation.requires_human_review,
        reason=investigation.reason,
        status="open",
        assigned_to=None,
        created_at=now,
        updated_at=now,
        resolved_at=None,
        resolution_notes=None,
    )