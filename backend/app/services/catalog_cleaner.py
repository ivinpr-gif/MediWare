"""Catalogue cleaning, normalization, deduplication, and quality reporting."""

import csv
import io
import json
import re
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.models.medicine import Medicine

THERAPEUTIC_TO_CATEGORY: Dict[str, str] = {
    "antibiotic": "Antibiotic / Anti-infective",
    "analgesic": "Analgesic / Antipyretic",
    "antacid": "Gastrointestinal",
    "antihistamine": "Allergy & Respiratory",
    "bronchodilator": "Allergy & Respiratory",
    "antidiabetic": "Antidiabetic",
    "antihypertensive": "Cardiovascular",
    "diuretic": "Cardiovascular",
    "corticosteroid": "Corticosteroid",
    "antidepressant": "Neuropathic / Pain (CNS)",
    "other": "General / Other",
}

_PUNCT_RE = re.compile(r"[^a-z0-9\s]+")
_SPACE_RE = re.compile(r"\s+")


def normalize_text(value: Optional[str]) -> str:
    """Lowercase, strip punctuation, and collapse whitespace for matching."""
    if not value:
        return ""
    cleaned = _PUNCT_RE.sub(" ", value.lower())
    return _SPACE_RE.sub(" ", cleaned).strip()


def _parse_optional_float(raw: Optional[str]) -> Optional[float]:
    if raw is None:
        return None
    s = raw.strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _parse_bool(raw: Optional[str]) -> bool:
    return (raw or "").strip().lower() in {"true", "1", "yes"}


@dataclass
class CatalogQualityReport:
    """Data quality summary produced during catalogue cleaning and ingestion."""

    total_rows_read: int = 0
    rows_loaded: int = 0
    exact_duplicates_removed: int = 0
    missing_composition_count: int = 0
    missing_category_derived_count: int = 0
    missing_strength_count: int = 0
    missing_pack_metadata_count: int = 0
    discontinued_count: int = 0
    mrp_nonpositive_nullified: int = 0
    mrp_high_outliers_gt_10000: int = 0
    in_inventory_universe_count: int = 0


def clean_catalog_rows(raw_rows: Iterable[Dict[str, str]]) -> Tuple[List[Dict], CatalogQualityReport]:
    """Clean, normalize, and deduplicate raw medicine catalogue rows."""
    report = CatalogQualityReport()
    dedup_map: Dict[Tuple[str, str, str, str, str, str], Dict] = {}

    for row in raw_rows:
        report.total_rows_read += 1

        brand_name = _SPACE_RE.sub(" ", (row.get("brand_name") or "").strip())
        if not brand_name:
            continue
        manufacturer = _SPACE_RE.sub(" ", (row.get("manufacturer") or "Unknown").strip())
        dosage_form = (row.get("dosage_form") or "").strip().lower() or None
        generic_name = _SPACE_RE.sub(" ", (row.get("generic_name") or "").strip()) or None
        strength = _SPACE_RE.sub(" ", (row.get("strength") or "").strip()) or None
        pack_size = _parse_optional_float(row.get("pack_size"))
        pack_unit = (row.get("pack_unit") or "").strip().lower() or None
        therapeutic_class = (row.get("therapeutic_class") or "").strip().lower() or "other"
        raw_category = (row.get("category") or "").strip()
        composition = (row.get("composition") or "").strip() or None
        is_discontinued = _parse_bool(row.get("is_discontinued"))
        in_universe = _parse_bool(row.get("in_inventory_universe"))

        if not composition:
            report.missing_composition_count += 1
        if not raw_category:
            report.missing_category_derived_count += 1
            category = THERAPEUTIC_TO_CATEGORY.get(therapeutic_class, "General / Other")
        else:
            category = raw_category

        if not strength:
            report.missing_strength_count += 1
        if pack_size is None or not pack_unit:
            report.missing_pack_metadata_count += 1
        if is_discontinued:
            report.discontinued_count += 1

        mrp = _parse_optional_float(row.get("mrp_inr"))
        if mrp is not None and mrp <= 0:
            report.mrp_nonpositive_nullified += 1
            mrp = None
        elif mrp is not None and mrp > 10000:
            report.mrp_high_outliers_gt_10000 += 1

        try:
            num_active = int(float(row.get("num_active_ingredients") or 1))
        except ValueError:
            num_active = 1

        src_id_raw = (row.get("product_id") or "").strip()
        source_product_id = int(src_id_raw) if src_id_raw.isdigit() else None

        norm_parts = [brand_name, generic_name or "", strength or "", dosage_form or ""]
        normalized_name = normalize_text(" ".join(norm_parts))

        record = {
            "source_product_id": source_product_id,
            "brand_name": brand_name,
            "normalized_name": normalized_name,
            "manufacturer": manufacturer,
            "dosage_form": dosage_form,
            "pack_size": pack_size,
            "pack_unit": pack_unit,
            "mrp_inr": mrp,
            "generic_name": generic_name,
            "strength": strength,
            "num_active_ingredients": max(1, num_active),
            "therapeutic_class": therapeutic_class,
            "category": category,
            "composition": composition,
            "is_discontinued": is_discontinued,
            "in_inventory_universe": in_universe,
        }

        dedup_key = (
            normalize_text(brand_name),
            normalize_text(manufacturer),
            dosage_form or "",
            normalize_text(strength),
            f"{pack_size:.2f}" if pack_size is not None else "",
            pack_unit or "",
        )
        existing = dedup_map.get(dedup_key)
        if existing is not None:
            report.exact_duplicates_removed += 1
            # Prefer stocked universe items and non-discontinued items
            existing_score = (int(existing["in_inventory_universe"]), int(not existing["is_discontinued"]))
            new_score = (int(in_universe), int(not is_discontinued))
            if new_score > existing_score:
                dedup_map[dedup_key] = record
        else:
            dedup_map[dedup_key] = record

    cleaned = list(dedup_map.values())
    report.rows_loaded = len(cleaned)
    report.in_inventory_universe_count = sum(1 for r in cleaned if r["in_inventory_universe"])
    return cleaned, report


def _iter_csv_rows_from_source(source_path: Path) -> Iterable[Dict[str, str]]:
    if source_path.suffix.lower() == ".zip":
        with zipfile.ZipFile(source_path, "r") as zf:
            names = zf.namelist()
            target = next((n for n in names if n.endswith("medicine_catalog.csv")), None)
            if target is None:
                target = next((n for n in names if n.endswith(".csv")), None)
            if not target:
                raise FileNotFoundError(f"No medicine catalogue CSV found in {source_path}")
            with zf.open(target) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace", newline=""))
                for row in reader:
                    yield row
    else:
        csv_path = source_path / "medicine_catalog.csv" if source_path.is_dir() else source_path
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                yield row


def ingest_catalog(
    db: Session,
    source_path: Path,
    replace_existing: bool = True,
    chunk_size: int = 10000,
    report_output_path: Optional[Path] = None,
) -> CatalogQualityReport:
    """Load cleaned medicines into the database and optionally write a JSON quality report."""
    cleaned_rows, report = clean_catalog_rows(_iter_csv_rows_from_source(source_path))

    if replace_existing:
        db.execute(delete(Medicine))
        db.commit()
    else:
        existing_ids = set(db.execute(select(Medicine.source_product_id)).scalars().all())
        cleaned_rows = [r for r in cleaned_rows if r["source_product_id"] not in existing_ids]

    for start in range(0, len(cleaned_rows), chunk_size):
        batch = cleaned_rows[start : start + chunk_size]
        db.execute(insert(Medicine), batch)
    db.commit()

    if report_output_path is not None:
        report_output_path.parent.mkdir(parents=True, exist_ok=True)
        report_output_path.write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")

    return report
