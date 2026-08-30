from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.sessions import (
    SessionError,
    authenticate_session,
)
from backend.identity import EmployeeIdentity


def get_current_employee(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> EmployeeIdentity:
    """
    Authenticate the employee using a session bearer token.

    Expected header:

        Authorization: Bearer <session-token>

    The employee identity is reconstructed from the server-side
    session and current employee account.
    """

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )

    scheme, separator, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not separator or not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication header.",
        )

    try:
        return authenticate_session(
            db=db,
            token=token,
        )

    except SessionError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
        ) from exc