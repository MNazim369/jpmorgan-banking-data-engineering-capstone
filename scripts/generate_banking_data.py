"""Generate deterministic synthetic banking source data for local development."""
from __future__ import annotations

import argparse
import csv
import random
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def write_csv(path: Path, rows: Iterable[dict], fieldnames: list[str], overwrite: bool) -> int:
    """Write records to CSV; preserve an existing file unless overwrite is requested."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        print(f"SKIP existing file (use --overwrite to replace): {path}")
        return 0
    count = 0
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
            count += 1
    print(f"WROTE {count:>7} rows: {path}")
    return count


def generate(output_dir: Path, customers: int, transactions: int, seed: int, overwrite: bool) -> dict[str, int]:
    """Generate related synthetic datasets across five fictional source systems."""
    if customers < 1 or transactions < 1:
        raise ValueError("customers and transactions must both be positive")
    rng = random.Random(seed)
    today = date.today()
    customer_rows = []
    for i in range(1, customers + 1):
        customer_rows.append({
            "customer_id": f"C{i:07d}",
            "first_name": f"Customer{i}",
            "last_name": f"Demo{i}",
            "email": f"customer{i}@example.test",
            "city": ["Mumbai", "Pune", "Hyderabad", "Nagpur", "Delhi"][i % 5],
            "segment": ["RETAIL", "PREMIUM", "SME"][i % 3],
            "status": "ACTIVE" if i % 17 else "INACTIVE",
            "updated_at": (datetime.now(UTC) - timedelta(days=rng.randint(0, 300))).isoformat(),
        })
    account_rows = []
    for i in range(1, customers + 1):
        account_rows.append({
            "account_id": f"A{i:08d}",
            "customer_id": f"C{i:07d}",
            "account_type": ["SAVINGS", "CURRENT", "SALARY"][i % 3],
            "currency": "INR",
            "account_status": "OPEN" if i % 23 else "CLOSED",
            "opened_date": (today - timedelta(days=rng.randint(30, 2500))).isoformat(),
            "balance": f"{rng.uniform(1000, 900000):.2f}",
        })
    transaction_rows = []
    for i in range(1, transactions + 1):
        customer_no = rng.randint(1, customers)
        amount = round(rng.uniform(50, 150000), 2)
        if i % 97 == 0:
            amount = -amount  # deliberate quality defect
        transaction_rows.append({
            "transaction_id": f"T{i:010d}",
            "account_id": f"A{customer_no:08d}",
            "customer_id": f"C{customer_no:07d}",
            "transaction_ts": (datetime.now(UTC) - timedelta(minutes=rng.randint(1, 500000))).isoformat(),
            "business_date": (today - timedelta(days=rng.randint(0, 365))).isoformat(),
            "transaction_type": ["DEBIT", "CREDIT", "TRANSFER"][i % 3],
            "amount": f"{amount:.2f}",
            "currency": "INR",
            "status": ["SUCCESS", "SUCCESS", "PENDING", "FAILED"][i % 4],
            "source_channel": ["MOBILE", "ATM", "BRANCH", "UPI"][i % 4],
        })
    # Add a duplicate transaction intentionally so deduplication can be demonstrated.
    if transaction_rows:
        transaction_rows.append(dict(transaction_rows[0]))

    branches = [
        {"branch_id": "B001", "branch_name": "Mumbai Central", "city": "Mumbai", "region": "WEST"},
        {"branch_id": "B002", "branch_name": "Pune Camp", "city": "Pune", "region": "WEST"},
        {"branch_id": "B003", "branch_name": "Hyderabad Hitech", "city": "Hyderabad", "region": "SOUTH"},
        {"branch_id": "B004", "branch_name": "Nagpur Main", "city": "Nagpur", "region": "CENTRAL"},
    ]
    loan_rows = []
    for i in range(1, max(2, customers // 3) + 1):
        customer_no = ((i - 1) % customers) + 1
        loan_rows.append({
            "loan_id": f"L{i:07d}",
            "customer_id": f"C{customer_no:07d}",
            "branch_id": branches[i % len(branches)]["branch_id"],
            "loan_type": ["HOME", "PERSONAL", "AUTO"][i % 3],
            "principal_amount": f"{rng.uniform(100000, 5000000):.2f}",
            "outstanding_amount": f"{rng.uniform(50000, 3500000):.2f}",
            "loan_status": ["ACTIVE", "ACTIVE", "CLOSED"][i % 3],
            "disbursement_date": (today - timedelta(days=rng.randint(10, 1800))).isoformat(),
        })
    crm_rows = [
        {"crm_update_id": f"CRM{i:07d}", "customer_id": f"C{i:07d}",
         "relationship_manager": f"RM{(i % 12) + 1:02d}", "preferred_contact": "EMAIL",
         "updated_at": datetime.now(UTC).isoformat()}
        for i in range(1, customers + 1)
    ]
    pos_rows = []
    for i in range(1, max(10, transactions // 5) + 1):
        pos_rows.append({
            "pos_transaction_id": f"P{i:09d}",
            "branch_id": branches[i % len(branches)]["branch_id"],
            "business_date": (today - timedelta(days=rng.randint(0, 365))).isoformat(),
            "amount": f"{rng.uniform(100, 50000):.2f}",
            "currency": "INR",
            "status": "SUCCESS" if i % 9 else "FAILED",
        })
    customer_changes = [
        {"change_id": f"CHG{i:07d}", "customer_id": f"C{i:07d}",
         "city": ["Mumbai", "Pune", "Hyderabad", "Nagpur"][i % 4],
         "segment": ["RETAIL", "PREMIUM", "SME"][i % 3],
         "effective_at": (datetime.now(UTC) - timedelta(days=i % 30)).isoformat()}
        for i in range(1, customers + 1) if i % 5 == 0
    ]

    datasets = [
        ("mysql/customers.csv", customer_rows, list(customer_rows[0])),
        ("mysql/accounts.csv", account_rows, list(account_rows[0])),
        ("mysql/customer_changes.csv", customer_changes,
         ["change_id", "customer_id", "city", "segment", "effective_at"]),
        ("teradata/transactions.csv", transaction_rows, list(transaction_rows[0])),
        ("sap_hana/branches.csv", branches, list(branches[0])),
        ("sap_hana/loans.csv", loan_rows, list(loan_rows[0])),
        ("salesforce/customers_crm.csv", crm_rows, list(crm_rows[0])),
        ("pos/branch_pos.csv", pos_rows, list(pos_rows[0])),
    ]
    counts = {}
    for relative, rows, fields in datasets:
        counts[relative] = write_csv(output_dir / relative, rows, fields, overwrite)
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=1000)
    parser.add_argument("--transactions", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=27)
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "data" / "raw")
    parser.add_argument("--overwrite", action="store_true", help="Replace existing generated CSV files.")
    args = parser.parse_args()
    generate(args.output_dir, args.customers, args.transactions, args.seed, args.overwrite)


if __name__ == "__main__":
    main()
