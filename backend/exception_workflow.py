from sqlalchemy.orm import Session

from backend.exception_cases import create_exception_case
from backend.reconciliation import ReconciliationResult
from backend.repository import (
    get_active_exception_case,
    save_exception_case,
)


def persist_exception_cases(
    db: Session,
    results: list[ReconciliationResult],
) -> int:
    """
    Create and persist exception cases for reconciliation results.

    Matched results do not create exception cases.

    Existing active exception cases are not duplicated.

    Returns the number of newly persisted exception cases.
    """

    persisted_count = 0

    for result in results:
        exception_case = create_exception_case(result)

        if exception_case is None:
            continue

        existing_case = get_active_exception_case(
            db=db,
            transaction_id=exception_case.transaction_id,
            reconciliation_status=exception_case.reconciliation_status,
        )

        if existing_case is not None:
            continue

        save_exception_case(
            db=db,
            exception_case=exception_case,
        )

        persisted_count += 1

    return persisted_count