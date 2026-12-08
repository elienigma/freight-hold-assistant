from collections import Counter
from pathlib import Path
import hashlib
import json

from src.config import EXPORT_DIR, COMPANY_DIR, DATA_DIR


def file_hash(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def scan_directory(root, category):
    if not root.is_dir():
        raise FileNotFoundError(
            f"Source directory missing: {category}"
        )

    records = []

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue

        records.append({
            "category": category,
            "relative_path": path.relative_to(root).as_posix(),
            "extension": path.suffix.lower(),
            "size_bytes": path.stat().st_size,
            "sha256": file_hash(path),
        })

    return records


def build_inventory():
    records = (
        scan_directory(EXPORT_DIR, "exports")
        + scan_directory(COMPANY_DIR, "company_files")
    )

    counts = Counter(
        record["extension"] for record in records
    )

    categories = Counter(
        record["category"] for record in records
    )

    output = {
        "total_files": len(records),
        "file_types": dict(counts),
        "categories": dict(categories),
        "files": records,
    }

    target = DATA_DIR / "source_inventory.json"

    target.write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    print("=" * 45)
    print("FREIGHT SOURCE INVENTORY")
    print("=" * 45)

    for category, count in categories.items():
        print(f"{category}: {count}")

    print("\nFile types:")

    for extension, count in sorted(counts.items()):
        print(f"  {extension}: {count}")

    print(f"\nTotal files: {len(records)}")
    print("Inventory saved locally.")
    print("Legacy database accessed: NO")

    return output


if __name__ == "__main__":
    build_inventory()
