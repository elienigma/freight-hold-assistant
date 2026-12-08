import json
import time

from collections import Counter

import pymupdf

from src.config import DATA_DIR, EXPORT_DIR

from src.ingestion.documents import extract_pdf

from src.ingestion.evidence_linker import (
    EvidenceLinker,
)

from src.ingestion.ocr_linker import (
    classify_ocr_text,
    RESTRICTED_PATTERN,
)


def evaluate_bundle(pages, matcher):

    categories = [
        classify_ocr_text(page["text"])
        for page in pages
    ]

    result = {
        "page_count": len(pages),
        "page_categories": categories,
        "job_references": [],
        "review_required": True,
        "ai_eligible": False,
    }

    if "restricted" in categories:

        result["status"] = "restricted"
        return result

    if not categories or any(
        category in (
            "unclassified",
            "insufficient_text",
        )
        for category in categories
    ):

        result["status"] = "manual_review"
        return result

    matches = set()

    for page in pages:

        matches.update(
            matcher(page["text"])
        )

    result["job_references"] = sorted(matches)

    if len(matches) == 1:

        result["status"] = "linked"

    elif len(matches) > 1:

        result["status"] = "ambiguous"

    else:

        result["status"] = "no_reference"

    return result


def process_bundles():

    index_file = DATA_DIR / "linked_evidence.json"

    records = json.loads(
        index_file.read_text(encoding="utf-8")
    )

    linker = EvidenceLinker()

    root = EXPORT_DIR.resolve()

    counts = Counter()

    started = time.monotonic()

    for record in records:

        if record.get("extraction_status") != "ocr_required":
            continue

        if record.get("ocr_status"):
            continue

        path = (
            EXPORT_DIR / record["source"]
        ).resolve()

        if not path.is_relative_to(root):

            counts["unsafe_path"] += 1
            continue

        if not path.is_file():

            counts["missing_file"] += 1
            continue

        try:

            with pymupdf.open(path) as document:

                page_count = len(document)

            if page_count <= 1:
                continue

            counts["attempted"] += 1
            counts["pages_examined"] += page_count

            record["review_required"] = True
            record["ai_eligible"] = False

            if RESTRICTED_PATTERN.search(path.stem):

                record["ocr_status"] = "restricted"

                counts["restricted"] += 1
                continue

            pages = extract_pdf(path)

            if len(pages) != page_count:

                record["ocr_status"] = "manual_review"

                counts["incomplete_extraction"] += 1
                continue

            result = evaluate_bundle(
                pages,
                linker.match,
            )

            status = result["status"]

            record["ocr_status"] = status

            record["ocr_category"] = "mixed_bundle"

            record["page_categories"] = (
                result["page_categories"]
            )

            record["association_verified"] = False

            if status in ("linked", "ambiguous"):

                matches = sorted(
                    set(result["job_references"])
                    | set(record.get("job_references", []))
                )

                status = (
                    "linked"
                    if len(matches) == 1
                    else "ambiguous"
                )

                record["ocr_status"] = status
                record["job_references"] = matches
                record["link_status"] = status

                record["association_method"] = (
                    "local_ocr_bundle"
                )

            counts[status] += 1

        except Exception:

            record["ocr_status"] = "failed"
            record["ai_eligible"] = False
            record["review_required"] = True

            counts["failed"] += 1

    temporary = index_file.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(records, indent=2),
        encoding="utf-8",
    )

    temporary.replace(index_file)

    print("=" * 45)
    print("MULTI-PAGE OCR BUNDLE PROCESSING")
    print("=" * 45)

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print(
        "Elapsed seconds:",
        round(time.monotonic() - started, 2),
    )

    print("Raw OCR text persisted: NO")
    print("External AI requests: NO")
    print("Customer delivery authorized: NO")

    return counts


if __name__ == "__main__":

    process_bundles()
