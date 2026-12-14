"""Shared CSV settlement helpers for the local mock billers."""

import csv
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO

from flask import Response

SETTLEMENT_COLUMNS = (
    "paylink_reference",
    "biller_transaction_id",
    "service_id",
    "amount",
    "currency",
    "status",
    "settled_at",
)


def utc_timestamp() -> str:
    """Return an ISO-8601 UTC timestamp ending in Z."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def create_settlement_record(
    data: dict,
    transaction_id: str,
    status: str,
    *,
    amount_override=None,
) -> dict[str, str]:
    """Build one normalized row from a mock biller's payment request."""
    amount = amount_override
    if amount is None:
        amount = data.get("amount")
    if amount is None and data.get("amount_piasters") is not None:
        amount = Decimal(str(data["amount_piasters"])) / Decimal("100")

    try:
        amount_text = format(Decimal(str(amount)).quantize(Decimal("0.01")), "f")
    except (InvalidOperation, TypeError, ValueError):
        amount_text = ""

    return {
        "paylink_reference": str(data.get("paylink_reference", "")),
        "biller_transaction_id": transaction_id,
        "service_id": str(data.get("service_id", "")),
        "amount": amount_text,
        "currency": str(data.get("currency", "EGP")),
        "status": status,
        "settled_at": utc_timestamp(),
    }


def settlement_csv_response(records: list[dict], requested_date: str | None) -> Response:
    """Return the requested UTC day's settlement rows as a downloadable CSV."""
    if requested_date:
        try:
            date.fromisoformat(requested_date)
        except ValueError:
            return Response(
                "date must use YYYY-MM-DD format\n",
                status=400,
                mimetype="text/plain",
            )
        day = requested_date
    else:
        day = datetime.now(timezone.utc).date().isoformat()

    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=SETTLEMENT_COLUMNS)
    writer.writeheader()
    for record in records:
        if record.get("settled_at", "").startswith(day):
            writer.writerow(record)

    response = Response(output.getvalue(), mimetype="text/csv; charset=utf-8")
    response.headers["Content-Disposition"] = f'attachment; filename="settlement-{day}.csv"'
    return response
