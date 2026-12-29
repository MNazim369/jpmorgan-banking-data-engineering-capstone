from pathlib import Path
import csv

base = Path("data/raw")

for file in base.rglob("*.csv"):
    with open(file, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = sum(1 for _ in reader)

    print(file, "Rows:", rows)