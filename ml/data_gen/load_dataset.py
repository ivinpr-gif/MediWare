"""Helper wrapper in /ml/data_gen/ to regenerate or inspect synthetic pharmacy data."""

from pathlib import Path
import subprocess
import sys


def regenerate(catalog_csv: str, out_dir: str) -> None:
    """Invoke the seeded synthetic dataset generator."""
    script = Path(__file__).parent / "generate_dataset.py"
    subprocess.check_call([sys.executable, str(script), catalog_csv, out_dir])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python load_dataset.py <catalog_csv> <out_dir>")
        sys.exit(1)
    regenerate(sys.argv[1], sys.argv[2])
