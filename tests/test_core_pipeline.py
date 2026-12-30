"""Integration tests for the local banking pipeline."""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_generator_and_pipeline(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "generate_banking_data.py"),
         "--customers", "20", "--transactions", "100", "--seed", "27",
         "--output-dir", str(raw), "--overwrite"],
        check=True,
    )
    bronze, silver, gold = tmp_path / "bronze", tmp_path / "silver", tmp_path / "gold"
    from src.ingestion.local_ingestion import ingest_all
    from src.transformations.bronze_to_silver import run_bronze_to_silver
    from src.transformations.silver_to_gold import run_silver_to_gold

    ingest_all(raw, bronze, batch_id="test-batch")
    run_bronze_to_silver(bronze, silver)
    run_silver_to_gold(silver, gold)

    assert len(rows(silver / "customers.csv")) == 20
    assert len(rows(gold / "customer_360.csv")) == 20
    assert len(rows(gold / "daily_transaction_summary.csv")) > 0
    assert (silver / "quarantine" / "transactions_rejected.csv").exists()


def test_transaction_quality_quarantines_bad_rows() -> None:
    from src.quality.data_quality import validate_transactions

    data = [
        {"transaction_id": "T1", "account_id": "A1", "amount": "100", "business_date": "2026-12-01"},
        {"transaction_id": "T2", "account_id": "A1", "amount": "-2", "business_date": "2026-12-01"},
        {"transaction_id": "T1", "account_id": "A1", "amount": "100", "business_date": "2026-12-01"},
    ]
    accepted, rejected = validate_transactions(data, {"A1"})
    assert len(accepted) == 1
    assert len(rejected) == 2
