"""Data quality checks for core banking entities."""
from __future__ import annotations

from datetime import date
from typing import Any


def is_valid_date(value: str) -> bool:
    """Return True when value is a valid ISO date."""
    try:
        date.fromisoformat(value[:10])
        return True
    except (TypeError, ValueError):
        return False


def validate_transactions(rows: list[dict[str, Any]], valid_accounts: set[str]) -> tuple[list[dict], list[dict]]:
    """Split transactions into accepted and quarantined records."""
    accepted, rejected = [], []
    seen: set[str] = set()
    for row in rows:
        reason = ""
        transaction_id = str(row.get("transaction_id", "")).strip()
        account_id = str(row.get("account_id", "")).strip()
        try:
            amount = float(row.get("amount", ""))
        except (TypeError, ValueError):
            amount = 0.0
            reason = "INVALID_AMOUNT"
        if not reason and not transaction_id:
            reason = "MISSING_TRANSACTION_ID"
        elif not reason and transaction_id in seen:
            reason = "DUPLICATE_TRANSACTION_ID"
        elif not reason and account_id not in valid_accounts:
            reason = "UNKNOWN_ACCOUNT_ID"
        elif not reason and amount <= 0:
            reason = "NON_POSITIVE_AMOUNT"
        elif not reason and not is_valid_date(str(row.get("business_date", ""))):
            reason = "INVALID_BUSINESS_DATE"
        if reason:
            rejected.append({**row, "_reject_reason": reason})
        else:
            seen.add(transaction_id)
            accepted.append({**row, "amount": f"{amount:.2f}"})
    return accepted, rejected


def validate_foreign_key(rows: list[dict], field: str, valid_keys: set[str]) -> list[dict]:
    """Return rows whose foreign key exists in the supplied parent-key set."""
    return [row for row in rows if str(row.get(field, "")) in valid_keys]
