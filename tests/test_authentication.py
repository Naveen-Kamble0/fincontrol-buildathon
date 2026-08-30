import pytest

from backend.authentication import (
    AuthenticationError,
    authenticate_employee,
    authenticate_employee_account,
    hash_password,
    verify_password,
)


def test_password_is_hashed():
    password = "StrongTestPassword123!"

    password_hash = hash_password(password)

    assert password_hash != password
    assert password_hash.startswith("$argon2")


def test_same_password_produces_different_hashes():
    password = "StrongTestPassword123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash


def test_correct_password_verifies():
    password = "StrongTestPassword123!"

    password_hash = hash_password(password)

    assert verify_password(
        password=password,
        password_hash_value=password_hash,
    ) is True


def test_wrong_password_does_not_verify():
    password_hash = hash_password(
        "StrongTestPassword123!"
    )

    assert verify_password(
        password="WrongPassword123!",
        password_hash_value=password_hash,
    ) is False


def test_empty_password_cannot_be_hashed():
    with pytest.raises(AuthenticationError):
        hash_password("")


def test_empty_password_cannot_authenticate():
    password_hash = hash_password(
        "StrongTestPassword123!"
    )

    with pytest.raises(AuthenticationError):
        authenticate_employee(
            employee_id="EMP-AUTH-001",
            password="",
            password_hash_value=password_hash,
            role="reviewer",
        )


def test_authentication_returns_employee_identity():
    password = "StrongTestPassword123!"
    password_hash = hash_password(password)

    identity = authenticate_employee(
        employee_id="EMP-AUTH-002",
        password=password,
        password_hash_value=password_hash,
        role="reviewer",
    )

    assert identity.employee_id == "EMP-AUTH-002"
    assert identity.role == "reviewer"


def test_invalid_credentials_do_not_create_identity():
    password_hash = hash_password(
        "CorrectPassword123!"
    )

    with pytest.raises(AuthenticationError):
        authenticate_employee(
            employee_id="EMP-AUTH-003",
            password="WrongPassword123!",
            password_hash_value=password_hash,
            role="reviewer",
        )


def test_empty_employee_id_is_rejected():
    password_hash = hash_password(
        "CorrectPassword123!"
    )

    with pytest.raises(AuthenticationError):
        authenticate_employee(
            employee_id="   ",
            password="CorrectPassword123!",
            password_hash_value=password_hash,
            role="reviewer",
        )

def test_successful_employee_login_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_account import create_employee_account
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-001",
            username="login_audit001",
            password="StrongPassword123!",
            role="reviewer",
        )

        authenticate_employee_account(
            db=db,
            username="login_audit001",
            password="StrongPassword123!",
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-001",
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


def test_failed_employee_login_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_account import create_employee_account
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-002",
            username="login_audit002",
            password="StrongPassword123!",
            role="reviewer",
        )

        with pytest.raises(AuthenticationError):
            authenticate_employee_account(
                db=db,
                username="login_audit002",
                password="WrongPassword123!",
            )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-002",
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

def test_inactive_employee_login_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_account import (
        create_employee_account,
        set_employee_active_status,
    )
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-003",
            username="login_audit003",
            password="StrongPassword123!",
            role="reviewer",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-003",
            is_active=False,
        )

        with pytest.raises(AuthenticationError):
            authenticate_employee_account(
                db=db,
                username="login_audit003",
                password="StrongPassword123!",
            )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-LOGIN-AUDIT-003",
        )

        assert len(history) == 3

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "account_deactivated"
        assert history[1].success is True

        assert history[2].action == "login_failed"
        assert history[2].success is False
        assert history[2].details == (
            "Employee account is inactive."
        )

    finally:
        db.close()