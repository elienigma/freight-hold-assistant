import re

from collections import Counter

import pymupdf as fitz

from src.config import EXPORT_DIR


FIELD_PATTERNS = {
    "consignee": r"\bconsignee\b",
    "gross_weight": r"\bgross\s*(weight|wt)\b",
    "net_weight": r"\bnet\s*(weight|wt)\b",
    "quantity": r"\b(quantity|qty|packages|cartons)\b",
    "description": r"\bdescription\b",
    "bill_of_lading": r"\bbill\s+of\s+lading\b",
    "invoice": r"\b(commercial\s+invoice|invoice)\b",
    "packing_list": r"\bpacking\s+list\b",
    "declaration": r"\b(customs\s+declaration|declaration)\b",
}


def inspect_documents():

    counts = Counter()
    field_counts = Counter()
    prefixes = Counter()

    for path in sorted(EXPORT_DIR.rglob("*.pdf")):

        counts["pdf_files"] += 1

        prefix = re.split(
            r"[_\-\d]",
            path.stem.upper(),
            maxsplit=1,
        )[0]

        prefixes[prefix or "UNKNOWN"] += 1

        try:

            with fitz.open(path) as document:

                counts["pages"] += len(document)

                text = "\n".join(
                    page.get_text()
                    for page in document
                )

                if len(text.strip()) < 40:

                    counts["ocr_required"] += 1
                    continue

                counts["native_text_available"] += 1

                for field, pattern in FIELD_PATTERNS.items():

                    if re.search(
                        pattern,
                        text,
                        re.IGNORECASE,
                    ):

                        field_counts[field] += 1

        except Exception:

            counts["extraction_failed"] += 1

    print("DOCUMENT STRUCTURE DIAGNOSTICS")

    print("\nDocument statistics:")

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("\nRecognized field labels:")

    for key, value in sorted(field_counts.items()):

        print(f"{key}: {value}")

    print("\nRecognized filename categories:")

    allowed = {
        "BL", "INV", "INVOICE", "PL",
        "PACKING", "K1", "K2", "CUS",
        "CUSTOMS", "DECLARATION", "PERMIT",
        "BUNDLE", "SCAN", "DOC", "AN", "DO",
    }

    safe_prefixes = Counter()

    for prefix, count in prefixes.items():

        category = (
            prefix if prefix in allowed
            else "OTHER"
        )

        safe_prefixes[category] += count

    for key, value in sorted(safe_prefixes.items()):

        print(f"{key}: {value}")

    print("\nRaw document content exported: NO")
    print("OCR performed: NO")
    print("External AI requests: NO")


if __name__ == "__main__":

    inspect_documents()
