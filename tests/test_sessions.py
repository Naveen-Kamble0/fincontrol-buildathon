from datetime import datetime, timedelta, timezone

import pytest

from backend.employee_account import create_employee_account
from backend.identity import EmployeeIdentity
from backend.models import EmployeeSessionRecord
from backend.sessions import (
    SessionError,
    authenticate_session,
    create_employee_session,
    get_active_session,
    revoke_employee_session,
)


def create_test_employee(
    db,
    employee_id="EMP-SESSION-001",
    username="session001",
    password="StrongPassword123!",
    role="reviewer",
):
    return create_employee_account(
        db=db,
        employee_id=employee_id,
        username=username,
        password=password,
        role=role,
    )


def test_session_creation_returns_random_token():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-001",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        assert token
        assert len(token) > 40

    finally:
        db.close()


def test_session_tokens_are_different():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-002",
            role="reviewer",
        )

        first_token = create_employee_session(
            db=db,
            identity=identity,
        )

        second_token = create_employee_session(
            db=db,
            identity=identity,
        )

        assert first_token != second_token

    finally:
        db.close()


def test_raw_token_is_not_stored():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-003",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        record = (
            db.query(EmployeeSessionRecord)
            .filter(
                EmployeeSessionRecord.employee_id
                == "EMP-SESSION-003"
            )
            .first()
        )

        assert record is not None
        assert record.token_hash != token
        assert len(record.token_hash) == 64

    finally:
        db.close()


def test_active_session_can_be_retrieved():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-004",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        record = get_active_session(
            db=db,
            token=token,
        )

        assert record is not None
        assert record.employee_id == "EMP-SESSION-004"
        assert record.is_active is True
        assert record.revoked_at is None

    finally:
        db.close()


def test_invalid_token_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        record = get_active_session(
            db=db,
            token="invalid-session-token",
        )

        assert record is None

    finally:
        db.close()


def test_expired_session_is_not_active():
    from tests.conftest import TestSessionLocal
    from backend.sessions import _hash_token

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-005",
            role="reviewer",
        )

        token = "expired-test-token"

        now = datetime.now(timezone.utc)

        record = EmployeeSessionRecord(
            session_id="SES-EXPIRED-001",
            employee_id=identity.employee_id,
            token_hash=_hash_token(token),
            created_at=now - timedelta(minutes=60),
            expires_at=now - timedelta(minutes=30),
            revoked_at=None,
            is_active=True,
        )

        db.add(record)
        db.commit()

        assert get_active_session(
            db=db,
            token=token,
        ) is None

    finally:
        db.close()


def test_session_authentication_reconstructs_identity():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_test_employee(
            db=db,
            employee_id="EMP-SESSION-006",
            username="session006",
            role="senior_reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-006",
            role="senior_reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        authenticated_identity = authenticate_session(
            db=db,
            token=token,
        )

        assert authenticated_identity.employee_id == (
            "EMP-SESSION-006"
        )
        assert authenticated_identity.role == (
            "senior_reviewer"
        )

    finally:
        db.close()


def test_session_uses_current_employee_role():
    from tests.conftest import TestSessionLocal
    from backend.employee_account import (
        get_employee_account,
    )

    db = TestSessionLocal()

    try:
        create_test_employee(
            db=db,
            employee_id="EMP-SESSION-007",
            username="session007",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-007",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        account = get_employee_account(
            db=db,
            employee_id="EMP-SESSION-007",
        )

        assert account is not None

        account.role = "senior_reviewer"
        db.commit()

        authenticated_identity = authenticate_session(
            db=db,
            token=token,
        )

        assert authenticated_identity.role == (
            "senior_reviewer"
        )

    finally:
        db.close()


def test_inactive_employee_cannot_authenticate_session():
    from tests.conftest import TestSessionLocal
    from backend.employee_account import (
        set_employee_active_status,
    )

    db = TestSessionLocal()

    try:
        create_test_employee(
            db=db,
            employee_id="EMP-SESSION-008",
            username="session008",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-008",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-SESSION-008",
            is_active=False,
        )

        with pytest.raises(SessionError):
            authenticate_session(
                db=db,
                token=token,
            )

    finally:
        db.close()


def test_session_can_be_revoked():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-009",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        revoke_employee_session(
            db=db,
            token=token,
        )

        assert get_active_session(
            db=db,
            token=token,
        ) is None

    finally:
        db.close()


def test_invalid_session_authentication_fails():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        with pytest.raises(SessionError):
            authenticate_session(
                db=db,
                token="invalid-session-token",
            )

    finally:
        db.close()


def test_invalid_session_duration_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-010",
            role="reviewer",
        )

        with pytest.raises(SessionError):
            create_employee_session(
                db=db,
                identity=identity,
                duration_minutes=0,
            )

    finally:
        db.close()

def test_session_creation_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_test_employee(
            db=db,
            employee_id="EMP-SESSION-AUDIT-001",
            username="session_audit001",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-AUDIT-001",
            role="reviewer",
        )

        create_employee_session(
            db=db,
            identity=identity,
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-SESSION-AUDIT-001",
        )

        assert len(history) == 2

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "session_created"
        assert history[1].success is True
        assert history[1].details == (
            "Employee session created successfully."
        )

    finally:
        db.close()


def test_session_revocation_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_test_employee(
            db=db,
            employee_id="EMP-SESSION-AUDIT-002",
            username="session_audit002",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-AUDIT-002",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        revoke_employee_session(
            db=db,
            token=token,
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-SESSION-AUDIT-002",
        )

        assert len(history) == 3

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "session_created"
        assert history[1].success is True

        assert history[2].action == "session_revoked"
        assert history[2].success is True

    finally:
        db.close()

def test_expired_session_is_marked_inactive():
    from tests.conftest import TestSessionLocal
    from backend.sessions import _hash_token

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-EXPIRED-001",
            role="reviewer",
        )

        token = "expired-inactive-test-token"

        now = datetime.now(timezone.utc)

        record = EmployeeSessionRecord(
            session_id="SES-EXPIRED-INACTIVE-001",
            employee_id=identity.employee_id,
            token_hash=_hash_token(token),
            created_at=now - timedelta(minutes=60),
            expires_at=now - timedelta(minutes=30),
            revoked_at=None,
            is_active=True,
        )

        db.add(record)
        db.commit()

        result = get_active_session(
            db=db,
            token=token,
        )

        assert result is None

        db.refresh(record)

        assert record.is_active is False
        assert record.revoked_at is not None

    finally:
        db.close()

def test_expired_session_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )
    from backend.sessions import _hash_token

    db = TestSessionLocal()

    try:
        employee_id = "EMP-SESSION-EXPIRED-AUDIT-001"
        token = "expired-audit-test-token"

        now = datetime.now(timezone.utc)

        record = EmployeeSessionRecord(
            session_id="SES-EXPIRED-AUDIT-001",
            employee_id=employee_id,
            token_hash=_hash_token(token),
            created_at=now - timedelta(minutes=60),
            expires_at=now - timedelta(minutes=30),
            revoked_at=None,
            is_active=True,
        )

        db.add(record)
        db.commit()

        result = get_active_session(
            db=db,
            token=token,
        )

        assert result is None

        history = get_employee_security_audit(
            db=db,
            employee_id=employee_id,
        )

        assert len(history) == 1
        assert history[0].action == "session_expired"
        assert history[0].success is True

    finally:
        db.close()

def test_revoking_one_session_does_not_revoke_another():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        identity = EmployeeIdentity(
            employee_id="EMP-SESSION-MULTI-001",
            role="reviewer",
        )

        first_token = create_employee_session(
            db=db,
            identity=identity,
        )

        second_token = create_employee_session(
            db=db,
            identity=identity,
        )

        assert first_token != second_token

        revoke_employee_session(
            db=db,
            token=first_token,
        )

        first_session = get_active_session(
            db=db,
            token=first_token,
        )

        second_session = get_active_session(
            db=db,
            token=second_token,
        )

        assert first_session is None

        assert second_session is not None
        assert second_session.employee_id == (
            "EMP-SESSION-MULTI-001"
        )
        assert second_session.is_active is True
        assert second_session.revoked_at is None

    finally:
        db.close()