from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.database import Base, engine, get_db
from backend import models
from backend.exception_workflow import persist_exception_cases
from backend.ingestion import (
    IngestionError,
    ingest_settlements,
    ingest_transactions,
)
from backend.exception_authorized import (
    update_exception_case_authorized,
)

from backend.investigation import investigate_exception
from backend.reconciliation import reconcile_transactions
from backend.audit import get_exception_case_audit
from backend.api_auth import get_current_employee
from backend.authorization import (
    ACTION_INGEST,
    ACTION_RECONCILE,
    ACTION_VIEW,
    ACTION_VIEW_AUDIT,
    AuthorizationError,
    authorize,
)
from backend.authentication import (
    AuthenticationError,
    authenticate_employee_account,
)
from backend.employee_account import (
    EmployeeAccountError,
    create_employee_account,
)
from backend.employee_management import (
    EmployeeManagementError,
    create_razorpay_employee,
    provision_razorpay_employee,
    get_all_employee_profiles,
    get_employee_profile,
    accept_employee_invitation,
)
from backend.sessions import (
    SessionError,
    
    create_employee_session,
    revoke_employee_session,
)

from backend.identity import EmployeeIdentity

from backend.metrics import summarize_reconciliation
from backend.repository import (
    RepositoryError,
    get_exception_case,
    get_exception_cases,
    get_settlements,
    get_transactions,
    save_settlements,
    save_transactions,
    
)
from backend.schemas import (
    EmployeeLoginRequest,
    EmployeeLoginResponse,
    InitialAdminSetupRequest,
    InitialAdminSetupResponse,
    ExceptionCaseUpdateRequest,
    ReconciliationRequest,
    SettlementIngestionRequest,
    TransactionIngestionRequest,
    RazorpayEmployeeCreateRequest,
    RazorpayEmployeeProfile,
    EmployeeInvitationCreateResponse,
    EmployeeInvitationAcceptRequest,
    EmployeeInvitationAcceptResponse,
)


app = FastAPI(
    title="FinControl AI",
    description="Financial operations controller for FinNova Capital",
    version="0.1.0",
)
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post(
    "/employees/razorpay",
    response_model=EmployeeInvitationCreateResponse,
)
def create_razorpay_employee_endpoint(
    request: RazorpayEmployeeCreateRequest,
    current_employee: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> EmployeeInvitationCreateResponse:
    """
    Provision a Razorpay employee and create an account
    setup invitation.
    """

    try:
        result = provision_razorpay_employee(
            db=db,
            current_employee=current_employee,
            employee_id=request.employee_id,
            razorpay_employee_id=request.razorpay_employee_id,
            full_name=request.full_name,
            corporate_email=request.corporate_email,
            role=request.role,
            department=request.department,
            designation=request.designation,
        )

    except EmployeeManagementError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    invitation = result["invitation"]

    return EmployeeInvitationCreateResponse(
        message="Employee provisioned successfully. Account setup invitation created.",
        employee_id=request.employee_id,
        invitation_token=result["invitation_token"],
        expires_at=invitation.expires_at,
    )


@app.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "service": "FinControl AI",
        "version": "0.1.0",
    }

@app.post(
    "/auth/login",
    response_model=EmployeeLoginResponse,
)
def employee_login(
    request: EmployeeLoginRequest,
    db: Session = Depends(get_db),
) -> EmployeeLoginResponse:
    """
    Authenticate an employee and create a server-side session.

    The client supplies username and password.
    The trusted employee identity comes from the database.
    """

    try:
        identity = authenticate_employee_account(
            db=db,
            username=request.username,
            password=request.password,
        )

        session_token = create_employee_session(
            db=db,
            identity=identity,
        )

    except AuthenticationError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
        ) from exc

    except SessionError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    return EmployeeLoginResponse(
        access_token=session_token,
        token_type="bearer",
        employee_id=identity.employee_id,
        role=identity.role,
    )

@app.post(
    "/auth/accept-invitation",
    response_model=EmployeeInvitationAcceptResponse,
)
def accept_employee_invitation_endpoint(
    request: EmployeeInvitationAcceptRequest,
    db: Session = Depends(get_db),
) -> EmployeeInvitationAcceptResponse:
    """
    Allow an invited employee to complete their
    FinControl account setup.
    """

    try:
        account = accept_employee_invitation(
            db=db,
            token=request.token,
            username=request.username,
            password=request.password,
        )

    except EmployeeManagementError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return EmployeeInvitationAcceptResponse(
        message="Employee account created successfully.",
        employee_id=account.employee_id,
        username=account.username,
        role=account.role,
    )

@app.post("/auth/logout")
def employee_logout(
    identity: EmployeeIdentity = Depends(get_current_employee),
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """
    Revoke the authenticated employee's current session.

    The session token is supplied through the Authorization
    Bearer header and is never stored or returned by this endpoint.
    """

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    scheme, separator, token = authorization.partition(" ")

    if (
        scheme.lower() != "bearer"
        or not separator
        or not token
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication header.",
        )

    try:
        revoke_employee_session(
            db=db,
            token=token,
        )

    except SessionError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
        ) from exc

    return {
        "status": "logged_out",
    }




@app.get(
    "/employees/razorpay",
    response_model=list[RazorpayEmployeeProfile],
)
def get_razorpay_employees_endpoint(
    current_employee: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> list[RazorpayEmployeeProfile]:
    """
    Retrieve Razorpay employees registered with FinControl AI.
    """

    try:
        records = get_all_employee_profiles(
            db=db,
            current_employee=current_employee,
        )

    except EmployeeManagementError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    return [
        RazorpayEmployeeProfile.model_validate(record)
        for record in records
    ]


@app.get(
    "/employees/razorpay/{employee_id}",
    response_model=RazorpayEmployeeProfile,
)
def get_razorpay_employee_endpoint(
    employee_id: str,
    current_employee: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> RazorpayEmployeeProfile:
    """
    Retrieve one Razorpay employee profile.
    """

    try:
        record = get_employee_profile(
            db=db,
            current_employee=current_employee,
            employee_id=employee_id,
        )

    except EmployeeManagementError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Razorpay employee profile not found.",
        )

    return RazorpayEmployeeProfile.model_validate(
        record
    )

@app.get("/exceptions/{case_id}/audit")
def get_exception_case_audit_data(
    case_id: str,
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """
    Retrieve the complete audit history for an exception case.
    """
    try:
        authorize(
            role=identity.role,
            action=ACTION_VIEW_AUDIT,
        )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    case = get_exception_case(
    
        db=db,
        case_id=case_id,
    )

    if case is None:
        raise HTTPException(
            status_code=404,
            detail=f"Exception case '{case_id}' was not found.",
        )

    history = get_exception_case_audit(
        db=db,
        case_id=case_id,
    )

    return [
    {
        "id": record.id,
        "case_id": record.case_id,
        "action": record.action,
        "previous_status": record.previous_status,
        "new_status": record.new_status,
        "assigned_to": record.assigned_to,
        "actor_employee_id": record.actor_employee_id,
        "resolution_notes": record.resolution_notes,
        "changed_at": record.changed_at,
    }
    for record in history
]


@app.post("/ingest/transactions")
def ingest_transaction_data(
    request: TransactionIngestionRequest,
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Accept, validate, and persist transaction records.

    All transaction records and the source are supplied by
    the external caller. No financial records are hard-coded.
    """

    try:
        authorize(
            role=identity.role,
            action=ACTION_INGEST,
        )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    try:
        transactions = ingest_transactions(
            [
                transaction.model_dump(mode="python")
                for transaction in request.rows
            ]
        )

        record_count = save_transactions(
            db=db,
            transactions=transactions,
            source=request.source,
        )

    except IngestionError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RepositoryError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    return {
        "status": "accepted",
        "record_count": record_count,
        "source": request.source,
        "transactions": [
            transaction.model_dump(mode="json")
            for transaction in transactions
        ],
    }


@app.post("/ingest/settlements")
def ingest_settlement_data(
    request: SettlementIngestionRequest,
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Accept, validate, and persist settlement records.

    All settlement records and the source are supplied by
    the external caller. No settlement records are hard-coded.
    """

    try:
        authorize(
            role=identity.role,
            action=ACTION_INGEST,
        )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    try:
        settlements = ingest_settlements(
            [
                settlement.model_dump(mode="python")
                for settlement in request.rows
            ]
        )

        record_count = save_settlements(
            db=db,
            settlements=settlements,
            source=request.source,
        )

    except IngestionError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RepositoryError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    return {
        "status": "accepted",
        "record_count": record_count,
        "source": request.source,
        "settlements": [
            settlement.model_dump(mode="json")
            for settlement in settlements
        ],
    }


@app.post("/reconcile")
def reconcile_data(
    request: ReconciliationRequest,
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Run deterministic reconciliation between internal transactions
    and external settlement records.

    No LLM or AI logic is used to determine reconciliation status.
    """
    try:
        authorize(
            role=identity.role,
            action=ACTION_RECONCILE,
        )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    results = reconcile_transactions(
        transactions=request.transactions,
        settlements=request.settlements,
    )

    try:
        exception_case_count = persist_exception_cases(
            db=db,
            results=results,
        )

    except RepositoryError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    summary = summarize_reconciliation(results)

    return {
        "status": "completed",
        "record_count": len(results),
        "exception_case_count": exception_case_count,
        "summary": summary.model_dump(mode="json"),
        "results": [
            {
                **result.model_dump(mode="json"),
                "investigation": investigate_exception(result).model_dump(
                    mode="json"
                ),
            }
            for result in results
        ],
    }


@app.post("/reconcile/database")
def reconcile_database(
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Run deterministic reconciliation using records stored in PostgreSQL.

    No transaction or settlement records are supplied by the caller.
    The reconciliation engine operates on records retrieved from the
    database through the repository layer.
    """
    try:
        authorize(
            role=identity.role,
            action=ACTION_RECONCILE,
        )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    transactions = get_transactions(db)
    settlements = get_settlements(db)

    results = reconcile_transactions(
        transactions=transactions,
        settlements=settlements,
    )
    try:
        exception_case_count = persist_exception_cases(
            db=db,
            results=results,
        )
    except RepositoryError as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc
    summary = summarize_reconciliation(results)
    return {
        "status": "completed",
        "transaction_count": len(transactions),
        "settlement_count": len(settlements),
        "record_count": len(results),
        "exception_case_count": exception_case_count,
        "summary": summary.model_dump(mode="json"),
        "results": [
            {
                **result.model_dump(mode="json"),
                "investigation": investigate_exception(result).model_dump(
                    mode="json"
                ),
            }
            for result in results
        ],
    }

@app.get("/exceptions")
def list_exception_cases(
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    """
    Retrieve all stored exception cases.

    Cases are returned in database creation order.
    """

    try:
        authorize(
            role=identity.role,
            action=ACTION_VIEW,
        )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    exception_cases = get_exception_cases(db)

    return [
        {
            "case_id": case.case_id,
            "transaction_id": case.transaction_id,
            "reconciliation_status": case.reconciliation_status,
            "priority": case.priority,
            "requires_human_review": case.requires_human_review,
            "reason": case.reason,
            "status": case.status,
            "assigned_to": case.assigned_to,
            "created_at": case.created_at,
            "updated_at": case.updated_at,
            "resolved_at": case.resolved_at,
            "resolution_notes": case.resolution_notes,
        }
        for case in exception_cases
    ]

@app.get("/exceptions/{case_id}")
def get_exception_case_data(
    case_id: str,
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    
    """
    Retrieve one exception case by case ID.
    """
    try:
         authorize(
            role=identity.role,
            action=ACTION_VIEW,
        )
    except AuthorizationError as exc:
         raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    case = get_exception_case(
        db=db,
        case_id=case_id,
    )

    if case is None:
        raise HTTPException(
            status_code=404,
            detail=f"Exception case '{case_id}' was not found.",
        )

    return {
        "case_id": case.case_id,
        "transaction_id": case.transaction_id,
        "reconciliation_status": case.reconciliation_status,
        "priority": case.priority,
        "requires_human_review": case.requires_human_review,
        "reason": case.reason,
        "status": case.status,
        "assigned_to": case.assigned_to,
        "created_at": case.created_at,
        "updated_at": case.updated_at,
        "resolved_at": case.resolved_at,
        "resolution_notes": case.resolution_notes,
    }

@app.patch("/exceptions/{case_id}")
def update_exception_case_data(
    case_id: str,
    request: ExceptionCaseUpdateRequest,
    identity: EmployeeIdentity = Depends(
        get_current_employee
    ),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    Update operational fields of an exception case.

    Core reconciliation facts remain immutable.
    """

    try:
     case = update_exception_case_authorized(
        db=db,
        case_id=case_id,
        identity=identity,
        status=request.status,
        assigned_to=request.assigned_to,
        resolution_notes=request.resolution_notes,
    )
    except AuthorizationError as exc:
        raise HTTPException(
            status_code=403,
            detail=str(exc),
        ) from exc

    
    

        

    except RepositoryError as exc:
        if "was not found" in str(exc):
            raise HTTPException(
                status_code=404,
                detail=str(exc),
            ) from exc

        raise HTTPException(
            status_code=500,
            detail=str(exc),
        ) from exc

    return {
        "status": "updated",
        "exception_case": {
            "case_id": case.case_id,
            "transaction_id": case.transaction_id,
            "reconciliation_status": case.reconciliation_status,
            "priority": case.priority,
            "requires_human_review": case.requires_human_review,
            "reason": case.reason,
            "status": case.status,
            "assigned_to": case.assigned_to,
            "created_at": case.created_at,
            "updated_at": case.updated_at,
            "resolved_at": case.resolved_at,
            "resolution_notes": case.resolution_notes,
        },
    }