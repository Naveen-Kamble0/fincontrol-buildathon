import pytest

from backend.authentication import (
    AuthenticationError,
    authenticate_employee_account,
)
from backend.employee_account import create_employee_account
from backend.employee_security_audit import (
    get_employee_security_audit,
)

def test_employee_can_authenticate_with_valid_credentials():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-001",
            username="auth001",
            password="StrongPassword123!",
            role="reviewer",
        )

        identity = authenticate_employee_account(
            db=db,
            username="auth001",
            password="StrongPassword123!",
        )

        assert identity.employee_id == "EMP-AUTH-001"
        assert identity.role == "reviewer"

    finally:
        db.close()


def test_wrong_password_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-002",
            username="auth002",
            password="StrongPassword123!",
            role="operations",
        )

        with pytest.raises(AuthenticationError):
            authenticate_employee_account(
                db=db,
                username="auth002",
                password="WrongPassword123!",
            )

    finally:
        db.close()


def test_unknown_username_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        with pytest.raises(AuthenticationError):
            authenticate_employee_account(
                db=db,
                username="does-not-exist",
                password="StrongPassword123!",
            )

    finally:
        db.close()


def test_inactive_employee_cannot_authenticate():
    from tests.conftest import TestSessionLocal
    from backend.employee_account import set_employee_active_status

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-003",
            username="auth003",
            password="StrongPassword123!",
            role="senior_reviewer",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-AUTH-003",
            is_active=False,
        )

        with pytest.raises(AuthenticationError):
            authenticate_employee_account(
                db=db,
                username="auth003",
                password="StrongPassword123!",
            )

    finally:
        db.close()


def test_role_is_taken_from_employee_account():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-004",
            username="auth004",
            password="StrongPassword123!",
            role="senior_reviewer",
        )

        identity = authenticate_employee_account(
            db=db,
            username="auth004",
            password="StrongPassword123!",
        )

        assert identity.role == "senior_reviewer"

    finally:
        db.close()

def test_failed_employee_authentication_is_audited():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUDIT-AUTH-001",
            username="audit_auth001",
            password="StrongPassword123!",
            role="reviewer",
        )

        with pytest.raises(AuthenticationError):
            authenticate_employee_account(
                db=db,
                username="audit_auth001",
                password="WrongPassword123!",
            )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-AUTH-001",
        )

        assert len(history) == 2

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "login_failed"
        assert history[1].success is False
        assert history[1].details == (
            "Invalid employee credentials."
        )

    finally:
        db.close()


def test_successful_employee_authentication_is_audited():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUDIT-AUTH-002",
            username="audit_auth002",
            password="StrongPassword123!",
            role="reviewer",
        )

        authenticate_employee_account(
            db=db,
            username="audit_auth002",
            password="StrongPassword123!",
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-AUTH-002",
        )

        assert len(history) == 2

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "login_success"
        assert history[1].success is True
        assert history[1].details == (
            "Employee authentication succeeded."
        )

    finally:
        db.close()