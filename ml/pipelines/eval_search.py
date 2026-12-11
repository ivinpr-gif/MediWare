"""Evaluate the MediFind hybrid search pipeline on search_logs.csv."""

import argparse
import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import SessionLocal
from app.services.search_service import SearchService


def evaluate_search(zip_or_dir: Path, sample_size: int = 500, out_path: Path | None = None) -> dict:
    rows = []
    if zip_or_dir.suffix.lower() == ".zip":
        with zipfile.ZipFile(zip_or_dir, "r") as zf:
            target = next(n for n in zf.namelist() if n.endswith("search_logs.csv"))
            with zf.open(target) as raw:
                reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="replace", newline=""))
                for i, r in enumerate(reader):
                    if i >= sample_size:
                        break
                    rows.append(r)
    else:
        with (zip_or_dir / "search_logs.csv").open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            for i, r in enumerate(reader):
                if i >= sample_size:
                    break
                rows.append(r)

    total = 0
    mol_top1 = 0
    mol_top5 = 0
    prod_total = 0
    prod_top1 = 0
    prod_top5 = 0
    by_typo: dict[str, dict[str, int]] = defaultdict(lambda: {"n": 0, "mol_top1": 0, "mol_top5": 0})

    with SessionLocal() as db:
        svc = SearchService(db)
        for i, r in enumerate(rows, start=1):
            res = svc.search_medicines(q=r["query_text"], limit=5, log_search=False)
            if i % 50 == 0:
                print(f"Evaluated {i}/{len(rows)} queries...", flush=True)
            gt_mol = r["gt_intended_molecule"].strip().lower()
            gt_pid = int(r["gt_intended_product_id"]) if r["gt_intended_product_id"].strip().isdigit() else None
            typo = r["gt_typo_type"].strip() or "none"

            top_mols = [(c.generic_name or "").strip().lower() for c in res.results]
            top_pids = [c.source_product_id for c in res.results]

            total += 1
            by_typo[typo]["n"] += 1
            if top_mols and top_mols[0] == gt_mol:
                mol_top1 += 1
                by_typo[typo]["mol_top1"] += 1
            if gt_mol in top_mols:
                mol_top5 += 1
                by_typo[typo]["mol_top5"] += 1

            if gt_pid is not None:
                prod_total += 1
                if top_pids and top_pids[0] == gt_pid:
                    prod_top1 += 1
                if gt_pid in top_pids:
                    prod_top5 += 1

    summary = {
        "sample_size": total,
        "molecule_top1_acc": round(mol_top1 / total, 4) if total else 0.0,
        "molecule_top5_acc": round(mol_top5 / total, 4) if total else 0.0,
        "product_eval_count": prod_total,
        "product_top1_acc": round(prod_top1 / prod_total, 4) if prod_total else 0.0,
        "product_top5_acc": round(prod_top5 / prod_total, 4) if prod_total else 0.0,
        "by_typo_type": {
            k: {
                "n": v["n"],
                "molecule_top1_acc": round(v["mol_top1"] / v["n"], 4),
                "molecule_top5_acc": round(v["mol_top5"] / v["n"], 4),
            }
            for k, v in sorted(by_typo.items())
        },
    }

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Benchmark MediFind search pipeline on search_logs.csv")
    parser.add_argument("--source", required=True, help="Path to pharmacy_dataset.zip or folder")
    parser.add_argument("--sample", type=int, default=400)
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parents[1] / "reports" / "search_benchmark.json"),
    )
    args = parser.parse_args()
    res = evaluate_search(Path(args.source), sample_size=args.sample, out_path=Path(args.out))
    print(json.dumps(res, indent=2))
