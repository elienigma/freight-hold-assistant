import argparse
import json
import re
import time

from collections import Counter

import pymupdf

from src.config import DATA_DIR, EXPORT_DIR

from src.ingestion.documents import extract_pdf

from src.ingestion.evidence_linker import (
    EvidenceLinker,
)


RESTRICTED_PATTERN = re.compile(
    r"\b("
    r"passport|pasport|mykad|nric|"
    r"identity\s+card|kad\s+pengenalan|"
    r"bank\s+statement|birth\s+certificate|"
    r"driving\s+licen[cs]e"
    r")\b",
    re.IGNORECASE,
)


def classify_ocr_text(text):

    if RESTRICTED_PATTERN.search(text):

        return "restricted"

    if re.search(
        r"\b\d{6}[- ]\d{2}[- ]\d{4}\b",
        text,
    ):

        return "restricted"

    if len(text.strip()) < 40:

        return "insufficient_text"

    title = text.strip().splitlines()[0].strip().upper()

    allowed_titles = {
        "BILL OF LADING": "bill_of_lading",
        "COMMERCIAL INVOICE": "invoice",
        "PACKING LIST": "packing_list",
        "CUSTOMS DECLARATION FORM K1": "declaration_k1",
        "CUSTOMS DECLARATION FORM K2": "declaration_k2",
        "DELIVERY ORDER": "delivery_order",
        "ARRIVAL NOTICE": "arrival_notice",
    }

    return allowed_titles.get(
        title,
        "unclassified",
    )


def process_ocr(limit=10):

    index_file = DATA_DIR / "linked_evidence.json"

    records = json.loads(
        index_file.read_text(encoding="utf-8")
    )

    linker = EvidenceLinker()

    counts = Counter()

    root = EXPORT_DIR.resolve()

    started = time.monotonic()

    for record in records:

        if counts["attempted"] >= limit:
            break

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

        if RESTRICTED_PATTERN.search(path.stem):

            record["ocr_status"] = "restricted"

            counts["restricted_filename"] += 1
            continue

        try:

            with pymupdf.open(path) as document:

                if len(document) != 1:

                    counts["bundle_deferred"] += 1
                    continue

            counts["attempted"] += 1

            pages = extract_pdf(path)

            text = "\n".join(
                page["text"]
                for page in pages
            )

            category = classify_ocr_text(text)

            record["ocr_category"] = category
            record["review_required"] = True
            record["ai_eligible"] = False

            if category in (
                "restricted",
                "unclassified",
                "insufficient_text",
            ):

                record["ocr_status"] = category

                counts[category] += 1

                continue

            matches = sorted(
                set(linker.match(text))
                | set(record.get("job_references", []))
            )

            record["ocr_status"] = "completed"

            record["ocr_matches"] = matches

            record["association_verified"] = False

            if len(matches) == 1:

                record["job_references"] = matches

                record["link_status"] = "linked"

                record["association_method"] = (
                    "local_ocr_reference"
                )

                counts["linked"] += 1

            elif len(matches) > 1:

                record["job_references"] = matches

                record["link_status"] = "ambiguous"

                counts["ambiguous"] += 1

            else:

                counts["no_reference"] += 1

            counts["completed"] += 1

        except Exception:

            record["ocr_status"] = "failed"

            counts["failed"] += 1

    temporary = index_file.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(records, indent=2),
        encoding="utf-8",
    )

    temporary.replace(index_file)

    elapsed = time.monotonic() - started

    print("=" * 45)
    print("LOCAL OCR PROCESSING")
    print("=" * 45)

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("Elapsed seconds:", round(elapsed, 2))

    if counts["attempted"]:

        print(
            "Average seconds per attempt:",
            round(elapsed / counts["attempted"], 2),
        )

    print(
        "Total linked evidence:",
        sum(
            record["link_status"] == "linked"
            for record in records
        ),
    )

    print("Raw OCR text persisted: NO")
    print("External AI requests: NO")
    print("Customer delivery authorized: NO")

    return counts


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=10,
    )

    args = parser.parse_args()

    if args.limit < 1:

        parser.error("Limit must be positive")

    process_ocr(args.limit)
