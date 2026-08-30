from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.main import app
from backend.repository import save_exception_case
from backend.schemas import ExceptionCase
from tests.conftest import TestSessionLocal
from backend.employee_account import create_employee_account
from backend.identity import EmployeeIdentity
from backend.sessions import create_employee_session

client = TestClient(app)
def create_test_auth_token(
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

def test_get_exception_case_audit():
    db = TestSessionLocal()

    try:
        now = datetime.now(timezone.utc)

        case = ExceptionCase(
            case_id="CASE-AUDIT-API-001",
            transaction_id="TXN-AUDIT-API-001",
            reconciliation_status="amount_mismatch",
            priority="high",
            requires_human_review=True,
            reason="API audit test.",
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

    finally:
        db.close()

        token = create_test_auth_token(
        employee_id="EMP-AUDIT-READ-001",
        username="audit_read_001",
        role="operations",
    )

        response = client.get(
        "/exceptions/CASE-AUDIT-API-001/audit",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1
    assert body[0]["case_id"] == "CASE-AUDIT-API-001"
    assert body[0]["action"] == "case_created"
    assert body[0]["previous_status"] is None
    assert body[0]["new_status"] == "open"


def test_get_exception_case_audit_not_found():
        token = create_test_auth_token(
        employee_id="EMP-AUDIT-READ-002",
        username="audit_read_002",
        role="operations",
    )
        response = client.get(
        "/exceptions/CASE-AUDIT-API-NOT-FOUND/audit",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

        assert response.status_code == 404