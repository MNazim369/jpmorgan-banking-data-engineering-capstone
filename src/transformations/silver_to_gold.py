"""Build business-facing Gold reporting tables from Silver CSV datasets."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from src.common.io_utils import read_csv, write_csv


def run_silver_to_gold(silver_dir: Path, gold_dir: Path) -> dict[str, int]:
    """Generate customer, account, transaction, loan, branch and revenue reports."""
    gold_dir.mkdir(parents=True, exist_ok=True)
    customers = read_csv(silver_dir / "customers.csv")
    accounts = read_csv(silver_dir / "accounts.csv")
    transactions = read_csv(silver_dir / "transactions.csv")
    loans = read_csv(silver_dir / "loans.csv")
    branches = read_csv(silver_dir / "branches.csv")
    crm = read_csv(silver_dir / "customers_crm.csv")
    pos = read_csv(silver_dir / "branch_pos.csv")

    crm_by_customer = {r["customer_id"]: r for r in crm}
    accounts_by_customer: dict[str, list[dict]] = defaultdict(list)
    for row in accounts:
        accounts_by_customer[row["customer_id"]].append(row)
    tx_by_account: dict[str, list[dict]] = defaultdict(list)
    daily: dict[str, dict] = defaultdict(lambda: {"transaction_count": 0, "total_amount": 0.0})
    revenue = defaultdict(float)
    for row in transactions:
        tx_by_account[row["account_id"]].append(row)
        day = row["business_date"][:10]
        daily[day]["transaction_count"] += 1
        daily[day]["total_amount"] += float(row["amount"])
        revenue[row["transaction_type"]] += float(row["amount"])

    customer_360 = []
    for customer in customers:
        cid = customer["customer_id"]
        customer_accounts = accounts_by_customer.get(cid, [])
        customer_360.append({
            "customer_id": cid, "customer_name": f'{customer.get("first_name", "")} {customer.get("last_name", "")}'.strip(),
            "city": customer.get("city", ""), "segment": customer.get("segment", ""),
            "account_count": len(customer_accounts),
            "total_balance": f'{sum(float(a.get("balance") or 0) for a in customer_accounts):.2f}',
            "relationship_manager": crm_by_customer.get(cid, {}).get("relationship_manager", ""),
        })
    account_summary = []
    for account in accounts:
        txs = tx_by_account.get(account["account_id"], [])
        account_summary.append({
            "account_id": account["account_id"], "customer_id": account["customer_id"],
            "account_type": account.get("account_type", ""), "balance": account.get("balance", "0"),
            "transaction_count": len(txs),
            "transaction_amount": f'{sum(float(t["amount"]) for t in txs):.2f}',
        })
    daily_summary = [
        {"business_date": day, "transaction_count": values["transaction_count"],
         "total_amount": f'{values["total_amount"]:.2f}'}
        for day, values in sorted(daily.items())
    ]
    loan_summary = []
    for loan_type in sorted({r.get("loan_type", "") for r in loans}):
        subset = [r for r in loans if r.get("loan_type") == loan_type]
        loan_summary.append({
            "loan_type": loan_type, "loan_count": len(subset),
            "principal_amount": f'{sum(float(r["principal_amount"]) for r in subset):.2f}',
            "outstanding_amount": f'{sum(float(r["outstanding_amount"]) for r in subset):.2f}',
        })
    pos_by_branch = defaultdict(float)
    for row in pos:
        if row.get("status") == "SUCCESS":
            pos_by_branch[row["branch_id"]] += float(row["amount"])
    branch_performance = []
    for branch in branches:
        branch_performance.append({
            "branch_id": branch["branch_id"], "branch_name": branch.get("branch_name", ""),
            "city": branch.get("city", ""), "pos_revenue": f'{pos_by_branch[branch["branch_id"]]:.2f}',
        })
    revenue_metrics = [
        {"transaction_type": kind, "total_amount": f"{amount:.2f}"}
        for kind, amount in sorted(revenue.items())
    ]
    tables = {
        "customer_360": customer_360, "account_summary": account_summary,
        "daily_transaction_summary": daily_summary, "loan_portfolio_summary": loan_summary,
        "branch_performance": branch_performance, "revenue_metrics": revenue_metrics,
    }
    for name, rows in tables.items():
        write_csv(gold_dir / f"{name}.csv", rows)
    counts = {name: len(rows) for name, rows in tables.items()}
    print("GOLD:", counts)
    return counts
