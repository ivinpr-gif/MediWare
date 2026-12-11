"""CLI script to clean, deduplicate, and load the medicine catalogue."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.core.database import SessionLocal
from app.services.catalog_cleaner import ingest_catalog


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and load medicine catalogue into MediFind DB.")
    parser.add_argument("--source", required=True, help="Path to medicine_catalog.csv or pharmacy_dataset.zip")
    parser.add_argument(
        "--report",
        default=str(Path(__file__).resolve().parents[3] / "ml" / "reports" / "catalog_quality_report.json"),
        help="Path to write JSON data quality report",
    )
    parser.add_argument("--append", action="store_true", help="Append only new source_product_ids instead of replacing")
    args = parser.parse_args()

    with SessionLocal() as db:
        report = ingest_catalog(
            db=db,
            source_path=Path(args.source),
            replace_existing=not args.append,
            report_output_path=Path(args.report),
        )
    print(json.dumps(asdict(report), indent=2))


if __name__ == "__main__":
    main()
