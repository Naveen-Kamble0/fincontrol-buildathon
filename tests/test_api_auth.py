

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api_auth import get_current_employee
from backend.database import get_db
from backend.employee_account import create_employee_account
from backend.sessions import create_employee_session
from backend.identity import EmployeeIdentity
from tests.conftest import TestSessionLocal


def create_test_app():
    app = FastAPI()

    @app.get("/protected")
    def protected_route(
        identity: EmployeeIdentity = __import__(
            "fastapi"
        ).Depends(get_current_employee),
    ):
        return {
            "employee_id": identity.employee_id,
            "role": identity.role,
        }

    return app


def test_missing_authorization_is_rejected():
    app = create_test_app()
    client = TestClient(app)

    response = client.get("/protected")

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Authentication required."
    )


def test_invalid_authorization_header_is_rejected():
    app = create_test_app()
    client = TestClient(app)

    response = client.get(
        "/protected",
        headers={
            "Authorization": "Basic something"
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Invalid authentication header."
    )


def test_invalid_bearer_token_is_rejected():
    app = create_test_app()
    client = TestClient(app)

    response = client.get(
        "/protected",
        headers={
            "Authorization": "Bearer invalid-token"
        },
    )

    assert response.status_code == 401
    assert "Invalid or expired" in response.json()["detail"]


def test_valid_session_authenticates_employee():
    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-API-AUTH-001",
            username="api_auth001",
            password="StrongPassword123!",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-API-AUTH-001",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

    finally:
        db.close()

    app = create_test_app()

    def override_get_db():
        db = TestSessionLocal()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)

    response = client.get(
        "/protected",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["employee_id"] == "EMP-API-AUTH-001"
    assert data["role"] == "reviewer"


def test_inactive_employee_session_is_rejected():
    from backend.employee_account import (
        set_employee_active_status,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-API-AUTH-002",
            username="api_auth002",
            password="StrongPassword123!",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-API-AUTH-002",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-API-AUTH-002",
            is_active=False,
        )

    finally:
        db.close()

    app = create_test_app()

    def override_get_db():
        db = TestSessionLocal()

        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    client = TestClient(app)

    response = client.get(
        "/protected",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401