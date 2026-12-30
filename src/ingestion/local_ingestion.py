"""Local-file ingestion adapter used to simulate five banking source systems."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from src.common.io_utils import read_csv, write_csv

SOURCE_FILES = {
    "mysql_customers": "mysql/customers.csv",
    "mysql_accounts": "mysql/accounts.csv",
    "mysql_customer_changes": "mysql/customer_changes.csv",
    "teradata_transactions": "teradata/transactions.csv",
    "sap_branches": "sap_hana/branches.csv",
    "sap_loans": "sap_hana/loans.csv",
    "salesforce_customers": "salesforce/customers_crm.csv",
    "pos_transactions": "pos/branch_pos.csv",
}


def ingest_all(raw_dir: Path, bronze_dir: Path, batch_id: str | None = None) -> dict[str, int]:
    """Copy each source dataset into Bronze with ingestion metadata."""
    batch = batch_id or str(uuid4())
    ingested_at = datetime.now(UTC).isoformat()
    counts: dict[str, int] = {}
    for table_name, relative_path in SOURCE_FILES.items():
        source_path = raw_dir / relative_path
        rows = read_csv(source_path)
        enriched = [
            {**row, "_source_system": table_name.split("_")[0].upper(),
             "_batch_id": batch, "_ingested_at": ingested_at}
            for row in rows
        ]
        target = bronze_dir / f"{table_name}.csv"
        write_csv(target, enriched)
        counts[table_name] = len(enriched)
        print(f"BRONZE {table_name}: {len(enriched)} rows")
    return counts
