

import pytest

from backend.ingestion import (
    IngestionError,
    ingest_settlements,
    ingest_transactions,
    load_csv,
)


def test_ingest_transaction_from_external_input():
    rows = [
        {
            "transaction_id": "TXN-USER-001",
            "merchant_id": "MERCHANT-001",
            "amount_minor": "125000",
            "currency": "INR",
            "transaction_type": "payment",
            "status": "successful",
            "occurred_at": "2026-08-25T10:30:00+00:00",
            "reference_id": "REF-001",
        }
    ]

    transactions = ingest_transactions(rows)

    assert len(transactions) == 1
    assert transactions[0].transaction_id == "TXN-USER-001"
    assert transactions[0].amount_minor == 125000
    assert transactions[0].currency == "INR"


def test_ingest_settlement_from_external_input():
    rows = [
        {
            "settlement_id": "SET-001",
            "transaction_id": "TXN-USER-001",
            "settled_amount_minor": "125000",
            "currency": "INR",
            "settlement_status": "settled",
            "settled_at": "2026-08-25T11:00:00+00:00",
        }
    ]

    settlements = ingest_settlements(rows)

    assert len(settlements) == 1
    assert settlements[0].transaction_id == "TXN-USER-001"
    assert settlements[0].settled_amount_minor == 125000


def test_invalid_transaction_is_rejected():
    rows = [
        {
            "transaction_id": "TXN-INVALID",
            "merchant_id": "MERCHANT-001",
            "amount_minor": "-500",
            "currency": "INR",
            "transaction_type": "payment",
            "status": "successful",
            "occurred_at": "2026-08-25T10:30:00+00:00",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_transactions(rows)


def test_unknown_transaction_field_is_rejected():
    rows = [
        {
            "transaction_id": "TXN-001",
            "merchant_id": "MERCHANT-001",
            "amount_minor": "1000",
            "currency": "INR",
            "transaction_type": "payment",
            "status": "successful",
            "occurred_at": "2026-08-25T10:30:00+00:00",
            "unexpected_field": "should-not-be-accepted",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_transactions(rows)


def test_missing_csv_file_is_rejected():
    with pytest.raises(IngestionError):
        load_csv("data/file-that-does-not-exist.csv")

def test_invalid_transaction_datetime_is_rejected():
    rows = [
        {
            "transaction_id": "TXN-BAD-DATE-001",
            "merchant_id": "MERCHANT-001",
            "amount_minor": "1000",
            "currency": "INR",
            "transaction_type": "payment",
            "status": "successful",
            "occurred_at": "not-a-datetime",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_transactions(rows)


def test_missing_transaction_required_field_is_rejected():
    rows = [
        {
            "transaction_id": "TXN-MISSING-001",
            "merchant_id": "MERCHANT-001",
            "currency": "INR",
            "transaction_type": "payment",
            "status": "successful",
            "occurred_at": "2026-08-25T10:30:00+00:00",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_transactions(rows)


def test_invalid_settlement_datetime_is_rejected():
    rows = [
        {
            "settlement_id": "SET-BAD-DATE-001",
            "transaction_id": "TXN-001",
            "settled_amount_minor": "1000",
            "currency": "INR",
            "settlement_status": "settled",
            "settled_at": "not-a-datetime",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_settlements(rows)


def test_missing_settlement_required_field_is_rejected():
    rows = [
        {
            "settlement_id": "SET-MISSING-001",
            "transaction_id": "TXN-001",
            "currency": "INR",
            "settlement_status": "settled",
            "settled_at": "2026-08-25T11:00:00+00:00",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_settlements(rows)


def test_invalid_settlement_is_rejected():
    rows = [
        {
            "settlement_id": "SET-INVALID-001",
            "transaction_id": "TXN-001",
            "settled_amount_minor": "-100",
            "currency": "INR",
            "settlement_status": "settled",
            "settled_at": "2026-08-25T11:00:00+00:00",
        }
    ]

    with pytest.raises(IngestionError):
        ingest_settlements(rows)


def test_empty_csv_header_is_rejected(tmp_path):
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("", encoding="utf-8")

    with pytest.raises(IngestionError):
        load_csv(csv_file)


def test_csv_rows_are_loaded(tmp_path):
    csv_file = tmp_path / "transactions.csv"
    csv_file.write_text(
        "transaction_id,merchant_id,amount_minor,currency,"
        "transaction_type,status,occurred_at\n"
        "TXN-CSV-001,MERCHANT-001,1000,INR,payment,"
        "successful,2026-08-25T10:30:00+00:00\n",
        encoding="utf-8",
    )

    rows = load_csv(csv_file)

    assert len(rows) == 1
    assert rows[0]["transaction_id"] == "TXN-CSV-001"