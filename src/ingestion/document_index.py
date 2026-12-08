import re
import json

from collections import Counter
from pathlib import Path

from src.config import EXPORT_DIR, DATA_DIR


JOB_REFERENCE = re.compile(
    r"(?:IM|EX)\d{6}",
    re.IGNORECASE,
)

RESTRICTED_PATTERN = re.compile(
    r"passport|pasport|nric|mykad|"
    r"identity|identity.card|"
    r"ic.copy|id.copy|kad.pengenalan|"
    r"signature|bank.statement",
    re.IGNORECASE,
)


def classify_document(path):

    name = path.stem.lower()

    if RESTRICTED_PATTERN.search(
        path.as_posix()
    ):
        return "restricted"

    if path.suffix.lower() == ".eml":
        return "email"

    if "packing" in name:
        return "packing_list"

    if "invoice" in name:
        return "invoice"

    if re.search(
        r"bill.of.lading|(?:^|[_-])bl(?:[_-]|$)",
        name,
    ):
        return "bill_of_lading"

    if "permit" in name:
        return "permit"

    if "declaration" in name or "customs" in name:
        return "customs"

    if "delivery" in name:
        return "delivery"

    if "arrival" in name:
        return "arrival_notice"

    if "bundle" in name:
        return "mixed_bundle"

    return "unclassified"


def build_document_index():

    records = []

    for path in sorted(EXPORT_DIR.rglob("*")):

        if not path.is_file():
            continue

        if path.suffix.lower() not in (
            ".pdf", ".eml"
        ):
            continue

        relative = path.relative_to(
            EXPORT_DIR
        ).as_posix()

        references = sorted({
            match.upper()
            for match in JOB_REFERENCE.findall(
                relative
            )
        })

        category = classify_document(
            Path(relative)
        )

        records.append({
            "source": relative,
            "category": category,
            "job_references": references,
            "size_bytes": path.stat().st_size,
            "review_required": True,
            "ai_eligible": False,
        })

    target = DATA_DIR / "document_index.json"

    target.write_text(
        json.dumps(records, indent=2),
        encoding="utf-8",
    )

    counts = Counter(
        row["category"]
        for row in records
    )

    print("=" * 45)
    print("DOCUMENT EVIDENCE INVENTORY")
    print("=" * 45)

    for category, count in sorted(counts.items()):
        print(f"{category}: {count}")

    print("\nTotal documents:", len(records))

    print(
        "Documents linked by job reference:",
        sum(
            bool(row["job_references"])
            for row in records
        ),
    )

    print("AI eligible documents: 0")
    print("External AI requests: NO")

    return records


if __name__ == "__main__":
    build_document_index()
