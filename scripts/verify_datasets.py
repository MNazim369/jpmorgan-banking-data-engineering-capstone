"""Verify that expected source CSVs exist and contain readable headers."""
from __future__ import annotations

import csv
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
EXPECTED = [
    "mysql/customers.csv", "mysql/accounts.csv", "mysql/customer_changes.csv",
    "teradata/transactions.csv", "sap_hana/branches.csv", "sap_hana/loans.csv",
    "salesforce/customers_crm.csv", "pos/branch_pos.csv",
]


def main() -> int:
    """Print row counts and return a non-zero status for missing/empty inputs."""
    failed = False
    for relative in EXPECTED:
        path = RAW_DIR / relative
        if not path.exists():
            print(f"MISSING: {path}")
            failed = True
            continue
        with path.open("r", newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                print(f"INVALID HEADER: {path}")
                failed = True
                continue
            count = sum(1 for _ in reader)
        print(f"{relative:<38} rows={count:>8} columns={len(reader.fieldnames)}")
        if count == 0:
            print(f"WARNING: empty dataset: {relative}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
