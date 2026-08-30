import pytest

from backend.authorization import AuthorizationError
from backend.exception_authorized import (
    update_exception_case_authorized,
)
from backend.identity import EmployeeIdentity
from backend.repository import save_exception_case
from backend.schemas import ExceptionCase


def make_case(case_id: str) -> ExceptionCase:
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)

    return ExceptionCase(
        case_id=case_id,
        transaction_id=f"TXN-{case_id}",
        reconciliation_status="amount_mismatch",
        priority="high",
        requires_human_review=True,
        reason="Test authorized workflow.",
        status="open",
        assigned_to=None,
        created_at=now,
        updated_at=now,
        resolved_at=None,
        resolution_notes=None,
    )


def test_operations_can_assign_case():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-AUTH-001"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-OPERATIONS-001",
            role="operations",
        )

        updated = update_exception_case_authorized(
            db=db,
            case_id="CASE-AUTH-001",
            identity=identity,
            status="assigned",
            assigned_to="reviewer-001",
        )

        assert updated.status == "assigned"
        assert updated.assigned_to == "reviewer-001"

    finally:
        db.close()


def test_operations_cannot_resolve_case():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-AUTH-002"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-OPERATIONS-002",
            role="operations",
        )

        with pytest.raises(AuthorizationError):
            update_exception_case_authorized(
                db=db,
                case_id="CASE-AUTH-002",
                identity=identity,
                status="resolved",
            )

    finally:
        db.close()


def test_reviewer_can_investigate():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-AUTH-003"),
        )

        operations_identity = EmployeeIdentity(
            employee_id="EMP-OPERATIONS-003",
            role="operations",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-AUTH-003",
            identity=operations_identity,
            status="assigned",
            assigned_to="reviewer-003",
        )

        reviewer_identity = EmployeeIdentity(
            employee_id="EMP-REVIEWER-003",
            role="reviewer",
        )

        updated = update_exception_case_authorized(
            db=db,
            case_id="CASE-AUTH-003",
            identity=reviewer_identity,
            status="investigating",
        )

        assert updated.status == "investigating"

    finally:
        db.close()


def test_reviewer_can_resolve():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-AUTH-004"),
        )

        operations_identity = EmployeeIdentity(
            employee_id="EMP-OPERATIONS-004",
            role="operations",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-AUTH-004",
            identity=operations_identity,
            status="assigned",
            assigned_to="reviewer-004",
        )

        reviewer_identity = EmployeeIdentity(
            employee_id="EMP-REVIEWER-004",
            role="reviewer",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-AUTH-004",
            identity=reviewer_identity,
            status="investigating",
        )

        updated = update_exception_case_authorized(
            db=db,
            case_id="CASE-AUTH-004",
            identity=reviewer_identity,
            status="resolved",
            resolution_notes="Investigation completed.",
        )

        assert updated.status == "resolved"
        assert updated.resolved_at is not None

    finally:
        db.close()