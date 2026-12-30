
"""Run the local banking pipeline from raw data through Gold reporting."""
import argparse
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Make the repository root available for project imports.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion.local_ingestion import ingest_all
from src.transformations.bronze_to_silver import run_bronze_to_silver
from src.transformations.silver_to_gold import run_silver_to_gold


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true")
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "raw"
    )
    args = parser.parse_args()

    bronze = PROJECT_ROOT / "data" / "bronze"
    silver = PROJECT_ROOT / "data" / "silver"
    gold = PROJECT_ROOT / "data" / "gold"

    if args.reset:
        for path in (bronze, silver, gold):
            if path.exists():
                shutil.rmtree(path)

    print("STEP 1: INGEST RAW TO BRONZE")
    ingest_all(args.raw_dir, bronze)

    print("STEP 2: BRONZE TO SILVER")
    run_bronze_to_silver(bronze, silver)

    print("STEP 3: SILVER TO GOLD")
    run_silver_to_gold(silver, gold)

    print("PIPELINE COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
