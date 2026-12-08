import json

from collections import Counter, defaultdict
from pathlib import Path

from src.config import DATA_DIR, EXPORT_DIR

from src.ingestion.document_fields import (
    extract_native_document,
)


def link_invoice_records(records, extracted):

    invoices = defaultdict(list)
    packing_lists = defaultdict(list)

    counts = Counter()

    for record in records:

        source = record["source"]

        documents = extracted.get(source, [])

        if len(documents) != 1:
            continue

        document = documents[0]

        reference = str(
            document.get("invoice_reference") or ""
        ).strip()

        if not reference:
            continue

        document_type = document.get("document_type")

        if document_type == "invoice":

            invoices[reference].append(record)

        elif document_type == "packing_list":

            packing_lists[reference].append(record)

    for reference, invoice_records in invoices.items():

        packing_records = packing_lists.get(
            reference, []
        )

        if (
            len(invoice_records) != 1
            or len(packing_records) != 1
        ):

            counts["non_unique_or_missing_match"] += 1
            continue

        invoice = invoice_records[0]
        packing = packing_records[0]

        if invoice.get("link_status") != "unlinked":

            counts["existing_association_preserved"] += 1
            continue

        if invoice.get("job_references"):

            counts["conflicting_association"] += 1
            continue

        references = packing.get(
            "job_references", []
        )

        if (
            packing.get("link_status") != "linked"
            or len(references) != 1
        ):

            counts["packing_list_not_uniquely_linked"] += 1
            continue

        invoice["job_references"] = list(references)

        invoice["link_status"] = "linked"

        invoice["association_method"] = (
            "unique_invoice_reference"
        )

        invoice["association_source"] = (
            packing["source"]
        )

        invoice["association_verified"] = False
        invoice["review_required"] = True
        invoice["ai_eligible"] = False

        counts["invoices_linked"] += 1

    return counts


def enhance_invoice_links():

    index_file = DATA_DIR / "linked_evidence.json"

    records = json.loads(
        index_file.read_text(encoding="utf-8")
    )

    extracted = {}

    root = EXPORT_DIR.resolve()

    for record in records:

        source = record["source"]

        path = (EXPORT_DIR / source).resolve()

        if not path.is_relative_to(root):
            continue

        if not path.is_file():
            continue

        if path.suffix.lower() != ".pdf":
            continue

        if record.get("extraction_status") != "completed":
            continue

        prefix = path.stem.split("_")[0].upper()

        if prefix not in ("INV", "PL"):
            continue

        try:

            extracted[source] = (
                extract_native_document(path)
            )

        except Exception:

            continue

    before = Counter(
        record["link_status"]
        for record in records
    )

    result = link_invoice_records(
        records,
        extracted,
    )

    after = Counter(
        record["link_status"]
        for record in records
    )

    temporary = index_file.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(records, indent=2),
        encoding="utf-8",
    )

    temporary.replace(index_file)

    print("=" * 45)
    print("INVOICE REFERENCE LINKING")
    print("=" * 45)

    print("Before:", dict(before))
    print("After:", dict(after))

    for key, value in sorted(result.items()):

        print(f"{key}: {value}")

    print("Total evidence records:", len(records))

    print(
        "AI eligible records:",
        sum(
            bool(record.get("ai_eligible"))
            for record in records
        ),
    )

    print("Raw invoice references exported: NO")
    print("External AI requests: NO")

    return result


if __name__ == "__main__":

    enhance_invoice_links()
