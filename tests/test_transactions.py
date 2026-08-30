from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from backend.schemas import Transaction


def test_valid_transaction():
    transaction = Transaction(
        transaction_id="TXN-001",
        merchant_id="MERCHANT-001",
        amount_minor=125075,
        currency="INR",
        transaction_type="payment",
        status="successful",
        occurred_at=datetime.now(timezone.utc),
    )

    assert transaction.amount_minor == 125075
    assert transaction.currency == "INR"
    assert transaction.status == "successful"


def test_negative_amount_is_rejected():
    with pytest.raises(ValidationError):
        Transaction(
            transaction_id="TXN-002",
            merchant_id="MERCHANT-001",
            amount_minor=-100,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
        )


def test_invalid_transaction_type_is_rejected():
    with pytest.raises(ValidationError):
        Transaction(
            transaction_id="TXN-003",
            merchant_id="MERCHANT-001",
            amount_minor=1000,
            currency="INR",
            transaction_type="invalid",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
        )


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        Transaction(
            transaction_id="TXN-004",
            merchant_id="MERCHANT-001",
            amount_minor=1000,
            currency="INR",
            transaction_type="payment",
            status="successful",
            occurred_at=datetime.now(timezone.utc),
            unknown_field="should_fail",
        )