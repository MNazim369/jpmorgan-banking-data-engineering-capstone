"""Small, dependency-free CSV and filesystem helpers."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def read_csv(path: Path) -> list[dict[str, str]]:
    """Read a CSV file as dictionaries, returning an empty list for a missing file."""
    if not path.exists():
        raise FileNotFoundError(f"Required source file not found: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    """Write dictionaries to CSV, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    if not fieldnames:
        fieldnames = ["_empty"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def count_csv_rows(path: Path) -> int:
    """Count data rows in a CSV without loading the full file into memory."""
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return max(0, sum(1 for _ in csv.DictReader(handle)))
