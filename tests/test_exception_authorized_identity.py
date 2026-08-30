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
        reason="Identity authorization test.",
        status="open",
        assigned_to=None,
        created_at=now,
        updated_at=now,
        resolved_at=None,
        resolution_notes=None,
    )


def test_identity_can_assign_case():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-ID-001"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-OPERATIONS-001",
            role="operations",
        )

        updated = update_exception_case_authorized(
            db=db,
            case_id="CASE-ID-001",
            identity=identity,
            status="assigned",
        )

        assert updated.status == "assigned"

    finally:
        db.close()


def test_identity_role_controls_authorization():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-ID-002"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-OPERATIONS-002",
            role="operations",
        )

        with pytest.raises(AuthorizationError):
            update_exception_case_authorized(
                db=db,
                case_id="CASE-ID-002",
                identity=identity,
                status="resolved",
            )

    finally:
        db.close()


def test_identity_employee_id_is_recorded_in_audit():
    from tests.conftest import TestSessionLocal
    from backend.audit import get_exception_case_audit

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-ID-003"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-REVIEWER-003",
            role="reviewer",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-ID-003",
            identity=identity,
            status="assigned",
        )

        history = get_exception_case_audit(
            db=db,
            case_id="CASE-ID-003",
        )

        latest = history[-1]

        assert latest.action == "status_change"
        assert latest.previous_status == "open"
        assert latest.new_status == "assigned"
        assert latest.assigned_to == "EMP-REVIEWER-003"

    finally:
        db.close()

def test_reviewer_cannot_close_case():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-ID-004"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-REVIEWER-004",
            role="reviewer",
        )

        with pytest.raises(AuthorizationError):
            update_exception_case_authorized(
                db=db,
                case_id="CASE-ID-004",
                identity=identity,
                status="closed",
            )

    finally:
        db.close()


def test_senior_reviewer_can_close_case():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case("CASE-ID-005"),
        )

        identity = EmployeeIdentity(
            employee_id="EMP-SENIOR-005",
            role="senior_reviewer",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-ID-005",
            identity=identity,
            status="assigned",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-ID-005",
            identity=identity,
            status="investigating",
        )

        update_exception_case_authorized(
            db=db,
            case_id="CASE-ID-005",
            identity=identity,
            status="resolved",
            resolution_notes="Investigation completed.",
        )

        updated = update_exception_case_authorized(
            db=db,
            case_id="CASE-ID-005",
            identity=identity,
            status="closed",
        )

        assert updated.status == "closed"

    finally:
        db.close()