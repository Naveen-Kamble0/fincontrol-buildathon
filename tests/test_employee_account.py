import pytest

from backend.employee_account import (
    EmployeeAccountError,
    change_employee_password,
    create_employee_account,
    get_employee_account,
    get_employee_account_by_username,
    set_employee_active_status,
)


def test_create_employee_account_stores_hash_not_password():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        record = create_employee_account(
            db=db,
            employee_id="EMP-001",
            username="employee001",
            password="StrongPassword123!",
            role="operations",
        )

        assert record.employee_id == "EMP-001"
        assert record.username == "employee001"
        assert record.role == "operations"
        assert record.is_active is True

        assert record.password_hash != "StrongPassword123!"
        assert record.password_hash.startswith("$argon2")

    finally:
        db.close()


def test_get_employee_account():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-002",
            username="employee002",
            password="StrongPassword123!",
            role="reviewer",
        )

        record = get_employee_account(
            db=db,
            employee_id="EMP-002",
        )

        assert record is not None
        assert record.employee_id == "EMP-002"
        assert record.role == "reviewer"

    finally:
        db.close()


def test_get_employee_account_by_username():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-003",
            username="employee003",
            password="StrongPassword123!",
            role="senior_reviewer",
        )

        record = get_employee_account_by_username(
            db=db,
            username="employee003",
        )

        assert record is not None
        assert record.employee_id == "EMP-003"
        assert record.role == "senior_reviewer"

    finally:
        db.close()


def test_invalid_role_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        with pytest.raises(EmployeeAccountError):
            create_employee_account(
                db=db,
                employee_id="EMP-004",
                username="employee004",
                password="StrongPassword123!",
                role="super_admin",
            )

    finally:
        db.close()


def test_duplicate_employee_id_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-005",
            username="employee005",
            password="StrongPassword123!",
            role="operations",
        )

        with pytest.raises(EmployeeAccountError):
            create_employee_account(
                db=db,
                employee_id="EMP-005",
                username="different_username",
                password="AnotherPassword123!",
                role="reviewer",
            )

    finally:
        db.close()


def test_duplicate_username_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-006",
            username="employee006",
            password="StrongPassword123!",
            role="operations",
        )

        with pytest.raises(EmployeeAccountError):
            create_employee_account(
                db=db,
                employee_id="EMP-007",
                username="employee006",
                password="AnotherPassword123!",
                role="reviewer",
            )

    finally:
        db.close()


def test_employee_can_be_deactivated():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-008",
            username="employee008",
            password="StrongPassword123!",
            role="reviewer",
        )

        updated = set_employee_active_status(
            db=db,
            employee_id="EMP-008",
            is_active=False,
        )

        assert updated.is_active is False

        retrieved = get_employee_account(
            db=db,
            employee_id="EMP-008",
        )

        assert retrieved is not None
        assert retrieved.is_active is False

    finally:
        db.close()


def test_employee_can_be_reactivated():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-009",
            username="employee009",
            password="StrongPassword123!",
            role="operations",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-009",
            is_active=False,
        )

        updated = set_employee_active_status(
            db=db,
            employee_id="EMP-009",
            is_active=True,
        )

        assert updated.is_active is True

    finally:
        db.close()

def test_employee_can_change_password():
    from tests.conftest import TestSessionLocal
    from backend.passwords import verify_password

    db = TestSessionLocal()

    try:
        record = create_employee_account(
            db=db,
            employee_id="EMP-010",
            username="employee010",
            password="OldPassword123!",
            role="operations",
        )

        old_hash = record.password_hash

        updated = change_employee_password(
            db=db,
            employee_id="EMP-010",
            current_password="OldPassword123!",
            new_password="NewPassword456!",
        )

        assert updated.password_hash != old_hash
        assert updated.password_hash != "NewPassword456!"

        assert verify_password(
            "NewPassword456!",
            updated.password_hash,
        ) is True

        assert verify_password(
            "OldPassword123!",
            updated.password_hash,
        ) is False

    finally:
        db.close()


def test_wrong_current_password_is_rejected():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-011",
            username="employee011",
            password="OldPassword123!",
            role="reviewer",
        )

        with pytest.raises(EmployeeAccountError):
            change_employee_password(
                db=db,
                employee_id="EMP-011",
                current_password="WrongPassword123!",
                new_password="NewPassword456!",
            )

    finally:
        db.close()


def test_new_password_must_differ_from_current_password():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-012",
            username="employee012",
            password="SamePassword123!",
            role="operations",
        )

        with pytest.raises(EmployeeAccountError):
            change_employee_password(
                db=db,
                employee_id="EMP-012",
                current_password="SamePassword123!",
                new_password="SamePassword123!",
            )

    finally:
        db.close()


def test_inactive_employee_cannot_change_password():
    from tests.conftest import TestSessionLocal

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-013",
            username="employee013",
            password="OldPassword123!",
            role="reviewer",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-013",
            is_active=False,
        )

        with pytest.raises(EmployeeAccountError):
            change_employee_password(
                db=db,
                employee_id="EMP-013",
                current_password="OldPassword123!",
                new_password="NewPassword456!",
            )

    finally:
        db.close()

def test_changing_password_revokes_active_sessions():
    from tests.conftest import TestSessionLocal
    from backend.identity import EmployeeIdentity
    from backend.sessions import (
        create_employee_session,
        get_active_session,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-014",
            username="employee014",
            password="OldPassword123!",
            role="reviewer",
        )

        identity = EmployeeIdentity(
            employee_id="EMP-014",
            role="reviewer",
        )

        token = create_employee_session(
            db=db,
            identity=identity,
        )

        assert get_active_session(
            db=db,
            token=token,
        ) is not None

        change_employee_password(
            db=db,
            employee_id="EMP-014",
            current_password="OldPassword123!",
            new_password="NewPassword456!",
        )

        assert get_active_session(
            db=db,
            token=token,
        ) is None

    finally:
        db.close()

def test_changing_password_revokes_all_active_sessions_only_for_employee():
    from tests.conftest import TestSessionLocal
    from backend.identity import EmployeeIdentity
    from backend.sessions import (
        create_employee_session,
        get_active_session,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-015",
            username="employee015",
            password="OldPassword123!",
            role="reviewer",
        )

        create_employee_account(
            db=db,
            employee_id="EMP-016",
            username="employee016",
            password="OtherPassword123!",
            role="operations",
        )

        identity_one = EmployeeIdentity(
            employee_id="EMP-015",
            role="reviewer",
        )

        identity_two = EmployeeIdentity(
            employee_id="EMP-016",
            role="operations",
        )

        first_token = create_employee_session(
            db=db,
            identity=identity_one,
        )

        second_token = create_employee_session(
            db=db,
            identity=identity_one,
        )

        other_employee_token = create_employee_session(
            db=db,
            identity=identity_two,
        )

        assert get_active_session(
            db=db,
            token=first_token,
        ) is not None

        assert get_active_session(
            db=db,
            token=second_token,
        ) is not None

        assert get_active_session(
            db=db,
            token=other_employee_token,
        ) is not None

        change_employee_password(
            db=db,
            employee_id="EMP-015",
            current_password="OldPassword123!",
            new_password="NewPassword456!",
        )

        assert get_active_session(
            db=db,
            token=first_token,
        ) is None

        assert get_active_session(
            db=db,
            token=second_token,
        ) is None

        assert get_active_session(
            db=db,
            token=other_employee_token,
        ) is not None

    finally:
        db.close()

def test_account_creation_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUDIT-ACCOUNT-001",
            username="audit_account001",
            password="StrongPassword123!",
            role="operations",
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-ACCOUNT-001",
        )

        assert len(history) == 1
        assert history[0].action == "account_created"
        assert history[0].success is True
        assert "operations" in history[0].details

    finally:
        db.close()


def test_password_change_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUDIT-PASSWORD-001",
            username="audit_password001",
            password="OldPassword123!",
            role="reviewer",
        )

        change_employee_password(
            db=db,
            employee_id="EMP-AUDIT-PASSWORD-001",
            current_password="OldPassword123!",
            new_password="NewPassword456!",
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-PASSWORD-001",
        )

        assert len(history) == 2

        assert history[0].action == "account_created"
        assert history[0].success is True

        assert history[1].action == "password_changed"
        assert history[1].success is True
        assert (
            history[1].details
            == (
                "Employee password changed successfully. "
                "All active employee sessions were revoked."
            )
        )

    finally:
        db.close()


def test_account_deactivation_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUDIT-STATUS-001",
            username="audit_status001",
            password="StrongPassword123!",
            role="operations",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-AUDIT-STATUS-001",
            is_active=False,
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-STATUS-001",
        )

        assert len(history) == 2

        assert history[1].action == "account_deactivated"
        assert history[1].success is True
        assert "False" in history[1].details

    finally:
        db.close()


def test_account_reactivation_creates_security_audit_event():
    from tests.conftest import TestSessionLocal
    from backend.employee_security_audit import (
        get_employee_security_audit,
    )

    db = TestSessionLocal()

    try:
        create_employee_account(
            db=db,
            employee_id="EMP-AUDIT-STATUS-002",
            username="audit_status002",
            password="StrongPassword123!",
            role="operations",
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-AUDIT-STATUS-002",
            is_active=False,
        )

        set_employee_active_status(
            db=db,
            employee_id="EMP-AUDIT-STATUS-002",
            is_active=True,
        )

        history = get_employee_security_audit(
            db=db,
            employee_id="EMP-AUDIT-STATUS-002",
        )

        assert len(history) == 3

        assert history[1].action == "account_deactivated"
        assert history[1].success is True

        assert history[2].action == "account_activated"
        assert history[2].success is True
        assert "True" in history[2].details

    finally:
        db.close()