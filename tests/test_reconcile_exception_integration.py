from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend.database import get_db
from backend.employee_account import create_employee_account
from backend.main import app
from backend.repository import (
    get_exception_cases,
    save_settlements,
    save_transactions,
)
from backend.schemas import SettlementRecord, Transaction
from tests.conftest import TestSessionLocal


client = TestClient(app)


def override_get_db():
    db = TestSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def get_reviewer_auth_headers(
    employee_id: str,
    username: str,
) -> dict[str, str]:
    """
    Create a reviewer test account, authenticate it,
    and return the bearer authorization headers.
    """

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id=employee_id,
            username=username,
            password="StrongPassword123!",
            role="reviewer",
        )
    finally:
        db.close()

    response = client.post(
        "/auth/login",
        json={
            "username": username,
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    token = data["access_token"]

    return {
        "Authorization": f"Bearer {token}",
    }


def test_reconcile_persists_exception_case():
    headers = get_reviewer_auth_headers(
        employee_id="EMP-RECON-AUTH-001",
        username="recon_auth001",
    )

    response = client.post(
        "/reconcile",
        headers=headers,
        json={
            "transactions": [
                {
                    "transaction_id": "TXN-API-001",
                    "merchant_id": "MERCHANT-API-001",
                    "amount_minor": 150000,
                    "currency": "INR",
                    "transaction_type": "payment",
                    "status": "successful",
                    "occurred_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "reference_id": "REF-API-001",
                }
            ],
            "settlements": [
                {
                    "settlement_id": "SET-API-001",
                    "transaction_id": "TXN-API-001",
                    "settled_amount_minor": 149000,
                    "currency": "INR",
                    "settlement_status": "settled",
                    "settled_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }
            ],
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "completed"
    assert body["record_count"] == 1
    assert body["exception_case_count"] == 1
    assert body["results"][0]["status"] == "amount_mismatch"

    db = TestSessionLocal()

    try:
        cases = get_exception_cases(db)

        assert any(
            case.transaction_id == "TXN-API-001"
            and case.reconciliation_status == "amount_mismatch"
            and case.priority == "high"
            for case in cases
        )

    finally:
        db.close()


def test_reconcile_matched_transaction_creates_no_exception_case():
    headers = get_reviewer_auth_headers(
        employee_id="EMP-RECON-AUTH-002",
        username="recon_auth002",
    )

    response = client.post(
        "/reconcile",
        headers=headers,
        json={
            "transactions": [
                {
                    "transaction_id": "TXN-API-MATCHED-001",
                    "merchant_id": "MERCHANT-API-002",
                    "amount_minor": 100000,
                    "currency": "INR",
                    "transaction_type": "payment",
                    "status": "successful",
                    "occurred_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "reference_id": "REF-API-MATCHED-001",
                }
            ],
            "settlements": [
                {
                    "settlement_id": "SET-API-MATCHED-001",
                    "transaction_id": "TXN-API-MATCHED-001",
                    "settled_amount_minor": 100000,
                    "currency": "INR",
                    "settlement_status": "settled",
                    "settled_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }
            ],
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "completed"
    assert body["record_count"] == 1
    assert body["exception_case_count"] == 0
    assert body["results"][0]["status"] == "matched"


def test_reconcile_database_persists_exception_case():
    db = TestSessionLocal()

    try:
        transaction = Transaction(
            transaction_id="TXN-DB-API-001",
            merchant_id="MERCHANT-DB-001",
            amount_minor=200000,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
            reference_id="REF-DB-API-001",
        )

        settlement = SettlementRecord(
            settlement_id="SET-DB-API-001",
            transaction_id="TXN-DB-API-001",
            settled_amount_minor=199000,
            currency="INR",
            settlement_status="settled",
            settled_at=datetime.now(timezone.utc),
        )

        save_transactions(
            db=db,
            transactions=[transaction],
            source="integration-test",
        )

        save_settlements(
            db=db,
            settlements=[settlement],
            source="integration-test",
        )

    finally:
        db.close()

    headers = get_reviewer_auth_headers(
        employee_id="EMP-RECON-AUTH-003",
        username="recon_auth003",
    )

    response = client.post(
        "/reconcile/database",
        headers=headers,
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "completed"
    assert body["exception_case_count"] >= 1

    assert any(
        result["transaction_id"] == "TXN-DB-API-001"
        and result["status"] == "amount_mismatch"
        for result in body["results"]
    )


def test_reconcile_returns_correct_exception_case_count():
    headers = get_reviewer_auth_headers(
        employee_id="EMP-RECON-AUTH-004",
        username="recon_auth004",
    )

    response = client.post(
        "/reconcile",
        headers=headers,
        json={
            "transactions": [
                {
                    "transaction_id": "TXN-API-COUNT-001",
                    "merchant_id": "MERCHANT-COUNT-001",
                    "amount_minor": 50000,
                    "currency": "INR",
                    "transaction_type": "payment",
                    "status": "successful",
                    "occurred_at": datetime.now(
                        timezone.utc
                    ).isoformat(),
                }
            ],
            "settlements": [],
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["record_count"] == 1
    assert body["exception_case_count"] == 1
    assert body["results"][0]["status"] == "missing_in_settlement"