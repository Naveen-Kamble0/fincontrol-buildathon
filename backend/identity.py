from dataclasses import dataclass
from typing import Literal


EmployeeRole = Literal[
    "operations",
    "reviewer",
    "senior_reviewer",
    "admin",
]


class IdentityError(Exception):
    """Raised when an employee identity is invalid."""


@dataclass(frozen=True)
class EmployeeIdentity:
    """
    Represents the authenticated employee context.

    This is an internal identity abstraction for the current
    system architecture. It does not perform authentication itself.
    """

    employee_id: str
    role: EmployeeRole

    def __post_init__(self) -> None:
        if not self.employee_id.strip():
            raise IdentityError(
                "A non-empty employee ID is required."
            )