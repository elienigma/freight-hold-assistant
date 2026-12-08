from collections import Counter

from src.ingestion.documents import extract_pdf

from src.ingestion.ocr_linker import (
    classify_ocr_text,
    RESTRICTED_PATTERN,
)

from src.ingestion.document_fields import (
    extract_fields,
)


SUPPORTED_CATEGORIES = {
    "bill_of_lading",
    "invoice",
    "packing_list",
    "declaration_k1",
    "declaration_k2",
}


def extract_screened_fields(
    pages,
    source,
    matcher,
    expected_job,
):

    categories = [
        classify_ocr_text(page["text"])
        for page in pages
    ]

    if not categories:

        return []

    blocked = {
        "restricted",
        "unclassified",
        "insufficient_text",
    }

    if any(
        category in blocked
        for category in categories
    ):

        return []

    matches = set()

    for page in pages:

        matches.update(
            matcher(page["text"])
        )

    if matches != {expected_job}:

        return []

    documents = []

    for number, page in enumerate(pages, 1):

        category = categories[number - 1]

        if category not in SUPPORTED_CATEGORIES:
            continue

        result = extract_fields(
            page["text"],
            source,
            number,
        )

        if not result:
            continue

        if result.get("document_type") != category:
            continue

        result["extraction_method"] = "local_ocr"

        result["verified"] = False
        result["review_required"] = True
        result["ai_eligible"] = False

        documents.append(result)

    return documents


def extract_ocr_document(
    path,
    record,
    matcher,
    expected_job,
):

    if record.get("ocr_status") not in (
        "completed",
        "linked",
    ):

        return []

    if record.get("link_status") != "linked":

        return []

    if record.get("job_references") != [
        expected_job
    ]:

        return []

    if RESTRICTED_PATTERN.search(path.stem):

        return []

    pages = extract_pdf(path)

    return extract_screened_fields(
        pages,
        record["source"],
        matcher,
        expected_job,
    )


if __name__ == "__main__":

    import json

    from src.config import DATA_DIR, EXPORT_DIR

    from src.ingestion.evidence_linker import (
        EvidenceLinker,
    )

    records = json.loads(
        (DATA_DIR / "linked_evidence.json").read_text(
            encoding="utf-8"
        )
    )

    linker = EvidenceLinker()

    counts = Counter()
    categories = Counter()
    fields = Counter()

    root = EXPORT_DIR.resolve()

    for record in records:

        if record.get("ocr_status") not in (
            "completed",
            "linked",
        ):

            continue

        if record.get("link_status") != "linked":
            continue

        references = record.get(
            "job_references", []
        )

        if len(references) != 1:
            continue

        path = (
            EXPORT_DIR / record["source"]
        ).resolve()

        if not path.is_relative_to(root):
            continue

        counts["documents_examined"] += 1

        try:

            documents = extract_ocr_document(
                path,
                record,
                linker.match,
                references[0],
            )

            if not documents:

                counts["no_usable_fields"] += 1
                continue

            counts["documents_with_fields"] += 1

            for document in documents:

                categories[
                    document["document_type"]
                ] += 1

                for field in (
                    "consignee",
                    "buyer",
                    "importer",
                    "exporter",
                    "weight_kg",
                    "quantity",
                    "description",
                ):

                    if document.get(field) is not None:

                        fields[field] += 1

        except Exception:

            counts["extraction_failed"] += 1

    print("OCR FIELD EXTRACTION")

    print("Coverage:", dict(counts))
    print("Document types:", dict(categories))
    print("Extracted fields:", dict(fields))

    print("Raw field values persisted: NO")
    print("External AI requests: NO")
    print("Customer delivery authorized: NO")
