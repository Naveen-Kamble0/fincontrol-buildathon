import pytest

from backend.employee_security_audit import (
    EmployeeSecurityAuditError,
    get_employee_security_audit,
    record_employee_security_event,
)
from tests.conftest import TestSessionLocal


def test_record_employee_security_event():
    db = TestSessionLocal()

    try:
        record = record_employee_security_event(
            db=db,
            employee_id="EMP-AUDIT-001",
            action="login_success",
            success=True,
            details="Employee authentication succeeded.",
        )

        assert record.employee_id == "EMP-AUDIT-001"
        assert record.action == "login_success"
        assert record.success is True
        assert (
            record.details
            == "Employee authentication succeeded."
        )

    finally:
        db.close()


def test_get_employee_security_audit_returns_events_in_order():
    db = TestSessionLocal()

    try:
        record_employee_security_event(
            db=db,
            employee_id="EMP-AUDIT-002",
            action="login_failed",
            success=False,
            details="Invalid employee credentials.",
        )

        record_employee_security_event(
            db=db,
            employee_id="EMP-AUDIT-002",
            action="login_success",
            success=True,
            details="Employee authentication succeeded.",
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-002",
        )

        assert len(history) == 2

        assert history[0].action == "login_failed"
        assert history[0].success is False

        assert history[1].action == "login_success"
        assert history[1].success is True

    finally:
        db.close()


def test_security_audit_isolated_by_employee():
    db = TestSessionLocal()

    try:
        record_employee_security_event(
            db=db,
            employee_id="EMP-AUDIT-003",
            action="login_success",
            success=True,
        )

        record_employee_security_event(
            db=db,
            employee_id="EMP-AUDIT-004",
            action="login_success",
            success=True,
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-003",
        )

        assert len(history) == 1
        assert history[0].employee_id == "EMP-AUDIT-003"

    finally:
        db.close()


def test_empty_employee_id_is_rejected():
    db = TestSessionLocal()

    try:
        with pytest.raises(EmployeeSecurityAuditError):
            record_employee_security_event(
                db=db,
                employee_id="",
                action="login_success",
                success=True,
            )

    finally:
        db.close()


def test_empty_action_is_rejected():
    db = TestSessionLocal()

    try:
        with pytest.raises(EmployeeSecurityAuditError):
            record_employee_security_event(
                db=db,
                employee_id="EMP-AUDIT-005",
                action="",
                success=True,
            )

    finally:
        db.close()


def test_details_over_500_characters_are_rejected():
    db = TestSessionLocal()

    try:
        with pytest.raises(EmployeeSecurityAuditError):
            record_employee_security_event(
                db=db,
                employee_id="EMP-AUDIT-006",
                action="login_failed",
                success=False,
                details="x" * 501,
            )

    finally:
        db.close()


def test_security_audit_can_store_event_without_details():
    db = TestSessionLocal()

    try:
        record = record_employee_security_event(
            db=db,
            employee_id="EMP-AUDIT-007",
            action="session_revoked",
            success=True,
        )

        assert record.details is None

    finally:
        db.close()