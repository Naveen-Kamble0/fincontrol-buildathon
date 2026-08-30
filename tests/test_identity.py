import pytest

from backend.identity import (
    EmployeeIdentity,
    IdentityError,
)


def test_employee_identity_is_created():
    identity = EmployeeIdentity(
        employee_id="EMP-001",
        role="reviewer",
    )

    assert identity.employee_id == "EMP-001"
    assert identity.role == "reviewer"


def test_employee_identity_is_immutable():
    identity = EmployeeIdentity(
        employee_id="EMP-002",
        role="operations",
    )

    with pytest.raises(Exception):
        identity.role = "admin"


def test_empty_employee_id_is_rejected():
    with pytest.raises(IdentityError):
        EmployeeIdentity(
            employee_id="   ",
            role="reviewer",
        )


def test_supported_roles_are_accepted():
    roles = [
        "operations",
        "reviewer",
        "senior_reviewer",
        "admin",
    ]

    for role in roles:
        identity = EmployeeIdentity(
            employee_id=f"EMP-{role}",
            role=role,
        )

        assert identity.role == role