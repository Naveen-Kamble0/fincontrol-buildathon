import pytest
from fastapi.testclient import TestClient

from backend.database import get_db
from backend.employee_account import create_employee_account
from backend.identity import EmployeeIdentity
from backend.main import app
from backend.repository import save_exception_case
from backend.sessions import create_employee_session
from backend.schemas import ExceptionCase
from tests.conftest import TestSessionLocal


client = TestClient(app)


def override_get_db():
    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def create_test_token(
    employee_id: str,
    username: str,
    role: str,
) -> str:
    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id=employee_id,
            username=username,
            password="StrongPassword123!",
            role=role,
        )

        identity = EmployeeIdentity(
            employee_id=employee_id,
            role=role,
        )

        return create_employee_session(
            db=db,
            identity=identity,
        )

    finally:
        db.close()


def make_case(case_id: str) -> ExceptionCase:
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)

    return ExceptionCase(
        case_id=case_id,
        transaction_id=f"TXN-{case_id}",
        reconciliation_status="amount_mismatch",
        priority="high",
        requires_human_review=True,
        reason="Authentication test case.",
        status="open",
        assigned_to=None,
        created_at=now,
        updated_at=now,
        resolved_at=None,
        resolution_notes=None,
    )


def test_list_exceptions_requires_authentication():
    response = client.get("/exceptions")

    assert response.status_code == 401


def test_get_exception_requires_authentication():
    response = client.get(
        "/exceptions/CASE-READ-AUTH-001"
    )

    assert response.status_code == 401


def test_exception_audit_requires_authentication():
    response = client.get(
        "/exceptions/CASE-READ-AUTH-001/audit"
    )

    assert response.status_code == 401


def test_authenticated_employee_can_list_exceptions():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_case(
                "CASE-READ-AUTH-002"
            ),
        )
    finally:
        db.close()

    token = create_test_token(
        employee_id="EMP-READ-AUTH-001",
        username="read_auth001",
        role="operations",
    )

    response = client.get(
        "/exceptions",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert any(
        case["case_id"] == "CASE-READ-AUTH-002"
        for case in data
    )