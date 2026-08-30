from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


TransactionType = Literal[
    "payment",
    "refund",
    "chargeback",
    "fee",
    "adjustment",
]

TransactionStatus = Literal[
    "pending",
    "successful",
    "failed",
    "reversed",
]

SettlementStatus = Literal[
    "settled",
    "pending",
    "failed",
]
ExceptionCaseStatus = Literal[
    "open",
    "assigned",
    "investigating",
    "escalated",
    "resolved",
    "closed",
]


class Transaction(BaseModel):
    """
    Canonical financial transaction representation.

    Monetary values are stored in minor currency units.
    For INR, 100 paise = ₹1.
    """

    model_config = ConfigDict(extra="forbid")

    transaction_id: str = Field(
        min_length=1,
        max_length=100,
    )

    merchant_id: str = Field(
        min_length=1,
        max_length=100,
    )

    amount_minor: int = Field(gt=0)

    currency: str = Field(
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
    )

    transaction_type: TransactionType
    status: TransactionStatus

    occurred_at: datetime

    reference_id: str | None = Field(
        default=None,
        max_length=100,
    )


class SettlementRecord(BaseModel):
    """
    Represents a transaction reported by an external settlement source.
    """

    model_config = ConfigDict(extra="forbid")

    settlement_id: str = Field(
        min_length=1,
        max_length=100,
    )

    transaction_id: str = Field(
        min_length=1,
        max_length=100,
    )

    settled_amount_minor: int = Field(ge=0)

    currency: str = Field(
        min_length=3,
        max_length=3,
        pattern=r"^[A-Z]{3}$",
    )

    settlement_status: SettlementStatus

    settled_at: datetime


class TransactionIngestionRequest(BaseModel):
    """
    API request for ingesting transaction records.

    The source identifies where the records originated.
    The transaction records themselves are supplied by the caller.
    """

    model_config = ConfigDict(extra="forbid")

    source: str = Field(
        min_length=1,
        max_length=50,
    )

    rows: list[Transaction] = Field(
        min_length=1,
    )


class SettlementIngestionRequest(BaseModel):
    """
    API request for ingesting settlement records.

    The source identifies where the records originated.
    The settlement records themselves are supplied by the caller.
    """

    model_config = ConfigDict(extra="forbid")

    source: str = Field(
        min_length=1,
        max_length=50,
    )

    rows: list[SettlementRecord] = Field(
        min_length=1,
    )
class ReconciliationRequest(BaseModel):
    """
    API request for running deterministic reconciliation.

    Both internal transactions and external settlements are
    supplied by the caller.
    """

    model_config = ConfigDict(extra="forbid")

    transactions: list[Transaction] = Field(
        min_length=0,
    )

    settlements: list[SettlementRecord] = Field(
        min_length=0,
    )
class ExceptionCase(BaseModel):
    """
    Represents a financial reconciliation exception that
    requires operational investigation and resolution.
    """

    model_config = ConfigDict(extra="forbid")

    case_id: str = Field(
        min_length=1,
        max_length=100,
    )

    transaction_id: str = Field(
        min_length=1,
        max_length=100,
    )

    reconciliation_status: str = Field(
        min_length=1,
        max_length=50,
    )

    priority: Literal[
        "low",
        "medium",
        "high",
        "critical",
    ]

    requires_human_review: bool

    reason: str = Field(
        min_length=1,
        max_length=500,
    )

    status: ExceptionCaseStatus = "open"

    assigned_to: str | None = Field(
        default=None,
        max_length=100,
    )

    created_at: datetime
    updated_at: datetime

    resolved_at: datetime | None = None

    resolution_notes: str | None = Field(
        default=None,
        max_length=1000,
    )

class ExceptionCaseUpdateRequest(BaseModel):
    """
    API request for updating operational fields of an exception case.

    Core reconciliation facts cannot be modified through this request.
    """

    model_config = ConfigDict(extra="forbid")

    status: ExceptionCaseStatus | None = None

    assigned_to: str | None = Field(
        default=None,
        max_length=100,
    )

    resolution_notes: str | None = Field(
        default=None,
        max_length=1000,
    )

class EmployeeLoginRequest(BaseModel):
    """
    API request for employee authentication.

    The client supplies only the username and plaintext password
    for the authentication request. The password is never stored.
    """

    model_config = ConfigDict(extra="forbid")

    username: str = Field(
        min_length=1,
        max_length=150,
    )

    password: str = Field(
        min_length=1,
    )


class EmployeeLoginResponse(BaseModel):
    """
    Response returned after successful employee authentication.
    """

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    employee_id: str
    role: str

class InitialAdminSetupRequest(BaseModel):
    """
    Request used to create the first FinControl AI administrator.

    This endpoint is only available while no employee accounts
    exist in the database.
    """

    model_config = ConfigDict(extra="forbid")

    employee_id: str = Field(
        min_length=1,
        max_length=100,
    )

    username: str = Field(
        min_length=1,
        max_length=150,
    )

    password: str = Field(
        min_length=1,
    )


class InitialAdminSetupResponse(BaseModel):
    """
    Response returned after the initial administrator is created.
    """

    message: str
    employee_id: str
    username: str
    role: Literal["admin"] = "admin"

class RazorpayEmployeeCreateRequest(BaseModel):
    """
    Request for creating a Razorpay employee profile
    inside FinControl AI.
    """

    model_config = ConfigDict(extra="forbid")
    role: Literal[
        "operations",
        "reviewer",
        "senior_reviewer",
    ]
    employee_id: str = Field(
        min_length=1,
        max_length=100,
    )

    razorpay_employee_id: str = Field(
        min_length=1,
        max_length=100,
    )

    full_name: str = Field(
        min_length=1,
        max_length=150,
    )

    corporate_email: str = Field(
        min_length=3,
        max_length=254,
    )

    department: str | None = Field(
        default=None,
        max_length=100,
    )

    designation: str | None = Field(
        default=None,
        max_length=100,
    )


class RazorpayEmployeeProfile(BaseModel):
    """
    Razorpay employee profile returned by FinControl AI.
    """

    model_config = ConfigDict(from_attributes=True)

    employee_id: str
    razorpay_employee_id: str
    full_name: str
    corporate_email: str
    department: str | None = None
    designation: str | None = None
    created_at: datetime
    updated_at: datetime

class EmployeeInvitationCreateRequest(BaseModel):
    """
    Request for creating an employee account invitation.

    The employee profile must already exist.
    """

    model_config = ConfigDict(extra="forbid")

    employee_id: str = Field(
        min_length=1,
        max_length=100,
    )


class EmployeeInvitationCreateResponse(BaseModel):
    """
    Response containing the development invitation token.

    In production, the token would be delivered through
    the organization's approved invitation channel.
    """

    message: str
    employee_id: str
    invitation_token: str
    expires_at: datetime


class EmployeeInvitationAcceptRequest(BaseModel):
    """
    Request used by an invited employee to complete
    their FinControl account setup.
    """

    model_config = ConfigDict(extra="forbid")

    token: str = Field(
        min_length=1,
        max_length=500,
    )

    username: str = Field(
        min_length=1,
        max_length=150,
    )

    password: str = Field(
        min_length=1,
    )


class EmployeeInvitationAcceptResponse(BaseModel):
    """
    Response returned after successful invitation acceptance.
    """

    message: str
    employee_id: str
    username: str
    role: str



