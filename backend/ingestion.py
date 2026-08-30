import csv
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from backend.schemas import SettlementRecord, Transaction


class IngestionError(Exception):
    """Raised when external financial data cannot be ingested safely."""


def _parse_datetime(value: Any) -> datetime:
    """
    Convert an external datetime value into a Python datetime.

    ISO-8601 datetime strings are expected from external sources.
    """
    if isinstance(value, datetime):
        return value

    if not isinstance(value, str) or not value.strip():
        raise IngestionError("A valid occurred_at/settled_at value is required.")

    try:
        return datetime.fromisoformat(value.strip())
    except ValueError as exc:
        raise IngestionError(
            f"Invalid datetime value: {value!r}"
        ) from exc


def ingest_transactions(
    rows: list[dict[str, Any]],
) -> list[Transaction]:
    """
    Validate and convert external transaction records.

    No financial transaction data is hard-coded here.
    All records come from the caller.
    """
    transactions: list[Transaction] = []

    for row_number, row in enumerate(rows, start=1):
        try:
            normalized_row = dict(row)

            normalized_row["amount_minor"] = int(
                normalized_row["amount_minor"]
            )

            normalized_row["occurred_at"] = _parse_datetime(
                normalized_row["occurred_at"]
            )

            transactions.append(
                Transaction.model_validate(normalized_row)
            )

        except (
    KeyError,
    ValueError,
    TypeError,
    ValidationError,
    IngestionError,
) as exc:
            raise IngestionError(
                f"Invalid transaction record at row {row_number}: {exc}"
            ) from exc

    return transactions


def ingest_settlements(
    rows: list[dict[str, Any]],
) -> list[SettlementRecord]:
    """
    Validate and convert external settlement records.

    No settlement data is hard-coded here.
    All records come from the caller.
    """
    settlements: list[SettlementRecord] = []

    for row_number, row in enumerate(rows, start=1):
        try:
            normalized_row = dict(row)

            normalized_row["settled_amount_minor"] = int(
                normalized_row["settled_amount_minor"]
            )

            normalized_row["settled_at"] = _parse_datetime(
                normalized_row["settled_at"]
            )

            settlements.append(
                SettlementRecord.model_validate(normalized_row)
            )

        except (
    KeyError,
    ValueError,
    TypeError,
    ValidationError,
    IngestionError,
) as exc:
            raise IngestionError(
                f"Invalid settlement record at row {row_number}: {exc}"
            ) from exc

    return settlements


def load_csv(path: str | Path) -> list[dict[str, str]]:
    """
    Load external CSV data into dictionaries.

    This function does not assume any specific financial records.
    """
    file_path = Path(path)

    if not file_path.exists():
        raise IngestionError(
            f"Input file does not exist: {file_path}"
        )

    if not file_path.is_file():
        raise IngestionError(
            f"Input path is not a file: {file_path}"
        )

    try:
        with file_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                raise IngestionError(
                    "CSV file does not contain a header row."
                )

            return [
                dict(row)
                for row in reader
            ]

    except OSError as exc:
        raise IngestionError(
            f"Unable to read CSV file: {file_path}"
        ) from exc