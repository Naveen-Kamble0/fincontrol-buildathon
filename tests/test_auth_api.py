import pytest
from fastapi.testclient import TestClient

from backend.database import get_db
from backend.employee_account import create_employee_account
from backend.main import app
from tests.conftest import TestSessionLocal
from datetime import datetime, timezone

from backend.identity import EmployeeIdentity
from backend.repository import save_exception_case
from backend.schemas import ExceptionCase

client = TestClient(app)


def override_get_db():
    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def test_employee_login_returns_session_token():
    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGIN-API-001",
            username="login_api001",
            password="StrongPassword123!",
            role="reviewer",
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": "login_api001",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["employee_id"] == "EMP-LOGIN-API-001"
    assert data["role"] == "reviewer"


def test_employee_login_rejects_wrong_password():
    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGIN-API-002",
            username="login_api002",
            password="StrongPassword123!",
            role="reviewer",
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": "login_api002",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert "Invalid employee credentials" in (
        response.json()["detail"]
    )


def test_employee_login_rejects_unknown_username():
    response = client.post(
        "/auth/login",
        json={
            "username": "does-not-exist",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert "Invalid employee credentials" in (
        response.json()["detail"]
    )


def test_inactive_employee_cannot_login():
    from backend.employee_account import (
        set_employee_active_status,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGIN-API-003",
            username="login_api003",
            password="StrongPassword123!",
            role="reviewer",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-LOGIN-API-003",
            is_active=False,
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": "login_api003",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert "inactive" in response.json()["detail"].lower()


def test_employee_login_rejects_missing_password():
    response = client.post(
        "/auth/login",
        json={
            "username": "login_api004",
        },
    )

    assert response.status_code == 422


def test_employee_login_rejects_extra_fields():
    response = client.post(
        "/auth/login",
        json={
            "username": "login_api005",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )

    assert response.status_code == 422

def test_employee_logout_revokes_session():
    from backend.identity import EmployeeIdentity
    from backend.sessions import create_employee_session
    from backend.employee_account import create_employee_account

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGOUT-API-001",
            username="logout_api001",
            password="StrongPassword123!",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-LOGOUT-API-001",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

    finally:
        db.close()

    response = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "logged_out"


def test_employee_logout_requires_authentication():
    response = client.post("/auth/logout")

    assert response.status_code == 401


def test_revoked_session_cannot_be_used_again():
    from datetime import datetime, timezone

    from backend.identity import EmployeeIdentity
    from backend.repository import save_exception_case
    from backend.schemas import ExceptionCase
    from backend.sessions import create_employee_session

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-LOGOUT-API-002",
            username="logout_api002",
            password="StrongPassword123!",
            role="reviewer",
        )

        now = datetime.now(timezone.utc)

        case = ExceptionCase(
            case_id="CASE-LOGOUT-API-002",
            transaction_id="TXN-LOGOUT-API-002",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="Logout authorization test.",
            status="open",
            assigned_to=None,
            created_at=now,
            updated_at=now,
            resolved_at=None,
            resolution_notes=None,
        )

        save_exception_case(
            db=db,
            exception_case=case,
        )

        identity = EmployeeIdentity(
            employee_id="EMP-LOGOUT-API-002",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

    finally:
        db.close()

    logout_response = client.post(
        "/auth/logout",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert logout_response.status_code == 200

    protected_response = client.patch(
        "/exceptions/CASE-LOGOUT-API-002",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "investigating",
        },
    )

    assert protected_response.status_code == 401

def test_successful_login_creates_security_audit_event():
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-AUDIT-001",
            username="auth_audit001",
            password="StrongPassword123!",
            role="reviewer",
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": "auth_audit001",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    db = TestSessionLocal()

    try:
        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUTH-AUDIT-001",
        )

        assert len(history) == 3

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "login_success"
        assert history[1].success is True
        assert (
            history[1].details
            == "Employee authentication succeeded."
        )
        assert history[2].action == "session_created"
        assert history[2].success is True
        assert (
    history[2].details
    == "Employee session created successfully."
)

    finally:
        db.close()


def test_failed_login_creates_security_audit_event():
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-AUDIT-002",
            username="auth_audit002",
            password="StrongPassword123!",
            role="reviewer",
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": "auth_audit002",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401

    db = TestSessionLocal()

    try:
        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUTH-AUDIT-002",
        )

        assert len(history) == 2

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "login_failed"
        assert history[1].success is False
        assert (
            history[1].details
            == "Invalid employee credentials."
        )

    finally:
        db.close()


def test_inactive_login_creates_security_audit_event():
    from backend.employee_account import (
        set_employee_active_status,
    )
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUTH-AUDIT-003",
            username="auth_audit003",
            password="StrongPassword123!",
            role="reviewer",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-AUTH-AUDIT-003",
            is_active=False,
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": "auth_audit003",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 401

    db = TestSessionLocal()

    try:
        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUTH-AUDIT-003",
        )

        assert len(history) == 3

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "account_deactivated"
        assert history[1].success is True

        assert history[2].action == "login_failed"
        assert history[2].success is False
        assert (
            history[2].details
            == "Employee account is inactive."
        )

    finally:
        db.close()