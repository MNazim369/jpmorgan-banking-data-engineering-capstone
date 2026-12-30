"""Source-specific entry point for salesforce local ingestion."""
from pathlib import Path

from src.ingestion.local_ingestion import SOURCE_FILES


def source_files(raw_dir: Path) -> list[Path]:
    """Return configured local files for this source system."""
    return [raw_dir / rel for name, rel in SOURCE_FILES.items() if name.startswith("salesforce")]
