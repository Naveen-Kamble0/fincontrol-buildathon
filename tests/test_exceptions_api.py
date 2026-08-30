from datetime import datetime, timezone
from urllib import response

from fastapi.testclient import TestClient

from backend.main import app
from backend.repository import save_exception_case
from backend.schemas import ExceptionCase
from tests.conftest import TestSessionLocal
from backend.database import get_db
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

def make_exception_case(
    case_id: str = "CASE-API-001",
    transaction_id: str = "TXN-API-001",
) -> ExceptionCase:
    now = datetime.now(timezone.utc)

    return ExceptionCase(
        case_id=case_id,
        transaction_id=transaction_id,
        reconciliation_status="amount_mismatch",
        priority="high",
        requires_human_review=True,
        reason="The settled amount differs from the internal transaction.",
        status="open",
        assigned_to=None,
        created_at=now,
        updated_at=now,
        resolved_at=None,
        resolution_notes=None,
    )


def test_get_exception_cases():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(),
        )
    finally:
        db.close()
    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-READ-001",
        username="exception_read_001",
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

    assert isinstance(data, list)
    assert any(
        case["case_id"] == "CASE-API-001"
        for case in data
    )


def test_get_exception_case_by_id():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-002",
                transaction_id="TXN-API-002",
            ),
        )
    finally:
        db.close()
        token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-READ-002",
        username="exception_read_002",
        role="operations",
    )

        response = client.get(
        "/exceptions/CASE-API-002",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["case_id"] == "CASE-API-002"
    assert data["transaction_id"] == "TXN-API-002"
    assert data["status"] == "open"
    assert data["priority"] == "high"
    assert data["requires_human_review"] is True


def test_get_missing_exception_case_returns_404():
    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-READ-003",
        username="exception_read_003",
        role="operations",
    )

    response = client.get(
        "/exceptions/CASE-DOES-NOT-EXIST",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 404

    data = response.json()

    assert "not found" in data["detail"]


def test_update_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-003",
                transaction_id="TXN-API-003",
            ),
        )
    finally:
        db.close()
        token = create_test_auth_token(
    employee_id="EMP-EXCEPTION-API-003",
    username="exception_api_003",
    role="operations",
)

    response = client.patch(
    "/exceptions/CASE-API-003",
    headers={
        "Authorization": f"Bearer {token}",
    },
    json={
        "status": "assigned",
        "assigned_to": "reviewer-001",
    },
)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "updated"

    case = data["exception_case"]

    assert case["case_id"] == "CASE-API-003"
    assert case["status"] == "assigned"
    assert case["assigned_to"] == "reviewer-001"

    # Core reconciliation facts must remain unchanged.
    assert case["transaction_id"] == "TXN-API-003"
    assert case["reconciliation_status"] == "amount_mismatch"
    assert case["priority"] == "high"


def test_resolve_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-004",
                transaction_id="TXN-API-004",
            ),
        )
    finally:
        db.close()
        token = create_test_auth_token(
    employee_id="EMP-EXCEPTION-API-004",
    username="exception_api_004",
    role="reviewer",
)

    response = client.patch(
    "/exceptions/CASE-API-004",
    headers={
        "Authorization": f"Bearer {token}",
    },
    json={
        "status": "resolved",
        "resolution_notes": (
            "Settlement discrepancy investigated and resolved."
        ),
    },
)


    assert response.status_code == 200

    data = response.json()
    case = data["exception_case"]

    assert case["status"] == "resolved"
    assert (
        case["resolution_notes"]
        == "Settlement discrepancy investigated and resolved."
    )
    assert case["resolved_at"] is not None

def test_operations_cannot_resolve_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-AUTH-005",
                transaction_id="TXN-API-AUTH-005",
            ),
        )
    finally:
        db.close()

    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-AUTH-005",
        username="exception_auth_005",
        role="operations",
    )

    response = client.patch(
        "/exceptions/CASE-API-AUTH-005",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "resolved",
        },
    )

    assert response.status_code == 403

    data = response.json()

    assert "not authorized" in data["detail"].lower()


def test_reviewer_cannot_close_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-AUTH-006",
                transaction_id="TXN-API-AUTH-006",
            ),
        )
    finally:
        db.close()

    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-AUTH-006",
        username="exception_auth_006",
        role="reviewer",
    )

    response = client.patch(
        "/exceptions/CASE-API-AUTH-006",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "closed",
        },
    )

    assert response.status_code == 403

    data = response.json()

    assert "not authorized" in data["detail"].lower()


def test_senior_reviewer_can_close_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-AUTH-007",
                transaction_id="TXN-API-AUTH-007",
            ),
        )
    finally:
        db.close()

    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-AUTH-007",
        username="exception_auth_007",
        role="senior_reviewer",
    )

    response = client.patch(
        "/exceptions/CASE-API-AUTH-007",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "closed",
        },
    )

    
    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "updated"
    assert data["exception_case"]["status"] == "closed"

def test_reviewer_can_escalate_investigating_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-ESCALATE-001",
                transaction_id="TXN-API-ESCALATE-001",
            ),
        )
    finally:
        db.close()

    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-ESCALATE-001",
        username="exception_escalate_001",
        role="reviewer",
    )

    # First move the case into investigation.
    investigate_response = client.patch(
        "/exceptions/CASE-API-ESCALATE-001",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "investigating",
        },
    )

    assert investigate_response.status_code == 200
    assert (
        investigate_response.json()["exception_case"]["status"]
        == "investigating"
    )

    # Now escalate because the reviewer cannot resolve it.
    escalate_response = client.patch(
        "/exceptions/CASE-API-ESCALATE-001",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "escalated",
            "resolution_notes": (
                "Additional senior review is required "
                "to determine the appropriate resolution."
            ),
        },
    )

    assert escalate_response.status_code == 200

    data = escalate_response.json()
    case = data["exception_case"]

    assert case["case_id"] == "CASE-API-ESCALATE-001"
    assert case["status"] == "escalated"
    assert (
        case["resolution_notes"]
        == (
            "Additional senior review is required "
            "to determine the appropriate resolution."
        )
    )

    # Core reconciliation facts remain unchanged.
    assert case["transaction_id"] == "TXN-API-ESCALATE-001"
    assert case["reconciliation_status"] == "amount_mismatch"
    assert case["priority"] == "high"


def test_operations_cannot_escalate_exception_case():
    db = TestSessionLocal()

    try:
        save_exception_case(
            db=db,
            exception_case=make_exception_case(
                case_id="CASE-API-ESCALATE-AUTH-002",
                transaction_id="TXN-API-ESCALATE-AUTH-002",
            ),
        )
    finally:
        db.close()

    token = create_test_auth_token(
        employee_id="EMP-EXCEPTION-ESCALATE-AUTH-002",
        username="exception_escalate_auth_002",
        role="operations",
    )

    # Operations must not be able to start an investigation either.
    investigate_response = client.patch(
        "/exceptions/CASE-API-ESCALATE-AUTH-002",
        headers={
            "Authorization": f"Bearer {token}",
        },
        json={
            "status": "investigating",
        },
    )

    assert investigate_response.status_code == 403

    data = investigate_response.json()

    assert "not authorized" in data["detail"].lower()