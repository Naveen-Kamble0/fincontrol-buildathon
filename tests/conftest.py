import os

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker

load_dotenv(".env.test", override=True)

from backend.database import Base
from backend.models import (
    EmployeeAccountRecord,
    EmployeeSecurityAuditRecord,
    EmployeeSessionRecord,
    ExceptionCaseAuditRecord,
    ExceptionCaseRecord,
    SettlementRecordDB,
    TransactionRecord,
)


TEST_DATABASE_URL = os.getenv("DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "Test DATABASE_URL is not configured."
    )


test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)

TestSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
)


@pytest.fixture(scope="session", autouse=True)
def test_database():
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(autouse=True)
def clean_database():
    """
    Give every test a clean database state.

    Tests must not depend on data created by another test.
    """

    db = TestSessionLocal()

    try:
        db.execute(delete(EmployeeSecurityAuditRecord))
        db.execute(delete(EmployeeSessionRecord))
        db.execute(delete(EmployeeAccountRecord))
        db.execute(delete(ExceptionCaseAuditRecord))
        db.execute(delete(ExceptionCaseRecord))
        db.execute(delete(SettlementRecordDB))
        db.execute(delete(TransactionRecord))
        db.commit()

        yield

    finally:
        db.rollback()
        db.close()