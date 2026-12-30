"""Clean Bronze records into Silver datasets and quarantine invalid transactions."""
from __future__ import annotations

from pathlib import Path

from src.common.io_utils import read_csv, write_csv
from src.quality.data_quality import validate_transactions


def run_bronze_to_silver(bronze_dir: Path, silver_dir: Path) -> dict[str, int]:
    """Create cleaned Silver tables from the local Bronze CSV tables."""
    silver_dir.mkdir(parents=True, exist_ok=True)
    customers = read_csv(bronze_dir / "mysql_customers.csv")
    accounts = read_csv(bronze_dir / "mysql_accounts.csv")
    transactions = read_csv(bronze_dir / "teradata_transactions.csv")
    branches = read_csv(bronze_dir / "sap_branches.csv")
    loans = read_csv(bronze_dir / "sap_loans.csv")
    crm = read_csv(bronze_dir / "salesforce_customers.csv")
    pos = read_csv(bronze_dir / "pos_transactions.csv")

    customer_ids = {r["customer_id"] for r in customers if r.get("customer_id")}
    clean_customers = [r for r in customers if r.get("customer_id") and r.get("email")]
    clean_accounts = [r for r in accounts if r.get("account_id") and r.get("customer_id") in customer_ids]
    account_ids = {r["account_id"] for r in clean_accounts}
    clean_tx, rejected_tx = validate_transactions(transactions, account_ids)
    branch_ids = {r["branch_id"] for r in branches}
    clean_loans = [r for r in loans if r.get("customer_id") in customer_ids and r.get("branch_id") in branch_ids]
    clean_crm = [r for r in crm if r.get("customer_id") in customer_ids]
    clean_pos = [r for r in pos if r.get("branch_id") in branch_ids]

    tables = {
        "customers": clean_customers, "accounts": clean_accounts,
        "transactions": clean_tx, "branches": branches, "loans": clean_loans,
        "customers_crm": clean_crm, "branch_pos": clean_pos,
    }
    for name, rows in tables.items():
        write_csv(silver_dir / f"{name}.csv", rows)
    write_csv(silver_dir / "quarantine" / "transactions_rejected.csv", rejected_tx)
    counts = {name: len(rows) for name, rows in tables.items()}
    counts["transactions_rejected"] = len(rejected_tx)
    print("SILVER:", counts)
    return counts
